from typing import Any, Dict

from app.services import audit, finance, hr, ops, pr, research
from app.services.openclaw_runtime import call_openclaw, openclaw_enabled

SERVICE_HANDLERS = {
    "hr": hr.run,
    "finance": finance.run,
    "pr": pr.run,
    "ops": ops.run,
    "audit": audit.run,
    "research": research.run,
}


def dispatch(service_key: str, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if service_key not in SERVICE_HANDLERS:
        return {"summary": f"No handler for service: {service_key}", "params": params}

    if openclaw_enabled():
        ok, result = call_openclaw(service_key, action, params)
        if ok:
            return result

        # Preserve resiliency: runtime failure should not break user flow.
        local_result = SERVICE_HANDLERS[service_key](action, params)
        local_result["execution_mode"] = "local_fallback"
        local_result["fallback_reason"] = result.get("error", "unknown")
        return local_result

    local_result = SERVICE_HANDLERS[service_key](action, params)
    local_result["execution_mode"] = "local"
    return local_result
