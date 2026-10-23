"""FR-041: an executing missing checkpoint must not receive a stack hash."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from config_layer import production_bundle, production_config
from config_layer.stack_version import StackVersionError, compute_stack_version


@pytest.mark.xfail(strict=True, reason='FR-041')
def test_missing_executing_checkpoint_fails_closed(monkeypatch, tmp_path):
    missing = tmp_path / "missing-checkpoint.pkl"
    assert not missing.exists()
    member = SimpleNamespace(family="probe", selected_version="v1", artifact_path=missing,
                             executes_checkpoint=True, execution_status="EXECUTING", contested=False)
    bundle = SimpleNamespace(members={"probe": member}, divergences=(),
                             executing_families=lambda: ("probe",))
    monkeypatch.setattr(production_bundle, "load_production_bundle", lambda **kwargs: bundle)
    root = Path(__file__).resolve()
    root = next(p for p in root.parents if (p / "active_models.yaml").is_file())
    with pytest.raises(StackVersionError):
        compute_stack_version(repo_root=root, active_version=production_config.get_active_version())
