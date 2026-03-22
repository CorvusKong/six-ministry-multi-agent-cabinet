#!/usr/bin/env bash
set -euo pipefail

cat <<'EOF'
Token rotation checklist:
1) Telegram: BotFather -> /revoke old token -> create new token
2) Discord: Developer Portal -> Bot -> Reset Token
3) Update orchestrator/.env TELEGRAM_BOT_TOKEN and DISCORD_BOT_TOKEN
4) Restart stack:
   sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-mock up -d --build
5) Verify:
   - Telegram /status returns response
   - Discord /assign in #ceo returns dispatch
6) Check audit trail:
   curl "http://127.0.0.1:8080/audit/recent?limit=20"
EOF
