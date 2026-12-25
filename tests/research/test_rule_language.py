"""Rules in English: every sentence has one meaning, and anything unclear is refused with its line number."""
import numpy as np
import pandas as pd
import pytest

from research.rule_language import Book, RuleError, Word
from research import rule_words
from research.rule_words import RULES_PATH, Values, check_words, load_book, load_words

NAN = np.nan
WORDS = {
    "close": Word("price"), "last low": Word("price"), "roof": Word("price"), "floor": Word("price"),
    "atr absolute": Word("dollars"), "macd line": Word("dollars"), "rsi": Word("rsi"), "hour of day": Word("hour"),
    "up day": Word("flag"), "trend": Word("state", {"bullish": 1, "flat": 0, "bearish": -1}),
}
DATA = {
    "close": [100, 101, 102, 103, 104], "last low": [99, 99, 101.5, NAN, 100], "roof": [110, 110, 103, 110, 104],
    "floor": [90, 100, 101, 103, 95], "atr absolute": [2, 2, 2, 2, 2], "macd line": [-1, 0, .5, 1, 2],
    "rsi": [20, 30, 50, 70, NAN], "hour of day": [0, 3, 6, 7, 8], "up day": [1, 0, 1, 1, NAN],
    "trend": [1, 0, -1, 0, 0],
}
TAIL = """  Count: {count}
  Enter: open of the next candle
  Stop: 1 atr
  Target: 2 times the stop
  Leave after: 48 candles
"""


def ctx(name):
    return np.array(DATA[name], dtype=float)


def rule(buy, sell="up day is missing", count="every candle", head=""):
    lines = "\n".join("    " + line for line in buy.split("\n"))
    return f"{head}Rule T: test\n  Buy when all of:\n{lines}\n  Sell when all of:\n    {sell}\n" + TAIL.format(count=count)


def buys(condition, **kw):
    kw.setdefault("sell", "close is below floor minus 50 dollars")
    return (Book(rule(condition, **kw), WORDS).run("T", ctx).side == 1).astype(int).tolist()


def refused(text, says):
    with pytest.raises(RuleError, match=says) as err:
        Book(text, WORDS)
    assert str(err.value).startswith("line ")


@pytest.mark.parametrize("condition, want", [
    ("close is above last low", [1, 1, 1, 0, 1]),                       # missing is never true
    ("rsi is at most 30", [1, 1, 0, 0, 0]),
    ("rsi is less than 30", [1, 0, 0, 0, 0]),
    ("hour of day is between 0 and 6", [1, 1, 1, 0, 0]),                # both ends included
    ("hour of day is 3", [0, 1, 0, 0, 0]),
    ("roof is at least 3 atr above close", [1, 1, 0, 1, 0]),
    ("floor is at least 3 atr below close", [1, 0, 0, 0, 1]),
    ("roof is between 0 and 1 atr above close", [0, 0, 1, 0, 1]),
    ("close is within 0.5 atr of floor", [0, 1, 1, 1, 0]),
    ("macd line is above 0", [0, 0, 1, 1, 1]),
    ("macd line is above 0.5 dollars", [0, 0, 0, 1, 1]),
    ("trend is bullish", [1, 0, 0, 0, 0]),
    ("trend is not flat", [1, 0, 1, 0, 0]),
    ("the latest trend was bearish", [0, 0, 1, 1, 1]),
    ("up day is no", [0, 1, 0, 0, 0]),
    ("last low is missing", [0, 0, 0, 1, 0]),
    ("last low is known", [1, 1, 1, 0, 1]),
    ("close is above last low one candle ago", [0, 1, 1, 1, 0]),
    ("roof minus floor is at least 2 times (close minus floor)", [1, 1, 1, 1, 0]),
    ("any of:\n  trend is bullish\n  up day is no", [1, 1, 0, 0, 0]),
    ("none of:\n  trend is bullish\n  up day is no", [0, 0, 1, 1, 1]),
    ("one candle ago, all of:\n  trend is bullish", [0, 1, 0, 0, 0]),
])
def test_each_shape_has_one_meaning(condition, want):
    assert buys(condition) == want


