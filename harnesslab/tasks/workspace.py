"""Worktrees de pylint, entornos por versión de astroid y ejecución de pytest.

Los entornos no instalan pylint: ``python -m pytest`` importa el del propio worktree.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

ASTROID_RE = re.compile(r"^astroid==([^\s#;]+)", re.MULTILINE)
RESULT_RE = re.compile(r"^(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+(\S+)", re.MULTILINE)


def git(repo: Path, *args: str, check: bool = True, input_: str | None = None) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        input=input_,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} falló:\n{proc.stderr}")
    return proc.stdout


@dataclass
class Worktree:
    path: Path
    repo: Path

    def apply(self, patch: str) -> bool:
        """Aplica un parche. Devuelve False si no aplica limpiamente."""
        if not patch.strip():
            return True
        proc = subprocess.run(
            ["git", "-C", str(self.path), "apply", "--whitespace=nowarn", "-"],
            input=patch,
            text=True,
            capture_output=True,
            check=False,
        )
        return proc.returncode == 0

    def diff(self, exclude_tests: bool = True) -> str:
        """Diff del estado actual frente a HEAD (incluye ficheros nuevos)."""
        git(self.path, "add", "-A")
        args = ["diff", "--cached", "HEAD", "--", "."]
        if exclude_tests:
            args.append(":(exclude)tests")
        out = git(self.path, *args)
        git(self.path, "reset", "-q")
        return out

    def reset(self) -> None:
        git(self.path, "reset", "-q", "--hard")
        git(self.path, "clean", "-qfd")

    def remove(self) -> None:
        git(self.repo, "worktree", "remove", "--force", str(self.path), check=False)
        shutil.rmtree(self.path, ignore_errors=True)


def make_worktree(repo: Path, commit: str, root: Path | None = None) -> Worktree:
    root = root or Path(tempfile.gettempdir()) / "harnesslab-wt"
    root.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix=f"{commit[:9]}-", dir=root))
    path.rmdir()
    git(repo, "worktree", "add", "-q", "--detach", str(path), commit)
    return Worktree(path=path, repo=repo)


def make_snapshot(repo: Path, commit: str, dest: Path) -> Worktree:
    """Copia de ``commit`` sin historial (el clon contiene el commit de la solución)."""
    dest.mkdir(parents=True, exist_ok=False)
    archive = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit],
                             capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive.stdout, check=True)
    git(dest, "init", "-q")
    git(dest, "add", "-A")
    git(dest, "-c", "user.name=harnesslab", "-c", "user.email=harnesslab@localhost",
        "commit", "-q", "-m", "base")
    return Worktree(path=dest, repo=dest)


def astroid_pin(repo: Path, commit: str) -> str:
    text = git(repo, "show", f"{commit}:requirements_test_min.txt", check=False)
    match = ASTROID_RE.search(text)
    return match.group(1) if match else ""


class EnvManager:
    """Un entorno virtual por versión de astroid, creado bajo demanda con ``uv``."""

    def __init__(self, envs_dir: Path, python: str = "3.13") -> None:
        self.envs_dir = envs_dir
        self.python = python

    def python_for(self, worktree: Worktree, pin: str) -> Path:
        env = self.envs_dir / f"astroid-{pin or 'unpinned'}"
        py = env / "bin" / "python"
        if py.exists():
            return py
        env.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["uv", "venv", "-q", "--python", self.python, str(env)], check=True)
        reqs = self._requirements(worktree.path, pin)
        req_file = env / "requirements.txt"
        req_file.write_text("\n".join(reqs) + "\n", encoding="utf-8")
        subprocess.run(
            ["uv", "pip", "install", "-q", "--python", str(py), "-r", str(req_file)],
            check=True,
        )
        return py

    @staticmethod
    def _requirements(src: Path, pin: str) -> list[str]:
        """Dependencias de test de pylint sin instalar el propio pylint."""
        reqs: list[str] = []
        for line in (src / "requirements_test_min.txt").read_text().splitlines():
            line = line.split("#", 1)[0].strip()
            if not line or line.startswith("-e"):
                continue
            reqs.append(line)
        project = tomllib.loads((src / "pyproject.toml").read_text())["project"]
        for dep in project.get("dependencies", []):
            if not dep.startswith("astroid"):
                reqs.append(dep)
        for extra in ("testutils", "spelling"):
            reqs.extend(project.get("optional-dependencies", {}).get(extra, []))
        if pin and not any(r.startswith("astroid") for r in reqs):
            reqs.append(f"astroid=={pin}")
        reqs.append("pytest-timeout")
        return reqs


TMP_ROOT_RE = re.compile(r"/[^\s\[\]]*?/(?:harnesslab-wt/[^/\]]+|harnesslab-ws-[^/\]]+/repo)")


def normalize_test_id(test_id: str, root: str = "") -> str:
    if root:
        test_id = test_id.replace(root, "{root}")
    return TMP_ROOT_RE.sub("{root}", test_id)


@dataclass
class TestRun:
    outcomes: dict[str, str]
    returncode: int
    seconds: float
    tail: str

    def passed(self, test_id: str) -> bool:
        return self.outcomes.get(test_id) == "PASSED"


def run_pytest(
    python: Path,
    worktree: Worktree,
    targets: list[str],
    timeout: int = 900,
) -> TestRun:
    """Ejecuta pytest en el worktree y devuelve el resultado de cada test."""
    if not targets:
        return TestRun({}, 0, 0.0, "")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("PYTHONPATH", None)
    cmd = [
        str(python), "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider",
        "--timeout=300", *targets,
    ]
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, cwd=worktree.path, capture_output=True, text=True, env=env,
            timeout=timeout, check=False,
        )
        out = proc.stdout + proc.stderr
        code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        code = -1
    seconds = time.monotonic() - start
    outcomes: dict[str, str] = {}
    root = str(worktree.path)
    for status, node in RESULT_RE.findall(out):
        # rutas absolutas en tests parametrizados
        outcomes[normalize_test_id(node, root)] = status
    return TestRun(outcomes, code, seconds, out[-3000:])
