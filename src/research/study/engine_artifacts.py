"""engine_artifacts: read one BacktestRunner output folder (events + trades) and count its funnel.

Owner of the two helpers the retired timeframe ladder carried privately (`research.timeframe_ladder.run`
re-exports them so its callers keep working). Selection is strict: a run folder holds exactly one
`*_events.jsonl` and at most one `*_trades.csv`; anything else raises instead of picking the newest file.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path


class EngineArtifactError(ValueError):
    """A run folder does not hold exactly one events file (or holds more than one trades file)."""


def funnel_counts(events: list[dict], n_journal: int) -> dict:
    """State entries plus the journal trade count. Counts only."""

    def _n(state: str) -> int:
        return sum(1 for ev in events if ev.get("event") == "STATE_TRANSITION" and ev.get("state_to") == state)

    return {
        "SWEEP": _n("SWEEP"),
        "DISPLACEMENT": _n("DISPLACEMENT"),
        "EXPANSION": _n("EXPANSION"),
        "RETEST": _n("RETEST"),
        "TRADE_OPENED": sum(1 for ev in events if ev.get("event") == "TRADE_OPENED"),
        "journal_trades": int(n_journal),
    }


def find_events_file(output_dir: Path) -> Path:
    """The one `*_events.jsonl` under `output_dir`; raises when there is none or more than one."""
    found = sorted(Path(output_dir).rglob("*_events.jsonl"))
    if len(found) != 1:
        raise EngineArtifactError(f"{output_dir}: expected exactly one *_events.jsonl, found {len(found)}: "
                                  f"{[p.name for p in found]}")
    return found[0]


def read_engine_artifacts(output_dir: Path) -> tuple[list[dict], list[dict]]:
    """(events, trades) of one run folder. No trades file = no trades; more than one raises."""
    events_path = find_events_file(output_dir)
    with events_path.open(encoding="utf-8") as fh:
        events = [json.loads(line) for line in fh if line.strip()]
    trade_paths = sorted(Path(output_dir).rglob("*_trades.csv"))
    if len(trade_paths) > 1:
        raise EngineArtifactError(f"{output_dir}: more than one *_trades.csv: {[p.name for p in trade_paths]}")
    if not trade_paths:
        return events, []
    with trade_paths[0].open(encoding="utf-8", newline="") as fh:
        return events, list(csv.DictReader(fh))
