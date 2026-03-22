from typing import Any, Dict


def run(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if action == "workout_plan":
        return {
            "department": "bingbu",
            "summary": "Workout plan drafted",
            "plan": [
                "Mon/Wed/Fri: 45m strength",
                "Tue/Thu: 30m cardio",
                "Daily: 8k steps and hydration reminder",
            ],
        }

    return {
        "department": "bingbu",
        "summary": f"Action accepted: {action}",
        "params": params,
    }
