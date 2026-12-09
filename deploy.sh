#!/usr/bin/env bash
# turnibot ni Linux serverga (Ubuntu/Debian) to'liq avtomatik deploy qiladi.
#
# Ishlatish:
#   ./deploy.sh root@1.2.3.4
#   ./deploy.sh ubuntu@1.2.3.4 -p 2222        # boshqa SSH port
#
# Birinchi marta ham, kodni yangilaganda ham shu buyruqning o'zi yetadi.
# Lokal .env fayl (BOT_TOKEN, ADMINS) serverga xavfsiz ko'chiriladi.

set -euo pipefail

APP_NAME="turnibot"
APP_DIR="/opt/${APP_NAME}"

# ---------- argumentlar ----------
if [[ $# -lt 1 ]]; then
  echo "Ishlatish: $0 user@server [-p port]" >&2
  exit 1
fi
TARGET="$1"; shift
SSH_PORT=22
while [[ $# -gt 0 ]]; do
  case "$1" in
    -p|--port) SSH_PORT="$2"; shift 2 ;;
    *) echo "Noma'lum argument: $1" >&2; exit 1 ;;
  esac
done

cd "$(dirname "$0")"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m✔\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m✘ %s\033[0m\n' "$*" >&2; exit 1; }

SSH_OPTS=(-p "$SSH_PORT" -o ServerAliveInterval=30 -o StrictHostKeyChecking=accept-new)

# ---------- lokal tekshiruvlar ----------
info "Lokal tekshiruvlar"
[[ -f .env ]] || die ".env topilmadi. cp .env.example .env qilib, BOT_TOKEN va ADMINS ni to'ldiring."
grep -Eq '^BOT_TOKEN=.+' .env || die ".env ichida BOT_TOKEN bo'sh"
grep -Eq '^ADMINS=.+' .env    || die ".env ichida ADMINS bo'sh"
command -v rsync >/dev/null    || die "Lokal kompyuterda rsync yo'q"
ssh "${SSH_OPTS[@]}" -o BatchMode=yes -o ConnectTimeout=10 "$TARGET" true 2>/dev/null \
  || ssh "${SSH_OPTS[@]}" -o ConnectTimeout=10 "$TARGET" true \
  || die "Serverga SSH orqali ulanib bo'lmadi: $TARGET"
ok "Tekshiruvlar o'tdi"

# ---------- server tayyorlash ----------
info "Serverni tayyorlash (paketlar, uv, papka)"
ssh "${SSH_OPTS[@]}" "$TARGET" APP_DIR="$APP_DIR" bash -s <<'REMOTE'
set -euo pipefail
SUDO=""; [[ $(id -u) -ne 0 ]] && SUDO="sudo"

if ! command -v rsync >/dev/null || ! command -v curl >/dev/null; then
  $SUDO apt-get update -qq
  $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y -qq rsync curl ca-certificates >/dev/null
fi

if [[ ! -x "$HOME/.local/bin/uv" ]]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null
fi

$SUDO mkdir -p "$APP_DIR"
$SUDO chown "$(id -un):$(id -gn)" "$APP_DIR"
REMOTE
ok "Server tayyor"

# ---------- kodni yuklash ----------
info "Kodni serverga yuklash"
rsync -az --delete \
  -e "ssh ${SSH_OPTS[*]}" \
  --exclude '.git/' --exclude '.venv/' --exclude '__pycache__/' \
  --exclude '.env' --exclude 'deploy.sh' \
  ./ "$TARGET:$APP_DIR/"
rsync -az --chmod=F600 -e "ssh ${SSH_OPTS[*]}" .env "$TARGET:$APP_DIR/.env"
ok "Kod va .env yuklandi"

# ---------- o'rnatish va ishga tushirish ----------
info "Kutubxonalarni o'rnatish va xizmatni ishga tushirish"
ssh "${SSH_OPTS[@]}" "$TARGET" APP_DIR="$APP_DIR" APP_NAME="$APP_NAME" bash -s <<'REMOTE'
set -euo pipefail
SUDO=""; [[ $(id -u) -ne 0 ]] && SUDO="sudo"
UV="$HOME/.local/bin/uv"

cd "$APP_DIR"
"$UV" sync --frozen --no-dev -q

$SUDO tee "/etc/systemd/system/${APP_NAME}.service" >/dev/null <<EOF
[Unit]
Description=${APP_NAME} Telegram bot
After=network-online.target
Wants=network-online.target

[Service]
User=$(id -un)
WorkingDirectory=${APP_DIR}
ExecStart=${UV} run --frozen --no-dev main.py
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

$SUDO systemctl daemon-reload
$SUDO systemctl enable "$APP_NAME" >/dev/null 2>&1
$SUDO systemctl restart "$APP_NAME"

sleep 4
if $SUDO systemctl is-active --quiet "$APP_NAME"; then
  echo "ACTIVE"
else
  echo "FAILED"
  $SUDO journalctl -u "$APP_NAME" -n 30 --no-pager
  exit 1
fi
REMOTE

ok "Bot ishlayapti!"
cat <<EOF

Foydali buyruqlar:
  Loglar:      ssh -p $SSH_PORT $TARGET 'sudo journalctl -u $APP_NAME -f'
  Holat:       ssh -p $SSH_PORT $TARGET 'sudo systemctl status $APP_NAME'
  To'xtatish:  ssh -p $SSH_PORT $TARGET 'sudo systemctl stop $APP_NAME'
  Yangilash:   ./deploy.sh $TARGET
EOF
