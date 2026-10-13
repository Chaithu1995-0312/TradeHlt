"""costs.py — conservative flat cost model for the falsification phase (M1–M6).

The purpose of M1–M6 is *falsification, not execution realism*. A simple model that
slightly OVER-penalizes is strictly preferable to a sophisticated one that under-
estimates and manufactures false edges. We therefore apply a flat round-trip haircut:

    round_trip = entry (0.05%) + exit (0.05%) + slippage_reserve (0.02%) = 0.12% = 12 bps

applied symmetrically to every trade. `forward_walk` stays pure GROSS geometry; the cost
is converted to R units and subtracted by `EdgeAggregator` so every gate qualifies on
NET RR. Cost-model evolution (see plan): M1–M6 flat → M7 observed → M8 per-symbol.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_ROUND_TRIP_BPS = 12.0   # 0.12%


@dataclass(frozen=True)
class CostModel:
    """Flat round-trip cost expressed in basis points of entry price."""

    round_trip_bps: float = DEFAULT_ROUND_TRIP_BPS

    def cost_r(self, entry: float, risk_distance: float) -> float:
        """Round-trip cost expressed in R units (= cost_price / risk_distance).

        risk_distance is the 1R price distance (sl_atr_mult * atr). A trade risking a
        small distance relative to price pays proportionally more cost in R terms —
        which correctly penalizes tight-stop / high-churn hypotheses.
        """
        if risk_distance <= 0:
            raise ValueError(f"CostModel.cost_r: non-positive risk_distance ({risk_distance})")
        cost_price = (self.round_trip_bps / 10_000.0) * entry
        return cost_price / risk_distance

    def net_rr(self, gross_rr: float, entry: float, risk_distance: float) -> float:
        """Net an outcome's gross R by the round-trip cost."""
        return gross_rr - self.cost_r(entry, risk_distance)


# Canonical instances.
DEFAULT_COST_MODEL = CostModel()                  # 12 bps — used everywhere by default
ZERO_COST = CostModel(round_trip_bps=0.0)          # for pure-geometry math tests only


# ══════════════════════════════════════════════════════════════════════════════
# Component cost model — SEM-015 BROKER_EXECUTION_COST_DECOMPOSITION
# ──────────────────────────────────────────────────────────────────────────────
# ADDITIVE. Everything above this line is untouched: `CostModel` /
# `DEFAULT_COST_MODEL` remain the default everywhere, so every existing result
# stays byte-identical until a config explicitly opts in (`costs.cost_model`).
#
# Why this exists: the flat `round_trip_bps` above is one number applied to every
# instrument. Real trading cost is a property of the BROKER and the ORDER TYPE,
# not of price level or volatility. It decomposes into:
#
#   half_spread  the bid/ask gap you cross on entry and again on exit
#   commission   the broker's per-side fee
#   slippage     drift between the price you asked for and the price you got,
#                which differs by ORDER TYPE (a stop slips more than a limit)
#   swap         overnight financing, charged per night held
#
# LEG ASYMMETRY (the reason this is not just `2 * c_per_side`): in this
# architecture a trade ENTERS on a market order at the signal bar's close and
# EXITS either on a stop (SL) or a limit (TP). Only the stop leg pays stop
# slippage, and a resting limit order never fills better than its level. The
# source calibration's `c_per_side` bundles stop slippage into a single per-side
# figure because ZONE-X, which commissioned it, places stops on BOTH legs — a
# correct convention there, and the wrong one here. This model applies each
# component to the legs that actually incur it.
#
# See the SEM-015 ontology node and results/research/xauusd_mt5_cost_calibration/.
# ══════════════════════════════════════════════════════════════════════════════

# Public compatibility exports; the implementation is shared with execution.
from core.execution_costs import (
    ComponentCostModel, UnmeasuredCostError, MEASURED, INSUFFICIENT_DATA, UNKNOWN,
    ENTRY_SLIP_MEASURED, ENTRY_SLIP_PROXY_FROM_STOP, _USABLE_STATUS, _STOP_EXITS,
)


# ── shared factory (research-framework consolidation Phase 3, 2026-09-14) ──────────────────────
def xau_measured_cost_model() -> ComponentCostModel:
    """The F-082 measured XAUUSD broker calibration — the `_XAU_COST` literal that was
    byte-identically duplicated in `research.mother_range.driver` and `research.sujan_crt.driver`.
    A single shared instance so the two never silently diverge."""
    return ComponentCostModel(
        half_spread=0.045,
        commission=0.040,
        entry_slippage=0.090,
        stop_slippage=0.090,
        swap_long_per_night=None,
        swap_short_per_night=None,
        instrument="XAUUSD",
        source="F-082 measured broker calibration; SEM-015 diagnostic net only",
        status="MEASURED",
        entry_slippage_basis=ENTRY_SLIP_PROXY_FROM_STOP,
    )
