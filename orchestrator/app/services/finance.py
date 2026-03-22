from typing import Any, Dict


def run(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if action == "monthly_summary":
        month = params.get("month", "current")
        return {
            "department": "hubu",
            "summary": f"Read-only finance summary for {month}",
            "notes": "No payment execution available in MVP.",
        }

    return {
        "department": "hubu",
        "summary": f"Action accepted: {action}",
        "params": params,
    }
