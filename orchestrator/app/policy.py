import os
from pathlib import Path
from typing import Dict, Set

import yaml


def _read_yaml(path: Path) -> Dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_telegram_allowlist(policy_dir: Path) -> Dict[str, Set[int]]:
    data = _read_yaml(policy_dir / "telegram-allowlist.yaml")

    users = data.get("allowed_user_ids", [])
    chats = data.get("allowed_chat_ids", [])

    def to_int_set(values):
        clean = set()
        for value in values:
            try:
                clean.add(int(value))
            except (TypeError, ValueError):
                continue
        return clean

    return {
        "users": to_int_set(users),
        "chats": to_int_set(chats),
    }


def policy_dir_from_env() -> Path:
    root = os.getenv("POLICY_DIR", "policy")
    return Path(root)


def load_discord_routing(policy_dir: Path) -> Dict:
    return _read_yaml(policy_dir / "discord-routing.yaml")
