"""Configuración del experimento (``config/experiment.toml``)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ModelConfig:
    model: str = "claude-opus-5-5"
    effort: str = "medium"  # fijado: el mismo en las tres condiciones
    max_turns: int = 30  # por mensaje al agente (enunciado, cada informe y la pista)
    timeout_s: int = 900  # por mensaje al agente


@dataclass
class HarnessConfig:
    max_iterations: int = 3
    sensors: list[str] = field(default_factory=lambda: [
        "patch_sanity", "syntax", "ruff", "symbols", "pylint_self", "related_tests",
    ])
    related_tests_timeout_s: int = 600
    functional_suite: bool = True  # incluir tests/test_functional.py en related_tests
    baseline_posthoc_sensors: bool = True  # sensores en el baseline, sin realimentación


@dataclass
class HumanConfig:
    escalate_after_failed_iterations: int = 2
    escalate_on_sensors: list[str] = field(default_factory=lambda: ["related_tests", "symbols"])
    max_interventions: int = 1


@dataclass
class ApiConfig:
    """Pausas y reintentos ante los límites y errores de la API."""

    pause_s: float = 10.0  # pausa entre intentos
    retry_wait_s: float = 60.0  # primera espera ante un error de la API; se dobla en cada reintento
    max_retries: int = 5  # reintentos seguidos del mismo intento antes de parar
    max_wait_s: float = 6 * 3600  # si el límite de uso se restablece más tarde, se para


@dataclass
class IsolationConfig:
    sandbox: bool = True  # sandbox de Bash de Claude Code, además del hook


@dataclass
class CarbonConfig:
    wh_per_1k_output_tokens: float = 1.0
    wh_per_1k_input_tokens: float = 0.05
    grid_g_co2_per_kwh: float = 150.0


@dataclass
class ExperimentConfig:
    repo: Path = Path("../pylint")
    tasks_file: Path = Path("data/tasks.jsonl")  # pasos 1-3
    experiment_tasks: Path = Path("data/experiment_tasks.jsonl")  # paso 4
    runs_dir: Path = Path("runs")
    envs_dir: Path = Path(".envs")
    samples: int = 5
    model: ModelConfig = field(default_factory=ModelConfig)
    harness: HarnessConfig = field(default_factory=HarnessConfig)
    human: HumanConfig = field(default_factory=HumanConfig)
    api: ApiConfig = field(default_factory=ApiConfig)
    isolation: IsolationConfig = field(default_factory=IsolationConfig)
    carbon: CarbonConfig = field(default_factory=CarbonConfig)


def load_config(path: Path | None) -> ExperimentConfig:
    cfg = ExperimentConfig()
    if path is None or not path.exists():
        return cfg
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    base = path.parent.parent if path.parent.name == "config" else path.parent
    for key in ("repo", "tasks_file", "experiment_tasks", "runs_dir", "envs_dir"):
        if key in data:
            setattr(cfg, key, (base / data[key]).resolve())
    if "samples" in data:
        cfg.samples = data["samples"]
    for section, obj in (("model", cfg.model), ("harness", cfg.harness), ("human", cfg.human),
                         ("api", cfg.api), ("isolation", cfg.isolation), ("carbon", cfg.carbon)):
        for key, value in data.get(section, {}).items():
            if hasattr(obj, key):
                setattr(obj, key, value)
    return cfg
