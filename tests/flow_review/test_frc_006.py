"""FRC-006: false-like API values must not silently enable boolean options."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-006", raises=AssertionError)
@pytest.mark.parametrize("value", ["false", "0", "no"])
def test_false_string_does_not_enable_boolean(value):
    from src.control_plane.registry import _coerce

    try:
        result = _coerce("bool", value)
    except ValueError:
        return  # Refusing string booleans is also safe.
    assert result is False, f"false-like input {value!r} enabled the option"
