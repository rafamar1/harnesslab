"""Enunciados de las tareas a partir de la issue que cierra cada commit.

El enunciado es el título y el primer mensaje de la issue, sin comentarios. Un JSON
``{task_id: texto}`` revisado a mano (``--from-file``) tiene prioridad.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from harnesslab.tasks.model import Task

API = "https://api.github.com/repos/pylint-dev/pylint/issues/{number}"
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


class GitHubError(RuntimeError):
    """No se pudo consultar GitHub (sin red, límite de peticiones...)."""


def fetch_issue(number: str) -> tuple[str, str] | None:
    """Título y texto de la issue; ``None`` si no existe o es un PR."""
    req = urllib.request.Request(API.format(number=number),
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "harnesslab"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return None
        raise GitHubError(f"GitHub respondió {exc.code} para #{number} "
                          "(¿límite de peticiones? prueba con GITHUB_TOKEN)") from exc
    except OSError as exc:
        raise GitHubError(f"no se pudo conectar con GitHub para #{number}: {exc}") from exc
    if "pull_request" in data:
        return None
    return data.get("title", ""), data.get("body") or ""


def issue_statement(title: str, body: str) -> str:
    body = COMMENT_RE.sub("", body).strip()
    return f"{title}\n\n{body}".strip()


def enrich(tasks: list[Task], manual: dict[str, str] | None = None) -> list[str]:
    """Sustituye el enunciado por el de la issue cuando existe. Devuelve los cambios."""
    changed = []
    for task in tasks:
        if manual and task.task_id in manual:
            task.problem_statement = manual[task.task_id]
            task.statement_source = "manual"
            changed.append(task.task_id)
            continue
        for number in task.issue_refs:
            issue = fetch_issue(number)
            if issue:
                task.problem_statement = issue_statement(*issue)
                task.statement_source = f"issue#{number}"
                changed.append(task.task_id)
                break
    return changed


def load_manual(path: Path | None) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8")) if path and path.exists() else {}