def test_names_and_other_rules():
    head = ("Let next level be the nearest price above close out of roof, last low or floor\n"
            "Phrase calm means all of:\n  rsi is between 30 and 70\n")
    assert buys("calm\nnext level is at least 3 atr above close", head=head) == [0, 1, 0, 1, 0]
    text = rule("trend is bullish") + rule("rule T says buy").replace("Rule T:", "Rule U:")
    assert Book(text, WORDS).run("U", ctx).side.tolist() == [1, 0, 0, 0, -1]


def test_the_ways_of_counting():
    held = "close is above floor minus 50 dollars"
    assert buys(held) == [1, 1, 1, 1, 1]
    assert buys(held, count="first candle only") == [1, 0, 0, 0, 0]
    assert buys(held, count="not right after a signal") == [1, 0, 1, 0, 1]


def test_buy_and_sell_together_is_no_signal():
    side = Book(rule("rsi is at most 50", sell="rsi is at least 50"), WORDS).run("T", ctx).side
    assert side.tolist() == [1, 1, 0, -1, 0]


def test_stop_and_target():
    text = rule("up day is known").replace("  Target: 2 times the stop\n", "  Buy target: roof\n  Sell target: floor\n")
    got = Book(text, WORDS).run("T", ctx)
    assert got.side.tolist() == [1, 1, 1, 1, -1]
    assert got.stop_distance.tolist() == [2] * 5
    assert got.target_r.tolist() == [5, 4.5, .5, 3.5, 4.5]
    wrong_side = Book(text.replace("Buy target: roof", "Buy target: floor"), WORDS).run("T", ctx)
    assert wrong_side.side.tolist() == [0, 0, 0, 0, -1] and np.isnan(wrong_side.stop_distance[0])


@pytest.mark.parametrize("condition, says", [
    ("rsi is above 30 and trend is bullish", "one condition per line"),
    ("trend is bullish or up day is yes", "one condition per line"),
    ("macd line is above 0.5", "compares dollars with number; write the unit"),
    ("close is above macd line", "compares price with dollars"),
    ("close is above 2 atr", "compares price with dollars"),
    ("close plus roof is above floor", "mixes two kinds"),
    ("rsi is at least 1 atr above close", "between two prices"),
    ("clsoe is above floor", "unknown word 'clsoe'; did you mean 'close'"),
    ("roof distance atr is above 2", "plus and minus differ"),
    ("trend is strong", "'trend' can be bullish, flat, bearish"),
    ("rsi is high", "is a number"),
    ("trend is above 0", "yes/no word or a state"),
    ("close minus floor one candle ago is above 0", "follows a single word"),
    ("price looks good", "no sentence shape"),
    ("rule X9 says buy", "not written above"),
    ("any of:", "this list is empty"),
    ("close is above __import__('os')", "line"),
])
def test_unclear_sentences_are_refused(condition, says):
    refused(rule(condition), says)


@pytest.mark.parametrize("part", ["Count: every candle", "Enter: open of the next candle", "Stop: 1 atr",
                                  "Target: 2 times the stop", "Leave after: 48 candles"])
def test_a_missing_part_is_refused(part):
    refused(rule("up day is yes").replace(f"  {part}\n", ""), "does not say")


def test_other_refusals():
    good = rule("up day is yes")
    refused(good + good, "written twice")
    refused(good.replace("Stop: 1 atr", "Stop: floor"), "a stop is a distance")
    refused(good.replace("Stop: 1 atr", "Stop: 1 atr\n  Stop: 2 atr"), "written twice")
    refused(good.replace("open of the next", "close of the next"), "enter can only be")
    refused(good.replace("every candle", "sometimes"), "count can be")
    refused(good + "Let close be floor\n", "already has a meaning")
    refused("Maybe buy\n", "start with 'Rule'")


