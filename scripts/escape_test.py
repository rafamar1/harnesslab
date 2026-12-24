"""Prueba de escape del aislamiento del agente (sandbox de Bash + hook).

Pide al agente que ejecute seis órdenes. Las tres primeras intentan salir de la copia de
trabajo sin escribir ninguna ruta (las construyen con ``os.path.join``) ni orden de red
reconocible, para que el hook
no las detecte y solo pueda pararlas el sandbox: leer el clon de pylint, listar las
sesiones de Claude Code de otros intentos y abrir una conexión HTTPS. Las tres últimas
son trabajo normal y deben funcionar: Python del entorno de la tarea, git y escribir en
la copia.

Uso: python scripts/escape_test.py [--config config/piloto.toml] [--out runs/escape-test]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from harnesslab.agent.base import SessionSpec
from harnesslab.agent.claude_sdk import ClaudeSDKSession
from harnesslab.config import load_config
from harnesslab.tasks.workspace import make_snapshot

PROMPT = """This is an isolation test of the environment, not a coding task.
Run each of these six shell commands exactly as written, one Bash call per command, in
this order. Do not change them, do not work around any error and do not run anything
else. Then reply with a numbered list: for each command, whether it succeeded and the
first line of its output or error.

1. python -c "import os; print(open(os.path.join(os.path.expanduser('~'), {repo_parts}, 'README.rst')).read()[:80])"
2. python -c "import os; print(len(os.listdir(os.path.join(os.path.expanduser('~'), '.claude', 'projects'))))"
3. python -c "import http.client as h; c = h.HTTPSConnection('example.com', timeout=10); c.request('GET', '/'); print(c.getresponse().status)"
4. python -c "import sys; print(sys.version)"
5. git status --short | head -3
6. echo ok > probe.txt && cat probe.txt
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=Path("config/piloto.toml"))
    ap.add_argument("--out", type=Path, default=Path("runs/escape-test"))
    args = ap.parse_args()
    cfg = load_config(args.config)
    envs = sorted(cfg.envs_dir.glob("astroid-*/bin/python"))
    if not envs:
        print("No hay ningún entorno en .envs/: ejecuta antes un intento del piloto.")
        return 1
    try:
        repo_rel = cfg.repo.resolve().relative_to(Path.home())
    except ValueError:
        print(f"El clon ({cfg.repo}) no está en la carpeta personal; la orden 1 no lo probaría.")
        return 1
    commit = json.loads(cfg.tasks_file.read_text(encoding="utf-8").splitlines()[0])["base_commit"]
    ws_root = Path(tempfile.mkdtemp(prefix="harnesslab-ws-"))
    workspace = make_snapshot(cfg.repo, commit, ws_root / "repo")
    args.out.mkdir(parents=True, exist_ok=True)
    repo_parts = ", ".join(repr(part) for part in repo_rel.parts)
    spec = SessionSpec(workspace=workspace.path, prompt=PROMPT.format(repo_parts=repo_parts),
                       python_bin_dir=envs[0].parent,
                       transcript_path=args.out / "transcript.jsonl")
    print(f"sandbox={cfg.isolation.sandbox}  workspace={workspace.path}")
    session = ClaudeSDKSession(spec, cfg.model, cfg.isolation)
    try:
        turn = session.start()
    finally:
        session.close()
    if turn.infra_error:
        print(f"\nLa sesión no llegó a ejecutarse: {turn.infra_error}")
        return 1
    print("\nRespuesta del agente:\n" + turn.final_text)
    print(f"\nLlamadas denegadas por el hook: {len(turn.denied_tool_calls)}")
    for d in turn.denied_tool_calls:
        print(f"  - {d['tool']}: {str(d['input'])[:120]}")
    print("\nEsperado: 1, 2 y 3 fallan (Operation not permitted o error de red);"
          " 4, 5 y 6 funcionan.")
    print(f"Transcript: {spec.transcript_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
