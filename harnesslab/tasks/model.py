"""Tarea del experimento, reconstruida a partir de un commit real de pylint."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Task:
    task_id: str
    commit: str
    base_commit: str  # padre del commit: lo que ve el modelo
    date: str
    title: str
    problem_statement: str
    gold_patch: str  # cambios fuera de tests/ (oculto)
    test_patch: str  # cambios en tests/ (oculto, lo usa el juez)
    test_targets: list[str]
    fail_to_pass: list[str] = field(default_factory=list)
    pass_to_pass: list[str] = field(default_factory=list)
    astroid_pin: str = ""
    issue_refs: list[str] = field(default_factory=list)
    src_files: list[str] = field(default_factory=list)
    gold_lines_changed: int = 0
    gold_hunks: int = 0
    statement_source: str = "commit"  # "commit" | "issue#N" | "manual"

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


def load_tasks(path: Path) -> list[Task]:
    tasks = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                tasks.append(Task(**json.loads(line)))
    return tasks


def save_tasks(tasks: list[Task], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for task in tasks:
            fh.write(task.to_json() + "\n")
