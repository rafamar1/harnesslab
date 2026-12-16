"""Configuración del experimento (``config/experiment.toml``)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ModelConfig:
    model: str = "claude-opus-5-5"
    max_turns: int = 30
    timeout_s: int = 900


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
    seed: int = 0
    model: ModelConfig = field(default_factory=ModelConfig)
    harness: HarnessConfig = field(default_factory=HarnessConfig)
    human: HumanConfig = field(default_factory=HumanConfig)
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
    for key in ("samples", "seed"):
        if key in data:
            setattr(cfg, key, data[key])
    for section, obj in (("model", cfg.model), ("harness", cfg.harness),
                         ("human", cfg.human), ("carbon", cfg.carbon)):
        for key, value in data.get(section, {}).items():
            if hasattr(obj, key):
                setattr(obj, key, value)
    return cfg
