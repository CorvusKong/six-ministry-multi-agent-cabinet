import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple

import httpx

PROMPT_MAP = {
    "hr": "01_libu_hr.md",
    "finance": "02_hubu_finance.md",
    "pr": "03_libu_pr.md",
    "ops": "04_bingbu_ops.md",
    "audit": "05_xingbu_audit.md",
    "research": "06_gongbu_research.md",
}


def openclaw_enabled() -> bool:
    return os.getenv("OPENCLAW_ENABLED", "false").lower() in {"1", "true", "yes", "on"}


def _prompt_dir() -> Path:
    default_path = Path(__file__).resolve().parents[2] / "prompts" / "openclaw"
    configured = os.getenv("OPENCLAW_PROMPT_DIR", "").strip()
    return Path(configured) if configured else default_path


def _read_prompt(service_key: str) -> str:
    prompt_file = PROMPT_MAP.get(service_key)
    if not prompt_file:
        return ""

    output_contract = _prompt_dir() / "00_output_contract.md"
    service_prompt = _prompt_dir() / prompt_file

    parts = []
    if output_contract.exists():
        parts.append(output_contract.read_text(encoding="utf-8"))
    if service_prompt.exists():
        parts.append(service_prompt.read_text(encoding="utf-8"))

    return "\n\n".join(parts).strip()


def _build_payload(service_key: str, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "department": service_key,
        "action": action,
        "params": params,
        "response_format": "json",
        "system_prompt": _read_prompt(service_key),
    }


def call_openclaw(service_key: str, action: str, params: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    base_url = os.getenv("OPENCLAW_API_URL", "http://openclaw:8080").rstrip("/")
    endpoint = os.getenv("OPENCLAW_EXECUTE_PATH", "/v1/agent/execute")
    timeout = float(os.getenv("OPENCLAW_TIMEOUT_SECONDS", "20"))
    api_key = os.getenv("OPENCLAW_API_KEY", "").strip()

    payload = _build_payload(service_key, action, params)
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(base_url + endpoint, headers=headers, json=payload)
        resp.raise_for_status()

        data = resp.json()

        # Accept a few common response shapes from different runtimes.
        if isinstance(data, dict) and "result" in data and isinstance(data["result"], dict):
            result = data["result"]
        elif isinstance(data, dict):
            result = data
        else:
            result = {
                "department": service_key,
                "summary": "OpenClaw returned non-object response",
                "raw": str(data),
            }

        result.setdefault("department", service_key)
        result.setdefault("summary", f"OpenClaw handled action: {action}")
        result.setdefault("evidence", ["openclaw_runtime_response"])
        result.setdefault("confidence", 0.7)
        result.setdefault("risk_level", "low")
        result.setdefault("next_actions", [])
        result["execution_mode"] = "openclaw"
        return True, result
    except Exception as exc:
        return False, {
            "department": service_key,
            "summary": f"OpenClaw fallback: local handler used ({exc.__class__.__name__})",
            "error": str(exc),
            "execution_mode": "fallback",
        }


def debug_payload(service_key: str, action: str, params: Dict[str, Any]) -> str:
    return json.dumps(_build_payload(service_key, action, params), ensure_ascii=False, indent=2)
