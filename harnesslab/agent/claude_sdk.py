"""Sesión del agente con el Claude Agent SDK.

Todas las condiciones usan las mismas herramientas, el mismo esfuerzo y ningún ajuste
de usuario (``setting_sources=[]``). Como ``setting_sources=[]`` no impide que se carguen
los conectores de claude.ai de la cuenta, la memoria automática ni las skills, se
desactivan aparte (variables de entorno, ``strict_mcp_config`` y ``skills=[]``).

El aislamiento tiene dos capas:

- el *sandbox* de Bash de Claude Code (opcional, ``[isolation] sandbox``): lo aplica el
  sistema operativo a cada orden y a los programas que lanza; sin red y sin lectura de la
  carpeta personal, salvo el entorno de Python de la tarea y la carpeta de sesión del
  propio intento;
- un hook ``PreToolUse`` que rechaza las órdenes que acceden a la red o nombran rutas
  fuera de la copia de trabajo, y registra cada denegación. Busca patrones en la entrada
  de las herramientas, así que por sí solo no es un aislamiento del sistema operativo.

Los errores de infraestructura (límite de uso, errores de la API o del proceso) se
marcan en ``AgentTurn.infra_error`` para que el intento se repita en lugar de contar
como un fallo del agente.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import tempfile
from dataclasses import asdict, is_dataclass
from pathlib import Path

from harnesslab.agent.base import AgentTurn, SessionSpec, Usage
from harnesslab.config import IsolationConfig, ModelConfig

TOOLS = ["Read", "Grep", "Glob", "Edit", "Write", "Bash"]
NETWORK_RE = re.compile(
    r"https?://|\b(curl|wget|gh|ssh|scp|nc|telnet)\b|\bpip\s+(install|download)\b|\buv\s+(pip|add|sync)\b"
    r"|urllib|requests\.get|socket\.",
    re.IGNORECASE,
)
PATH_TOKEN_RE = re.compile(r"(?<![\w.])(/[^\s'\";|&<>]+|\.\./[^\s'\";|&<>]*)")
ALLOWED_PREFIXES = ("/tmp", "/dev/null", "/usr", "/bin")
# Errores del mensaje del asistente que no dependen del agente sino de la API o la cuenta.
INFRA_ASSISTANT_ERRORS = {"rate_limit", "server_error", "authentication_failed", "billing_error"}
# Entorno del agente: sin conectores de claude.ai ni memoria automática (``setting_sources=[]``
# no los controla) y sin la configuración global de git del usuario.
AGENT_ENV = {
    "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
    "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    # Git busca ~/.config/git/{ignore,attributes} aunque no haya configuración global, y con el
    # sandbox avisaría de un error de acceso en cada orden.
    "GIT_CONFIG_COUNT": "2",
    "GIT_CONFIG_KEY_0": "core.excludesFile",
    "GIT_CONFIG_VALUE_0": "/dev/null",
    "GIT_CONFIG_KEY_1": "core.attributesFile",
    "GIT_CONFIG_VALUE_1": "/dev/null",
}


def claude_session_dir(workspace: Path) -> Path:
    """Carpeta donde Claude Code guarda la sesión (y las salidas largas) de ``workspace``.

    Claude Code la nombra con la ruta de trabajo, cambiando cada carácter no alfanumérico
    por un guion. Como cada intento usa una copia en una carpeta temporal nueva, la carpeta
    de sesión es distinta en cada intento.
    """
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return base / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(workspace.resolve()))


def base_interpreter_root(venv: Path) -> Path | None:
    """Raíz de la instalación de Python de la que cuelga un entorno virtual (``pyvenv.cfg``)."""
    cfg = venv / "pyvenv.cfg"
    if not cfg.exists():
        return None
    for line in cfg.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "home" and value.strip():
            return Path(value.strip()).parent
    return None


def sandbox_settings(workspace: Path, venv: Path | None) -> dict:
    """Ajustes del *sandbox* de Bash para un intento.

    Sin red (ningún dominio permitido) y sin leer la carpeta personal, donde están el clon
    de pylint con la solución en su historial, los datos y resultados de harnesslab y las
    sesiones de otros intentos. Se permite leer solo lo que el agente necesita: el entorno
    de Python de la tarea, la instalación de Python de la que depende y la carpeta de sesión
    del propio intento. Tampoco se pueden leer los worktrees del juez, que contienen los
    tests ocultos. Si el *sandbox* no puede arrancar, la sesión falla en lugar de seguir sin él.
    """
    home = Path.home()
    allow = [str(claude_session_dir(workspace)), str(home / ".claude" / "shell-snapshots")]
    if venv is not None:
        # uv enlaza ``cpython-3.13-...`` a la versión exacta: se permiten el enlace y su destino.
        root = base_interpreter_root(venv)
        for path in (venv, root):
            if path is not None:
                allow += [str(path), str(path.resolve())]
        allow = list(dict.fromkeys(allow))
    judge_worktrees = Path(tempfile.gettempdir()) / "harnesslab-wt"
    return {
        "enabled": True,
        "autoAllowBashIfSandboxed": True,
        "allowUnsandboxedCommands": False,
        "failIfUnavailable": True,
        "network": {"allowedDomains": []},
        "filesystem": {"denyRead": [str(home), str(judge_worktrees.resolve())], "allowRead": allow},
    }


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
                if value and not _within(str(value), root) and not str(value).startswith(extra_allowed):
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
    def __init__(self, spec: SessionSpec, cfg: ModelConfig,
                 isolation: IsolationConfig | None = None) -> None:
        self.spec = spec
        self.cfg = cfg
        self.isolation = isolation or IsolationConfig()
        self._runner = asyncio.Runner()
        self._client = None
        self._denied: list[dict] = []

    def _options(self):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

        env = dict(AGENT_ENV)
        # La variable tiene prioridad sobre la opción ``effort``: se fija al mismo valor.
        env["CLAUDE_CODE_EFFORT_LEVEL"] = self.cfg.effort
        venv = self.spec.python_bin_dir.parent if self.spec.python_bin_dir else None
        if self.spec.python_bin_dir:
            env["PATH"] = f"{self.spec.python_bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
            env["VIRTUAL_ENV"] = str(venv)
        system_prompt = {"type": "preset", "preset": "claude_code"}
        if self.spec.guides:
            system_prompt["append"] = self.spec.guides
        allowed = [str(claude_session_dir(self.spec.workspace))]
        if venv is not None:
            allowed.append(str(venv))
        return ClaudeAgentOptions(
            tools=TOOLS,
            allowed_tools=TOOLS,
            permission_mode="acceptEdits",
            system_prompt=system_prompt,
            cwd=str(self.spec.workspace),
            model=self.cfg.model,
            effort=self.cfg.effort,
            max_turns=self.cfg.max_turns,
            setting_sources=[],
            strict_mcp_config=True,
            skills=[],
            env=env,
            sandbox=sandbox_settings(self.spec.workspace, venv) if self.isolation.sandbox else None,
            hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[make_guard(
                self.spec.workspace, self._denied, tuple(allowed),
            )])]},
        )

    async def _ask(self, prompt: str) -> AgentTurn:
        from claude_agent_sdk import (
            AssistantMessage,
            ClaudeSDKClient,
            RateLimitEvent,
            ResultMessage,
            ToolUseBlock,
        )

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
                    if msg.error in INFRA_ASSISTANT_ERRORS:
                        turn.infra_error = turn.infra_error or msg.error
                    for block in msg.content:
                        if isinstance(block, ToolUseBlock):
                            turn.tool_calls.append({"name": block.name, "input": block.input})
                elif isinstance(msg, RateLimitEvent):
                    info = msg.rate_limit_info
                    if info.status == "rejected":
                        turn.infra_error = f"rate_limit:{info.rate_limit_type or 'unknown'}"
                        turn.resets_at = info.resets_at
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
                    if msg.is_error and (msg.api_error_status or msg.terminal_reason == "api_error"):
                        turn.infra_error = turn.infra_error or f"api_error:{msg.api_error_status or ''}"
        finally:
            if fh:
                fh.close()
        turn.denied_tool_calls = self._denied[denied_before:]
        return turn

    def _run(self, prompt: str) -> AgentTurn:
        from claude_agent_sdk import ClaudeSDKError, ResultError

        coro = asyncio.wait_for(self._ask(prompt), timeout=self.cfg.timeout_s)
        try:
            return self._runner.run(coro)
        except TimeoutError:
            # El límite de tiempo es del diseño: cuenta como fallo del agente.
            return AgentTurn(usage=Usage(), is_error=True, stop_reason="timeout")
        except ResultError as exc:
            if exc.api_error_status or exc.terminal_reason == "api_error":
                return AgentTurn(usage=Usage(), is_error=True, stop_reason=exc.subtype or "error",
                                 infra_error=f"api_error:{exc.api_error_status or ''}")
            return AgentTurn(usage=Usage(), is_error=True, stop_reason=exc.subtype or "error")
        except ClaudeSDKError as exc:
            # El proceso de Claude Code no arranca o se cae (incluido un *sandbox* que no
            # puede iniciarse): no es un fallo del agente.
            return AgentTurn(usage=Usage(), is_error=True, stop_reason="process_error",
                             infra_error=f"process_error:{type(exc).__name__}: {str(exc)[:300]}")

    def start(self) -> AgentTurn:
        return self._run(self.spec.prompt)

    def send(self, message: str) -> AgentTurn:
        return self._run(message)

    def close(self) -> None:
        if self._client is not None:
            with contextlib.suppress(Exception):
                self._runner.run(self._client.disconnect())
            self._client = None
        self._runner.close()

