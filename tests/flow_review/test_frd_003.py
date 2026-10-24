"""FRD-003: a failed stat must leave an inventory row or a diagnostic."""
import importlib.util
from pathlib import Path

import pytest
from openpyxl import load_workbook


@pytest.mark.xfail(strict=True, reason="FRD-003", raises=AssertionError)
def test_stat_failure_is_reported(tmp_path, monkeypatch, capsys, caplog):
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd003_index", repo / "scripts/governance/_build_doc_tracking_index.py"
    )
    index = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(index)
    monkeypatch.setattr(index, "ROOT", tmp_path)
    monkeypatch.setattr(index, "DOCS", tmp_path / "docs")
    good, bad = tmp_path / "good.md", tmp_path / "unreadable.md"
    for path in (good, bad):
        path.write_text("# Fixture\n", encoding="utf-8")
    monkeypatch.setattr(index, "collect_files", lambda: [good, bad])
    original_stat = Path.stat
    failures = []

    def fail_one_stat(path, *args, **kwargs):
        if path == bad:
            failures.append(path)
            raise PermissionError("FRD-003 injected stat failure")
        return original_stat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", fail_one_stat)
    index.main()  # No real-repo main invocation or output.
    output = capsys.readouterr()
    wb = load_workbook(tmp_path / "DOC_TRACKING_INDEX.xlsx")
    try:
        inventory = list(wb["Master_Index"].values)
        assert good.name in {row[2] for row in inventory[1:]}
        assert failures, "The injected stat error must actually occur"
        all_cells = "\n".join(str(cell) for sheet in wb for row in sheet.values for cell in row)
        diagnostics = all_cells + output.out + output.err + caplog.text
        assert bad.name in diagnostics or "FRD-003 injected stat failure" in diagnostics, (
            "FRD-003: unreadable.md vanished from every sheet and stdout/stderr/logs "
            "after stat raised PermissionError"
        )
    finally:
        wb.close()
