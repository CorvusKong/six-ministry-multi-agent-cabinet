#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="${ROOT_DIR}/orchestrator/.env"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "[cutover] missing ${ENV_FILE}" >&2
  exit 1
fi

cd "$ROOT_DIR"

set_kv() {
  local key="$1"
  local value="$2"
  if grep -qE "^${key}=" "$ENV_FILE"; then
    sed -i "s#^${key}=.*#${key}=${value}#" "$ENV_FILE"
  else
    echo "${key}=${value}" >> "$ENV_FILE"
  fi
}

set_kv "OPENCLAW_ENABLED" "true"
set_kv "OPENCLAW_API_URL" "http://openclaw-real:8080"
set_kv "OPENCLAW_EXECUTE_PATH" "/v1/agent/execute"

echo "[cutover] OPENCLAW_ENABLED=true"
echo "[cutover] OPENCLAW_API_URL=http://openclaw-real:8080"

echo "[cutover] starting stack with openclaw-real profile"
sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-real up -d --build

echo "[cutover] task smoke test"
RESULT="$(curl -s -X POST http://127.0.0.1:8080/task \
  -H 'Content-Type: application/json' \
  -d '{"source":"discord","actor":"ceo","target":"gongbu","action":"news_digest","params":{"scope":"ai"}}')"

echo "$RESULT"

if echo "$RESULT" | grep -q '"execution_mode":"openclaw"'; then
  echo "[cutover] SUCCESS: openclaw execution path active"
else
  echo "[cutover] WARNING: openclaw execution not confirmed, check orchestrator logs"
fi
