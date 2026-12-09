# turnibot

Telegram bot: `/add` orqali rasm, F.I.SH, guruh va telefon raqamini yig'ib, `ADMINS` ro'yxatidagi adminlarga yuboradi.

## Ishga tushirish

```bash
cp .env.example .env   # BOT_TOKEN va ADMINS ni to'ldiring
uv run main.py
```

## Deploy (Ubuntu/Debian server)

```bash
./deploy.sh root@SERVER_IP          # birinchi o'rnatish va har bir yangilash
./deploy.sh ubuntu@SERVER_IP -p 2222
```

Skript serverga `uv` o'rnatadi, kodni va `.env` ni ko'chiradi, `systemd` xizmatini yaratib botni ishga tushiradi.

Loglar: `ssh root@SERVER_IP 'journalctl -u turnibot -f'`
