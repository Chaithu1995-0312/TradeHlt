"""FRC-451: the path codec must preserve legal execution state identities."""
from types import SimpleNamespace
import pytest
from _t044_support import fr006_temp_patch


@pytest.mark.xfail(strict=True, reason="FRC-451", raises=AssertionError)
def test_contract():
    from config_layer.state_identity import CRTState
    from utils.pattern_hasher import encode_crt_path, decode_crt_path
    states = [CRTState.SHADOW_PENDING.name, CRTState.EXPIRED.name]
    control = [SimpleNamespace(to_state=s) for s in ("SWEEP", "EXPANSION")]
    assert decode_crt_path(encode_crt_path(control)) == ["SWEEP", "EXPANSION"]
    assert decode_crt_path(encode_crt_path([SimpleNamespace(to_state=s) for s in states])) == states
