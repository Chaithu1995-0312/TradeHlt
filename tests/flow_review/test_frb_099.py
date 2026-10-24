"""FRB-099: liquidity-grab direction follows the shape catalog."""
import pytest

from research.episode_propositions import build_direction_alignment, dir_sign_shape


@pytest.mark.xfail(strict=True, reason="FRB-099")
def test_liquidity_grabs_use_catalog_direction():
    episode = dict(episode_id="test", crt={"state": "SWEEP", "event": {"direction": "LONG"}},
                   feature_states={"trend_bias": "Bullish"},
                   market_shape={"name": "BuySideLiquidityGrab"})
    proposition = build_direction_alignment(episode)
    actual = (dir_sign_shape("BuySideLiquidityGrab"), dir_sign_shape("SellSideLiquidityGrab"),
              proposition.relation)
    assert actual == (-1, 1, "CONFLICT"), f"liquidity-grab direction inverted: {actual}"
