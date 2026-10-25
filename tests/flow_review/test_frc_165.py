"""FRC-165: a terminal control character must not prevent exporting a report."""
import io
import openpyxl
from openpyxl.utils.exceptions import IllegalCharacterError
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-165", raises=AssertionError)
def test_excel_export_handles_terminal_control_character(sandbox):
    from src.control_plane.report_api import RunReportAPI
    api = RunReportAPI()
    clean = api.excel_bytes({}, {"stdout": "clean"}, [])
    assert openpyxl.load_workbook(io.BytesIO(clean))["Stdout"].cell(1, 1).value == "clean"
    try:
        data = api.excel_bytes({}, {"stdout": "before\x1b[31mafter"}, [])
    except IllegalCharacterError as exc:
        raise AssertionError(f"Raw log control character prevents workbook export: {exc}") from exc
    assert openpyxl.load_workbook(io.BytesIO(data)).sheetnames == ["Summary", "Stdout", "Stderr", "Artifacts"]
