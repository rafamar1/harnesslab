"""Sesión del agente con el Claude Agent SDK.

Todas las condiciones usan las mismas herramientas y ningún ajuste de usuario
(``setting_sources=[]``). Un hook ``PreToolUse`` rechaza las órdenes que acceden a la
red o nombran rutas fuera de la copia de trabajo, y registra cada denegación. El hook
busca patrones en la entrada de las herramientas; no es un aislamiento del sistema
operativo, así que una orden escrita para esquivar esos patrones no se detendría.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path

from harnesslab.agent.base import AgentTurn, SessionSpec, Usage
from harnesslab.config import ModelConfig

TOOLS = ["Read", "Grep", "Glob", "Edit", "Write", "Bash"]
NETWORK_RE = re.compile(
    r"https?://|\b(curl|wget|gh|ssh|scp|nc|telnet)\b|\bpip\s+(install|download)\b|\buv\s+(pip|add|sync)\b"
    r"|urllib|requests\.get|socket\.",
    re.IGNORECASE,
)
PATH_TOKEN_RE = re.compile(r"(?<![\w.])(/[^\s'\";|&<>]+|\.\./[^\s'\";|&<>]*)")
ALLOWED_PREFIXES = ("/tmp", "/dev/null", "/usr", "/bin")


def _within(path: str, root: Path) -> bool:
    try:
        resolved = (root / path).resolve() if not os.path.isabs(path) else Path(path).resolve()
        return resolved == root or root in resolved.parents
    except (OSError, ValueError):
        return False


def bash_escapes(cmd: str, root: Path, extra_allowed: tuple[str, ...] = ()) -> bool:
    """True si el comando menciona rutas fuera del workspace y de las permitidas."""
    for token in PATH_TOKEN_RE.findall(cmd):
        if token.startswith(ALLOWED_PREFIXES + extra_allowed):
            continue
        if not _within(token, root):
            return True
    return False


def make_guard(root: Path, denied: list[dict], extra_allowed: tuple[str, ...] = ()):
    root = root.resolve()

    async def guard(input_data, tool_use_id, context):
        name = input_data.get("tool_name", "")
        args = input_data.get("tool_input", {}) or {}
        reason = ""
        if name == "Bash":
            cmd = str(args.get("command", ""))
            if NETWORK_RE.search(cmd):
                reason = "Acceso a red no permitido en este experimento."
            elif bash_escapes(cmd, root, extra_allowed):
                reason = "Solo se permite trabajar dentro del repositorio de la tarea."
        else:
            for key in ("file_path", "path", "notebook_path"):
                value = args.get(key)
                if value and not _within(str(value), root):
                    reason = "Solo se permite acceder a ficheros del repositorio de la tarea."
        if reason:
            denied.append({"tool": name, "input": args, "reason": reason})
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                           "permissionDecision": "deny",
                                           "permissionDecisionReason": reason}}
        return {}

    return guard


def _jsonable(obj):
    if is_dataclass(obj):
        return {"type": type(obj).__name__, **{k: _jsonable(v) for k, v in asdict(obj).items()}}
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return repr(obj)


class ClaudeSDKSession:
    def __init__(self, spec: SessionSpec, cfg: ModelConfig) -> None:
        self.spec = spec
        self.cfg = cfg
        self._runner = asyncio.Runner()
        self._client = None
        self._denied: list[dict] = []

    def _options(self):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

        env = {}
        if self.spec.python_bin_dir:
            env["PATH"] = f"{self.spec.python_bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
            env["VIRTUAL_ENV"] = str(self.spec.python_bin_dir.parent)
        system_prompt = {"type": "preset", "preset": "claude_code"}
        if self.spec.guides:
            system_prompt["append"] = self.spec.guides
        return ClaudeAgentOptions(
            tools=TOOLS,
            allowed_tools=TOOLS,
            permission_mode="acceptEdits",
            system_prompt=system_prompt,
            cwd=str(self.spec.workspace),
            model=self.cfg.model,
            max_turns=self.cfg.max_turns,
            setting_sources=[],
            env=env,
            hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[make_guard(
                self.spec.workspace, self._denied,
                (str(self.spec.python_bin_dir.parent),) if self.spec.python_bin_dir else (),
            )])]},
        )

    async def _ask(self, prompt: str) -> AgentTurn:
        from claude_agent_sdk import AssistantMessage, ClaudeSDKClient, ResultMessage, ToolUseBlock

        if self._client is None:
            self._client = ClaudeSDKClient(options=self._options())
            await self._client.connect()
        denied_before = len(self._denied)
        await self._client.query(prompt)
        turn = AgentTurn(usage=Usage())
        transcript = self.spec.transcript_path
        fh = transcript.open("a", encoding="utf-8") if transcript else None
        try:
            if fh:
                fh.write(json.dumps({"type": "Prompt", "text": prompt}, ensure_ascii=False) + "\n")
            async for msg in self._client.receive_response():
                if fh:
                    fh.write(json.dumps(_jsonable(msg), ensure_ascii=False) + "\n")
                if isinstance(msg, AssistantMessage):
                    for block in msg.content:
                        if isinstance(block, ToolUseBlock):
                            turn.tool_calls.append({"name": block.name, "input": block.input})
                elif isinstance(msg, ResultMessage):
                    usage = msg.usage or {}
                    turn.usage = Usage(
                        input_tokens=usage.get("input_tokens", 0),
                        output_tokens=usage.get("output_tokens", 0),
                        cache_read_tokens=usage.get("cache_read_input_tokens", 0),
                        cache_creation_tokens=usage.get("cache_creation_input_tokens", 0),
                        cost_usd=msg.total_cost_usd or 0.0,
                        duration_s=(msg.duration_ms or 0) / 1000,
                        api_duration_s=(msg.duration_api_ms or 0) / 1000,
                        turns=msg.num_turns or 0,
                    )
                    turn.final_text = msg.result or ""
                    turn.is_error = bool(msg.is_error)
                    turn.stop_reason = msg.subtype or ""
        finally:
            if fh:
                fh.close()
        turn.denied_tool_calls = self._denied[denied_before:]
        return turn

    def _run(self, prompt: str) -> AgentTurn:
        coro = asyncio.wait_for(self._ask(prompt), timeout=self.cfg.timeout_s)
        try:
            return self._runner.run(coro)
        except TimeoutError:
            return AgentTurn(usage=Usage(), is_error=True, stop_reason="timeout")

    def start(self) -> AgentTurn:
        return self._run(self.spec.prompt)

    def send(self, message: str) -> AgentTurn:
        return self._run(message)

    def close(self) -> None:
        if self._client is not None:
            with contextlib.suppress(Exception):
                self._runner.run(self._client.disconnect())
        self._runner.close()

