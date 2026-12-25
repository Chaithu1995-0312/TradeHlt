"""Trading rules written in English that run (owner 2026-12-24: "English as code").

A rule book is a text file. Every sentence has one fixed shape and one meaning, and anything else is refused
with its line number. Words come from ``configs/research/rule_words.yaml``, which ties each one to an FM id, a kind
and one column or function. Sums are parsed by ``llm_research.safe_expr``; nothing is ever passed to eval.
Grammar and examples: docs/research/english-rules.md. Rules: configs/research/rules_in_english.txt.

Laws of the language (the same for every rule, so no rule repeats them):
  * finished candles only; a comparison with a missing value is false;
  * a candle on which buy and sell are both true gives no signal;
  * a signal whose stop or target is not on its own side of the close is dropped.
Research only: nothing here places an order, and a rule that compiles is not evidence of an edge.
"""
from __future__ import annotations

import ast
import difflib
import re
from dataclasses import dataclass

import numpy as np

from llm_research import safe_expr

LEVEL, DOLLARS, BARE = "price", "dollars", "number"
#: Kinds a plain number may be compared with. A price or a dollar amount needs its unit written.
NUMERIC = {BARE, "atr", "share", "score", "rsi", "candles", "hour", "minutes", "ratio"}
COUNTED = {"candles", "hour", "minutes"}
KINDS = NUMERIC | {LEVEL, DOLLARS, "flag", "state"}
COUNT = ("every candle", "first candle only", "not right after a signal")
FIELDS = ("buy", "sell", "count", "enter", "stop", "target", "leave after")
_COMPARE = {"above": np.greater, "more than": np.greater, "below": np.less, "less than": np.less,
            "at least": np.greater_equal, "at most": np.less_equal}
_MATHS = {"plus": "+", "minus": "-", "times": "*", "divided by": "/"}
_BLOCK = re.compile(r"(one candle ago, )?(all|any|none) of:$")
_NUM = r"-?\d+(?:\.\d+)?"


class RuleError(ValueError):
    """A sentence the language does not accept. The message names the line."""

    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}")


@dataclass(frozen=True)
class Word:
    kind: str
    states: dict | None = None         # state name -> value
    newer: str | None = None           # set on an older word: the standard word for the same thing


@dataclass(frozen=True)
class Signals:
    side: np.ndarray                   # +1 buy, -1 sell, 0 nothing
    stop_distance: np.ndarray          # price units
    target_r: np.ndarray               # target distance / stop distance


def _lag(values):
    values = np.asarray(values)
    first = False if values.dtype == bool else np.nan
    return np.concatenate([[first], values[:-1]]) if len(values) else values


def _id(name):
    return "w_" + re.sub(r"\W", "_", name)


