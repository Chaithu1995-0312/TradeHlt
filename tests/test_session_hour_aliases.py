"""Atlas alias certification: UTC formulas and live encoding, not feed clock provenance."""
import ast
import json
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from features import session_classifier as sc
from features.feature_schema import CANONICAL_FEATURES
from features.registry import load_ontology

ROOT = Path(__file__).resolve().parents[1]


def source_function(path, name, namespace=None):
    # Execute the actual leaf function without importing the live rail or initializing feeds.
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8-sig"))
    nodes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(nodes) == 1
    module = ast.Module(body=nodes, type_ignores=[])
    env = {} if namespace is None else dict(namespace)
    exec(compile(module, str(path), "exec"), env)
    return env[name]


def test_alias_registration_and_no_vector_rename():
    entries = load_ontology()["temporal_context"]
    assert set(entries["hour_of_day"]["aliases"]) == {"bar_hour", "timestamp_hour", "hour_of_timestamp"}
    assert set(entries["session"]["aliases"]) == {"session_state", "session_window_code"}
    assert entries["hour_of_day"]["id"] == "FM-051"
    assert entries["session"]["id"] == "FM-052"
    assert len(CANONICAL_FEATURES) == 79
    assert CANONICAL_FEATURES[31:33] == ("session", "hour_of_day")


def test_all_utc_minutes_pipeline_and_live_encoding():
    cfg = json.loads((ROOT / "configs/production/v2_htfcrt_2026_08.json").read_text(encoding="utf-8"))["feature_pipeline"]
    assert cfg["session_windows_utc"] == {"ASIA": [0, 9], "LONDON": [7, 16], "NEWYORK": [12, 21]}
    stamps = pd.date_range("2026-10-15", periods=1440, freq="min", tz="UTC")
    obj = SimpleNamespace(df=pd.DataFrame({"timestamp": stamps}), _fp_cfg=cfg,
                          calendar=SimpleNamespace(wall_series=lambda series: series))
    context = source_function("src/features/feature_pipeline.py", "compute_context", {"pd": pd, "np": np})
    context(obj)
    normalize = source_function("src/runtime/live_engine_hook.py", "_normalize_session")
    expected = [0] * 7 + [1] * 5 + [3] * 4 + [2] * 5 + [4] * 3
    assert obj.df["hour_of_day"].dtype == np.int8
    for row, stamp in zip(obj.df.itertuples(), stamps):
        assert row.hour_of_day == stamp.hour
        assert row.session == expected[stamp.hour]
        assert sc.encode_session_ordinal(normalize(int(row.session))) == row.session
        assert sc.encode_session_ordinal(normalize(str(int(row.session)))) == row.session
    for code, label in enumerate(("asia", "london", "new_york", "overlap", "closed")):
        assert normalize(code) == label
        assert sc.encode_session_ordinal(label) == code
    for bad in (None, "not_a_session", 5, -1):
        with pytest.raises(ValueError):
            normalize(bad)


def test_missing_timestamp_not_silently_classified():
    with pytest.raises((ValueError, TypeError)):
        pd.Series([pd.NaT]).dt.hour.astype(np.int8)


def test_atlas_scopes_match_and_records_aliases():
    text = (ROOT / "HtmlArtifacts/canonical_feature_atlas.html").read_text(encoding="utf-8")
    for key in ("session", "hour_of_day"):
        m = re.search(r"^ " + key + r":(.*),$", text, re.M)
        finding = json.loads(m.group(1))
        assert finding["status"] == "MATCH"
        assert "upstream live clock provenance not certified" in finding["fields"]["Certification scope"]
