import os
from typing import Any, Dict

import discord
import httpx

from app.audit_store import write_audit_event
from app.policy import load_discord_routing, policy_dir_from_env


def _log(msg: str) -> None:
    print(msg, flush=True)


def _task_api_base_url() -> str:
    return os.getenv("ORCHESTRATOR_TASK_BASE_URL", "http://orchestrator:8080").rstrip("/")


def _parse_kv_params(tokens):
    params: Dict[str, Any] = {}
    for token in tokens:
        if "=" in token:
            key, value = token.split("=", 1)
            params[key] = value
    return params


def _parse_ceo_assign(content: str):
    # /assign <target> <action> key=value ...
    parts = content.strip().split()
    if len(parts) < 3:
        return None
    return {
        "target": parts[1],
        "action": parts[2],
        "params": _parse_kv_params(parts[3:]),
    }


def _parse_department_do(content: str):
    # /do <action> key=value ...
    parts = content.strip().split()
    if len(parts) < 2:
        return None
    return {
        "action": parts[1],
        "params": _parse_kv_params(parts[2:]),
    }


def _has_any_role(member: discord.Member, allowed_role_names):
    user_roles = {r.name for r in member.roles}
    return bool(user_roles.intersection(set(allowed_role_names)))


def _format_result(output: Dict[str, Any]) -> str:
    result = output.get("result") or {}
    summary = result.get("summary", "no summary") if isinstance(result, dict) else str(result)
    return "\n".join(
        [
            "[Discord Dispatch]",
            f"status: {output.get('status')}",
            f"target: {output.get('target')}",
            f"action: {output.get('action')}",
            f"routed_to: {output.get('routed_to')}",
            f"summary: {summary}",
            f"reason: {output.get('reason')}",
        ]
    )


class CabinetDiscordClient(discord.Client):
    def __init__(self, routing: Dict[str, Any], **kwargs):
        super().__init__(**kwargs)
        self.routing = routing
        self.guild_id = int(routing.get("guild_id", 0) or 0)
        self.ceo_channel_id = int(routing.get("ceo_channel_id", 0) or 0)
        self.channel_department_map = routing.get("channel_department_map", {})
        self.allowed_role_names = routing.get("allowed_role_names", ["CEO"])
        self.department_role_names = routing.get("department_role_names", {})

    async def on_ready(self):
        _log(f"Discord worker online as {self.user}")

    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        raw_content = message.content or ""
        _log(
            "recv: "
            f"guild={message.guild.id if message.guild else None} "
            f"channel={message.channel.id if message.channel else None} "
            f"user={message.author.id} content_len={len(raw_content)}"
        )
        if raw_content == "":
            _log("hint: empty message content; check MESSAGE CONTENT INTENT in Discord Developer Portal")

        if not isinstance(message.channel, discord.TextChannel):
            return

        if self.guild_id and message.guild and message.guild.id != self.guild_id:
            _log(f"ignore: guild mismatch guild={message.guild.id} expected={self.guild_id}")
            return

        member = message.author
        if not isinstance(member, discord.Member):
            return

        if not _has_any_role(member, self.allowed_role_names):
            _log(
                "ignore: missing allowed role "
                f"user={member.id} roles={[r.name for r in member.roles]} "
                f"required_any={self.allowed_role_names}"
            )
            return

        content = raw_content.strip()
        if not content.startswith("/"):
            _log(f"ignore: non-command content={content!r}")
            return

        # CEO channel allows cross-department /assign.
        if message.channel.id == self.ceo_channel_id and content.startswith("/assign"):
            parsed = _parse_ceo_assign(content)
            if not parsed:
                await message.reply("format: /assign <target> <action> key=value ...")
                return
            await self._dispatch_and_reply(message, parsed["target"], parsed["action"], parsed["params"], content)
            return

        # Department channels can run /do <action> and are auto-mapped to their own department target.
        dept = self.channel_department_map.get(str(message.channel.id))
        if dept and content.startswith("/do"):
            allowed_dept_roles = self.department_role_names.get(dept, [])
            if allowed_dept_roles and not _has_any_role(member, allowed_dept_roles):
                _log(
                    "ignore: missing department role "
                    f"dept={dept} user={member.id} roles={[r.name for r in member.roles]} "
                    f"required_any={allowed_dept_roles}"
                )
                await message.reply("permission denied for this department")
                return

            parsed = _parse_department_do(content)
            if not parsed:
                await message.reply("format: /do <action> key=value ...")
                return
            await self._dispatch_and_reply(message, dept, parsed["action"], parsed["params"], content)
            return

        if content in {"/help", "/start"}:
            await message.reply(
                "\n".join(
                    [
                        "Cabinet Discord commands:",
                        "CEO channel: /assign <target> <action> key=value ...",
                        "Department channel: /do <action> key=value ...",
                    ]
                )
            )

        _log(
            "ignore: command not matched "
            f"channel={message.channel.id} content={content} ceo_channel={self.ceo_channel_id}"
        )

    async def _dispatch_and_reply(self, message: discord.Message, target: str, action: str, params: Dict[str, Any], command: str):
        payload = {
            "source": "discord",
            "actor": message.author.name,
            "target": target,
            "action": action,
            "params": params,
        }

        output = {"status": "error", "reason": "dispatch_failed", "target": target, "action": action}
        try:
            async with httpx.AsyncClient(timeout=12) as client:
                resp = await client.post(_task_api_base_url() + "/task", json=payload)
            output = resp.json()
        except Exception:
            pass

        write_audit_event(
            event_type="discord_command",
            source="discord",
            actor=str(message.author.id),
            command=command,
            target=target,
            action=action,
            status=output.get("status", "error"),
            reason=output.get("reason"),
            detail={
                "channel_id": message.channel.id,
                "guild_id": message.guild.id if message.guild else None,
                "response": output,
            },
        )

        await message.reply(_format_result(output))


def main():
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not token:
        _log("DISCORD_BOT_TOKEN is empty. Skip Discord worker startup.")
        return

    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.messages = True

    routing = load_discord_routing(policy_dir_from_env())
    client = CabinetDiscordClient(routing=routing, intents=intents)
    client.run(token)


if __name__ == "__main__":
    main()
