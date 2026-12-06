# Restriction Bot

Telegram bot: restricted/private chat se media download karke channel, topic ya
private chat me transfer karta hai. Rename, caption, watermark, thumbnail,
bulk copy, plans + UPI payment, premium transfer, admin panel.

## Setup
1. `cp .env.example .env`
2. Env vars bharo
3. `pip install -r requirements.txt`
4. `python gen_session.py` → SESSION_STRING
5. `python main.py`

## Deploy
Render: Blueprint import, env vars bharo. VPS: systemd unit neeche.

## Admin
`/admin` — stats, pending, users, broadcast, UPI, QR, watermark, plans, ban, grant, join.

## User
`/start` `/help` `/plans` `/setdest` `/transfer`

## VPS systemd
```ini
[Unit]
Description=Restriction Bot
After=network.target

[Service]
WorkingDirectory=/root/restriction-bot
ExecStart=/root/restriction-bot/venv/bin/python main.py
Restart=always
RestartSec=5
EnvironmentFile=/root/restriction-bot/.env

[Install]
WantedBy=multi-user.target
