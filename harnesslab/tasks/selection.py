"""Registro de selección (``embudo.csv``) y paso 4: hoja de revisión manual y tareas finales."""

from __future__ import annotations

import csv
from pathlib import Path

from harnesslab.tasks.mining import Screening
from harnesslab.tasks.model import Task

FUNNEL_FIELDS = ["commit", "fecha", "titulo", "issues", "ficheros_codigo", "bloques", "lineas",
                 "resultado", "paso", "motivo"]
REVIEW_FIELDS = ["task_id", "commit", "fecha", "enunciado", "palabras", "bien_especificada",
                 "tests_justos", "decision", "motivo"]
INCLUDE = {"incluir", "si", "sí"}
EXCLUDE = {"excluir", "no"}


def write_funnel(path: Path, screenings: list[Screening], verdicts: dict[str, tuple[bool, str]]) -> dict:
    """Escribe el registro de selección y devuelve el recuento por paso."""
    counts = {"commits": len(screenings), "paso1": 0, "paso2": 0, "paso3": 0}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        out = csv.DictWriter(fh, FUNNEL_FIELDS)
        out.writeheader()
        for s in screenings:
            step, reason = s.step, s.reason
            if step is None:
                ok, why = verdicts.get(s.commit, (False, "sin validar"))
                step, reason = (None, why) if ok else (3, why)
            if step is None:
                counts["paso1"] += 1
                counts["paso2"] += 1
                counts["paso3"] += 1
            elif step > 1:
                counts["paso1"] += 1
                counts["paso2"] += step > 2
            out.writerow({
                "commit": s.commit, "fecha": s.date, "titulo": s.subject,
                "issues": " ".join(f"#{n}" for n in s.issues),
                "ficheros_codigo": " ".join(s.src_files), "bloques": s.hunks or "",
                "lineas": s.lines or "", "resultado": "válida" if step is None else "descartada",
                "paso": step or "", "motivo": reason,
            })
    return counts


def _words(text: str) -> int:
    return len(text.split())


def write_review_sheet(path: Path, tasks: list[Task], sheets_dir: Path) -> int:
    """Crea o completa la hoja de revisión sin borrar lo que ya se haya anotado."""
    previous: dict[str, dict] = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as fh:
            previous = {row["task_id"]: row for row in csv.DictReader(fh)}
    sheets_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for t in tasks:
        row = {"task_id": t.task_id, "commit": t.commit, "fecha": t.date,
               "enunciado": t.statement_source, "palabras": _words(t.problem_statement),
               "bien_especificada": "", "tests_justos": "", "decision": "", "motivo": ""}
        if not t.statement_source.startswith(("issue", "manual")):
            row.update(decision="excluir",
                       motivo="sin issue descargable (la referencia es un PR o no existe)")
        old = previous.get(t.task_id)
        if old:
            for key in ("bien_especificada", "tests_justos", "decision", "motivo"):
                if old.get(key):
                    row[key] = old[key]
        rows.append(row)
        (sheets_dir / f"{t.task_id}.md").write_text(_sheet(t), encoding="utf-8")
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        out = csv.DictWriter(fh, REVIEW_FIELDS)
        out.writeheader()
        out.writerows(rows)
    return len(rows)


def _sheet(t: Task) -> str:
    tests = "\n".join(f"- `{name}`" for name in t.fail_to_pass)
    return (f"# {t.task_id} · revisión\n\n"
            f"Commit `{t.commit[:12]}` ({t.date}) · enunciado: {t.statement_source}\n\n"
            "Criterios de SWE-bench Verified:\n"
            "1. ¿La issue explica el problema lo bastante como para resolverlo sin ver la solución?\n"
            "2. ¿Los tests ocultos comprueban solo lo que pide la issue, sin exigir detalles que no da"
            " (nombres exactos de mensajes nuevos, textos, opciones)?\n\n"
            f"## Enunciado que recibe el modelo\n\n{t.problem_statement}\n\n"
            f"## Tests ocultos que deben pasar (FAIL_TO_PASS)\n\n{tests}\n\n"
            f"## Parche de tests (oculto al modelo)\n\n```diff\n{t.test_patch}```\n")


def final_tasks(tasks: list[Task], review_path: Path) -> tuple[list[Task], list[str]]:
    """Devuelve las tareas marcadas como "incluir" y las que aún no tienen decisión."""
    with review_path.open(encoding="utf-8-sig", newline="") as fh:
        decisions = {row["task_id"]: row["decision"].strip().lower() for row in csv.DictReader(fh)}
    pending = [t.task_id for t in tasks if decisions.get(t.task_id, "") not in INCLUDE | EXCLUDE]
    chosen = [t for t in tasks if decisions.get(t.task_id, "") in INCLUDE]
    return chosen, pending
