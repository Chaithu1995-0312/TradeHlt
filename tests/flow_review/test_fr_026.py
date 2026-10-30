"""FR-026: validate_production(version=X) must not report the ACTIVE params as X.

params came from get_prod_metadata() (always PROD_VERSION) and the CRT base from
ConfigBuilder.from_production() with no version, so a non-active version was
validated as the active one under X's label. Acceptable outcomes: X's own params
are what get validated, or the call refuses (REJECT) without running anything.
"""
import json
from pathlib import Path

_OTHER = "v1_multi_2026_03"


def test_validate_production_loads_the_requested_version(tmp_path, monkeypatch):
    from config_layer import config_validator as cv
    from config_layer.production_config import PROD_VERSION

    root = Path(__file__).resolve().parents[2]
    other = json.loads((root / "configs" / "production" / f"{_OTHER}.json").read_text(encoding="utf-8"))
    assert _OTHER != PROD_VERSION

    calls = []
    monkeypatch.setattr(cv.ConfigValidator, "validate",
                        staticmethod(lambda **kw: calls.append(kw) or {"decision": "APPROVE"}))
    csv = Path(tmp_path) / "XAUUSD_M15.csv"
    csv.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")

    report = cv.ConfigValidator.validate_production(version=_OTHER, csv_paths={"XAUUSD": str(csv)})

    if calls:
        assert calls[0]["params"] == other["params"], "active params validated under another version's label"
    else:
        assert report["decision"] == "REJECT"
        assert _OTHER in report["hard_failures"][0]
