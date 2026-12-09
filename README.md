# turnibot

Telegram bot: `/add` orqali rasm, F.I.SH, guruh va telefon raqamini yig'ib, `ADMINS` ro'yxatidagi adminlarga yuboradi.

## Ishga tushirish

```bash
cp .env.example .env   # BOT_TOKEN va ADMINS ni to'ldiring
uv run main.py
```

## Deploy (Ubuntu/Debian server)

Serverda:

```bash
git clone https://github.com/alisher-abdimuminov/turnibot.git
cd turnibot
./deploy.sh          # BOT_TOKEN va ADMINS ni so'raydi
```

Yangilash: `cd turnibot && ./deploy.sh` (GitHub'dan tortadi va qayta ishga tushiradi).

Loglar: `journalctl -u turnibot -f`
