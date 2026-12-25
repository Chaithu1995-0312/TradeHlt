"""Values of the words in configs/research/rule_words.yaml, one per finished candle.

``load_words()`` gives the vocabulary for ``research.rule_language.Book``; ``Values(frame, ...)`` answers a word with
its column of an enriched ``FeaturePipeline`` frame or with one of the functions below. A function here calls the
existing producer of the word where TradeHlt has one, and restates the registry formula where it has none
(the older sweep family, which the pipeline no longer emits). Values at a candle use that candle and earlier ones only.
"""
from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from research import strict_words
from research.rule_language import Book, Word

ROOT = Path(__file__).resolve().parents[2]
WORDS_PATH = ROOT / "configs" / "research" / "rule_words.yaml"
RULES_PATH = ROOT / "configs" / "research" / "rules_in_english.txt"
GOLD_SPREAD_USD = 0.09           # measured full spread per ounce, as in the 27-rule test of 2026-12-24


def _table() -> dict:
    return yaml.safe_load(WORDS_PATH.read_text(encoding="utf-8"))


def word_table() -> dict[str, dict]:
    return _table()["words"]


def load_book(text: str | None = None) -> Book:
    """The rule book. A rule that is not in ``past_rules`` is refused when it uses an older word."""
    return Book(RULES_PATH.read_text(encoding="utf-8") if text is None else text, load_words(),
                past_rules=_table()["past_rules"])


def _ontology_rows() -> dict[str, dict]:
    from features.registry import load_ontology
    rows = {}
    for section, entries in load_ontology().items():
        for name, row in (entries.items() if isinstance(entries, dict) else ()):
            if isinstance(row, dict) and "formula" in row and re.fullmatch(r"FM-\d{3}", str(row.get("id"))):
                rows[row["id"]] = {**row, "name": name}
    return rows


def state_name(name: str) -> str:
    """'SellSideSweep' -> 'sell side sweep', 'BearishCHoCH' -> 'bearish choch'."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).replace("CHo CH", "CHoCH").lower()


def load_words() -> dict[str, Word]:
    rows, out = _ontology_rows(), {}
    for name, entry in word_table().items():
        states = entry.get("states")
        if entry["kind"] == "state" and not states:
            states = {state_name(s["name"]): s["value"] for s in rows[entry["fm"]]["states"]}
        out[name] = Word(entry["kind"], states, entry.get("newer"))
    return out


def check_words() -> list[str]:
    """Each word is its FM row's name, and a column that another FM owns in the feature vector is refused."""
    rows, problems = _ontology_rows(), []
    owner = {key: row for row in rows.values()
             for key in [(row.get("lineage") or {}).get("vector_key")] if isinstance(key, str)}
    for name, entry in word_table().items():
        if ("fm" in entry) == ("code" in entry) or ("column" in entry) == ("make" in entry):
            problems.append(f"{name}: give one of fm / code and one of column / make")
        if "newer" in entry and (entry["newer"] not in word_table() or "newer" in word_table()[entry["newer"]]):
            problems.append(f"{name}: {entry['newer']} is not a standard word")
        if "make" in entry and not hasattr(Values, entry["make"]):
            problems.append(f"{name}: rule_words.py has no {entry['make']}")
        if "fm" in entry:
            row = rows.get(entry["fm"])
            if row is None:
                problems.append(f"{name}: {entry['fm']} does not exist")
            elif not entry.get("part") and row["name"].replace("_", " ") != name:
                problems.append(f"{name}: {entry['fm']} is called {row['name']}")
            held = owner.get(entry.get("column"))
            if held and held["id"] != entry["fm"]:
                problems.append(f"{name}: column {entry['column']} holds {held['id']} {held['name']}, not {entry['fm']}")
    return problems


