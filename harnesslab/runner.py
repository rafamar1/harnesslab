"""Ejecución de las condiciones experimentales: baseline, harness y harness-human.

Cada intento trabaja sobre una copia sin historial del repositorio y se guarda en
``runs/<id>/<condición>/<tarea>/sample_<n>/``. Los intentos ya guardados se saltan.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from harnesslab.agent.base import SessionSpec, Usage
from harnesslab.agent.claude_sdk import ClaudeSDKSession
from harnesslab.config import ExperimentConfig
from harnesslab.evaluation.judge import evaluate
from harnesslab.harness.guides import FEEDBACK_TEMPLATE, HARNESS_GUIDES, HUMAN_TEMPLATE, TASK_PROMPT
from harnesslab.harness.human import Reviewer, ask_human, console_reviewer, should_escalate
from harnesslab.harness.sensors import SensorContext, current_diff, format_report, run_sensors
from harnesslab.tasks.model import Task, load_tasks
from harnesslab.tasks.workspace import EnvManager, make_snapshot

CONDITIONS = ("baseline", "harness", "harness-human")


def run_attempt(cfg: ExperimentConfig, envs: EnvManager, task: Task, condition: str,
                sample: int, out_dir: Path, reviewer: Reviewer | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    ws_root = Path(tempfile.mkdtemp(prefix="harnesslab-ws-"))
    workspace = make_snapshot(cfg.repo, task.base_commit, ws_root / "repo")
    python = envs.python_for(workspace, task.astroid_pin)
    spec = SessionSpec(
        workspace=workspace.path,
        prompt=TASK_PROMPT.format(problem_statement=task.problem_statement),
        guides=HARNESS_GUIDES if condition != "baseline" else "",
        python_bin_dir=python.parent,
        transcript_path=out_dir / "transcript.jsonl",
    )
    usage = Usage()
    checks: list[dict] = []
    interventions: list[dict] = []
    tool_calls = 0
    denied: list[dict] = []
    errors: list[str] = []
    sensor_seconds = 0.0
    start = time.monotonic()
    session = ClaudeSDKSession(spec, cfg.model)

    def turn_done(turn):
        nonlocal usage, tool_calls
        usage += turn.usage
        tool_calls += len(turn.tool_calls)
        denied.extend(turn.denied_tool_calls)
        if turn.is_error:
            errors.append(turn.stop_reason or "error")

    def sense(phase: str):
        nonlocal sensor_seconds
        diff, files = current_diff(workspace)
        ctx = SensorContext(workspace, python, diff, files,
                            functional_suite=cfg.harness.functional_suite,
                            tests_timeout_s=cfg.harness.related_tests_timeout_s,
                            cache_dir=cfg.envs_dir / "base_failures")
        results = run_sensors(ctx, cfg.harness.sensors)
        sensor_seconds += sum(r.seconds for r in results)
        checks.append({"phase": phase, "passed": all(r.passed for r in results),
                       "sensors": [r.to_dict() for r in results]})
        return diff, results

    feedback_rounds = 0
    try:
        turn_done(session.start())
        accepted = not errors
        if condition == "baseline":
            if cfg.harness.baseline_posthoc_sensors:
                sense("posthoc")
        else:
            while True:
                diff, results = sense(f"check-{len(checks) + 1}")
                if all(r.passed for r in results):
                    accepted = True
                    break
                accepted = False
                report = format_report(results)
                if condition == "harness-human":
                    trigger = should_escalate(cfg.human, len(checks), results, len(interventions))
                    if trigger:
                        iv = ask_human(reviewer or console_reviewer, len(checks), trigger,
                                       task.problem_statement, diff, report)
                        interventions.append(iv.to_dict())
                        if iv.decision == "accept":
                            accepted = True
                            break
                        if iv.decision == "hint":
                            turn_done(session.send(HUMAN_TEMPLATE.format(hint=iv.hint)))
                            continue
                if feedback_rounds >= cfg.harness.max_iterations:
                    break
                feedback_rounds += 1
                turn_done(session.send(FEEDBACK_TEMPLATE.format(
                    iteration=feedback_rounds, max_iterations=cfg.harness.max_iterations,
                    report=report)))
    finally:
        session.close()

    final_diff, _ = current_diff(workspace)
    wall = time.monotonic() - start
    evaluation = evaluate(cfg.repo, task, final_diff, python)
    record = {
        "task_id": task.task_id,
        "condition": condition,
        "sample": sample,
        "model": cfg.model.model,
        "accepted": accepted,
        "resolved": evaluation.resolved,
        "evaluation": evaluation.to_dict(),
        "usage": usage.to_dict(),
        "wall_s": round(wall, 2),
        "sensor_s": round(sensor_seconds, 2),
        "human_s": round(sum(i["seconds"] for i in interventions), 2),
        "checks": checks,
        "feedback_rounds": feedback_rounds,
        "interventions": interventions,
        "tool_calls": tool_calls,
        "denied_tool_calls": denied,
        "errors": errors,
        "patch_lines": sum(1 for ln in final_diff.splitlines()
                           if ln[:1] in "+-" and not ln.startswith(("+++", "---"))),
    }
    (out_dir / "patch.diff").write_text(final_diff, encoding="utf-8")
    (out_dir / "attempt.json").write_text(json.dumps(record, indent=2, ensure_ascii=False),
                                          encoding="utf-8")
    shutil.rmtree(ws_root, ignore_errors=True)
    return record


def run_condition(cfg: ExperimentConfig, condition: str, run_id: str,
                  task_ids: list[str] | None = None, samples: int | None = None,
                  limit: int | None = None, reviewer: Reviewer | None = None) -> list[dict]:
    if condition not in CONDITIONS:
        raise ValueError(f"condición desconocida: {condition}")
    tasks = load_tasks(cfg.experiment_tasks)
    if task_ids:
        tasks = [t for t in tasks if t.task_id in task_ids]
    if limit:
        tasks = tasks[:limit]
    samples = samples or cfg.samples
    run_dir = cfg.runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    snapshot = run_dir / "config.json"
    if not snapshot.exists():
        snapshot.write_text(json.dumps(asdict(cfg), indent=2, default=str), encoding="utf-8")
    envs = EnvManager(cfg.envs_dir)
    records = []
    total = len(tasks) * samples
    n = 0
    for task in tasks:
        for sample in range(samples):
            n += 1
            out_dir = run_dir / condition / task.task_id / f"sample_{sample}"
            done = out_dir / "attempt.json"
            if done.exists():
                records.append(json.loads(done.read_text()))
                continue
            rec = run_attempt(cfg, envs, task, condition, sample, out_dir, reviewer)
            records.append(rec)
            u = rec["usage"]
            print(f"[{n}/{total}] {condition} {task.task_id} s{sample}: "
                  f"{'RESUELTA' if rec['resolved'] else 'no resuelta'} "
                  f"(aceptada={rec['accepted']}, tokens in/out={u['input_tokens']}/"
                  f"{u['output_tokens']}, {rec['wall_s']:.0f}s)", flush=True)
    return records
