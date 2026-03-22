from typing import Any, Dict


def run(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if action == "news_digest":
        scope = params.get("scope", "ai")
        return {
            "department": "gongbu",
            "summary": f"Daily {scope} news digest prepared",
            "items": [
                "Model updates tracked",
                "Tooling release notes summarized",
                "Market signal snapshot generated",
            ],
        }

    return {
        "department": "gongbu",
        "summary": f"Action accepted: {action}",
        "params": params,
    }
