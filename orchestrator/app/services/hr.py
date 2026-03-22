from typing import Any, Dict


def run(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if action == "bot_kpi":
        return {
            "department": "libu",
            "summary": "KPI digest generated",
            "metrics": {
                "on_time_rate": 0.92,
                "adoption_rate": 0.67,
                "hallucination_rate": 0.04,
            },
        }

    return {
        "department": "libu",
        "summary": f"Action accepted: {action}",
        "params": params,
    }
