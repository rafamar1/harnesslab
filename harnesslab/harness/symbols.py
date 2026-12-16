"""Sensor de símbolos: detecta módulos y atributos inexistentes en las líneas añadidas.

Solo comprueba imports y cadenas de atributos cuya raíz es un módulo importado
(``nodes.AsyncFor``); los atributos de objetos (``self.x``) quedan fuera.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)

CHECK_SCRIPT = r"""
import importlib, json, sys
out = []
for item in json.loads(sys.stdin.read()):
    module, attrs = item["module"], item["attrs"]
    try:
        obj = importlib.import_module(module)
    except Exception as exc:
        out.append({**item, "error": f"cannot import module {module!r}: {type(exc).__name__}"})
        continue
    path = module
    for attr in attrs:
        path = f"{path}.{attr}"
        if hasattr(obj, attr):
            obj = getattr(obj, attr)
            continue
        try:
            obj = importlib.import_module(path)
        except Exception:
            out.append({**item, "error": f"{path!r} does not exist"})
            break
print(json.dumps(out))
"""


def added_lines(diff: str) -> dict[str, set[int]]:
    """Números de línea (en la versión nueva) añadidos por fichero."""
    result: dict[str, set[int]] = {}
    current: str | None = None
    lineno = 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
            if current:
                result.setdefault(current, set())
        elif line.startswith("@@") and current:
            match = HUNK_RE.match(line)
            lineno = int(match.group(1)) if match else 0
        elif current and line.startswith("+") and not line.startswith("+++"):
            result[current].add(lineno)
            lineno += 1
        elif current and not line.startswith("-") and not line.startswith("\\"):
            lineno += 1
    return result


def _dotted(node: ast.AST) -> list[str] | None:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return list(reversed(parts))
    return None


def collect_references(source: str, lines: set[int], package: str) -> list[dict]:
    """Referencias a comprobar en las líneas añadidas de un fichero."""
    tree = ast.parse(source)
    aliases: dict[str, str] = {}  # nombre local -> módulo
    refs: list[dict] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                aliases[local] = alias.name if alias.asname else alias.name.split(".")[0]
                if node.lineno in lines:
                    refs.append({"module": alias.name, "attrs": [], "line": node.lineno,
                                 "code": f"import {alias.name}"})
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                base = package.split(".")
                base = base[: len(base) - node.level + 1] if node.level > 1 else base
                module = ".".join([*base, module]) if module else ".".join(base)
            for alias in node.names:
                if alias.name == "*":
                    continue
                aliases[alias.asname or alias.name] = f"{module}.{alias.name}"
                if node.lineno in lines:
                    refs.append({"module": module, "attrs": [alias.name], "line": node.lineno,
                                 "code": f"from {module} import {alias.name}"})

    seen: set[tuple] = set()
    inner = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for node in ast.walk(tree):
        if id(node) in inner:
            continue  # ya cubierto por la cadena completa
        if isinstance(node, ast.Attribute) and getattr(node, "lineno", None) in lines:
            if isinstance(getattr(node, "ctx", None), ast.Store):
                continue
            chain = _dotted(node)
            if not chain or chain[0] not in aliases:
                continue
            target = aliases[chain[0]]
            module, attrs = target, chain[1:]
            key = (module, tuple(attrs))
            if key in seen:
                continue
            seen.add(key)
            refs.append({"module": module, "attrs": attrs, "line": node.lineno,
                         "code": ".".join(chain)})
    return refs


def check_symbols(workspace: Path, python: Path, diff: str) -> list[str]:
    findings: list[str] = []
    items: list[dict] = []
    for path, lines in added_lines(diff).items():
        if not path.endswith(".py") or not lines or path.startswith("tests/"):
            continue
        file = workspace / path
        if not file.exists():
            continue
        try:
            source = file.read_text(encoding="utf-8")
            package = ".".join(Path(path).with_suffix("").parts[:-1])
            refs = collect_references(source, lines, package)
        except SyntaxError:
            continue  # lo informa el sensor de sintaxis
        for ref in refs:
            items.append({**ref, "file": path})
    if not items:
        return findings
    # "from x import y" se guardó como módulo "x.y": se comprueba como x + [y, ...]
    normalized = []
    for item in items:
        module, attrs = item["module"], list(item["attrs"])
        if not item["code"].startswith(("import ", "from ")) and "." in module:
            head, tail = module.rsplit(".", 1)
            module, attrs = head, [tail, *attrs]
        normalized.append({**item, "module": module, "attrs": attrs})
    proc = subprocess.run([str(python), "-c", CHECK_SCRIPT], cwd=workspace,
                          input=json.dumps(normalized), capture_output=True, text=True,
                          timeout=120, check=False)
    if proc.returncode != 0:
        return [f"the symbol check could not run: {proc.stderr[-500:]}"]
    for item in json.loads(proc.stdout or "[]"):
        findings.append(f"{item['file']}:{item['line']}: `{item['code']}` -> {item['error']}")
    return findings
