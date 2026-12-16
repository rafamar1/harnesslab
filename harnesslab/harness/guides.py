"""Prompts del experimento.

``TASK_PROMPT`` es el mismo en las tres condiciones. ``HARNESS_GUIDES`` (guías,
*feedforward*) se añade al prompt de sistema solo en las condiciones con harness, y
``FEEDBACK_TEMPLATE`` lleva al agente el informe de los sensores (*feedback*).
"""

TASK_PROMPT = """\
You are working in a checkout of the pylint repository (Python). Resolve the \
following issue by changing the source code under `pylint/`.

<issue>
{problem_statement}
</issue>

Edit the files directly in the repository. When you are done, reply with a short \
summary of the change."""

HARNESS_GUIDES = """\
# How to work on this repository

1. Locate, then plan. Find the checker or module involved with Grep/Glob and read it \
and its existing tests. Before editing, write a short plan: which files you will change \
and why.
2. Keep the change minimal. Change only the behaviour the issue describes. Do not \
refactor unrelated code, rename public symbols or change message ids.
3. Fix what is asked, not only what is checked. Make the behaviour described in the \
issue correct for any input, not just for the examples. Do not weaken or delete existing \
tests to make them pass; update a test's expected output only when the issue asks for \
that change of behaviour.
4. Use only APIs that exist. Use only functions, classes and attributes that already \
exist in `pylint`, `astroid` or the standard library; if unsure, check with Grep first.
5. Follow the project's conventions and run its tests. Use type hints, \
`from __future__ import annotations` and the helpers in `pylint/checkers/utils.py`. \
Checkers are tested with functional tests (`tests/functional/<letter>/<name>.py` plus \
the expected output in `<name>.txt`); run the related ones with \
`python -m pytest tests/test_functional.py -k <name>`. Changes under `tests/` are not \
part of the evaluated solution.
6. Fix what the automatic checks report, do not silence it. After you finish, these \
checks run on your change and you receive their report: patch sanity, Python syntax, \
ruff, existence of every referenced module attribute, pylint's own configuration on the \
changed files, and the existing tests of the changed modules. Fix the cause; do not add \
`# pylint: disable`, `# noqa` or similar to hide a finding."""

FEEDBACK_TEMPLATE = """\
The automatic checks found problems in your change (iteration {iteration} of \
{max_iterations}):

{report}

Fix these problems in the repository. When you are done, reply with a short summary."""

HUMAN_TEMPLATE = """\
A human reviewer looked at your change and left this comment:

{hint}

Take it into account and update the repository. When you are done, reply with a \
short summary."""
