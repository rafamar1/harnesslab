"""Tests unitarios del prototipo (no necesitan el repositorio de pylint ni el modelo)."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import pytest

from harnesslab.agent.claude_sdk import NETWORK_RE, bash_escapes
from harnesslab.config import HumanConfig
from harnesslab.harness.human import should_escalate
from harnesslab.harness.sensors import SensorResult, format_report, related_test_targets
from harnesslab.harness.symbols import added_lines, check_symbols, collect_references
from harnesslab.metrics.passk import mean_pass_at_k, pass_at_k
from harnesslab.tasks.mining import Candidate, Screening, count_hunks
from harnesslab.tasks.mining import test_targets as map_test_targets
from harnesslab.tasks.model import Task
from harnesslab.tasks.selection import final_tasks, write_funnel, write_review_sheet
from harnesslab.tasks.workspace import normalize_test_id


@pytest.mark.parametrize(("n", "c", "k", "expected"), [
    (5, 0, 1, 0.0), (5, 1, 1, 0.2), (5, 5, 1, 1.0), (5, 1, 5, 1.0), (5, 0, 5, 0.0),
    (10, 3, 5, 1 - (21 / 252)),
])
def test_pass_at_k(n, c, k, expected):
    assert pass_at_k(n, c, k) == pytest.approx(expected)


def test_pass_at_k_needs_enough_samples():
    with pytest.raises(ValueError):
        pass_at_k(3, 1, 5)
    assert mean_pass_at_k({"a": (3, 1)}, 5) is None
    assert mean_pass_at_k({"a": (5, 5), "b": (5, 0)}, 1) == pytest.approx(0.5)


DIFF = """\
diff --git a/pkg/use.py b/pkg/use.py
--- a/pkg/use.py
+++ b/pkg/use.py
@@ -1,2 +1,4 @@
 import os
+from pkg.mod import real, fake
 x = 1
