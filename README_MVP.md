# Cabinet Bots MVP (No OpenClaw)

This MVP runs a six-department orchestrator first, then you can plug OpenClaw later.

## 1. Prepare env file

```bash
cd /home/corvus/cabinet-bots
cp orchestrator/.env.example orchestrator/.env
```

Edit `orchestrator/.env` and set `TELEGRAM_BOT_TOKEN`.

Edit `orchestrator/policy/telegram-allowlist.yaml` and replace with your Telegram user/chat IDs.

## 2. Run with Docker

```bash
docker compose -f docker-compose_mvp.yml up -d --build
```

## 3. Verify API

```bash
curl http://127.0.0.1:8080/health

curl -X POST http://127.0.0.1:8080/task \
  -H "Content-Type: application/json" \
  -d '{"source":"telegram","actor":"ceo","target":"gongbu","action":"news_digest","params":{"scope":"ai"}}'

curl http://127.0.0.1:8080/daily-memorial
```

## 4. Telegram webhook setup

Point webhook to:

```text
https://<your-domain>/telegram/webhook
```

Supported Telegram commands:

```text
/brief
/risk
/status
/kpi
/assign <dept> <action> key=value key=value
/approve <task_id>
/help
```

Example:

```text
/assign gongbu news_digest scope=ai
```

## 5. Security baseline

- Sensitive actions are blocked in code: `payment_execute`, `bank_transfer`, `pii_export`, `contract_raw_download`.
- Telegram is allowlist-only.
- Payment and banking actions are not implemented in MVP.

## 6. Audit logging (Postgres)

- Every Telegram command and `/task` call is written to `audit_events`.
- Configure via `AUDIT_DB_ENABLED` and `AUDIT_DB_DSN` in `orchestrator/.env`.

Query recent events:

```bash
curl "http://127.0.0.1:8080/audit/recent?limit=20"
```

## 7. Next step (after MVP)

- Add Discord worker and bind channels to departments.
- Persist task/audit logs into Postgres.
- Replace service stubs with OpenClaw planner/executor adapter.

## 8. Discord Integration (Channel Mapping + Role Check)

1. Create a Discord bot in Discord Developer Portal and enable `MESSAGE CONTENT INTENT`.
2. Put bot token in `orchestrator/.env` as `DISCORD_BOT_TOKEN`.
3. Edit `orchestrator/policy/discord-routing.yaml`:

```yaml
guild_id: <your_guild_id>
ceo_channel_id: <your_ceo_channel_id>
channel_department_map:
  "<gongbu_channel_id>": gongbu
  "<hubu_channel_id>": hubu
allowed_role_names:
  - CEO
  - Bot-Orchestrator
department_role_names:
  gongbu: [Bot-Research]
```

4. Start Discord worker profile:

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord up -d --build
```

5. Discord commands:

```text
CEO channel: /assign <target> <action> key=value ...
Department channel: /do <action> key=value ...
```

## 9. Daily Memorial Scheduler (Telegram + Discord)

Configure in `orchestrator/.env`:

```dotenv
DAILY_MEMORIAL_ENABLED=true
DAILY_MEMORIAL_TIME=09:00
DAILY_MEMORIAL_TIMEZONE=Asia/Shanghai
TELEGRAM_DAILY_CHAT_IDS=8753825943
DISCORD_DAILY_CHANNEL_IDS=1482374368087638117
```

Restart services:

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord up -d --build
```

Manual push test:

```bash
curl -X POST http://127.0.0.1:8080/daily-memorial/push
```

Scheduler writes `daily_memorial_push` records to audit table and `/audit/recent` endpoint.

## 10. Production Hardening (Done)

Use the runbook:

```text
ops/PROD_HARDENING_CHECKLIST.md
```

Key executable scripts:

```bash
# Token rotation checklist
bash ops/scripts/rotate_tokens_checklist.sh

# One-off backup
bash ops/scripts/backup_postgres.sh

# Health and alert check
bash ops/scripts/health_alert.sh
```

Recommended cron:

```cron
*/5 * * * * cd /home/corvus/cabinet-bots && /usr/bin/bash ops/scripts/health_alert.sh >> logs/health_alert.log 2>&1
10 2 * * * cd /home/corvus/cabinet-bots && /usr/bin/bash ops/scripts/backup_postgres.sh >> logs/backup.log 2>&1
```