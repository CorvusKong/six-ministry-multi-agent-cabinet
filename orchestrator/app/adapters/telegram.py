import os
from typing import Any, Dict

import httpx
from fastapi import APIRouter

from app.audit_store import write_audit_event
from app.models import TaskRequest

router = APIRouter(prefix="/telegram", tags=["telegram"])


def _internal_base_url() -> str:
    return os.getenv("ORCHESTRATOR_INTERNAL_BASE_URL", "http://127.0.0.1:8080").rstrip("/")


async def _send_message(chat_id: int, text: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(url, json=payload)
    except Exception:
        # Do not fail webhook processing if Telegram sendMessage has transient issues.
        return


def _parse_assign(text: str) -> Dict[str, Any]:
    # /assign <dept> <action> key=value key=value
    parts = text.strip().split()
    if len(parts) < 3:
        return {"error": "format: /assign <dept> <action> [key=value ...]"}

    target = parts[1]
    action = parts[2]
    params: Dict[str, Any] = {}

    for token in parts[3:]:
        if "=" in token:
            key, value = token.split("=", 1)
            params[key] = value

    return {"target": target, "action": action, "params": params}


def _format_task_output(output: Dict[str, Any], title: str = "Task Result") -> str:
    status = output.get("status", "unknown")
    target = output.get("target", "-")
    action = output.get("action", "-")
    routed_to = output.get("routed_to") or "-"
    reason = output.get("reason")
    result = output.get("result") or {}
    summary = result.get("summary", "no summary") if isinstance(result, dict) else str(result)

    lines = [
        f"[{title}]",
        f"status: {status}",
        f"target: {target}",
        f"action: {action}",
        f"routed_to: {routed_to}",
        f"summary: {summary}",
    ]
    if reason:
        lines.append(f"reason: {reason}")
    return "\n".join(lines)


def _help_text() -> str:
    return "\n".join(
        [
            "Cabinet CEO commands:",
            "/brief - daily memorial",
            "/risk - audit risk report",
            "/status - orchestrator health",
            "/kpi - HR bot KPI digest",
            "/assign <dept> <action> key=value ...",
            "/approve <task_id> - placeholder approval",
        ]
    )


def register_telegram_webhook(app, allow_users, allow_chats):
    @router.post("/webhook")
    async def webhook(payload: Dict[str, Any]):
        message = payload.get("message", {})
        text = (message.get("text") or "").strip()
        chat = message.get("chat", {})
        from_user = message.get("from", {})

        chat_id = int(chat.get("id", 0) or 0)
        user_id = int(from_user.get("id", 0) or 0)

        if allow_users and user_id not in allow_users:
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor=str(user_id),
                command=text,
                status="ignored",
                reason="user_not_allowed",
                detail={"chat_id": chat_id},
            )
            return {"ok": True, "ignored": "user_not_allowed"}
        if allow_chats and chat_id not in allow_chats:
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor=str(user_id),
                command=text,
                status="ignored",
                reason="chat_not_allowed",
                detail={"chat_id": chat_id},
            )
            return {"ok": True, "ignored": "chat_not_allowed"}

        if text == "/brief":
            result = {"summary": "daily memorial unavailable"}
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(_internal_base_url() + "/daily-memorial")
                result = resp.json()
            except Exception:
                pass
            await _send_message(chat_id, "Daily memorial ready:\n" + result.get("summary", "no summary"))
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                status="ok",
                detail={"chat_id": chat_id},
            )
            return {"ok": True}

        if text == "/risk":
            task = TaskRequest(
                source="telegram",
                actor="ceo",
                target="xingbu",
                action="risk_report",
                params={},
            )
            output = {"status": "error", "reason": "risk_task_failed"}
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(_internal_base_url() + "/task", json=task.model_dump())
                output = resp.json()
            except Exception:
                pass
            await _send_message(chat_id, _format_task_output(output, title="Risk Report"))
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                target="xingbu",
                action="risk_report",
                status=output.get("status", "error"),
                reason=output.get("reason"),
                detail={"chat_id": chat_id, "response": output},
            )
            return {"ok": True}

        if text == "/status":
            payload = "[System Status]\nservice: unavailable"
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(_internal_base_url() + "/health")
                data = resp.json()
                payload = "\n".join(
                    [
                        "[System Status]",
                        f"ok: {data.get('ok')}",
                        f"service: {data.get('service')}",
                        f"mode: {data.get('mvp_mode')}",
                    ]
                )
            except Exception:
                pass
            await _send_message(chat_id, payload)
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                status="ok",
                detail={"chat_id": chat_id},
            )
            return {"ok": True}

        if text == "/kpi":
            task = TaskRequest(
                source="telegram",
                actor="ceo",
                target="libu",
                action="bot_kpi",
                params={},
            )
            output = {"status": "error", "reason": "kpi_task_failed"}
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(_internal_base_url() + "/task", json=task.model_dump())
                output = resp.json()
            except Exception:
                pass
            await _send_message(chat_id, _format_task_output(output, title="HR KPI"))
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                target="libu",
                action="bot_kpi",
                status=output.get("status", "error"),
                reason=output.get("reason"),
                detail={"chat_id": chat_id, "response": output},
            )
            return {"ok": True}

        if text.startswith("/assign"):
            parsed = _parse_assign(text)
            if "error" in parsed:
                await _send_message(chat_id, parsed["error"])
                write_audit_event(
                    event_type="telegram_command",
                    source="telegram",
                    actor="ceo",
                    command=text,
                    status="invalid",
                    reason="assign_format_error",
                    detail={"chat_id": chat_id},
                )
                return {"ok": True}

            task = TaskRequest(
                source="telegram",
                actor="ceo",
                target=parsed["target"],
                action=parsed["action"],
                params=parsed["params"],
            )
            output = {"status": "error", "reason": "assign_task_failed"}
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(_internal_base_url() + "/task", json=task.model_dump())
                output = resp.json()
            except Exception:
                pass
            await _send_message(chat_id, _format_task_output(output))
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                target=parsed["target"],
                action=parsed["action"],
                status=output.get("status", "error"),
                reason=output.get("reason"),
                detail={"chat_id": chat_id, "response": output},
            )
            return {"ok": True}

        if text.startswith("/approve"):
            parts = text.split(maxsplit=1)
            if len(parts) < 2:
                await _send_message(chat_id, "format: /approve <task_id>")
                write_audit_event(
                    event_type="telegram_command",
                    source="telegram",
                    actor="ceo",
                    command=text,
                    status="invalid",
                    reason="approve_format_error",
                    detail={"chat_id": chat_id},
                )
                return {"ok": True}

            task_id = parts[1].strip()
            await _send_message(
                chat_id,
                "\n".join(
                    [
                        "[Approval]",
                        f"task_id: {task_id}",
                        "status: recorded",
                        "note: MVP mode has no payment executor connected.",
                    ]
                ),
            )
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                action="approval_record",
                status="recorded",
                detail={"chat_id": chat_id, "task_id": task_id},
            )
            return {"ok": True}

        if text in {"/start", "/help"}:
            await _send_message(chat_id, _help_text())
            write_audit_event(
                event_type="telegram_command",
                source="telegram",
                actor="ceo",
                command=text,
                status="ok",
                detail={"chat_id": chat_id},
            )
            return {"ok": True}

        await _send_message(chat_id, _help_text())
        write_audit_event(
            event_type="telegram_command",
            source="telegram",
            actor="ceo",
            command=text,
            status="unknown_command",
            detail={"chat_id": chat_id},
        )
        return {"ok": True}

    app.include_router(router)
