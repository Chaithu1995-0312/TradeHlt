"""config_layer.conventions -- cross-module numeric CONVENTIONS, declared once in config.

2026-10-21 (user: "no hardcodes / defaults in code"): a number that several modules agree on is read
from ONE config section instead of being repeated as a literal. Strict: a missing section or key raises
``ConfigKeyMissingError``.

``score_conventions.neutral_score`` -- the no-edge point of a [0, 1] engine score. A score >= it votes
LONG, below it SHORT; ``abs(score - neutral) * 2`` is the confidence; a missing engine score reads as it.
"""
from __future__ import annotations

from config_layer.strict_config import tunables


def neutral_score() -> float:
    return float(tunables("score_conventions", ("neutral_score",), consumer="conventions")["neutral_score"])
