"""Interfaz de consola del prototipo."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from harnesslab.config import load_config


def _cmd_candidates(args, cfg) -> int:
    """Pasos 1 y 2: qué commits pasarían a validación."""
    from harnesslab.tasks.mining import screen_window

    screenings = screen_window(cfg.repo, args.since, args.until, args.branch)
    for s in screenings:
        mark = "OK " if s.step is None else f"p{s.step} "
        print(f"{mark}{s.commit[:9]}  {s.date}  {s.subject[:70]:<70}  {s.reason}")
    passed = [s for s in screenings if s.step is None]
    print(f"\n{len(screenings)} commits en la ventana; {len(passed)} pasan los pasos 1 y 2",
          file=sys.stderr)
    return 0


def _cmd_build_tasks(args, cfg) -> int:
    """Pasos 1-3: tareas validadas y registro de selección."""
    from harnesslab.tasks.mining import screen_window
    from harnesslab.tasks.model import load_tasks, save_tasks
    from harnesslab.tasks.selection import write_funnel
    from harnesslab.tasks.validate import append_verdict, validate_candidate
    from harnesslab.tasks.workspace import EnvManager, git

    out = Path(args.out) if args.out else cfg.tasks_file
    log_path = out.with_suffix(".log.jsonl")
    funnel_path = out.parent / "embudo.csv"
    verdicts: dict[str, tuple[bool, str]] = {}
    if log_path.exists():  # reanudar sin repetir los commits ya validados
        for row in log_path.read_text(encoding="utf-8").splitlines():
            if row.strip():
                v = json.loads(row)
                verdicts[v["commit"]] = (v["ok"], v["reason"])
    tasks = {t.commit: t for t in load_tasks(out)} if out.exists() else {}

    screenings = screen_window(cfg.repo, args.since, args.until, args.branch)
    cands = [s.candidate for s in screenings if s.candidate]
    print(f"{len(screenings)} commits del {args.since} al {args.until}; "
          f"{len(cands)} pasan los pasos 1 y 2. Validando (paso 3)...", flush=True)
    envs = EnvManager(cfg.envs_dir)
    for i, cand in enumerate(cands, 1):
        if cand.commit in verdicts and (not verdicts[cand.commit][0] or cand.commit in tasks):
            continue
        verdict = validate_candidate(cfg.repo, cand, envs)
        append_verdict(log_path, verdict)
        verdicts[cand.commit] = (verdict.ok, verdict.reason)
        mark = "OK " if verdict.ok else "-- "
        print(f"[{i}/{len(cands)}] {mark}{cand.commit[:9]} {verdict.reason} | {cand.subject[:60]}",
              flush=True)
        if verdict.task:
            tasks[cand.commit] = verdict.task
    window = {s.commit for s in screenings}
    final = sorted((t for c, t in tasks.items() if c in window and verdicts.get(c, (False,))[0]),
                   key=lambda t: (t.date, t.task_id))
    save_tasks(final, out)
    counts = write_funnel(funnel_path, screenings, verdicts)
    head = git(cfg.repo, "rev-parse", args.branch).strip()
    meta = {"since": args.since, "until": args.until, "branch": args.branch,
            "pylint_head": head, "last_commit_in_window": screenings[-1].commit if screenings else "",
            "counts": {**counts, "tareas": len(final)}}
    (out.parent / "seleccion.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    print(f"\nCommits en la ventana:        {counts['commits']}")
    print(f"Paso 1 (candidatos):          {counts['paso1']}")
    print(f"Paso 2 (tamaño, Lite):        {counts['paso2']}")
    print(f"Paso 3 (validación):          {counts['paso3']}")
    print(f"\nTareas en {out}; registro en {funnel_path}")
    return 0


def _cmd_fetch_issues(args, cfg) -> int:
    """Enunciados desde las issues y hoja de revisión manual (paso 4)."""
    from harnesslab.tasks.issues import GitHubError, enrich, load_manual
    from harnesslab.tasks.model import load_tasks, save_tasks
    from harnesslab.tasks.selection import write_review_sheet

    tasks = load_tasks(cfg.tasks_file)
    try:
        changed = enrich(tasks, load_manual(Path(args.from_file) if args.from_file else None))
    except GitHubError as exc:
        print(f"Error: {exc}. No se ha cambiado nada; vuelve a lanzarlo.", file=sys.stderr)
        return 1
    save_tasks(tasks, cfg.tasks_file)
    review = cfg.tasks_file.parent / "revision.csv"
    n = write_review_sheet(review, tasks, cfg.tasks_file.parent / "revision")
    sin_issue = [t.task_id for t in tasks if not t.statement_source.startswith(("issue", "manual"))]
    print(f"{len(changed)} de {len(tasks)} enunciados tomados de su issue.")
    if sin_issue:
        print(f"Sin issue descargable (ya marcadas para excluir): {', '.join(sin_issue)}")
    print(f"Hoja de revisión: {review} ({n} filas); hojas de lectura en "
          f"{cfg.tasks_file.parent / 'revision'}/")
    return 0


def _cmd_select(args, cfg) -> int:
    """Paso 4: las tareas marcadas como "incluir" en revision.csv."""
    from harnesslab.tasks.model import load_tasks, save_tasks
    from harnesslab.tasks.selection import final_tasks

    tasks = load_tasks(cfg.tasks_file)
    chosen, pending = final_tasks(tasks, cfg.tasks_file.parent / "revision.csv")
    if pending:
        print(f"Faltan decisiones en revision.csv para: {', '.join(pending)}", file=sys.stderr)
        return 1
    out = Path(args.out) if args.out else cfg.experiment_tasks
    save_tasks(chosen, out)
    for t in chosen:
        print(f"{t.task_id:<16} {t.date}  {t.gold_hunks} bloques  {t.gold_lines_changed:>3} líneas  "
              f"{t.statement_source}")
    print(f"\nPaso 4 (revisión): {len(chosen)} de {len(tasks)} tareas en {out}")
    return 0


def _cmd_run(args, cfg) -> int:
    from harnesslab.runner import run_condition

    run_condition(cfg, condition=args.condition, run_id=args.run_id,
                  task_ids=args.task, samples=args.samples, limit=args.limit)
    return 0


def _cmd_metrics(args, cfg) -> int:
    from harnesslab.metrics.aggregate import summarize

    summarize(cfg.runs_dir / args.run_id, cfg, k_values=args.k)
    return 0


def _cmd_plots(args, cfg) -> int:
    from harnesslab.report.plots import make_plots

    make_plots(cfg.runs_dir / args.run_id)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="harnesslab", description=__doc__.split("\n")[0])
    p.add_argument("--config", type=Path, default=Path("config/experiment.toml"))
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    def window(parser):
        parser.add_argument("--since", default="2026-09-01", help="primer día incluido (AAAA-MM-DD)")
        parser.add_argument("--until", default="2026-11-20", help="último día incluido (AAAA-MM-DD)")
        parser.add_argument("--branch", default="main")

    c = sub.add_parser("candidates", help="pasos 1 y 2: qué commits pasarían a validación")
    window(c)
    c.set_defaults(func=_cmd_candidates)

    b = sub.add_parser("build-tasks", help="pasos 1-3: tareas validadas y registro de selección")
    window(b)
    b.add_argument("--out", help="por defecto, tasks_file de la configuración")
    b.set_defaults(func=_cmd_build_tasks)

    f = sub.add_parser("fetch-issues", help="enunciados desde las issues y hoja de revisión")
    f.add_argument("--from-file", help="JSON {task_id: enunciado} revisado a mano")
    f.set_defaults(func=_cmd_fetch_issues)

    s = sub.add_parser("select", help="paso 4: tareas marcadas como incluir en revision.csv")
    s.add_argument("--out", help="por defecto, experiment_tasks de la configuración")
    s.set_defaults(func=_cmd_select)

    r = sub.add_parser("run", help="ejecuta una condición experimental")
    r.add_argument("condition", choices=["baseline", "harness", "harness-human"])
    r.add_argument("--run-id", required=True)
    r.add_argument("--task", nargs="*", help="limitar a estos task_id")
    r.add_argument("--samples", type=int)
    r.add_argument("--limit", type=int)
    r.set_defaults(func=_cmd_run)

    m = sub.add_parser("metrics", help="calcula métricas de una ejecución")
    m.add_argument("--run-id", required=True)
    m.add_argument("-k", type=int, nargs="*", default=[1, 5])
    m.set_defaults(func=_cmd_metrics)

    g = sub.add_parser("plots", help="genera gráficas de una ejecución")
    g.add_argument("--run-id", required=True)
    g.set_defaults(func=_cmd_plots)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config)
    return args.func(args, cfg)


if __name__ == "__main__":
    raise SystemExit(main())
