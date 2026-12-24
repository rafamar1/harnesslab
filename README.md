# harnesslab

Prototype for the TFG *Impacto del harness engineering sobre LLMs en el desarrollo de
software* (Rafael Márquez González, UOC, 2026-27).

It runs a coding agent (Claude, through the Claude Agent SDK) on tasks
rebuilt from real commits of [pylint](https://github.com/pylint-dev/pylint)
under three conditions, with the same prompt and the same tasks:

| Condition | Guides in the system prompt | Sensors with feedback | Human |
|---|---|---|---|
| `baseline` (agentic coding) | no | no (they are run afterwards only for the analysis) | no |
| `harness` | yes | yes, up to `max_iterations` rounds | no |
| `harness-human` | yes | yes | yes, if the escalation policy decides so |

and measures correctness (Pass@1, Pass@5, undetected defects, false rejections), cost
(tokens, USD, time), human effort and estimated carbon footprint.

## Structure

```
harnesslab/
  cli.py          console commands
  config.py       reads config/experiment.toml
  runner.py       runs the conditions
  tasks/          task selection
  agent/          Claude Agent SDK session
  harness/        guides, sensors and escalation
  evaluation/     judge (hidden tests)
  metrics/        Pass@k, cost and CO2
  report/         plots
config/           experiment configuration
data/             tasks and selection log
tests/            unit tests
```

## Installation

Requirements: Python 3.11+, git, [uv](https://docs.astral.sh/uv/) and the Claude Code CLI
(used by the Agent SDK).

```bash
git clone https://github.com/pylint-dev/pylint.git     # next to harnesslab/
cd harnesslab
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
pytest -q                                              # prototype tests
```

Each task runs with the astroid pinned by its commit; the environments are created
automatically in `.envs/` the first time.

## Task selection

Four steps, each one with a published source. The first three are scripts (git and
pytest, no AI); the fourth is done by the author and recorded.

| Step | What is checked | Source |
|---|---|---|
| 1. Candidates | non-automatic commit that changes `pylint/` and `tests/` and closes an issue ("Closes/Fixes/Resolves #N") | SWE-bench, stage II |
| 2. Size | the reference patch edits 1 file, with at most 3 change hunks, without creating or deleting files | SWE-bench Lite |
| 3. Validation | some test goes from failing to passing when the fix is applied, and none fails with it | SWE-bench, stage III |
| 4. Review | the issue is well specified and the tests do not require details the issue does not give | SWE-bench Verified |

Window: commits on the main branch from **01/09/2026 to 20/11/2026**, both included.

```bash
cd ../pylint && git checkout main && git pull && cd -
harnesslab candidates     # steps 1 and 2
harnesslab build-tasks    # steps 1-3
harnesslab fetch-issues   # statements from the issues
# Review data/revision.csv by hand
harnesslab select         # step 4
```

If `build-tasks` is interrupted, it can be relaunched without repeating what was already validated.
`fetch-issues` uses the GitHub API; with `GITHUB_TOKEN` the request limit is higher.

### Generated files

- `data/tasks.jsonl`: tasks that pass steps 1-3.
- `data/embudo.csv`: every commit in the window, with the step where it is discarded and the reason.
- `data/seleccion.json`: parameters, pylint commit used and count per step.
- `data/revision.csv`: decision (`incluir` or `excluir`) and reason for each task; in
  `data/revision/` there is one sheet per task to review it.
- `data/experiment_tasks.jsonl`: final tasks of the experiment.

## Experiment

```bash
harnesslab run baseline       --run-id exp1
harnesslab run harness        --run-id exp1
harnesslab run harness-human  --run-id exp1   # interactive: asks for hints on the console
harnesslab metrics --run-id exp1
harnesslab plots   --run-id exp1
```

Runs resume: attempts already saved in `runs/<id>/` are skipped.

## Validity of the experiment

- **Contamination:** only commits from 01/09/2026 to 20/11/2026, after the model's
  declared training cutoff (June 2026).
- **Solution leakage:** the agent works on a copy of the repository *without
  history* (the clone contains the solution commit); a hook rejects commands that
  reach the network or name paths outside the copy, and denied attempts are logged.
  The hook matches patterns in the tool inputs; it is not OS-level isolation, so a
  command written to avoid those patterns would not be stopped.
- **Same conditions:** same task prompt, same tools, no user settings
  (`setting_sources=[]`), model pinned in the configuration.
- **Separation of execution/metrics:** everything is saved in `runs/` and metrics are
  recomputed without calling the model again.

## License and authorship

TFG (UOC). Rafael Marquez, 2026.

The data in `data/` comes from [pylint](https://github.com/pylint-dev/pylint) and keeps its license (GPL-2.0-or-later).