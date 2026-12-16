"""Gráficas comparativas de una ejecución (requiere ``harnesslab metrics`` antes)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ORDER = ["baseline", "harness", "harness-human"]
LABELS = {"baseline": "Baseline", "harness": "Harness", "harness-human": "Harness + humano"}
COLORS = {"baseline": "#2a78d6", "harness": "#eb6834", "harness-human": "#1baf7a"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def _style(ax) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _label_bars(ax, bars, fmt: str) -> None:
    for bar in bars:
        h = bar.get_height()
        ax.annotate(fmt.format(h), (bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                    fontsize=8, color=INK)


def make_plots(run_dir: Path) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    summary = json.loads((run_dir / "summary.json").read_text())
    conds = [c for c in ORDER if c in summary]
    out = run_dir / "plots"
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
                         "axes.labelcolor": MUTED, "text.color": INK})
    paths: list[Path] = []

    # Pass@k
    metrics = [m for m in ("pass@1", "pass@5") if any(summary[c].get(m) is not None
                                                     for c in conds)]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    width = min(0.8 / max(len(conds), 1), 0.28)
    for i, cond in enumerate(conds):
        xs = [j + (i - (len(conds) - 1) / 2) * width for j in range(len(metrics))]
        ys = [summary[cond].get(m) or 0 for m in metrics]
        bars = ax.bar(xs, ys, width * 0.92, color=COLORS[cond], label=LABELS[cond])
        _label_bars(ax, bars, "{:.2f}")
    ax.set_xticks(range(len(metrics)), [m.capitalize() for m in metrics])
    ax.set_ylim(0, 1.1)
    ax.set_xlim(-0.6, len(metrics) - 0.4)
    ax.set_title("Corrección por condición")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncols=len(conds))
    _style(ax)
    paths.append(out / "passk.png")
    fig.tight_layout()
    fig.savefig(paths[-1], dpi=200)
    plt.close(fig)

    # Tokens
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.2))
    for ax, key, title in ((axes[0], "input_tokens", "Tokens de entrada por intento"),
                           (axes[1], "output_tokens", "Tokens de salida por intento")):
        bars = ax.bar([LABELS[c] for c in conds], [summary[c][key] for c in conds],
                      0.6, color=[COLORS[c] for c in conds])
        _label_bars(ax, bars, "{:,.0f}")
        ax.set_title(title)
        _style(ax)
    paths.append(out / "tokens.png")
    fig.tight_layout()
    fig.savefig(paths[-1], dpi=200)
    plt.close(fig)

    # Tiempo
    fig, ax = plt.subplots(figsize=(6, 3.4))
    parts = [("Agente", lambda r: max(r["wall_s"] - r["sensor_s"] - r["human_s"], 0), "#2a78d6"),
             ("Sensores", lambda r: r["sensor_s"], "#eb6834"),
             ("Humano", lambda r: r["human_s"], "#1baf7a")]
    bottoms = [0.0] * len(conds)
    for name, fn, color in parts:
        vals = [fn(summary[c]) for c in conds]
        ax.bar([LABELS[c] for c in conds], vals, 0.5, bottom=bottoms, color=color, label=name,
               edgecolor="white", linewidth=1.5)
        bottoms = [b + v for b, v in zip(bottoms, vals, strict=True)]
    for x, total in enumerate(bottoms):
        ax.annotate(f"{total:.0f} s", (x, total), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8)
    ax.set_title("Tiempo medio por intento")
    ax.set_ylabel("segundos")
    ax.legend(frameon=False, loc="upper left")
    _style(ax)
    paths.append(out / "time.png")
    fig.tight_layout()
    fig.savefig(paths[-1], dpi=200)
    plt.close(fig)

    # Por tarea
    rows = list(csv.DictReader((run_dir / "per_task.csv").open(encoding="utf-8")))
    tasks = sorted({r["task_id"] for r in rows})
    if tasks:
        rate = {(r["condition"], r["task_id"]): int(r["correct"]) / int(r["n"]) for r in rows}
        fig, ax = plt.subplots(figsize=(6, 0.25 * len(tasks) + 1.2))
        grid = [[rate.get((c, t), float("nan")) for c in conds] for t in tasks]
        im = ax.imshow(grid, aspect="auto", cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(conds)), [LABELS[c] for c in conds])
        ax.set_yticks(range(len(tasks)), tasks, fontsize=7)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title("Tasa de acierto por tarea")
        fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
        paths.append(out / "per_task.png")
        fig.tight_layout()
        fig.savefig(paths[-1], dpi=200)
        plt.close(fig)
    return paths
