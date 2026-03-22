from typing import Any, Dict

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="OpenClaw Mock Runtime", version="0.1.0")


class ExecuteRequest(BaseModel):
    department: str
    action: str
    params: Dict[str, Any] = Field(default_factory=dict)
    response_format: str = "json"
    system_prompt: str = ""


@app.get("/health")
def health():
    return {"ok": True, "service": "openclaw-mock"}


@app.post("/v1/agent/execute")
def execute(req: ExecuteRequest):
    # Training mode mock: deterministic structured response used to validate orchestration.
    result = {
        "department": req.department,
        "summary": f"[mock-openclaw] {req.department} handled action: {req.action}",
        "evidence": [
            "mock_runtime",
            f"action:{req.action}",
            f"param_keys:{','.join(sorted(req.params.keys())) if req.params else 'none'}",
        ],
        "confidence": 0.83,
        "risk_level": "low",
        "next_actions": [
            "review output in channel",
            "confirm policy constraints",
        ],
        "mock": True,
    }
    return {"status": "ok", "result": result}
