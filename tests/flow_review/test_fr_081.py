"""FR-081: characterize the explicitly implemented no-instrument fallback.

INSUFFICIENT EVIDENCE: no contract forbidding this fallback was established.
"""


def test_schema_dimension_uses_sorted_instrument_fallback():
    from config_layer.model_resolver import _identity_feature_schema_dim

    identity = {"selection": {"by_instrument": {
        "ZZZ": {"version": "z", "feature_schema_dim": 48},
        "AAA": {"version": "a", "feature_schema_dim": 39}}}}
    assert _identity_feature_schema_dim(identity, instrument=None) == 39
    assert _identity_feature_schema_dim(identity, instrument="ZZZ") == 48