class Book:
    """A compiled rule book. ``rules`` maps a rule name to its parts; ``run`` gives its signals.

    ``past_rules`` repeat an old result: only they may use a word that has a ``newer`` one."""

    def __init__(self, text: str, words: dict[str, Word], past_rules=()):
        for name, word in words.items():
            if word.kind not in KINDS or (word.kind == "state") != bool(word.states):
                raise ValueError(f"word {name!r}: bad kind {word.kind!r} or states")
        self.words, self.lets, self.phrases, self.rules, self.titles = dict(words), {}, {}, {}, {}
        self._older = {name: name for name, word in words.items() if word.newer}      # name -> the older word in it
        lines = [(i, len(raw) - len(raw.lstrip()), re.sub(r"\s+", " ", raw.strip()).replace("−", "-"))
                 for i, raw in enumerate(text.splitlines(), 1) if raw.strip() and not raw.lstrip().startswith("#")]
        at = 0
        while at < len(lines):
            no, indent, line = lines[at]
            end = at + 1
            while end < len(lines) and lines[end][1] > 0:
                end += 1
            body, low = lines[at + 1:end], line.lower()
            if indent:
                raise RuleError(no, "this line belongs to nothing above it")
            if m := re.fullmatch(r"let (.+?) be (.+)", low):
                self._let(no, m[1], m[2], body)
            elif m := re.fullmatch(r"phrase (.+?) means (all|any|none) of:", low):
                self._new_name(no, m[1])
                self.phrases[m[1]] = self._block(no, m[2], False, body)
            elif m := re.fullmatch(r"Rule (\w+): (.+)", line):
                if m[1] in self.rules:
                    raise RuleError(no, f"rule {m[1]} is written twice")
                self.rules[m[1]], self.titles[m[1]] = self._rule(no, m[1], body), m[2]
            else:
                raise RuleError(no, f"start with 'Rule', 'Let' or 'Phrase', not {line!r}")
            name = m[1] if low.startswith("rule ") else m[1].lower()
            if found := self._older_word(lines[at:end], skip=name):
                if name in self.rules and name not in past_rules:
                    raise RuleError(found[0], f"{found[1]!r} is the older formula and only repeats past results; "
                                              f"a new rule says {self.words[found[1]].newer!r}")
                self._older[f"rule {name.lower()} says" if name in self.rules else name] = found[1]
            at = end

    # ── names ────────────────────────────────────────────────────────────────────────────────────

    def _older_word(self, lines, skip):
        """(line, word) of the first older word used, also through a shared name or a quoted rule."""
        names = [n for n in (*self.words, *self.lets, *self.phrases, *self._older) if n != skip]
        find = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?!\w)")
        used = ((no, self._older.get(m[0])) for no, _, line in lines for m in find.finditer(line.lower()))
        return next((x for x in used if x[1]), None)

    def _new_name(self, no, name):
        if name in self.words or name in self.lets or name in self.phrases:
            raise RuleError(no, f"{name!r} already has a meaning")

    def _let(self, no, name, meaning, body):
        self._new_name(no, name)
        if body:
            raise RuleError(no, "a 'Let' is one line")
        if m := re.fullmatch(r"the nearest price (above|below) close out of (.+)", meaning):
            parts = [self._value(no, p) for p in re.split(r", | or ", m[2])]
            if any(kind != LEVEL for kind, _ in parts):
                raise RuleError(no, "the nearest price can only be chosen out of prices")
            up = m[1] == "above"
            close = self._value(no, "close")[1]

            def nearest(ctx):
                c, best = close(ctx), None
                for _, get in parts:
                    v = get(ctx)
                    v = np.where((v > c) if up else (v < c), v, np.nan)
                    best = v if best is None else (np.fmin if up else np.fmax)(best, v)
                return best
            self.lets[name] = (LEVEL, nearest)
        else:
            self.lets[name] = self._value(no, meaning)

    # ── values: sums of words, with kinds checked ────────────────────────────────────────────────

    def _value(self, no, text):
        text = text.strip()
        if text.endswith(" one candle ago"):
            text = text[:-len(" one candle ago")]
            if text not in self.words and text not in self.lets:
                raise RuleError(no, "'one candle ago' follows a single word, so that it is clear what it belongs to")
            kind, get = self._value(no, text)
            return kind, lambda ctx: _lag(get(ctx))
        kinds, gets = {}, {}

        def named(m):
            name = m[0]
            key = _id(name)
            if name in self.lets:
                kinds[key], gets[key] = self.lets[name]
            else:
                kinds[key], gets[key] = self.words[name].kind, lambda ctx, name=name: ctx(name)
            return key
        names = sorted([*self.words, *self.lets], key=len, reverse=True)
        source = re.sub(rf"({_NUM}) atr\b(?! absolute)", r"(\1 * atr absolute)", text)
        source = re.sub(rf"({_NUM}) dollars?\b", r"(\1 * one_dollar)", source)
        source = re.sub(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)", named, source)
        for word, sign in _MATHS.items():
            source = re.sub(rf"\b{word}\b", sign, source)
        kinds["one_dollar"], gets["one_dollar"] = DOLLARS, lambda ctx: 1.0
        unknown = [w for w in re.findall(r"[a-z_]\w*(?: [a-z_]\w*)*", source) if w not in kinds]
        if unknown:
            raise RuleError(no, self._unknown(unknown[0]))
        try:
            tree = safe_expr.parse(source, kinds, kind="formula").body
        except safe_expr.ExprError as exc:
            raise RuleError(no, f"cannot read the sum {text!r} ({exc})") from None
        kind = self._kind(no, tree, kinds, text)
        return kind, lambda ctx: _walk(tree, {k: gets[k](ctx) for k in kinds if k in source})

    def _unknown(self, text):
        if "distance" in text:
            return (f"{text!r} is not used in rules, because its plus and minus differ from word to word: "
                    "write '<price> is at least 2 atr above close' instead")
        near = difflib.get_close_matches(text, [*self.words, *self.lets, *self.phrases], n=1, cutoff=0.6)
        return f"unknown word {text!r}" + (f"; did you mean {near[0]!r}?" if near else "")

    def _kind(self, no, node, kinds, text):
        if isinstance(node, ast.Constant):
            return BARE
        if isinstance(node, ast.Name):
            kind = kinds[node.id]
            if kind in ("flag", "state"):
                raise RuleError(no, f"{text!r}: a yes/no word or a state cannot be used in a sum")
            return kind
        if isinstance(node, ast.UnaryOp):
            return self._kind(no, node.operand, kinds, text)
        a, b = (self._kind(no, side, kinds, text) for side in (node.left, node.right))
        if isinstance(node.op, (ast.Add, ast.Sub)):
            if a == b == LEVEL and isinstance(node.op, ast.Sub):
                return DOLLARS
            if a == b != LEVEL:
                return a
            if (a, b) == (LEVEL, DOLLARS):
                return LEVEL
            if BARE in (a, b) and {a, b} <= NUMERIC:
                return a if b == BARE else b
        elif isinstance(node.op, ast.Mult):
            if BARE in (a, b):
                other = a if b == BARE else b
                return DOLLARS if other == LEVEL else other
        elif isinstance(node.op, ast.Div):
            if b == BARE:
                return DOLLARS if a == LEVEL else a
            if a == b != LEVEL:
                return BARE
        return self._mix(no, text, a, b)

    @staticmethod
    def _mix(no, text, a, b):
        raise RuleError(no, f"{text!r} mixes two kinds that do not fit: {a} and {b}")

    def _same_kind(self, no, text, a, b, zero=False):
        fits = a == b or (BARE in (a, b) and {a, b} <= NUMERIC) or (zero and DOLLARS in (a, b))
        if not fits:
            hint = "; write the unit, such as '0.5 dollars' or '0.5 atr'" if BARE in (a, b) else ""
            raise RuleError(no, f"{text!r} compares {a} with {b}{hint}")

    # ── conditions ───────────────────────────────────────────────────────────────────────────────

    def _condition(self, no, text):
        text = text.lower()
        if text in self.phrases:
            return self.phrases[text]
        if m := re.fullmatch(r"rule (\w+) says (buy|sell)", text):
            rule = next((r for r in self.rules if r.lower() == m[1]), None)
            if rule is None:
                raise RuleError(no, f"rule {m[1].upper()} is not written above this line")
            want = 1 if m[2] == "buy" else -1
            return lambda ctx: self.run(rule, ctx).side == want
        if re.search(r"\bor\b", text) or re.search(r"\band\b", re.sub(r"is between \S.*? and ", "", text)):
            raise RuleError(no, "one condition per line: use an 'all of:' or 'any of:' list for 'and' and 'or'")
        if m := re.fullmatch(r"(.+) is (known|missing)", text):
            _, get = self._any_value(no, m[1])
            return lambda ctx: np.isnan(get(ctx)) == (m[2] == "missing")
        if m := re.fullmatch(rf"(.+) is (at least|at most|more than|less than) ({_NUM}) atr (above|below) (.+)", text):
            gap = self._gap(no, text, m[1], m[4], m[5])
            return lambda ctx: _COMPARE[m[2]](gap(ctx), float(m[3]))
        if m := re.fullmatch(rf"(.+) is between ({_NUM}) and ({_NUM}) atr (above|below) (.+)", text):
            gap = self._gap(no, text, m[1], m[4], m[5])
            return lambda ctx: (gap(ctx) >= float(m[2])) & (gap(ctx) <= float(m[3]))
        if m := re.fullmatch(rf"(.+) is within ({_NUM}) atr of (.+)", text):
            gap = self._gap(no, text, m[1], "above", m[3])
            return lambda ctx: np.abs(gap(ctx)) <= float(m[2])
        if m := re.fullmatch(r"(.+) is between (.+) and (.+)", text):
            (a, get), (b, low), (c, high) = (self._value(no, m[i]) for i in (1, 2, 3))
            self._same_kind(no, text, a, b, m[2] == "0")
            self._same_kind(no, text, a, c, m[3] == "0")
            return lambda ctx: (get(ctx) >= low(ctx)) & (get(ctx) <= high(ctx))
        if m := re.fullmatch(r"(.+) is (at least|at most|more than|less than|above|below) (.+)", text):
            (a, left), (b, right) = self._value(no, m[1]), self._value(no, m[3])
            self._same_kind(no, text, a, b, m[3] == "0")
            return lambda ctx: _COMPARE[m[2]](left(ctx), right(ctx))
        if m := re.fullmatch(r"the latest (.+) was (.+)", text):
            value = self._state(no, m[1], m[2])
            if value == 0:
                raise RuleError(no, "'the latest' looks for the last time something happened, so name what happened")

            def latest(ctx):
                v = ctx(m[1])
                at = np.maximum.accumulate(np.where(np.nan_to_num(v) != 0, np.arange(len(v)), -1))
                return np.where(at >= 0, v[at], 0) == value
            return latest
        if m := re.fullmatch(r"(.+?) is (not )?(.+)", text):
            word = self.words.get(m[1])
            if word and word.kind in COUNTED and re.fullmatch(_NUM, m[3]) and not m[2]:
                return lambda ctx: ctx(m[1]) == float(m[3])
            value = self._state(no, m[1], m[3])
            if m[2]:
                return lambda ctx: (ctx(m[1]) != value) & ~np.isnan(ctx(m[1]))
            return lambda ctx: ctx(m[1]) == value
        raise RuleError(no, f"no sentence shape fits {text!r}")

    def _any_value(self, no, text):
        if text in self.words:
            return self.words[text].kind, lambda ctx: ctx(text)
        return self._value(no, text)

    def _gap(self, no, text, level, side, base):
        (a, left), (b, right) = self._value(no, level), self._value(no, base)
        if (a, b) != (LEVEL, LEVEL):
            raise RuleError(no, f"{text!r}: 'atr above', 'atr below' and 'within' measure between two prices, not {a} and {b}")
        sign = 1 if side == "above" else -1
        return lambda ctx: sign * (left(ctx) - right(ctx)) / ctx("atr absolute")

    def _state(self, no, name, state):
        word = self.words.get(name)
        if word is None:
            raise RuleError(no, self._unknown(name))
        states = {"yes": 1, "no": 0} if word.kind == "flag" else word.states
        if not states:
            raise RuleError(no, f"{name!r} is a number: say 'is above', 'is below', 'is at least' or 'is at most'")
        if state not in states:
            raise RuleError(no, f"{name!r} can be {', '.join(states)}, not {state!r}")
        return states[state]

    # ── lists and rules ──────────────────────────────────────────────────────────────────────────

    def _block(self, no, how, ago, body):
        if not body:
            raise RuleError(no, "this list is empty")
        step, parts, at = body[0][1], [], 0
        while at < len(body):
            line, indent, text = body[at]
            if indent != step:
                raise RuleError(line, "the lines of one list must start at the same column")
            end = at + 1
            while end < len(body) and body[end][1] > step:
                end += 1
            if m := _BLOCK.fullmatch(text.lower()):
                parts.append(self._block(line, m[2], bool(m[1]), body[at + 1:end]))
            elif end > at + 1:
                raise RuleError(body[at + 1][0], "only 'all of:', 'any of:' or 'none of:' can have lines under it")
            else:
                parts.append(self._condition(line, text))
            at = end

        def test(ctx):
            rows = np.vstack([p(ctx) for p in parts])
            out = rows.all(0) if how == "all" else rows.any(0) if how == "any" else ~rows.any(0)
            return _lag(out).astype(bool) if ago else out
        return test

    def _rule(self, no, name, body):
        if not body:
            raise RuleError(no, f"rule {name} is empty")
        step, fields, at = body[0][1], {}, 0
        while at < len(body):
            line, indent, text = body[at]
            end = at + 1
            while end < len(body) and body[end][1] > step:
                end += 1
            low = text.lower()
            if indent != step:
                raise RuleError(line, "the parts of a rule must start at the same column")
            if m := re.fullmatch(r"(buy|sell) when (all|any) of:", low):
                key, value = m[1], self._block(line, m[2], False, body[at + 1:end])
            elif (m := re.fullmatch(r"((?:buy |sell )?(?:stop|target)|count|enter|leave after): (.+)", low)) and end == at + 1:
                key, value = m[1], self._part(line, m[1], m[2])
            else:
                raise RuleError(line, f"a rule has no part {text!r}")
            if key in fields:
                raise RuleError(line, f"{key!r} is written twice")
            fields[key] = value
            at = end
        for part in ("stop", "target"):
            if part in fields:
                if f"buy {part}" in fields or f"sell {part}" in fields:
                    raise RuleError(no, f"rule {name}: write one {part}, or one for buy and one for sell")
                fields[f"buy {part}"] = fields[f"sell {part}"] = fields[part]
            elif f"buy {part}" in fields and f"sell {part}" in fields:
                fields[part] = None
        missing = [f for f in FIELDS if f not in fields]
        if missing:
            raise RuleError(no, f"rule {name} does not say: {', '.join(missing)}")
        return fields

    def _part(self, no, key, text):
        if key == "count":
            if text not in COUNT:
                raise RuleError(no, f"count can be: {'; '.join(COUNT)}")
            return text
        if key == "enter":
            if text != "open of the next candle":
                raise RuleError(no, "enter can only be: open of the next candle")
            return text
        if key == "leave after":
            if not (m := re.fullmatch(r"(\d+) candles", text)):
                raise RuleError(no, "say 'leave after: 48 candles'")
            return int(m[1])
        if key.endswith("target") and (m := re.fullmatch(rf"({_NUM}) times the stop", text)):
            return "times", float(m[1])
        kind, get = self._value(no, text)
        want = DOLLARS if key.endswith("stop") else LEVEL
        if kind != want or (want == LEVEL and key == "target"):
            raise RuleError(no, "a stop is a distance, such as '1 atr'" if want == DOLLARS else
                            "a target is '2 times the stop', or a price given for buy and for sell")
        return "value", get

    def run(self, name, ctx) -> Signals:
        """Signals of one rule. ``ctx(word)`` returns that word's values, one per candle."""
        rule, close = self.rules[name], ctx("close")
        buy, sell = rule["buy"](ctx), rule["sell"](ctx)
        side = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0))
        if rule["count"] == "first candle only":
            side = np.where(side == np.nan_to_num(_lag(side.astype(float))), 0, side)
        elif rule["count"] == "not right after a signal":
            for i in range(1, len(side)):
                if side[i - 1]:
                    side[i] = 0
        both = lambda part, turn: np.where(side >= 0, turn(rule[f"buy {part}"], 1), turn(rule[f"sell {part}"], -1))
        stop = both("stop", lambda part, sign: np.broadcast_to(part[1](ctx), close.shape))
        with np.errstate(all="ignore"):
            target = both("target", lambda part, sign: np.full(close.shape, part[1]) if part[0] == "times"
                          else sign * (part[1](ctx) - close) / stop)
        side = np.where((stop > 0) & (target > 0), side, 0).astype(np.int8)
        return Signals(side, np.where(side != 0, stop, np.nan), np.where(side != 0, target, np.nan))


def _walk(node, values):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.UnaryOp):
        v = _walk(node.operand, values)
        return -v if isinstance(node.op, ast.USub) else v
    with np.errstate(all="ignore"):
        return safe_expr._BIN[type(node.op)](_walk(node.left, values), _walk(node.right, values))
