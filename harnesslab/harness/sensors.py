"""Sensores del harness, ejecutados tras cada turno del agente.

* ``patch_sanity``  el parche no está vacío y modifica código bajo ``pylint/``.
* ``syntax``        los ficheros modificados compilan.
* ``ruff``          avisos nuevos de ruff con la configuración del repositorio.
* ``symbols``       los módulos y atributos referenciados existen.
* ``pylint_self``   avisos nuevos de pylint con el ``pylintrc`` del repositorio.
* ``related_tests`` tests existentes relacionados con los módulos modificados.

Los linters solo informan de avisos nuevos respecto a la versión base del fichero.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from harnesslab.harness.symbols import check_symbols
from harnesslab.tasks.workspace import Worktree, run_pytest

MAX_FINDINGS = 15


@dataclass
class SensorResult:
    name: str
    passed: bool
    findings: list[str] = field(default_factory=list)
    seconds: float = 0.0
    skipped: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SensorContext:
    workspace: Worktree
    python: Path
    diff: str
    changed_files: list[str]
    functional_suite: bool = True
    tests_timeout_s: int = 600
    cache_dir: Path | None = None  # tests que ya fallan en la base


def changed_python_files(diff: str) -> list[str]:
    files = []
    for line in diff.splitlines():
        if line.startswith("+++ b/") and line.endswith(".py"):
            files.append(line[6:])
    return files


def _base_source(ctx: SensorContext, path: str) -> str | None:
    out = subprocess.run(["git", "-C", str(ctx.workspace.path), "show", f"HEAD:{path}"],
                         capture_output=True, text=True, check=False)
    return out.stdout if out.returncode == 0 else None


def patch_sanity(ctx: SensorContext) -> SensorResult:
    findings = []
    if not ctx.diff.strip():
        findings.append("The change is empty: no file under pylint/ was modified.")
    elif not any(f.startswith("pylint/") for f in ctx.changed_files):
        findings.append("The change does not modify any source file under pylint/.")
    if "\ndeleted file mode" in ctx.diff:
        findings.append("The change deletes files; this is rarely needed to fix an issue.")
    return SensorResult("patch_sanity", not findings, findings)


def syntax(ctx: SensorContext) -> SensorResult:
    findings = []
    for path in changed_python_files(ctx.diff):
        file = ctx.workspace.path / path
        if not file.exists():
            continue
        try:
            compile(file.read_text(encoding="utf-8"), path, "exec")
        except SyntaxError as exc:
            findings.append(f"{path}:{exc.lineno}: SyntaxError: {exc.msg}")
    return SensorResult("syntax", not findings, findings)


def _ruff(ctx: SensorContext, path: str, source: str) -> Counter:
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--output-format=json", "--no-fix",
         "--stdin-filename", path, "-"],
        cwd=ctx.workspace.path, input=source, capture_output=True, text=True, check=False,
    )
    try:
        items = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return Counter()
    return Counter(f"{i['code']}: {i['message']}" for i in items)


def ruff(ctx: SensorContext) -> SensorResult:
    findings = []
    for path in changed_python_files(ctx.diff):
        file = ctx.workspace.path / path
        if not file.exists() or path.startswith("tests/"):
            continue
        new = _ruff(ctx, path, file.read_text(encoding="utf-8"))
        old = _ruff(ctx, path, _base_source(ctx, path) or "")
        for key, count in (new - old).items():
            findings.append(f"{path}: {key}" + (f" (x{count})" if count > 1 else ""))
    return SensorResult("ruff", not findings, findings)


def symbols(ctx: SensorContext) -> SensorResult:
    findings = check_symbols(ctx.workspace.path, ctx.python, ctx.diff)
    return SensorResult("symbols", not findings, findings)


def _pylint(ctx: SensorContext, path: str, source: str) -> Counter:
    proc = subprocess.run(
        [str(ctx.python), "-m", "pylint", "--rcfile=pylintrc", "--output-format=json",
         "-rn", "-sn", "--from-stdin", path],
        cwd=ctx.workspace.path, input=source, capture_output=True, text=True, check=False,
        timeout=300,
    )
    try:
        items = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return Counter()
    return Counter(f"{i['symbol']} ({i['message-id']}): {i['message']}" for i in items)


def pylint_self(ctx: SensorContext) -> SensorResult:
    findings = []
    for path in changed_python_files(ctx.diff):
        file = ctx.workspace.path / path
        if not file.exists() or not path.startswith("pylint/"):
            continue
        new = _pylint(ctx, path, file.read_text(encoding="utf-8"))
        old = _pylint(ctx, path, _base_source(ctx, path) or "")
        for key, count in (new - old).items():
            findings.append(f"{path}: {key}" + (f" (x{count})" if count > 1 else ""))
    return SensorResult("pylint_self", not findings, findings)


def related_test_targets(root: Path, changed: list[str], functional_suite: bool) -> list[str]:
    targets: list[str] = []
    test_files = sorted(p.relative_to(root).as_posix() for p in (root / "tests").rglob("*.py")
                        if p.name.startswith(("test_", "unittest_")))
    for path in changed:
        if not path.startswith("pylint/"):
            continue
        stem = Path(path).stem
        targets += [t for t in test_files if Path(t).stem in (f"test_{stem}", f"unittest_{stem}")]
        if functional_suite and path.startswith(("pylint/checkers/", "pylint/extensions/")):
            targets.append("tests/test_functional.py")
        if path.startswith("pylint/pyreverse/"):
            targets.append("tests/pyreverse")
    return sorted(set(targets))


def _base_failures(ctx: SensorContext, targets: list[str]) -> set[str]:
    """Tests que ya fallan en la versión base, cacheados en disco por commit."""
    head = subprocess.run(["git", "-C", str(ctx.workspace.path), "rev-parse", "HEAD:"],
                          capture_output=True, text=True, check=False).stdout.strip()
    key = hashlib.sha1(f"{head}|{'|'.join(targets)}".encode()).hexdigest()[:16]
    cache = (ctx.cache_dir / f"{key}.json") if ctx.cache_dir else None
    if cache and cache.exists():
        return set(json.loads(cache.read_text()))
    tmp = Path(tempfile.mkdtemp(prefix="harnesslab-base-"))
    try:
        archive = subprocess.run(["git", "-C", str(ctx.workspace.path), "archive", "HEAD"],
                                 capture_output=True, check=True).stdout
        (tmp / "repo").mkdir()
        subprocess.run(["tar", "-x", "-C", str(tmp / "repo")], input=archive, check=True)
        run = run_pytest(ctx.python, Worktree(tmp / "repo", tmp / "repo"), targets,
                         timeout=ctx.tests_timeout_s)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failures = sorted(t for t, s in run.outcomes.items() if s in ("FAILED", "ERROR"))
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(failures))
    return set(failures)


def related_tests(ctx: SensorContext) -> SensorResult:
    targets = related_test_targets(ctx.workspace.path, ctx.changed_files, ctx.functional_suite)
    if not targets:
        return SensorResult("related_tests", True, [], skipped=True)
    run = run_pytest(ctx.python, ctx.workspace, targets, timeout=ctx.tests_timeout_s)
    failed = sorted(t for t, s in run.outcomes.items() if s in ("FAILED", "ERROR"))
    if failed:
        preexisting = _base_failures(ctx, targets)
        failed = [t for t in failed if t not in preexisting]
    findings = [f"FAILED {t}" for t in failed]
    if run.returncode not in (0, 1) and not run.outcomes:
        findings.append(f"pytest could not run the tests (exit {run.returncode}):\n"
                        f"{run.tail[-800:]}")
    return SensorResult("related_tests", not findings, findings)


SENSORS = {
    "patch_sanity": patch_sanity,
    "syntax": syntax,
    "ruff": ruff,
    "symbols": symbols,
    "pylint_self": pylint_self,
    "related_tests": related_tests,
}


def run_sensors(ctx: SensorContext, names: list[str]) -> list[SensorResult]:
    results = []
    for name in names:
        start = time.monotonic()
        try:
            result = SENSORS[name](ctx)
        except subprocess.TimeoutExpired:
            result = SensorResult(name, False, [f"{name} timed out"])
        result.seconds = round(time.monotonic() - start, 2)
        results.append(result)
        if name == "patch_sanity" and not result.passed:
            break
    return results


def format_report(results: list[SensorResult]) -> str:
    blocks = []
    for r in results:
        if r.passed:
            continue
        shown = r.findings[:MAX_FINDINGS]
        more = len(r.findings) - len(shown)
        body = "\n".join(f"  - {f}" for f in shown)
        if more > 0:
            body += f"\n  - ... and {more} more"
        blocks.append(f"[{r.name}]\n{body}")
    return "\n\n".join(blocks)


def current_diff(wt: Worktree) -> tuple[str, list[str]]:
    """Diff del agente sin ``tests/`` y lista de ficheros modificados."""
    diff = wt.diff(exclude_tests=True)
    files = [ln[6:] for ln in diff.splitlines() if ln.startswith("+++ b/")]
    files += [ln[6:] for ln in diff.splitlines()
              if ln.startswith("--- a/") and ln[6:] not in files]
    return diff, sorted(set(files))
