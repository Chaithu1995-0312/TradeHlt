"""FR-006: the caller must supply spread_pct; a missing quote must refuse the bar, never default.

Updated 2026-10-23 for the merged tree: S6 refuses with NO_TRADE (FM-146: no quote -> no trade)
instead of raising KeyError. Either is a refusal; a silent 0.0 spread is the defect.
"""


def test_missing_spread_refuses_bar(scalper, candle, scalp_features):
    control = scalper.compute(scalp_features, candle)
    assert control.signal == "BUY", "fixture must otherwise be actionable"
    del scalp_features["spread_pct"]
    assert scalper.compute(scalp_features, candle).signal == "NO_TRADE"
