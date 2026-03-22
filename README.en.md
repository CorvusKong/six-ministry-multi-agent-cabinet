# Corvus Cabinet Bots (English)

[![English](https://img.shields.io/badge/English-Current_Page-brightgreen)](README.en.md)
[![中文](https://img.shields.io/badge/中文-README.zh--CN.md-blue)](README.zh-CN.md)

A six-ministry multi-agent cabinet system (current Demo stage).

## 1. Vision

As CEO/PM, you orchestrate six department bots via Telegram and Discord to reduce effort in management, learning, health, intelligence, writing, and security.

Departments:
- Libu (HR): evaluates other bots' performance and reliability.
- Hubu (Finance): monthly revenue summary and financial daily suggestions (read-only, no payments).
- Libu PR (Learning): knowledge graph and learning plans.
- Bingbu (Ops/Health): workout and health habit planning.
- Xingbu (Audit/Security): privacy and permission governance.
- Gongbu (Research): AI news crawling, idea capture, collaboration with learning plan, writing and summaries.

## 2. Current Demo Capabilities

- Telegram CEO lane is running.
- Discord collaboration channels are running.
- Orchestrator routing and high-risk guardrail are running.
- Audit logs persist in Postgres.
- Daily memorial scheduled push (Telegram + Discord) is running.
- OpenClaw training mode (mock runtime) is running.

## 3. Folder Overview

- `orchestrator/`
  - Core orchestration service.
  - `app/main.py`: unified API entry (`/task`, `/daily-memorial`, `/audit/recent`, `/daily-memorial/push`).
  - `app/guard.py`: high-risk action blocking.
  - `app/router.py`: department routing.
  - `app/adapters/telegram.py`: Telegram command adapter.
  - `app/adapters/discord_worker.py`: Discord adapter, channel mapping, role checks.
  - `app/services/`: department execution layer.
  - `app/services/openclaw_runtime.py`: OpenClaw adapter with fallback.
  - `app/mock_openclaw.py`: local training mock runtime.
  - `app/audit_store.py`: audit persistence.
  - `app/daily_push.py`: daily memorial scheduler/pusher.
  - `policy/`: roles, cross-bot rules, allowlist, Discord routing.
  - `prompts/openclaw/`: six department prompt templates + output contract.

- `ops/`
  - `PROD_HARDENING_CHECKLIST.md`: production hardening checklist.
  - `INCIDENT_FIRST_RESPONSE.md`: incident response playbook.
  - `scripts/backup_postgres.sh`: backup.
  - `scripts/health_alert.sh`: health checks and alerts.
  - `scripts/emergency_panic.sh`: one-click emergency alert + shutdown.
  - `scripts/openclaw_real_cutover.sh`: mock-to-real OpenClaw cutover.
  - `scripts/rotate_tokens_checklist.sh`: token rotation steps.

- `data/`: Postgres/Redis data and backups.
- `logs/`: service and scheduler logs.
- `docker-compose_mvp.yml`: main stack with `discord`, `openclaw-mock`, `openclaw-real` profiles.

## 4. Multi-Agent Collaboration

1. CEO issues commands from Telegram or Discord.
2. Channel adapters receive and validate messages.
3. `guard.py` blocks high-risk actions.
4. `router.py` routes to the target department.
5. `services/__init__.py` executes:
   - `OPENCLAW_ENABLED=true`: call OpenClaw runtime first.
   - On failure: fallback to local handlers.
6. Results are written into `audit_events`.
7. Results are sent back to the originating channel.

## 5. Proper Data Feeding Strategy

Do not feed raw personal data to all bots directly.
Use layered governance:
- Raw layer: visible only to CEO + Xingbu.
- Feature layer: desensitized summaries for departments.
- Memory layer: per-department namespace.

Each memory item should include:
- source
- sensitivity level
- expiration time (TTL)
- visible departments

Support:
- revoke and forget (delete specific memory categories by command).

## 6. 4-Week Upgrade Plan

Week 1: unified JSON output contract
- `summary`, `evidence`, `confidence`, `risk_level`, `next_actions`

Week 2: task state machine
- `created -> assigned -> running -> blocked -> done`

Week 3: memory governance
- write-time desensitization, read-time filtering, TTL expiration

Week 4: switch from mock to real OpenClaw (keep fallback)
- move from rule-based responses to real reasoning collaboration.

## 7. Quick Start

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-mock up -d --build
```

## 8. Useful Commands

```bash
sudo docker compose -f docker-compose_mvp.yml ps
sudo docker compose -f docker-compose_mvp.yml logs --tail=200 orchestrator
sudo docker compose -f docker-compose_mvp.yml logs --tail=200 discord-worker
curl "http://127.0.0.1:8080/audit/recent?limit=20"
```

## 9. Security and Incident Handling

- One-click emergency shutdown:

```bash
cd /home/corvus/cabinet-bots
bash ops/scripts/emergency_panic.sh
```

- Runbooks:
  - `ops/PROD_HARDENING_CHECKLIST.md`
  - `ops/INCIDENT_FIRST_RESPONSE.md`
