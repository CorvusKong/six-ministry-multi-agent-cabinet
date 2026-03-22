from typing import Any, Dict


def handle_department_message(channel_name: str, text: str) -> Dict[str, Any]:
    # Placeholder adapter: in MVP, keep Discord integration as config + future hook.
    return {
        "status": "stub",
        "channel": channel_name,
        "received": text,
        "note": "Wire this function to your Discord gateway worker.",
    }
