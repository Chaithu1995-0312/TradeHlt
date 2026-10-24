"""FR-040: a corrupt registry must not masquerade as an empty registry."""
import json

import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-040")
def test_corrupt_registry_is_reported_instead_of_counted_empty(tmp_path, monkeypatch):
    isolate_imports(monkeypatch, tmp_path)
    from runtime.baseline_capture import _count_entries

    registry = tmp_path / "registry.json"
    registry.write_text("{}", encoding="utf-8")
    assert _count_entries(registry) == 0
    registry.write_text('{"model":', encoding="utf-8")
    # An existing malformed artifact is different from a valid empty registry.
    with pytest.raises((json.JSONDecodeError, ValueError, RuntimeError)):
        _count_entries(registry)
