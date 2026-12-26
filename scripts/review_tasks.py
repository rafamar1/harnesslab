"""Revisión manual de las tareas (paso 4 de la selección), desde la terminal.

Enseña cada tarea por partes, pregunta y guarda la respuesta en ``data/revision.csv``.
No usa ningún modelo ni sugiere respuestas: la decisión es de quien revisa.

Uso:
  python scripts/review_tasks.py                 # sigue por la primera sin decidir
  python scripts/review_tasks.py pylint-11362    # vuelve a revisar una tarea concreta
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from harnesslab.config import load_config
from harnesslab.tasks.model import Task, load_tasks
from harnesslab.tasks.selection import REVIEW_FIELDS

REVIEW = Path("data/revision.csv")
RED, GREEN, CYAN, BOLD, OFF = "\033[31m", "\033[32m", "\033[36m", "\033[1m", "\033[0m"


class Quit(Exception):
    pass


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        out = csv.DictWriter(fh, REVIEW_FIELDS)
        out.writeheader()
        out.writerows(rows)


def ask(question: str) -> str:
    """Pregunta de sí o no. Devuelve ``sí`` o ``no``; con ``q`` se sale."""
    while True:
        answer = input(f"{BOLD}{question}{OFF} (s/n, q = salir) > ").strip().lower()
        if answer in ("s", "si", "sí"):
            return "sí"
        if answer in ("n", "no"):
            return "no"
        if answer == "q":
            raise Quit


def color(diff: str) -> str:
    def paint(line: str) -> str:
        if line.startswith(("+++", "---", "diff ", "index ")):
            return BOLD + line + OFF
        tone = {"+": GREEN, "-": RED, "@": CYAN}.get(line[:1])
        return f"{tone}{line}{OFF}" if tone else line
    return "\n".join(paint(line) for line in diff.splitlines())


def review(task: Task, row: dict, position: str) -> None:
    """Rellena ``row`` con las respuestas. Solo la cambia si la revisión se completa."""
    print("\n" * 3 + "=" * 80)
    print(f"{BOLD}[{position}] {task.task_id}{OFF}\n")
    print(f"{BOLD}--- 1. ENUNCIADO ---{OFF}\n{task.problem_statement}\n")
    clear = ask("¿Se entiende qué hay que arreglar solo con el enunciado?")
    print(f"\n{BOLD}--- 2. TESTS OCULTOS QUE DEBEN PASAR ---{OFF}")
    print("\n".join(f"  {name}" for name in task.fail_to_pass))
    print(f"\n{BOLD}--- 3. PARCHE DE TESTS ---{OFF}\n{color(task.test_patch)}\n")
    fair = ask("¿Los tests piden solo lo que se puede deducir del enunciado?")
    decision = "incluir" if clear == fair == "sí" else "excluir"
    reason = ""
    if decision == "excluir":
        while not reason:
            reason = input(f"{BOLD}Motivo para excluirla, en una frase{OFF} > ").strip()
    row.update(bien_especificada=clear, tests_justos=fair, decision=decision, motivo=reason)
    print(f"Guardado: {task.task_id} -> {decision}")


def main() -> None:
    wanted = set(sys.argv[1:])
    rows = read_rows(REVIEW)
    tasks = {t.task_id: t for t in load_tasks(load_config(Path("config/experiment.toml")).tasks_file)}
    unknown = wanted - set(tasks)
    if unknown:
        sys.exit(f"No existe: {', '.join(sorted(unknown))}")
    try:
        for n, row in enumerate(rows, 1):
            if row["task_id"] in wanted or (not wanted and not row["decision"].strip()):
                review(tasks[row["task_id"]], row, f"{n}/{len(rows)}")
                write_rows(REVIEW, rows)
    except (Quit, EOFError, KeyboardInterrupt):
        print("\nRevisión en pausa. Para seguir, lanza el mismo comando.")
    included = sum(r["decision"].strip().lower() == "incluir" for r in rows)
    excluded = sum(r["decision"].strip().lower() == "excluir" for r in rows)
    print(f"\nIncluidas: {included} · Excluidas: {excluded} · Pendientes: "
          f"{len(rows) - included - excluded}")


if __name__ == "__main__":
    main()