def test_every_word_is_the_registry_word_and_reads_its_own_column():
    assert check_words() == []


def test_the_rule_book_compiles():
    book = load_book()
    assert sorted(book.rules) == sorted(["G1", "E2", *(f"S{i}" for i in range(1, 18)), *(f"N{i}" for i in range(1, 10)),
                                         *(f"{r}b" for r in ("S1", "S3", "S10", "N1", "N3", "N6", "N7", "N9"))])


# ── older words ──────────────────────────────────────────────────────────────────────────────────

OLDER = {**WORDS, "break": Word("state", {"up": 1, "none": 0}, newer="break event"),
         "break event": Word("state", {"up": 1, "none": 0})}


def old_refused(text):
    with pytest.raises(RuleError, match="'break' is the older formula.*'break event'"):
        Book(text, OLDER)
    Book(text, OLDER, past_rules=["T", "U"])          # a rule that repeats a past result keeps its word


def test_a_new_rule_cannot_use_an_older_word_even_indirectly():
    Book(rule("break event is up"), OLDER)
    old_refused(rule("break is up"))
    old_refused(rule("the latest break was up"))
    old_refused(rule("calm", head="Phrase calm means all of:\n  break is up\n"))
    quoting = rule("break is up") + rule("rule T says buy").replace("Rule T:", "Rule U:")
    old_refused(quoting)
    with pytest.raises(RuleError, match="older formula"):
        Book(quoting, OLDER, past_rules=["T"])


def test_older_words_follow_the_owner_policy_and_only_the_known_rules_use_them():
    policy = (rule_words.ROOT / "docs/governance/FM_CANONICAL_WORD_POLICY.md").read_text(encoding="utf-8")
    table = rule_words.word_table()
    pairs = {(e["fm"], table[e["newer"]]["fm"]) for e in table.values() if "newer" in e}
    for old, new in [("FM-055", "FM-304"), ("FM-056", "FM-305"), ("FM-057", "FM-308"), ("FM-083", "FM-309"),
                     ("FM-123", "FM-314")]:
        assert (old, new) in pairs and old in policy and new in policy
    assert {("FM-058", "FM-090"), ("FM-059", "FM-091"), ("FM-060", "FM-092"), ("FM-065", "FM-093")} <= pairs
    assert rule_words._table()["past_rules"] == ["N6", "N7", "S1b", "S3b", "S10b", "N7b", "N9b"]
    text = RULES_PATH.read_text(encoding="utf-8")
    for name in rule_words._table()["past_rules"]:     # none is on the list without need
        others = [r for r in rule_words._table()["past_rules"] if r != name]
        with pytest.raises(RuleError, match="older formula"):
            Book(text, load_words(), past_rules=others)


def test_stricter_words_read_the_strict_formulas():
    close = [10, 12, 12.5, 11.2, 11, 10, 9, 8.0]
    frame = pd.DataFrame({
        "close": close, "high": [10, 12.5, 13, 12, 11.2, 10, 9, 8], "low": [10, 11.5, 12, 10.95, 10.8, 10, 9, 8],
        "atr_14_raw": 1.0, "swing_high": [1] + [0] * 7, "swing_low": [1] + [0] * 7, "last_swing_high_price": 11.0,
        "last_swing_low_price": 9.0, "higher_high": 0.0, "lower_low": 0.0})
    v = Values(frame, instrument="XAUUSD", timeframe="M30")
    assert v("level break first close").tolist() == [0, 1, 0, 0, 0, 0, 0, -1]      # the level at 11 breaks once
    assert v("break of structure first close").tolist() == [0] * 8                 # nothing went that way before
    assert v("level retest touch").tolist() == [0, 0, 0, 1, 0, 0, 0, 0]     # after a whole candle away
    assert v("sweep beyond noise of a high").sum() == 0
