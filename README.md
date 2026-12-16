# harnesslab

Prototipo del TFG *Impacto del harness engineering sobre LLMs en el desarrollo de
software* (Rafael Márquez González, UOC, 2026-27).

Ejecuta un agente de programación (Claude, a través del Claude Agent SDK) sobre tareas
reconstruidas a partir de commits reales de [pylint](https://github.com/pylint-dev/pylint)
en tres condiciones, con el mismo prompt y las mismas tareas:

| Condición | Guías en el prompt de sistema | Sensores con realimentación | Persona |
|---|---|---|---|
| `baseline` (codificación agéntica) | no | no (se pasan después solo para el análisis) | no |
| `harness` | sí | sí, hasta `max_iterations` rondas | no |
| `harness-human` | sí | sí | sí, si la política de escalado lo decide |

y mide corrección (Pass@1, Pass@5, defectos no detectados, falsos rechazos), coste
(tokens, USD, tiempo), esfuerzo humano y huella de carbono estimada.

## Estructura

```
harnesslab/
  cli.py          comandos de consola
  config.py       lectura de config/experiment.toml
  runner.py       ejecución de las condiciones
  tasks/          selección de tareas
  agent/          Claude Agent SDK y simulador
  harness/        guías, sensores y escalado
  evaluation/     juez (tests ocultos)
  metrics/        Pass@k, coste y CO2
  report/         gráficas
config/           configuración del experimento
data/             tareas y registro de selección
tests/            tests unitarios
```

## Instalación

Requisitos: Python 3.11+, git, [uv](https://docs.astral.sh/uv/) y el CLI de Claude Code
(lo usa el Agent SDK).

```bash
git clone https://github.com/pylint-dev/pylint.git     # junto a harnesslab/
cd harnesslab
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
pytest -q                                              # tests del prototipo
```

Cada tarea se ejecuta con el astroid que fija su commit; los entornos se crean solos
en `.envs/` la primera vez.

## Selección de las tareas

Cuatro pasos, cada uno con una fuente publicada. Los tres primeros son scripts (git y
pytest, sin IA); el cuarto lo hace el autor y queda anotado.

| Paso | Qué se comprueba | Fuente |
|---|---|---|
| 1. Candidatos | commit no automático que cambia `pylint/` y `tests/` y cierra una issue ("Closes/Fixes/Resolves #N") | SWE-bench, etapa II |
| 2. Tamaño | el parche de referencia edita 1 fichero, con 3 bloques de cambio como mucho, sin crear ni borrar ficheros | SWE-bench Lite |
| 3. Validación | algún test pasa de fallar a pasar al aplicar el arreglo, y ninguno falla con él | SWE-bench, etapa III |
| 4. Revisión | la issue está bien especificada y los tests no exigen detalles que la issue no da | SWE-bench Verified |

Ventana: commits de la rama principal del **01/09/2026 al 20/11/2026**, ambos incluidos.

```bash
cd ../pylint && git checkout main && git pull && cd -
harnesslab candidates     # pasos 1 y 2
harnesslab build-tasks    # pasos 1-3
harnesslab fetch-issues   # enunciados a partir de las issues
# Para revisar a mano data/revision.csv
harnesslab select         # paso 4
```

Si `build-tasks` se interrumpe, se puede relanzar sin repetir lo ya validado.
`fetch-issues` usa la API de GitHub; con `GITHUB_TOKEN` el límite de peticiones es mayor.

### Ficheros generados

- `data/tasks.jsonl`: tareas que superan los pasos 1-3.
- `data/embudo.csv`: cada commit de la ventana, con el paso en que se descarta y el motivo.
- `data/seleccion.json`: parámetros, commit de pylint usado y recuento por paso.
- `data/revision.csv`: decisión (`incluir` o `excluir`) y motivo de cada tarea; en
  `data/revision/` hay una ficha por tarea para revisarla.
- `data/experiment_tasks.jsonl`: tareas finales del experimento.

## Experimento

```bash
harnesslab run baseline       --run-id exp1
harnesslab run harness        --run-id exp1
harnesslab run harness-human  --run-id exp1   # interactivo: pide pistas por consola
harnesslab metrics --run-id exp1
harnesslab plots   --run-id exp1
```

Las ejecuciones se reanudan: los intentos ya guardados en `runs/<id>/` se saltan.

## Validez del experimento

- **Contaminación:** solo commits del 01/09/2026 al 20/11/2026, posteriores al corte de
  entrenamiento declarado del modelo (junio de 2026).
- **Fuga de la solución:** el agente trabaja en una copia del repositorio *sin
  historial* (el clon contiene el commit de la solución); un hook bloquea la red y el
  acceso a rutas fuera de la copia, y se registran los intentos denegados.
- **Mismas condiciones:** mismo prompt de tarea, mismas herramientas, sin ajustes de
  usuario (`setting_sources=[]`), modelo fijado en la configuración.
- **Separación ejecución/métricas:** todo se guarda en `runs/` y las métricas se
  recalculan sin volver a llamar al modelo.
