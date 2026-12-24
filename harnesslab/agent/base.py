"""Tipos comunes del agente: consumo, turno y especificación de la sesión."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Self


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    api_duration_s: float = 0.0
    turns: int = 0

    def __iadd__(self, other: Usage) -> Self:
        for name in self.__dataclass_fields__:
            setattr(self, name, getattr(self, name) + getattr(other, name))
        return self

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AgentTurn:
    usage: Usage
    final_text: str = ""
    is_error: bool = False
    stop_reason: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    denied_tool_calls: list[dict] = field(default_factory=list)
    infra_error: str = ""  # límite de uso o error de la API o del proceso: el intento se repite
    resets_at: int | None = None  # cuándo se restablece el límite de uso (marca de tiempo Unix)


@dataclass
class SessionSpec:
    workspace: Path
    prompt: str
    guides: str = ""  # se añade al prompt de sistema solo en las condiciones con harness
    python_bin_dir: Path | None = None
    transcript_path: Path | None = None

