"""clean_labels -> corpus bar join is by bar position, verified against both clocks.

Regression for the 2026-11-12 defect: clean_labels (2026-07-23 build) carries broker-server
`decision_ts`, the corpus SSOT returns UTC (F-120), and mother_range_prior / visual_crt_prior
joined by timestamp, so every entry silently got the label of a bar 2-3 h later.
"""
from __future__ import annotations

import pytest

from research.evidence.queries import label_bar_positions

# Two UTC bars; the broker clock runs 3 h ahead, so bar 0's source time is bar 1's UTC time.
UTC = ["2024-05-23 02:00:00", "2024-05-23 05:00:00"]
SRC = ["2024-05-23 05:00:00", "2024-05-23 08:00:00"]


def test_broker_time_label_lands_on_its_own_bar_not_the_bar_with_that_utc_time():
    cols = {"entry_index": [0], "decision_ts": ["2024-05-23T05:00:00"]}
    # A timestamp join would pick bar 1 (UTC 05:00). The label belongs to bar 0.
    assert label_bar_positions(cols, UTC, SRC) == [0]


def test_utc_time_label_is_also_accepted():
    cols = {"entry_index": [1], "decision_ts": ["2024-05-23 05:00:00+00:00"]}
    assert label_bar_positions(cols, UTC, SRC) == [1]


def test_label_from_another_corpus_fails_closed():
    cols = {"entry_index": [0], "decision_ts": ["2024-05-23 06:15:00"]}
    with pytest.raises(ValueError, match="does not match bar 0"):
        label_bar_positions(cols, UTC, SRC)


def test_out_of_range_position_fails_closed():
    cols = {"entry_index": [5], "decision_ts": ["2024-05-23 05:00:00"]}
    with pytest.raises(ValueError, match="out of range"):
        label_bar_positions(cols, UTC, SRC)


def test_missing_entry_index_refuses():
    with pytest.raises(KeyError):
        label_bar_positions({"decision_ts": ["2024-05-23 05:00:00"]}, UTC, SRC)
