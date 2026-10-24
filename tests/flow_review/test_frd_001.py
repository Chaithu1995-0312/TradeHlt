"""FRD-001: PRIMARY must respect the workbook's own Ambiguity_Rule."""
import importlib.util
import os
from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import load_workbook


@pytest.mark.xfail(strict=True, reason="FRD-001", raises=AssertionError)
def test_family_primary_respects_authority_before_mtime(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd001_index", repo / "scripts/governance/_build_doc_tracking_index.py"
    )
    index = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(index)
    monkeypatch.setattr(index, "ROOT", tmp_path)
    monkeypatch.setattr(index, "DOCS", tmp_path / "docs")
    living = tmp_path / "docs/plans/policy.md"
    archived = tmp_path / "docs/plans/archived/policy_v2.md"
    for path, date in ((living, datetime(2026, 8, 1)), (archived, datetime(2026, 8, 5))):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Fixture\n", encoding="utf-8")
        os.utime(path, (date.timestamp(), date.timestamp()))
    index.main()  # ROOT and every output are confined to tmp_path.
    wb = load_workbook(tmp_path / "DOC_TRACKING_INDEX.xlsx")
    try:
        protocol = dict(wb["Role_Protocol"].values)
        assert "prefer highest Authority_Tier" in protocol["Ambiguity_Rule"]
        entries = list(wb["Master_Index"].values)
        rows = [dict(zip(entries[0], values)) for values in entries[1:]]
        assert len(rows) == 2
        assert {row["Authority_Tier"] for row in rows} == {"TIER2_PLANS", "TIER3_POINT_IN_TIME"}
        primary = next(row for row in rows if row["Ref_Priority"] == "PRIMARY")
        assert primary["Rel_Path"] == "docs/plans/policy.md", (
            "FRD-001: newer TIER3 archive becomes PRIMARY ahead of TIER2 plan: "
            f"{primary['Rel_Path']} ({primary['Authority_Tier']})"
        )
    finally:
        wb.close()
