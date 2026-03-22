from typing import Dict, Tuple

BLOCKED_ACTIONS = {
    "payment_execute",
    "bank_transfer",
    "pii_export",
    "contract_raw_download",
}


def check_action(action: str, actor: str, target: str) -> Tuple[bool, Dict[str, str]]:
    if action in BLOCKED_ACTIONS:
        return False, {"code": "sensitive_action", "detail": action}

    # Reserve audit department for policy and logging related actions.
    if target == "xingbu" and action not in {
        "policy_check",
        "risk_report",
        "permission_review",
        "log_audit",
    }:
        return False, {"code": "invalid_audit_action", "detail": action}

    if actor == "unknown":
        return False, {"code": "unauthenticated_actor", "detail": actor}

    return True, {"code": "ok", "detail": "accepted"}
