"""FRB-089: a partial oracle cannot support the advertised full path floor."""
import pytest

from research.episodes.projectors.spine import probe_ledger


@pytest.mark.xfail(strict=True, reason="FRB-089")
def test_partial_path_oracle_does_not_claim_parity_executable():
    row = {"trade_id": "T1", "direction": "long", "entry_raw": "100",
           "sl": "98", "opened_at": "0", "mfe_price": "1.0"}
    probe = probe_ledger([row])
    assert probe["required_present"]
    assert not probe["per_trade_path_parity_executable"], (
        "MFE alone advertised executable MFE/MAE/peak/trough parity", probe
    )