+y = os.path.joinx("a")
"""


def test_added_lines():
    assert added_lines(DIFF) == {"pkg/use.py": {2, 4}}


def test_collect_references_only_added_lines():
    src = "import os\nfrom pkg.mod import real, fake\nx = os.sep\ny = os.path.joinx('a')\n"
    refs = collect_references(src, {2, 4}, "pkg")
    codes = sorted(r["code"] for r in refs)
    assert codes == ["from pkg.mod import fake", "from pkg.mod import real", "os.path.joinx"]


def test_check_symbols_detects_invented_api(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("")
    (tmp_path / "pkg" / "mod.py").write_text("def real():\n    return 1\n")
    (tmp_path / "pkg" / "use.py").write_text(
        "import os\nfrom pkg.mod import real, fake\nx = 1\ny = os.path.joinx('a')\n")
    findings = check_symbols(tmp_path, Path(sys.executable), DIFF)
    joined = "\n".join(findings)
    assert "fake" in joined
    assert "os.path.joinx" in joined
    assert "import real`" not in joined
    assert len(findings) == 2



@pytest.mark.parametrize("cmd", [
    "curl https://github.com/pylint-dev/pylint/pull/1", "pip install foo",
    "python -c 'import urllib.request'", "gh pr view 1",
])
def test_network_commands_are_blocked(cmd):
    assert NETWORK_RE.search(cmd)


def test_bash_escapes(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    assert not bash_escapes("python -m pytest tests/test_functional.py -k foo", root)
    assert not bash_escapes(f"cat {root}/pylint/__init__.py", root)
    assert not bash_escapes("ls /tmp/x && echo hi > /dev/null", root)
    assert bash_escapes("git -C /home/claude/work/pylint log", root)
    assert bash_escapes("cat ../pylint/README.rst", root)



def test_should_escalate():
    cfg = HumanConfig(escalate_after_failed_iterations=2, escalate_on_sensors=["symbols"],
                      max_interventions=1)
    ok = [SensorResult("ruff", True)]
    lint = [SensorResult("ruff", False, ["E1"])]
    sym = [SensorResult("symbols", False, ["x"])]
    assert should_escalate(cfg, 1, ok, 0) == ""
    assert should_escalate(cfg, 1, lint, 0) == ""
    assert should_escalate(cfg, 2, lint, 0).startswith("2 iteraciones")
    assert should_escalate(cfg, 1, sym, 0).startswith("sensores críticos")
    assert should_escalate(cfg, 3, sym, 1) == ""


def test_format_report_skips_passing():
    report = format_report([SensorResult("ruff", True),
                            SensorResult("symbols", False, ["a.py:1: `x.y` -> does not exist"])])
    assert "[symbols]" in report and "[ruff]" not in report



def test_test_targets(tmp_path: Path):
    (tmp_path / "tests" / "checkers").mkdir(parents=True)
    (tmp_path / "tests" / "checkers" / "unittest_misc.py").write_text("")
    targets = map_test_targets(tmp_path, [
        "tests/functional/u/unused_variable.py", "tests/functional/u/unused_variable.313.txt",
        "tests/checkers/unittest_misc.py", "tests/pyreverse/functional/class_diagrams/a.py",
    ])
    assert targets == [
        "tests/test_functional.py::test_functional[unused_variable]",
        "tests/checkers/unittest_misc.py",
        "tests/pyreverse/test_pyreverse_functional.py",
    ]


def test_related_test_targets(tmp_path: Path):
    (tmp_path / "tests" / "checkers").mkdir(parents=True)
    (tmp_path / "tests" / "checkers" / "unittest_misc.py").write_text("")
    targets = related_test_targets(tmp_path, ["pylint/checkers/misc.py"], functional_suite=True)
    assert targets == ["tests/checkers/unittest_misc.py", "tests/test_functional.py"]
    assert related_test_targets(tmp_path, ["pylint/checkers/misc.py"], False) == [
        "tests/checkers/unittest_misc.py"]


def test_candidate_statement_strips_trailers():
    cand = Candidate("c", "p", "2026-10-01", "Fix crash in foo (#123)",
                     "Explain the bug.\n\nCloses #120\nCo-authored-by: X <x@y>",
                     [], [], "", "", 3)
    assert cand.commit_statement == "Fix crash in foo\n\nExplain the bug."
    assert cand.issue_refs == ["120"]
    assert cand.pr_number == "123"


def test_normalize_test_id():
    tid = "t.py::f[/tmp/harnesslab-wt/abc-123/tests/data]"
    assert normalize_test_id(tid) == "t.py::f[{root}/tests/data]"


def test_cli_help():
    out = subprocess.run([sys.executable, "-m", "harnesslab.cli", "--help"],
                         capture_output=True, text=True, check=True)
    assert "build-tasks" in out.stdout and "run" in out.stdout


def test_count_hunks():
    patch = ("diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n"
             "@@ -1,3 +1,3 @@\n-a\n+b\n@@ -10,3 +10,4 @@\n+c\n")
    assert count_hunks(patch) == 2


def test_funnel_counts_and_review(tmp_path):
    screenings = [Screening("a", "2026-09-01", "bot", step=1, reason="commit automático"),
                  Screening("b", "2026-09-02", "big", step=2, reason="edita 2 ficheros de código"),
                  Screening("c", "2026-09-03", "flaky"),
                  Screening("d", "2026-09-04", "good")]
    counts = write_funnel(tmp_path / "embudo.csv", screenings,
                          {"c": (False, "sin FAIL_TO_PASS"), "d": (True, "1 F2P, 0 P2P")})
    assert counts == {"commits": 4, "paso1": 3, "paso2": 2, "paso3": 1}
    rows = list(csv.DictReader((tmp_path / "embudo.csv").open(encoding="utf-8-sig")))
    assert [r["paso"] for r in rows] == ["1", "2", "3", ""]

    def task(tid, source):
        return Task(tid, tid, "p", "2026-09-04", "t", "issue text " * 25, "", "", [],
                    statement_source=source)
    tasks = [task("t1", "issue#1"), task("t2", "commit"), task("t3", "issue#3")]
    review = tmp_path / "revision.csv"
    write_review_sheet(review, tasks, tmp_path / "revision")
    rows = {r["task_id"]: r for r in csv.DictReader(review.open(encoding="utf-8-sig"))}
    assert rows["t2"]["decision"] == "excluir" and rows["t1"]["palabras"] == "50"
    assert final_tasks(tasks, review)[1] == ["t1", "t3"]          # faltan decisiones

    rows["t1"]["decision"], rows["t3"]["decision"] = "incluir", "excluir"
    with review.open("w", encoding="utf-8-sig", newline="") as fh:
        out = csv.DictWriter(fh, list(rows["t1"]))
        out.writeheader()
        out.writerows(rows.values())
    write_review_sheet(review, tasks, tmp_path / "revision")       # no borra lo anotado
    chosen, pending = final_tasks(tasks, review)
    assert [t.task_id for t in chosen] == ["t1"] and pending == []
