"""Pasos 1 (candidatos) y 2 (tamaño) de la selección de tareas, solo con git."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from harnesslab.tasks.workspace import git

# SWE-bench Lite
LITE_MAX_FILES = 1
LITE_MAX_HUNKS = 3

ISSUE_RE = re.compile(
    r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+(?:pylint-dev/pylint)?#(\d+)",
    re.IGNORECASE,
)
PR_RE = re.compile(r"\(#(\d+)\)")
TRAILER_RE = re.compile(r"^(Co-authored-by|Signed-off-by|Closes|Fixes|Refs?|Resolves)\b.*$",
                        re.IGNORECASE | re.MULTILINE)
AUTOMATIC_RE = re.compile(r"^(\[pre-commit|Bump |\[Backport|Revert |Merge )", re.IGNORECASE)


@dataclass
class Candidate:
    """Commit que supera los pasos 1 y 2: el material de una posible tarea."""

    commit: str
    parent: str
    date: str
    subject: str
    body: str
    src_files: list[str]
    test_files: list[str]
    gold_patch: str
    test_patch: str
    lines_changed: int
    hunks: int = 0

    @property
    def issue_refs(self) -> list[str]:
        return issue_refs(self.subject, self.body)

    @property
    def pr_number(self) -> str:
        match = PR_RE.findall(self.subject)
        return match[-1] if match else ""

    @property
    def commit_statement(self) -> str:
        """Mensaje del commit sin referencias (respaldo si no hay issue)."""
        subject = PR_RE.sub("", self.subject).strip()
        body = TRAILER_RE.sub("", self.body).strip()
        return f"{subject}\n\n{body}".strip()


@dataclass
class Screening:
    """Resultado de los pasos 1 y 2 para un commit (una fila del registro de selección)."""

    commit: str
    date: str
    subject: str
    step: int | None = None  # paso en el que se descarta; None si los supera
    reason: str = ""
    src_files: list[str] = field(default_factory=list)
    hunks: int = 0
    lines: int = 0
    issues: list[str] = field(default_factory=list)
    candidate: Candidate | None = None


def issue_refs(subject: str, body: str) -> list[str]:
    refs = ISSUE_RE.findall(body) + ISSUE_RE.findall(subject)
    return sorted(set(refs), key=int)


def count_hunks(patch: str) -> int:
    return sum(1 for line in patch.splitlines() if line.startswith("@@ "))


def _numstat_lines(repo: Path, parent: str, commit: str, paths: list[str]) -> int:
    if not paths:
        return 0
    total = 0
    for line in git(repo, "diff", "--numstat", parent, commit, "--", *paths).splitlines():
        added, removed, _ = line.split("\t", 2)
        if added != "-":
            total += int(added) + int(removed)
    return total


def window_commits(repo: Path, since: str, until: str, branch: str = "main") -> list[tuple[str, ...]]:
    """Commits de la rama principal entre ``since`` y ``until`` (incluidas), en orden.

    La fecha se compara en la zona horaria del propio commit.
    """
    margin = (date.fromisoformat(since) - timedelta(days=2)).isoformat()
    out = git(repo, "log", "--first-parent", "--no-merges", f"--since={margin}",
              "--format=%H%x00%cs%x00%an%x00%s", branch)
    rows = [tuple(line.split("\x00", 3)) for line in out.splitlines() if line.strip()]
    return [r for r in reversed(rows) if since <= r[1] <= until]


def screen_commit(repo: Path, commit: str, day: str, author: str, subject: str) -> Screening:
    s = Screening(commit=commit, date=day, subject=subject)
    body = git(repo, "log", "-1", "--format=%b", commit).strip()
    s.issues = issue_refs(subject, body)
    status = [line.split("\t") for line in
              git(repo, "diff-tree", "--no-commit-id", "-r", "--name-status", commit).splitlines()
              if line.strip()]
    src = [(st[0], st[-1]) for st in status if st[-1].startswith("pylint/")]
    tests = [st[-1] for st in status if st[-1].startswith("tests/")]
    s.src_files = [path for _, path in src]

    # Paso 1: candidatos
    if AUTOMATIC_RE.match(subject) or "[bot]" in author:
        s.step, s.reason = 1, "commit automático"
    elif not src:
        s.step, s.reason = 1, "no cambia código de pylint/"
    elif not tests:
        s.step, s.reason = 1, "no cambia tests/"
    elif not s.issues:
        s.step, s.reason = 1, "no cierra ninguna issue"
    if s.step:
        return s

    parent = git(repo, "rev-parse", f"{commit}^").strip()
    gold_patch = git(repo, "diff", parent, commit, "--", "pylint/")
    s.hunks = count_hunks(gold_patch)
    s.lines = _numstat_lines(repo, parent, commit, s.src_files)

    # Paso 2: tamaño
    if len(src) > LITE_MAX_FILES:
        s.step, s.reason = 2, f"edita {len(src)} ficheros de código"
    elif any(st[0] in ("A", "D") or st[0].startswith("R") for st, _ in src):
        s.step, s.reason = 2, "crea o borra ficheros"
    elif s.hunks > LITE_MAX_HUNKS:
        s.step, s.reason = 2, f"{s.hunks} bloques de cambio"
    if s.step:
        return s

    s.candidate = Candidate(
        commit=commit, parent=parent, date=day, subject=subject, body=body,
        src_files=s.src_files, test_files=tests, gold_patch=gold_patch,
        test_patch=git(repo, "diff", parent, commit, "--", "tests/"),
        lines_changed=s.lines, hunks=s.hunks,
    )
    return s


def screen_window(repo: Path, since: str, until: str, branch: str = "main") -> list[Screening]:
    return [screen_commit(repo, *row) for row in window_commits(repo, since, until, branch)]


def test_targets(repo_dir: Path, test_files: list[str]) -> list[str]:
    """Traduce los ficheros de test modificados a identificadores de pytest."""
    targets: list[str] = []
    for path in test_files:
        p = Path(path)
        if path.startswith("tests/functional/"):
            name = p.name.split(".", 1)[0]
            targets.append(f"tests/test_functional.py::test_functional[{name}]")
        elif path.startswith("tests/pyreverse/functional/"):
            targets.append("tests/pyreverse/test_pyreverse_functional.py")
        elif p.name.startswith(("test_", "unittest_")) and p.suffix == ".py":
            if (repo_dir / p).exists():
                targets.append(path)
        else:
            stem = p.stem
            candidates = sorted([*(repo_dir / "tests").rglob("test_*.py"),
                                 *(repo_dir / "tests").rglob("unittest_*.py")])
            for test_file in candidates:
                text = test_file.read_text(encoding="utf-8", errors="ignore")
                if stem and stem in text:
                    targets.append(str(test_file.relative_to(repo_dir)))
                    if len(targets) > 10:
                        break
    return list(dict.fromkeys(targets))
