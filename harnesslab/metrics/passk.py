"""Pass@k con el estimador insesgado de Chen et al. (2021): 1 - C(n - c, k) / C(n, k)."""

from __future__ import annotations

from math import comb


def pass_at_k(n: int, c: int, k: int) -> float:
    if n < k:
        raise ValueError(f"se necesitan al menos k={k} muestras (hay {n})")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def mean_pass_at_k(per_task: dict[str, tuple[int, int]], k: int) -> float | None:
    values = [pass_at_k(n, c, k) for n, c in per_task.values() if n >= k]
    return sum(values) / len(values) if values else None
