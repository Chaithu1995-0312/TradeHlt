"""english_family.py — rules written in English as a family for the honesty gate.

    PYTHONPATH=src python -m research.honesty_gate run INPUT.json english:RULE[,RULE] CORPUS_M15.csv OUT_DIR

candles -> FeaturePipeline -> words -> the rule's own signals, stops and targets. The gate calls the family again on
candles cut off right after a trade, and everything is worked out anew each time, so a word that looks ahead shows up.
On the full gold file one pass takes about two minutes and a run makes about twenty of them; each prints a line.

The input must agree with the text: "Leave after" is the longest hold and no hour is excluded outside the rule.
Running a rule here scores its profit, so it counts as a try. This file only brings the signals.
"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from research import rule_language, rule_words, strict_words
from research.honesty_gate.contracts import BacktestInput
from research.honesty_gate.engine import Signals
from research.rule_words import Values, load_book


class EnglishFamily:
    #: Hashed into the evidence next to this file: the text of the rules and what gives it its meaning.
    sources = tuple(map(Path, (rule_words.RULES_PATH, rule_words.WORDS_PATH, rule_language.__file__,
                               rule_words.__file__, strict_words.__file__)))

    def __init__(self, names: Sequence[str], inp: BacktestInput, text: Optional[str] = None):
        self.book, self.names, self.inp = load_book(text), list(names), inp
        for name in self.names:
            if name not in self.book.rules:
                raise ValueError(f"rule {name!r} is not in the rule book")
            hold = self.book.rules[name]["leave after"]
            if hold != inp.session.max_hold_candles:
                raise ValueError(f"rule {name} leaves after {hold} candles, but the input holds for {inp.session.max_hold_candles}")
        if inp.session.excluded_hours_utc or inp.session.excluded_weekdays:
            raise ValueError("the input excludes hours or days that the rule does not name; write them in the rule")

    def __call__(self, candles: Sequence, names: Optional[Sequence[str]] = None) -> Mapping[str, Signals]:
        print(f"  working out the words on {len(candles)} candles", flush=True)
        frame, at = self.frame(candles)
        values = Values(frame, instrument=self.inp.instrument, timeframe=self.inp.timeframe)
        return {name: self._signals(name, values, at, len(candles)) for name in names or self.names}

    def frame(self, candles: Sequence) -> tuple[pd.DataFrame, np.ndarray]:
        """The feature table, and the candle each of its rows belongs to (the first candles have no row)."""
        from features.feature_pipeline import FeaturePipeline

        raw = pd.DataFrame({k: [getattr(c, k) for c in candles]
                            for k in ("timestamp", "open", "high", "low", "close", "volume")})
        raw.attrs["instrument"] = self.inp.instrument
        frame = FeaturePipeline(raw, timeframe=self.inp.timeframe).run()[0].reset_index(drop=True)
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
        at = pd.Index(pd.to_datetime(raw["timestamp"], utc=True)).get_indexer(frame["timestamp"])
        if (at < 0).any() or (np.diff(at) != 1).any():
            raise ValueError("the feature table skips candles")
        return frame, at

    def _signals(self, name: str, values: Values, at: np.ndarray, n: int) -> Signals:
        got = self.book.run(name, values)
        side, stop, target = np.zeros(n, np.int8), np.ones(n), np.ones(n)
        on = got.side != 0
        side[at] = got.side
        stop[at[on]], target[at[on]] = got.stop_distance[on], got.target_r[on]
        buy, sell = (self.book.rules[name][f"{s} target"] for s in ("buy", "sell"))
        fixed = buy == sell and buy[0] == "times"      # else a price: its distance differs from candle to candle
        return Signals(side, stop, buy[1] if fixed else target)
