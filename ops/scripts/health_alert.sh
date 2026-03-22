#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

STACK_FILE="docker-compose_mvp.yml"
FAILED=""

# Check container states
PS_OUT="$(sudo docker compose -f "$STACK_FILE" ps --format json 2>/dev/null || true)"
if [[ -z "$PS_OUT" ]]; then
  FAILED+="compose_ps_empty;"
fi

if printf '%s' "$PS_OUT" | grep -Eq '"State":"(exited|restarting|dead)"'; then
  FAILED+="container_not_healthy;"
fi

# App health checks
if ! curl -fsS --max-time 8 http://127.0.0.1:8080/health >/dev/null 2>&1; then
  FAILED+="orchestrator_health_failed;"
fi

# If anything failed, send Telegram alert if configured
if [[ -n "$FAILED" ]]; then
  if [[ -f orchestrator/.env ]]; then
    # shellcheck disable=SC1091
    set -a; source orchestrator/.env; set +a
  fi

  ALERT_TEXT="[cabinet-alert] $(hostname) ${FAILED}"
  echo "$ALERT_TEXT"

  if [[ -n "${TELEGRAM_BOT_TOKEN:-}" && -n "${TELEGRAM_DAILY_CHAT_IDS:-}" ]]; then
    IFS=',' read -r -a CHAT_IDS <<< "$TELEGRAM_DAILY_CHAT_IDS"
    for chat_id in "${CHAT_IDS[@]}"; do
      chat_id="$(echo "$chat_id" | xargs)"
      [[ -z "$chat_id" ]] && continue
      curl -fsS -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
        -H 'Content-Type: application/json' \
        -d "{\"chat_id\":${chat_id},\"text\":\"${ALERT_TEXT}\"}" >/dev/null || true
    done
  fi

  exit 1
fi

echo "[health] ok"
