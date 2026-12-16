"""Métricas por condición a partir de los ``attempt.json`` de una ejecución.

Escribe ``summary.json``, ``summary.csv`` (una fila por condición) y ``per_task.csv``.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from harnesslab.config import ExperimentConfig
from harnesslab.metrics.carbon import co2_grams, energy_wh
from harnesslab.metrics.passk import mean_pass_at_k


def load_attempts(run_dir: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(run_dir.glob("*/*/sample_*/attempt.json"))]


def _avg(values) -> float:
    values = list(values)
    return round(mean(values), 4) if values else 0.0


def summarize(run_dir: Path, cfg: ExperimentConfig, k_values=(1, 5), quiet=False) -> dict:
    attempts = load_attempts(run_dir)
    by_cond: dict[str, list[dict]] = defaultdict(list)
    for a in attempts:
        by_cond[a["condition"]].append(a)

    per_task_rows = []
    task_resolved: dict[str, dict[str, float]] = defaultdict(dict)
    summary: dict[str, dict] = {}
    for cond, items in sorted(by_cond.items()):
        per_task: dict[str, tuple[int, int]] = {}
        grouped: dict[str, list[dict]] = defaultdict(list)
        for a in items:
            grouped[a["task_id"]].append(a)
        for tid, group in sorted(grouped.items()):
            n, c = len(group), sum(a["resolved"] for a in group)
            per_task[tid] = (n, c)
            task_resolved[cond][tid] = c / n
            per_task_rows.append({
                "condition": cond, "task_id": tid, "n": n, "correct": c,
                "accepted": sum(a["accepted"] for a in group),
                "input_tokens": _avg(a["usage"]["input_tokens"] for a in group),
                "output_tokens": _avg(a["usage"]["output_tokens"] for a in group),
                "wall_s": _avg(a["wall_s"] for a in group),
                "escalated": sum(bool(a["interventions"]) for a in group),
            })
        accepted = [a for a in items if a["accepted"]]
        rejected = [a for a in items if not a["accepted"]]
        u = [a["usage"] for a in items]
        row = {
            "condition": cond,
            "tasks": len(per_task),
            "attempts": len(items),
            "resolved_rate": _avg(a["resolved"] for a in items),
            # aceptados que el juez rechaza / rechazados que el juez acepta
            "undetected_defect_rate": _avg(not a["resolved"] for a in accepted) if accepted else None,
            "false_rejection_rate": _avg(a["resolved"] for a in rejected) if rejected else None,
            "input_tokens": _avg(x["input_tokens"] for x in u),
            "output_tokens": _avg(x["output_tokens"] for x in u),
            "cache_read_tokens": _avg(x["cache_read_tokens"] for x in u),
            "cost_usd": _avg(x["cost_usd"] for x in u),
            "agent_turns": _avg(x["turns"] for x in u),
            "wall_s": _avg(a["wall_s"] for a in items),
            "sensor_s": _avg(a["sensor_s"] for a in items),
            "feedback_rounds": _avg(a["feedback_rounds"] for a in items),
            "energy_wh": _avg(energy_wh(cfg.carbon, x["input_tokens"], x["output_tokens"])
                              for x in u),
            "co2_g": _avg(co2_grams(cfg.carbon, x["input_tokens"], x["output_tokens"]) for x in u),
            "interventions": _avg(len(a["interventions"]) for a in items),
            "human_s": _avg(a["human_s"] for a in items),
            "human_words": _avg(sum(i["words"] for i in a["interventions"]) for a in items),
            "denied_tool_calls": sum(len(a["denied_tool_calls"]) for a in items),
        }
        for k in k_values:
            row[f"pass@{k}"] = mean_pass_at_k(per_task, k)
        summary[cond] = row

    if "harness-human" in by_cond and "harness" in task_resolved:
        escalated = {a["task_id"] for a in by_cond["harness-human"] if a["interventions"]}
        needed = {t for t, rate in task_resolved["harness"].items() if rate < 1.0}
        tp = len(escalated & needed)
        summary["harness-human"]["escalation_precision"] = (
            round(tp / len(escalated), 4) if escalated else None)
        summary["harness-human"]["escalation_recall"] = round(tp / len(needed), 4) if needed else None

    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if summary:
        fields = sorted({k for row in summary.values() for k in row}, key=lambda k: (
            k != "condition", k))
        with (run_dir / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(summary.values())
    if per_task_rows:
        with (run_dir / "per_task.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(per_task_rows[0]))
            w.writeheader()
            w.writerows(per_task_rows)
    if not quiet:
        _print_table(summary, k_values)
    return summary


def _print_table(summary: dict, k_values) -> None:
    cols = [f"pass@{k}" for k in k_values] + [
        "undetected_defect_rate", "input_tokens", "output_tokens", "cost_usd", "wall_s",
        "feedback_rounds", "interventions", "co2_g"]
    print(f"{'condición':<15}" + "".join(f"{c:>24}" for c in cols))
    for cond, row in summary.items():
        cells = []
        for c in cols:
            v = row.get(c)
            cells.append(f"{'-' if v is None else round(v, 3):>24}")
        print(f"{cond:<15}" + "".join(cells))
