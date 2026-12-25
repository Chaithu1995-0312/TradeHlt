"""English rules as a family for the honesty gate: the same signals, the rule's own hold and target, no lookahead."""
import json

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pydantic")
pytest.importorskip("sklearn")

from research import english_family
from research.english_family import EnglishFamily
from research.honesty_gate import walk_forward
from research.honesty_gate.contracts import BacktestInput
from research.honesty_gate.engine import Engine, Signals
from tests.research.test_honesty_gate import candles_from, make_input, random_walk

RULES = """
Rule T1: up candle
  Buy when all of:
    close is above open
  Sell when all of:
    close is below open
  Count: every candle
  Enter: open of the next candle
  Stop: 5 dollars
  Target: 2 times the stop
  Leave after: 6 candles

Rule T2: up candle, to a price
  Buy when all of:
    close is above open
  Sell when all of:
    close is below open
  Count: every candle
  Enter: open of the next candle
  Stop: 5 dollars
  Buy target: high plus 10 dollars
  Sell target: low minus 10 dollars
  Leave after: 6 candles
"""


@pytest.fixture(autouse=True)
def bare_features(monkeypatch):
    """Prices only, without the first three candles, as the real table drops its first rows."""
    def frame(self, candles):
        f = pd.DataFrame({k: [getattr(c, k) for c in candles] for k in ("timestamp", "open", "high", "low", "close", "volume")})
        return f.iloc[3:].reset_index(drop=True), np.arange(3, len(candles))
    monkeypatch.setattr(EnglishFamily, "frame", frame)


def family(names=("T1",), text=RULES, **changes):
    return EnglishFamily(names, BacktestInput(**make_input(**changes)), text)


def test_signals_land_on_their_candle_and_a_fixed_target_stays_one_number():
    candles = random_walk(50)
    got = family()(candles)["T1"]
    want = np.sign([c.close - c.open for c in candles])
    want[:3] = 0
    assert got.side.tolist() == want.tolist() and got.target_r == 2 and set(got.stop_distance[3:]) == {5}


def test_a_price_target_is_traded_as_a_distance_per_candle():
    candles = candles_from([2000, 2000, 2000, 2000, 2001, 2001, 2030, 2030])
    s = family(["T2"])(candles)["T2"]
    assert s.side[4] == 1 and s.target_r[4] == pytest.approx((2001.5 + 10 - 2001) / 5)
    engine = Engine(candles, BacktestInput(**make_input()))
    engine.check("T2", s)
    booked, _ = engine.book(s, 4, 5)
    assert booked[0].trade.exit_kind == "TP_HIT" and booked[0].trade.gross_r == pytest.approx(2.1)


def test_the_input_must_agree_with_the_text():
    with pytest.raises(ValueError, match="leaves after 6 candles, but the input holds for 5"):
        family(session=dict(max_hold_candles=5))
    with pytest.raises(ValueError, match="write them in the rule"):
        family(session=dict(excluded_hours_utc=[3]))
    with pytest.raises(ValueError, match="not in the rule book"):
        family(["T9"])


def test_the_gate_runs_english_rules_and_pins_their_text(tmp_path, monkeypatch):
    search = dict(rules_tried_total=2)
    got = walk_forward.run(random_walk(), family(["T1", "T2"], search=search), BacktestInput(**make_input(search=search)),
                           corpus_sha256="0" * 64, out_dir=tmp_path / "a", use_mlflow=False)
    assert got.evidence.candidate_rules == 2 and got.evidence.lookahead_checks > 0
    changed = tmp_path / "rules.txt"
    changed.write_text("another text", encoding="utf-8")
    monkeypatch.setattr(EnglishFamily, "sources", (changed, *EnglishFamily.sources[1:]))
    assert walk_forward._code_sha256(family()) != got.evidence.code_sha256


def test_a_word_that_looks_ahead_is_caught(tmp_path, monkeypatch):
    honest = EnglishFamily.frame

    def ahead(self, candles):
        f, at = honest(self, candles)
        return f.assign(close=f["close"].shift(-1).fillna(f["close"])), at
    monkeypatch.setattr(EnglishFamily, "frame", ahead)
    with pytest.raises(walk_forward.LookaheadError):
        walk_forward.run(random_walk(), family(), BacktestInput(**make_input()), corpus_sha256="0" * 64,
                         out_dir=tmp_path / "a", use_mlflow=False)


def test_a_target_that_looks_ahead_is_caught():
    candles = random_walk(300)

    def leaky(cs, names=None):
        n = len(cs)
        return {"R": Signals(np.ones(n, int), np.full(n, 5.0), np.linspace(1, 2, n))}      # moves when candles are cut
    with pytest.raises(walk_forward.LookaheadError):
        walk_forward.check_no_lookahead(leaky, candles, {i: ("R", leaky(candles)["R"]) for i in range(60, 200, 10)}, checks=6, seed=1)


def test_price_targets_are_part_of_what_is_counted_and_old_counts_do_not_move():
    inp, side = BacktestInput(**make_input()), np.array([0, 1, -1])
    mark = lambda target: walk_forward.rule_fingerprint(Signals(side, np.full(3, 5.0), target), inp)
    assert mark(2) == mark(2.0) and mark(2.0) != mark(np.array([1, 2.0, 3])) != mark(np.array([1, 2.0, 4]))
    assert mark(np.array([1, 2.0, 3])) == mark(np.array([9, 2.0, 3]))                      # no signal there, no matter


@pytest.mark.parametrize("target", [0.0, np.array([1, np.nan, 1.0]), np.array([1, -1.0, 1])])
def test_a_missing_or_wrong_sided_target_is_refused(target):
    with pytest.raises(ValueError, match="must be positive"):
        Engine(candles_from([1, 1, 1]), BacktestInput(**make_input())).check("R", Signals(np.array([0, 1, 0]), np.ones(3), target))


def test_the_command_line_takes_rules_by_name(tmp_path, monkeypatch):
    from research.honesty_gate import __main__ as cli
    from tradehlt_research import rule_count

    seen = {}
    monkeypatch.setattr(cli, "load_candles", lambda path, inp: (random_walk(20), "x.csv", "0" * 64))
    monkeypatch.setattr(rule_count, "claim", lambda *a, **k: None)

    def fake(candles, fam, inp, **k):
        seen["names"], seen["type"] = fam.names, type(fam)
        raise rule_count.RuleCountError("stop here")
    monkeypatch.setattr(walk_forward, "run", fake)
    given = make_input(session=dict(max_hold_candles=48), timeframe="M30")
    (tmp_path / "in.json").write_text(json.dumps(given), encoding="utf-8")
    assert cli.main(["run", str(tmp_path / "in.json"), "english:S2,N3", "x.csv", str(tmp_path / "out")]) == 2
    assert seen == {"names": ["S2", "N3"], "type": english_family.EnglishFamily}
