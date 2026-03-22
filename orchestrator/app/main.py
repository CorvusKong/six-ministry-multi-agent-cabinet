import asyncio

from fastapi import FastAPI, HTTPException

from app.adapters.telegram import register_telegram_webhook
from app.audit_store import init_audit_table, recent_audit_events, write_audit_event
from app.guard import check_action
from app.models import TaskRequest, TaskResponse
from app.daily_push import daily_push_enabled, push_daily_memorial_once, run_daily_scheduler
from app.policy import load_telegram_allowlist, policy_dir_from_env
from app.router import ROUTES
from app.services import dispatch

app = FastAPI(title="Cabinet Bots Orchestrator", version="0.1.0")

allow = load_telegram_allowlist(policy_dir_from_env())
register_telegram_webhook(app, allow_users=allow["users"], allow_chats=allow["chats"])


@app.on_event("startup")
async def startup_init():
    init_audit_table()
    app.state.daily_scheduler_task = None
    if daily_push_enabled():
        app.state.daily_scheduler_task = asyncio.create_task(run_daily_scheduler())


@app.on_event("shutdown")
async def shutdown_cleanup():
    task = getattr(app.state, "daily_scheduler_task", None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


@app.get("/health")
def health():
    return {
        "ok": True,
        "service": "orchestrator",
        "mvp_mode": "without_openclaw",
    }


@app.post("/task", response_model=TaskResponse)
def create_task(req: TaskRequest):
    ok, meta = check_action(req.action, req.actor, req.target)
    if not ok:
        write_audit_event(
            event_type="task",
            source=req.source,
            actor=req.actor,
            command="/task",
            target=req.target,
            action=req.action,
            status="blocked",
            reason=f"{meta['code']}:{meta['detail']}",
            detail={"params": req.params},
        )
        return TaskResponse(
            status="blocked",
            target=req.target,
            action=req.action,
            reason=f"{meta['code']}:{meta['detail']}",
            result={},
        )

    service_key = ROUTES.get(req.target)
    if not service_key:
        raise HTTPException(status_code=400, detail="unknown target")

    result = dispatch(service_key, req.action, req.params)

    write_audit_event(
        event_type="task",
        source=req.source,
        actor=req.actor,
        command="/task",
        target=req.target,
        action=req.action,
        status="accepted",
        reason=None,
        detail={"params": req.params, "result": result},
    )

    return TaskResponse(
        status="accepted",
        target=req.target,
        routed_to=service_key,
        action=req.action,
        result=result,
    )


@app.get("/daily-memorial")
def daily_memorial():
    research = dispatch("research", "news_digest", {"scope": "ai"})
    pr = dispatch("pr", "learning_plan", {"horizon": "7d", "focus": "ai-agent"})
    finance = dispatch("finance", "monthly_summary", {"month": "current"})
    ops = dispatch("ops", "workout_plan", {})
    audit = dispatch("audit", "risk_report", {})

    summary = (
        "[Cabinet Daily Memorial]\n"
        f"- Gongbu: {research.get('summary')}\n"
        f"- Libu PR: {pr.get('summary')}\n"
        f"- Hubu: {finance.get('summary')}\n"
        f"- Bingbu: {ops.get('summary')}\n"
        f"- Xingbu: {audit.get('summary')}"
    )

    return {
        "summary": summary,
        "details": {
            "gongbu": research,
            "libu_pr": pr,
            "hubu": finance,
            "bingbu": ops,
            "xingbu": audit,
        },
    }


@app.get("/audit/recent")
def audit_recent(limit: int = 20):
    return {"items": recent_audit_events(limit=limit)}


@app.post("/daily-memorial/push")
async def daily_memorial_push_now():
    return await push_daily_memorial_once()
