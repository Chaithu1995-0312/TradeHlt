"""FRD-004: a future mtime is neither today nor yesterday."""
import importlib.util
from datetime import timedelta
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRD-004", raises=AssertionError)
def test_future_mtime_is_not_today_or_yesterday():
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd004_index", repo / "scripts/governance/_build_doc_tracking_index.py"
    )
    index = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(index)
    assert index.freshness_bucket(index.SESSION_DATE) == "TODAY/YESTERDAY"
    assert index.freshness_bucket(index.SESSION_DATE - timedelta(days=1)) == "TODAY/YESTERDAY"
    assert index.freshness_bucket(index.SESSION_DATE - timedelta(days=91)) == "OLDER_90D+"
    future = index.SESSION_DATE + timedelta(days=365)
    actual = index.freshness_bucket(future)
    assert actual != "TODAY/YESTERDAY", (
        f"FRD-004: {future.date()} is a year after {index.SESSION_DATE.date()} "
        f"but is classified {actual}"
    )
