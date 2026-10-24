"""FR-060: missing registry files are not absent optional sections."""
import pytest

from config_layer import production_config as prod
from runtime.bar_structure_snapshot import SnapshotConfig


@pytest.mark.xfail(strict=True, reason="FR-060")
def test_missing_config_file_is_not_silently_disabled(tmp_path, monkeypatch):
    missing = tmp_path / "missing_version.json"
    monkeypatch.setattr(prod, "_get_registry_path", lambda *a, **kw: missing)
    # Establish the loader's actual error before checking the sidecar factory.
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        prod.get_prod_section("bar_structure_snapshot", version="missing_version")
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        SnapshotConfig.from_prod_config(version="missing_version")
