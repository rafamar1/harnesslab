"""Estimación de energía y CO2 a partir de los tokens, con los factores de ``[carbon]``."""

from __future__ import annotations

from harnesslab.config import CarbonConfig


def energy_wh(cfg: CarbonConfig, input_tokens: int, output_tokens: int) -> float:
    return (input_tokens / 1000) * cfg.wh_per_1k_input_tokens + \
        (output_tokens / 1000) * cfg.wh_per_1k_output_tokens


def co2_grams(cfg: CarbonConfig, input_tokens: int, output_tokens: int) -> float:
    return energy_wh(cfg, input_tokens, output_tokens) / 1000 * cfg.grid_g_co2_per_kwh
