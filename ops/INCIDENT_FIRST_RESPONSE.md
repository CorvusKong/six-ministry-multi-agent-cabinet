# Incident First Response

Use this playbook for suspected privacy leak, payment manipulation, or remote takeover.

## 1) Immediate Panic (one command)

```bash
cd /home/corvus/cabinet-bots
bash ops/scripts/emergency_panic.sh
```

Optional custom alert text:

```bash
bash ops/scripts/emergency_panic.sh "[刑部紧急告警] 检测到异常，执行停机与凭据轮换。"
```

What it does:
- Sends alert to Telegram daily chat IDs
- Sends alert to Discord daily channel IDs
- Disables Telegram webhook and drops pending updates
- Stops full docker compose stack

## 2) Immediate Containment

- Rotate Telegram bot token (BotFather)
- Rotate Discord bot token (Developer Portal)
- Update `orchestrator/.env`
- Keep stack down until rotation is complete

## 3) Evidence Preservation

- Save recent audit:

```bash
# If stack is up before shutdown:
curl "http://127.0.0.1:8080/audit/recent?limit=200" > incident_audit_snapshot.json
```

- Archive container logs:

```bash
sudo docker compose -f docker-compose_mvp.yml logs > incident_docker_logs.txt
```

## 4) Recovery

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-mock up -d --build
```

Validate:

```bash
curl http://127.0.0.1:8080/health
curl "http://127.0.0.1:8080/audit/recent?limit=20"
```
