"""FRC-050: hygiene cannot pass absent evidence or nested failing checks."""
import json

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-050", raises=AssertionError)
@pytest.mark.parametrize("prior", [None, {"citation_floor": {"passed": False, "status": "fail"}}])
def test_hygiene_pack_requires_passing_evidence(tmp_path, monkeypatch, prior):
    from agent.modes import truth_mode

    monkeypatch.setattr(truth_mode, "_REPO", tmp_path)
    result = truth_mode._hygiene_pack(prior_json=json.dumps(prior) if prior is not None else "")
    assert not result["hygiene.passed"], result
