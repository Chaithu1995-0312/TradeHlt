"""fm_roles: the drafted role file matches the registry; runs refuse until the owner approves it."""
import copy

import pytest

from research.study import fm_roles


class TestFmRoles:
    def test_file_covers_every_registered_fm(self):
        d = fm_roles.load()
        assert set(d["fms"]) == fm_roles.registry_ids()
        assert all(fm_roles.by_role(d, r) for r in fm_roles.ROLE_VOCAB)

    def test_draft_refuses_a_run(self):
        d = fm_roles.load()
        if d["status"] == "APPROVED":
            pytest.skip("owner approved the list")
        with pytest.raises(fm_roles.FmRolesError, match="not approved"):
            fm_roles.require_approved(d)

    def test_search_size_formula(self):
        d = copy.deepcopy(fm_roles.load())
        d["fms"] = {"FM-1": {"roles": ["context"], "context_states": 3}, "FM-2": {"roles": ["setup"]},
                    "FM-3": {"roles": ["trigger"]}, "FM-4": {"roles": ["trigger", "exit"]}}
        d["stacks"] = [{"pair": "H4->M15", "context": ["H4", "W1"], "setup": ["H4", "H1"], "trigger": "M15"}]
        s = fm_roles.search_size(d)
        assert s["totals"] == {"A": 3 * 2 * 2 * 1 * 2, "B": 3 * 2 * 2 * 2 * 2}

    def test_setup_below_trigger_is_refused(self, tmp_path):
        text = fm_roles.ROLES_PATH.read_text(encoding="utf-8").replace(
            "setup: [H1],     trigger: M15}", "setup: [M15],    trigger: M15}")
        p = tmp_path / "roles.yaml"
        p.write_text(text, encoding="utf-8")
        with pytest.raises(fm_roles.FmRolesError, match="setup must be above"):
            fm_roles.load(p)
