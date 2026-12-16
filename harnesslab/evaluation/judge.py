"""Juez: aplica el parche del agente y los tests ocultos sobre ``base_commit``.

La tarea está resuelta si pasan todos los ``FAIL_TO_PASS`` y ``PASS_TO_PASS``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from harnesslab.tasks.model import Task
from harnesslab.tasks.workspace import make_worktree, run_pytest


@dataclass
class Evaluation:
    applied: bool
    resolved: bool
    f2p_passed: int = 0
    f2p_total: int = 0
    p2p_passed: int = 0
    p2p_total: int = 0
    failed_tests: list[str] = field(default_factory=list)
    seconds: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate(repo: Path, task: Task, patch: str, python: Path) -> Evaluation:
    f2p_total, p2p_total = len(task.fail_to_pass), len(task.pass_to_pass)
    if not patch.strip():
        return Evaluation(True, False, 0, f2p_total, 0, p2p_total)
    wt = make_worktree(repo, task.base_commit)
    try:
        if not wt.apply(patch):
            return Evaluation(False, False, 0, f2p_total, 0, p2p_total)
        if not wt.apply(task.test_patch):
            return Evaluation(False, False, 0, f2p_total, 0, p2p_total)
        run = run_pytest(python, wt, task.test_targets)
        f2p_ok = [t for t in task.fail_to_pass if run.passed(t)]
        p2p_ok = [t for t in task.pass_to_pass if run.passed(t)]
        failed = sorted(set(task.fail_to_pass + task.pass_to_pass) - set(f2p_ok) - set(p2p_ok))
        return Evaluation(
            applied=True,
            resolved=len(f2p_ok) == f2p_total and len(p2p_ok) == p2p_total,
            f2p_passed=len(f2p_ok), f2p_total=f2p_total,
            p2p_passed=len(p2p_ok), p2p_total=p2p_total,
            failed_tests=failed[:50], seconds=round(run.seconds, 2),
        )
    finally:
        wt.remove()
