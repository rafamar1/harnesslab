"""Escalado a una persona en la condición harness-human.

Se decide solo con los sensores, nunca con los tests ocultos. La persona ve el
enunciado, el diff y el informe de sensores, y responde con una pista, ``ok`` o ``skip``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import asdict, dataclass

from harnesslab.config import HumanConfig
from harnesslab.harness.sensors import SensorResult


@dataclass
class Intervention:
    iteration: int
    trigger: str
    decision: str  # "hint" | "accept" | "skip"
    hint: str
    seconds: float
    words: int

    def to_dict(self) -> dict:
        return asdict(self)


def should_escalate(cfg: HumanConfig, iteration: int, results: list[SensorResult],
                    interventions: int) -> str:
    """Motivo del escalado, o cadena vacía si no hay que escalar."""
    if interventions >= cfg.max_interventions:
        return ""
    failing = [r.name for r in results if not r.passed]
    if not failing:
        return ""
    critical = [n for n in failing if n in cfg.escalate_on_sensors]
    if critical:
        return f"sensores críticos: {', '.join(critical)}"
    if iteration >= cfg.escalate_after_failed_iterations:
        return f"{iteration} iteraciones sin superar: {', '.join(failing)}"
    return ""


Reviewer = Callable[[str], str]


def console_reviewer(text: str) -> str:
    print("\n" + "=" * 80 + "\n" + text + "\n" + "=" * 80)
    print("Escribe una pista para el agente (línea vacía para terminar), "
          "'ok' para aceptar el cambio o 'skip' para no intervenir:")
    lines = []
    while True:
        line = input("> ")
        if not line.strip():
            break
        lines.append(line)
        if line.strip().lower() in ("ok", "skip") and len(lines) == 1:
            break
    return "\n".join(lines)


def ask_human(reviewer: Reviewer, iteration: int, trigger: str, statement: str, diff: str,
              report: str) -> Intervention:
    text = (f"ESCALADO (iteración {iteration}): {trigger}\n\n--- ENUNCIADO ---\n{statement}\n\n"
            f"--- DIFF DEL AGENTE ---\n{diff or '(vacío)'}\n\n--- SENSORES ---\n{report or 'OK'}")
    start = time.monotonic()
    answer = reviewer(text).strip()
    seconds = round(time.monotonic() - start, 1)
    low = answer.lower()
    decision = "accept" if low == "ok" else "skip" if low in ("", "skip") else "hint"
    hint = answer if decision == "hint" else ""
    return Intervention(iteration, trigger, decision, hint, seconds, len(hint.split()))