class Values:
    """``values(word)`` -> float array over the rows of an enriched frame."""

    def __init__(self, frame: pd.DataFrame, *, instrument: str, timeframe: str):
        self.frame, self.instrument, self.timeframe = frame.reset_index(drop=True), instrument, timeframe
        self._table, self._cache = word_table(), {}

    def __call__(self, name: str) -> np.ndarray:
        if name not in self._cache:
            entry = self._table[name]
            values = self._col(entry["column"]) if "column" in entry else getattr(self, entry["make"])()
            self._cache[name] = np.asarray(values, dtype=float)
        return self._cache[name]

    def _col(self, column):
        return self.frame[column].astype(float).to_numpy()

    def _each(self, columns, score):
        """score(row) for every row; a row with a missing input has no value."""
        out = []
        for row in self.frame[list(columns)].astype(float).to_dict("records"):
            out.append(score(row) if all(np.isfinite(v) for v in row.values()) else np.nan)
        return np.array(out, dtype=float)

    # ── candle ───────────────────────────────────────────────────────────────────────────────────

    def same_direction_run(self):
        up, n, out = self("close") >= self("open"), 0, []
        for u in up:
            n = (max(n, 0) + 1) if u else (min(n, 0) - 1)
            out.append(n)
        return out

    def body_size_atr(self):
        return np.abs(self("close") - self("open")) / self("atr absolute")

    def true_range_atr(self):
        return self._col("true_range") / self("atr absolute")

    def minutes_since_last_candle(self):
        return self.frame["timestamp"].diff().dt.total_seconds() / 60

    def assumed_spread(self):
        if self.instrument != "XAUUSD":
            raise ValueError("the assumed spread was measured for XAUUSD only")
        return np.full(len(self.frame), GOLD_SPREAD_USD)

    # ── levels, zones, patterns: the producers strategies read ───────────────────────────────────

    @cached_property
    def _levels(self):
        from config_layer.production_config import get_prod_section
        from features.level_lifecycle import nearest_active_levels
        return nearest_active_levels(*(self._col(k) for k in ("high", "low", "close", "swing_high", "swing_low")),
                                     k=int(get_prod_section("feature_pipeline")["swing_window"]))

    def nearest_active_swing_high_level(self):
        return self._levels[0]

    def nearest_active_swing_low_level(self):
        return self._levels[1]

    def _proximity(self, direction):
        from features.strategy_context import ZONE_KINDS, zone_proximity
        from strategies.base_strategy import load_context_cfg
        radius = float(load_context_cfg()["zone_proximity_radius_atr"])
        columns = [f"{k}_zone_{p}" for k in ZONE_KINDS for p in ("side", "high", "low")]
        rows = self.frame[columns].astype(float).to_dict("records")
        got = (zone_proximity(r, direction, c, a, radius) for r, c, a in zip(rows, self("close"), self("atr absolute")))
        return [np.nan if v is None else v for v in got]

    def zone_proximity_for_buys(self):
        return self._proximity("BUY")

    def zone_proximity_for_sells(self):
        return self._proximity("SELL")

    def _pattern(self, direction):
        from features.confirmation_state import LONG_ARM, SHORT_ARM
        from features.strategy_context import pattern_evidence_score
        from strategies.base_strategy import load_context_cfg
        weights = load_context_cfg()["pattern_weights"]
        return self._each(LONG_ARM if direction == "BUY" else SHORT_ARM,
                          lambda row: pattern_evidence_score(row, direction, weights))

    def pattern_evidence_score_for_buys(self):
        return self._pattern("BUY")

    def pattern_evidence_score_for_sells(self):
        return self._pattern("SELL")

    # ── older words the pipeline no longer emits: registry formulas ──────────────────────────────

    def liquidity_sweep(self):
        """FM-058: against the last swing known one candle earlier."""
        high, low = (np.r_[np.nan, self(f"last swing {s} price")[:-1]] for s in ("high", "low"))
        h, l, c = self._col("high"), self("low"), self("close")
        return np.where((h > high) & (c <= high), 1, np.where((l < low) & (c >= low), -1, 0))

    def sweep_detected(self):
        return self("liquidity sweep") != 0

    def _seen(self, happened, key):
        from config_layer.production_config import get_prod_section
        window = int(get_prod_section("feature_pipeline")[key])
        return pd.Series(happened.astype(float)).rolling(window, min_periods=1).max().to_numpy() > 0

    def double_sweep(self):
        sweep = self("liquidity sweep")
        return self._seen(sweep > 0, "double_sweep_window") & self._seen(sweep < 0, "double_sweep_window")

    def candles_since_sweep(self):
        at = np.arange(len(self.frame), dtype=float)
        return at - pd.Series(np.where(self("liquidity sweep") != 0, at, np.nan)).ffill().to_numpy()

    def retest_depth(self):
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
        away = np.abs(self("close") - self("ema fast")) / self("atr absolute")
        flag = self._seen(self("liquidity sweep") != 0, "retest_lookback") & (away <= float(cfg["retest_atr_band_mult"]))
        return np.where(flag, np.clip(away, 0, 1), 0)

    def change_of_character(self):
        bos = self("break of structure")
        return np.where(bos * self("trend bias") < 0, bos, 0)

    def sideways(self):
        """FM-123: both swing pairs known, and neither rising nor falling."""
        known = np.isfinite(self("last swing high price")) & np.isfinite(self("last swing low price"))
        rising = (self._col("higher_high") == 1) & (self("higher low") == 1)
        falling = (self("lower high") == 1) & (self._col("lower_low") == 1)
        return known & ~rising & ~falling

    # ── stricter words: research.strict_words ────────────────────────────────────────────────────

    @cached_property
    def _swings(self):
        return tuple(self._col(k) for k in ("swing_high", "swing_low", "last_swing_high_price", "last_swing_low_price"))

    @cached_property
    def _noise(self):
        from config_layer.production_config import get_prod_section
        return float(get_prod_section("bar_structure_snapshot")["smc"]["eqh_eql_tolerance_atr"])

    @cached_property
    def _first_breaks(self):
        return strict_words.level_break_first_close(self("close"), *self._swings)

    def level_break_first_close(self):
        return self._first_breaks[0]

    def break_of_structure_first_close(self):
        return strict_words.break_of_structure_first_close(self._first_breaks[0])

    def level_retest_touch(self):
        from config_layer.production_config import get_prod_section
        return strict_words.level_retest_touch(
            self("high"), self("low"), self("close"), self("atr absolute"), *self._first_breaks,
            lookback=int(get_prod_section("feature_pipeline")["retest_lookback"]), noise_atr=self._noise)

    def sideways_inside_range(self):
        return strict_words.sideways_inside_range(self("close"), *self._swings)

    @cached_property
    def _noise_sweeps(self):
        return strict_words.sweep_beyond_noise(self("high"), self("low"), self("close"), self("atr absolute"),
                                               *self._swings, noise_atr=self._noise)

    def sweep_beyond_noise_of_a_high(self):
        return self._noise_sweeps[0]

    def sweep_beyond_noise_of_a_low(self):
        return self._noise_sweeps[1]

    # ── scores and votes: the engine's and strategies' own functions ─────────────────────────────

    def _crt(self, frame):
        from config_layer.production_config import get_prod_section
        from engines.scoring_engine import compute_scores
        weights = tuple(float(w) for w in get_prod_section("crt_engine")["score_component_weights"])
        keep, self.frame = self.frame, frame
        try:
            return self._each(
                ("body_ratio", "disp_strength", "atr_relative", "retest_depth", "candles_since_sweep", "sweep_detected",
                 "double_sweep"),
                lambda r: compute_scores(
                    body_ratio=r["body_ratio"], move=r["disp_strength"], atr=r["atr_relative"],
                    retest_depth=r["retest_depth"], candles_since_sweep=int(r["candles_since_sweep"]),
                    sweep_detected=bool(r["sweep_detected"]), double_sweep=bool(r["double_sweep"]),
                    score_weights=weights)["final"])
        finally:
            self.frame = keep

    def crt_vote_score(self):
        return self._crt(self.frame)

    def crt_vote_score_with_older_sweep_words(self):
        older = {"retest_depth": "retest depth", "candles_since_sweep": "candles since sweep",
                 "sweep_detected": "sweep detected", "double_sweep": "double sweep"}
        return self._crt(self.frame.assign(**{column: self(word) for column, word in older.items()}))

    @cached_property
    def _votes(self):
        from config_layer.production_config import get_prod_section
        from core.engine_runner import breakout_engine, detect_regime, trap_engine
        cfg = get_prod_section("engine_runner")["dual_engine"]
        columns = ["ema_spread", "momentum_score", "volatility_ratio", "trend_bias", "sweep_detected", "disp_strength", "ma_slope_z"]
        regimes, out = {"trend": 1, "range": 2, "neutral": 3}, []
        for row in self.frame[columns].to_dict("records"):
            b, t = breakout_engine(row, cfg), trap_engine(row, cfg)
            out.append((regimes[detect_regime(row, cfg)], b["score"], b["direction"], t["score"], t["direction"]))
        return np.array(out, dtype=float).reshape(-1, 5).T

    def engine_runner_regime(self):
        return self._votes[0]

    def engine_runner_breakout_vote_score(self):
        return self._votes[1]

    def engine_runner_breakout_vote_direction(self):
        return self._votes[2]

    def engine_runner_trap_vote_score(self):
        return self._votes[3]

    def engine_runner_trap_vote_direction(self):
        return self._votes[4]

    @cached_property
    def _s8(self):
        from strategies.s08_ml_ensemble import S08MLEnsemble
        return S08MLEnsemble(self.instrument, self.timeframe)

    def indicator_score(self):
        s8 = self._s8
        return self._each(("rsi_14", "momentum_score", "macd_hist_z", "volume_ratio", "ma_slope_z", "atr_relative"),
                          lambda r: min(max(s8._feature_score(r, r["atr_relative"], s8._cfg_s8), 0.0), 1.0))

    def indicator_votes(self):
        sides = {"BUY": 1, "SELL": -1, None: 0}
        return self._each(("trend_bias", "rsi_14", "macd_hist_z", "momentum_score"),
                          lambda r: sides[self._s8._vote_signal(r)])

    # ── S15's bands ──────────────────────────────────────────────────────────────────────────────

    @cached_property
    def _s15(self):
        from strategies.s15_structure_momentum import S15StructureMomentum
        return S15StructureMomentum(self.instrument, self.timeframe)

    def trading_candles_in_a_row(self):
        times, n, out = list(self.frame["timestamp"]), 0, []
        for i, t in enumerate(times):
            n = n + 1 if i and self._s15._contiguous(times[i - 1], t, across_closures=True) else 1
            out.append(n)
        return out

    def body_commitment(self):
        code = self._s15._magnitude_code
        return [np.nan if (v := code("body_commitment", x)) is None else v for x in self("body ratio")]

    def _band(self, name, column):
        """The band of each value among the last week of candles, as S15 asks for it."""
        n, x, out = self._s15._band_bars(), list(self._col(column)), []
        for i in range(len(x)):
            window = x[max(0, i + 1 - n):i + 1]
            code = self._s15._magnitude_code(name, x[i], window, as_of_index=len(window) - 1, window=n)
            out.append(np.nan if code is None else code)
        return out

    def atr_magnitude(self):
        return self._band("atr_magnitude", "atr_relative")

    def momentum_magnitude(self):
        return self._band("momentum_magnitude", "momentum_score")

    def sweep_upper_overshoot_atr(self):
        return self._col("sweep_upper_overshoot") / self("atr absolute")

    def sweep_lower_overshoot_atr(self):
        return self._col("sweep_lower_overshoot") / self("atr absolute")
