# Production Hardening Checklist

This checklist is the operational baseline for Corvus Cabinet Bots.

## A. Token Rotation

- Rotate Telegram bot token in BotFather.
- Rotate Discord bot token in Developer Portal.
- Update `orchestrator/.env`.
- Restart stack:

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-mock up -d --build
```

- Validate both channels (`/status` and `/assign`).

## B. Least Privilege

- Discord: keep `allowed_role_names` restricted to operation roles only.
- Discord department channels: assign department-specific roles (`Bot-Research`, `Bot-Finance`, etc.).
- Telegram: allowlist only your user/chat IDs in `orchestrator/policy/telegram-allowlist.yaml`.
- Do not add payment execution tools to any department.

## C. Backup

Nightly Postgres backup:

```bash
cd /home/corvus/cabinet-bots
bash ops/scripts/backup_postgres.sh
```

- Default retention: 14 days (`RETENTION_DAYS` env override).
- Backup location: `data/backups/postgres/`.

## D. Alerting

Health check and Telegram alert script:

```bash
cd /home/corvus/cabinet-bots
bash ops/scripts/health_alert.sh
```

Suggested cron:

```cron
*/5 * * * * cd /home/corvus/cabinet-bots && /usr/bin/bash ops/scripts/health_alert.sh >> logs/health_alert.log 2>&1
10 2 * * * cd /home/corvus/cabinet-bots && /usr/bin/bash ops/scripts/backup_postgres.sh >> logs/backup.log 2>&1
```

## E. Security Ops

- Restrict `.env` file permissions to owner-only.
- Do not commit `.env` or token values.
- Replace ngrok with a stable domain + HTTPS reverse proxy for production.
- Review `/audit/recent` weekly and archive logs.

## F. Verification Commands

```bash
curl http://127.0.0.1:8080/health
curl "http://127.0.0.1:8080/audit/recent?limit=20"
sudo docker compose -f docker-compose_mvp.yml ps
```
