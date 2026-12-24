"""Tests unitarios del prototipo (no necesitan el repositorio de pylint ni el modelo)."""

from __future__ import annotations

import asyncio
import csv
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from harnesslab.agent.base import SessionSpec
from harnesslab.agent.claude_sdk import (
    NETWORK_RE,
    ClaudeSDKSession,
    bash_escapes,
    claude_session_dir,
    make_guard,
    sandbox_settings,
)
from harnesslab.config import ApiConfig, HumanConfig, IsolationConfig, ModelConfig, load_config
from harnesslab.harness.human import should_escalate
from harnesslab.harness.sensors import SensorResult, format_report, related_test_targets
from harnesslab.harness.symbols import added_lines, check_symbols, collect_references
from harnesslab.metrics.passk import mean_pass_at_k, pass_at_k
from harnesslab.runner import InfraError, clean_stale_tmp, infra_wait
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


def test_claude_session_dir(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    ws = tmp_path / "harnesslab-ws-a_b" / "repo"
    ws.mkdir(parents=True)
    folder = claude_session_dir(ws)
    assert folder.parent == tmp_path / "cfg" / "projects"
    assert folder.name.endswith("-harnesslab-ws-a-b-repo")
    assert all(c.isalnum() or c == "-" for c in folder.name)


def test_guard_allows_only_own_session_dir(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    projects = "/home/u/.claude/projects"  # fuera de /tmp, que el hook permite
    own = f"{projects}/own"
    denied: list[dict] = []
    guard = make_guard(root, denied, (own,))

    def decide(tool, **tool_input):
        out = asyncio.run(guard({"tool_name": tool, "tool_input": tool_input}, None, None))
        return "deny" if out else "allow"

    assert decide("Read", file_path=f"{own}/tool-results/x.txt") == "allow"
    assert decide("Bash", command=f"tail -15 {own}/tool-results/x.txt") == "allow"
    assert decide("Read", file_path=f"{projects}/other/s.jsonl") == "deny"
    assert decide("Bash", command=f"cat {projects}/other/s.jsonl") == "deny"
    assert len(denied) == 2


def test_sandbox_settings(tmp_path: Path):
    venv = tmp_path / "env"
    venv.mkdir()
    exact = tmp_path / "cpython-3.13.18"
    exact.mkdir()
    link = tmp_path / "cpython-3.13"
    link.symlink_to(exact)
    (venv / "pyvenv.cfg").write_text(f"home = {link}/bin\nversion = 3.13\n")
    ws = tmp_path / "ws"
    ws.mkdir()
    sb = sandbox_settings(ws, venv)
    assert sb["enabled"] and not sb["allowUnsandboxedCommands"] and sb["failIfUnavailable"]
    assert sb["network"]["allowedDomains"] == []
    assert str(Path.home()) in sb["filesystem"]["denyRead"]
    allow = sb["filesystem"]["allowRead"]
    assert str(venv.resolve()) in allow and str(link) in allow and str(exact.resolve()) in allow
    assert str(claude_session_dir(ws)) in allow


def test_agent_options_isolate_the_account(tmp_path: Path):
    pytest.importorskip("claude_agent_sdk")
    spec = SessionSpec(workspace=tmp_path, prompt="p", python_bin_dir=tmp_path / "env" / "bin")
    opts = ClaudeSDKSession(spec, ModelConfig(effort="medium"), IsolationConfig(sandbox=False))._options()
    assert opts.env["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    assert opts.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"
    assert opts.env["CLAUDE_CODE_EFFORT_LEVEL"] == "medium" and opts.effort == "medium"
    assert opts.setting_sources == [] and opts.skills == [] and opts.strict_mcp_config
    assert opts.sandbox is None
    opts = ClaudeSDKSession(spec, ModelConfig(), IsolationConfig(sandbox=True))._options()
    assert opts.sandbox["enabled"]


def test_infra_wait():
    api = ApiConfig(retry_wait_s=60, max_retries=2, max_wait_s=3600)
    assert infra_wait(api, InfraError("api_error:529"), 0) == 60
    assert infra_wait(api, InfraError("api_error:529"), 1) == 120
    assert infra_wait(api, InfraError("api_error:529"), 2) is None
    assert infra_wait(api, InfraError("rate_limit", resets_at=1000 + 600), 0, now=1000) == 660
    assert infra_wait(api, InfraError("rate_limit", resets_at=1000 + 7200), 0, now=1000) is None


def test_load_config_api_isolation_and_effort(tmp_path: Path):
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    path = cfg_dir / "x.toml"
    path.write_text('samples = 3\n[model]\neffort = "low"\n[api]\npause_s = 2\n'
                    "[isolation]\nsandbox = false\n")
    cfg = load_config(path)
    assert cfg.samples == 3 and cfg.model.effort == "low"
    assert cfg.api.pause_s == 2 and cfg.isolation.sandbox is False
    assert not hasattr(cfg, "seed")


def test_clean_stale_tmp(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    old = tmp_path / "harnesslab-ws-old"
    new = tmp_path / "harnesslab-ws-new"
    old_wt = tmp_path / "harnesslab-wt" / "abc-old"
    for d in (old, new, old_wt):
        d.mkdir(parents=True)
    past = time.time() - 2 * 86400
    os.utime(old, (past, past))
    os.utime(old_wt, (past, past))
    assert clean_stale_tmp(tmp_path / "no-repo") == 2
    assert new.exists() and not old.exists() and not old_wt.exists()
