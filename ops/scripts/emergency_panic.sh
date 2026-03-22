#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f orchestrator/.env ]]; then
  echo "[panic] missing orchestrator/.env" >&2
  exit 1
fi

# shellcheck disable=SC1091
set -a; source orchestrator/.env; set +a

ALERT_TEXT="${1:-[刑部红色告警] 检测到疑似隐私泄露/支付劫持/远程操控，系统进入紧急停机流程。}"

send_telegram_alert() {
  local sent=0
  [[ -z "${TELEGRAM_BOT_TOKEN:-}" ]] && return 0
  [[ -z "${TELEGRAM_DAILY_CHAT_IDS:-}" ]] && return 0

  IFS=',' read -r -a TG_IDS <<< "$TELEGRAM_DAILY_CHAT_IDS"
  for chat_id in "${TG_IDS[@]}"; do
    chat_id="$(echo "$chat_id" | xargs)"
    [[ -z "$chat_id" ]] && continue
    curl -fsS -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
      -H "Content-Type: application/json" \
      -d "{\"chat_id\":${chat_id},\"text\":\"${ALERT_TEXT}\"}" >/dev/null || true
    sent=$((sent + 1))
  done
  echo "[panic] telegram alerts attempted: $sent"
}

send_discord_alert() {
  local sent=0
  [[ -z "${DISCORD_BOT_TOKEN:-}" ]] && return 0
  [[ -z "${DISCORD_DAILY_CHANNEL_IDS:-}" ]] && return 0

  IFS=',' read -r -a DC_IDS <<< "$DISCORD_DAILY_CHANNEL_IDS"
  for ch_id in "${DC_IDS[@]}"; do
    ch_id="$(echo "$ch_id" | xargs)"
    [[ -z "$ch_id" ]] && continue
    curl -fsS -X POST "https://discord.com/api/v10/channels/${ch_id}/messages" \
      -H "Authorization: Bot ${DISCORD_BOT_TOKEN}" \
      -H "Content-Type: application/json" \
      -d "{\"content\":\"${ALERT_TEXT}\"}" >/dev/null || true
    sent=$((sent + 1))
  done
  echo "[panic] discord alerts attempted: $sent"
}

disable_telegram_webhook() {
  [[ -z "${TELEGRAM_BOT_TOKEN:-}" ]] && return 0
  curl -fsS "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/deleteWebhook?drop_pending_updates=true" >/dev/null || true
  echo "[panic] telegram webhook disabled"
}

shutdown_stack() {
  sudo docker compose -f docker-compose_mvp.yml down --remove-orphans
  echo "[panic] stack is down"
}

echo "[panic] starting emergency flow"
send_telegram_alert
send_discord_alert
disable_telegram_webhook
shutdown_stack

echo "[panic] done"
