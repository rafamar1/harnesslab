"""Paso 3 de la selección: validación por ejecución.

Se ejecutan los tests afectados con ``test_patch`` (A) y con ``test_patch`` + ``gold_patch``
(B). La tarea es válida si hay algún ``FAIL_TO_PASS`` y ningún test falla en B.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from harnesslab.tasks.mining import Candidate, test_targets
from harnesslab.tasks.model import Task
from harnesslab.tasks.workspace import EnvManager, astroid_pin, make_worktree, run_pytest

log = logging.getLogger(__name__)


@dataclass
class Verdict:
    commit: str
    ok: bool
    reason: str
    task: Task | None = None
    seconds: float = 0.0


def validate_candidate(repo: Path, cand: Candidate, envs: EnvManager) -> Verdict:
    pin = astroid_pin(repo, cand.commit)
    wt = make_worktree(repo, cand.parent)
    try:
        python = envs.python_for(wt, pin)
        if not wt.apply(cand.test_patch):
            return Verdict(cand.commit, False, "test_patch no aplica")
        targets = test_targets(wt.path, cand.test_files)
        if not targets:
            return Verdict(cand.commit, False, "sin tests ejecutables")
        before = run_pytest(python, wt, targets)
        if not wt.apply(cand.gold_patch):
            return Verdict(cand.commit, False, "gold_patch no aplica")
        after = run_pytest(python, wt, targets)
        seconds = before.seconds + after.seconds
        if not after.outcomes:
            return Verdict(cand.commit, False, f"sin resultados tras gold: {after.tail[-300:]}",
                           seconds=seconds)
        broken = sorted(t for t, s in after.outcomes.items() if s in ("FAILED", "ERROR"))
        if broken:
            return Verdict(cand.commit, False, f"{len(broken)} tests fallan con gold",
                           seconds=seconds)
        f2p = sorted(t for t, s in after.outcomes.items()
                     if s == "PASSED" and not before.passed(t))
        p2p = sorted(t for t, s in after.outcomes.items() if s == "PASSED" and before.passed(t))
        if not f2p:
            return Verdict(cand.commit, False, "sin FAIL_TO_PASS", seconds=seconds)
        task = Task(
            task_id=f"pylint-{cand.pr_number or cand.commit[:9]}",
            commit=cand.commit,
            base_commit=cand.parent,
            date=cand.date,
            title=cand.subject,
            problem_statement=cand.commit_statement,
            gold_patch=cand.gold_patch,
            test_patch=cand.test_patch,
            test_targets=targets,
            fail_to_pass=f2p,
            pass_to_pass=p2p,
            astroid_pin=pin,
            issue_refs=cand.issue_refs,
            src_files=cand.src_files,
            gold_lines_changed=cand.lines_changed,
            gold_hunks=cand.hunks,
        )
        return Verdict(cand.commit, True, f"{len(f2p)} F2P, {len(p2p)} P2P", task, seconds)
    except Exception as exc:
        log.exception("Error validando %s", cand.commit)
        return Verdict(cand.commit, False, f"error: {exc}")
    finally:
        wt.remove()


def append_verdict(path: Path, verdict: Verdict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"commit": verdict.commit, "ok": verdict.ok,
                             "reason": verdict.reason, "seconds": round(verdict.seconds, 1)},
                            ensure_ascii=False) + "\n")
