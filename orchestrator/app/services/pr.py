from typing import Any, Dict


def run(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if action == "learning_plan":
        horizon = params.get("horizon", "7d")
        focus = params.get("focus", "ai-agent")
        return {
            "department": "libu_pr",
            "summary": "Learning plan drafted",
            "plan": [
                f"Day 1-2: read core papers on {focus}",
                "Day 3-4: build one small prototype",
                "Day 5-7: publish a practical memo",
            ],
            "horizon": horizon,
        }

    return {
        "department": "libu_pr",
        "summary": f"Action accepted: {action}",
        "params": params,
    }
