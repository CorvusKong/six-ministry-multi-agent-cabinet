import asyncio
import os
from datetime import datetime, timedelta
from typing import Dict, List
from zoneinfo import ZoneInfo

import httpx

from app.audit_store import write_audit_event


def _log(message: str) -> None:
    print(message, flush=True)


def _is_true(value: str) -> bool:
    return value.lower() in {"1", "true", "yes", "on"}


def daily_push_enabled() -> bool:
    return _is_true(os.getenv("DAILY_MEMORIAL_ENABLED", "false"))


def _csv_to_ints(raw: str) -> List[int]:
    values = []
    for part in (raw or "").split(","):
        item = part.strip()
        if not item:
            continue
        try:
            values.append(int(item))
        except ValueError:
            continue
    return values


def _parse_hhmm(value: str) -> tuple[int, int]:
    try:
        hh, mm = value.strip().split(":", 1)
        hour = max(0, min(23, int(hh)))
        minute = max(0, min(59, int(mm)))
        return hour, minute
    except Exception:
        return 9, 0


async def _fetch_daily_summary(base_url: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(base_url.rstrip("/") + "/daily-memorial")
    data = resp.json()
    return data.get("summary", "[Cabinet Daily Memorial] unavailable")


async def _send_telegram(summary: str, chat_ids: List[int]) -> int:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not chat_ids:
        return 0

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    sent = 0
    async with httpx.AsyncClient(timeout=12) as client:
        for chat_id in chat_ids:
            try:
                await client.post(url, json={"chat_id": chat_id, "text": summary})
                sent += 1
            except Exception:
                continue
    return sent


async def _send_discord(summary: str, channel_ids: List[int]) -> int:
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not token or not channel_ids:
        return 0

    sent = 0
    headers = {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=12) as client:
        for channel_id in channel_ids:
            url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
            try:
                await client.post(url, headers=headers, json={"content": summary})
                sent += 1
            except Exception:
                continue
    return sent


async def push_daily_memorial_once(base_url: str | None = None) -> Dict:
    internal_base = base_url or os.getenv("ORCHESTRATOR_INTERNAL_BASE_URL", "http://127.0.0.1:8080")
    tg_chat_ids = _csv_to_ints(os.getenv("TELEGRAM_DAILY_CHAT_IDS", ""))
    discord_channels = _csv_to_ints(os.getenv("DISCORD_DAILY_CHANNEL_IDS", ""))

    summary = "[Cabinet Daily Memorial] unavailable"
    status = "ok"
    reason = None

    try:
        summary = await _fetch_daily_summary(internal_base)
    except Exception as exc:
        status = "error"
        reason = f"summary_fetch_failed:{exc.__class__.__name__}"

    tg_sent = await _send_telegram(summary, tg_chat_ids)
    dc_sent = await _send_discord(summary, discord_channels)

    detail = {
        "telegram_sent": tg_sent,
        "discord_sent": dc_sent,
        "telegram_targets": tg_chat_ids,
        "discord_targets": discord_channels,
    }

    write_audit_event(
        event_type="daily_memorial_push",
        source="scheduler",
        actor="system",
        command="daily_push",
        status=status,
        reason=reason,
        detail=detail,
    )

    return {
        "status": status,
        "reason": reason,
        "telegram_sent": tg_sent,
        "discord_sent": dc_sent,
        "summary": summary,
    }


async def run_daily_scheduler() -> None:
    timezone_name = os.getenv("DAILY_MEMORIAL_TIMEZONE", "Asia/Shanghai")
    clock = os.getenv("DAILY_MEMORIAL_TIME", "09:00")
    hour, minute = _parse_hhmm(clock)

    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        tz = ZoneInfo("UTC")
        timezone_name = "UTC"

    _log(f"daily scheduler enabled at {hour:02d}:{minute:02d} {timezone_name}")

    while True:
        now = datetime.now(tz)
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_run <= now:
            next_run = next_run + timedelta(days=1)

        sleep_seconds = max(1, int((next_run - now).total_seconds()))
        _log(f"daily scheduler sleeping {sleep_seconds}s until {next_run.isoformat()}")

        await asyncio.sleep(sleep_seconds)

        try:
            result = await push_daily_memorial_once()
            _log(f"daily memorial pushed: {result}")
        except Exception as exc:
            _log(f"daily memorial push failed: {exc}")
        await asyncio.sleep(1)
