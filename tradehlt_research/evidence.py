"""Read isolated discovery results or a user-selected historical TradeJournal CSV."""
import csv
import hashlib
import io
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from pathlib import Path

FIELDS = ("direction", "session", "day_of_week")
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _./+-]{0,47}")
HEX = re.compile(r"[0-9a-f]{64}")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def parse(text):
    def reject(token):
        raise ValueError(f"Invalid JSON number {token}")
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject)


@dataclass(frozen=True)
class Sample:
    source: dict
    rows: list
    groups: dict

    def options(self, used):
        for field, counts in self.groups.items():
            for left, right in combinations(sorted(counts), 2):
                pair = [field, left, right]
                if pair not in used:
                    yield pair


def read_sample(path, expected_sha=None):
    path = Path(path)
    raw = path.read_bytes()
    if expected_sha is not None and digest(raw) != expected_sha:
        raise ValueError("Evidence bytes differ from reviewed source; no parsing performed")
    text = raw.decode("utf-8-sig")
    source = {"file": path.name, "sha256": digest(raw)}
    if path.suffix.lower() == ".csv":
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("Missing or duplicate CSV columns")
        rows = list(reader)
        source["kind"] = "explicit_discovery_csv"
    else:
        report = parse(text)
        if not isinstance(report, dict) or report.get("status") != "COMPLETED":
            raise ValueError("Expected COMPLETED research report")
        selection = report["selection"]
        if selection["method"] != "account_backtest" or report.get("validation") != "EXPLORATORY_NOT_HOLDOUT" or report.get("economic_claims_allowed", False) is not False:
            raise ValueError("Expected consistent account_backtest discovery validation markers")
        key = report["execution_id"]
        if not HEX.fullmatch(key) or (HEX.fullmatch(path.parent.name) and path.parent.name != key):
            raise ValueError("Invalid or mismatched execution ID")
        rows = report["trades"]
        count = report["statistics"]["trades"]
        if not isinstance(rows, list) or type(count) is not int or count != len(rows):
            raise ValueError("Inconsistent report trade count")
        source.update(kind="account_backtest", execution_id=key, instrument=selection["instrument"])
    if not rows:
        raise ValueError("No completed trades available")
    clean, ids = [], set()
    for i, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or None in row
                or str(row.get("carry_status", "")).strip().upper() == "UNMEASURED"):
            raise ValueError(f"Malformed trade or incomplete carry at row {i}")
        instrument = row.get("instrument", source.get("instrument"))
        if not isinstance(instrument, str) or not LABEL.fullmatch(instrument) or (
                instrument != source.setdefault("instrument", instrument)):
            raise ValueError("Missing or mixed instrument")
        tid = row["trade_id"]
        if not isinstance(tid, str) or not tid.strip() or tid in ids:
            raise ValueError(f"Missing or repeated trade ID at row {i}")
        ids.add(tid)
        raw_r = row["pnl_rr_net"]
        if isinstance(raw_r, bool) or not math.isfinite(float(raw_r)):
            raise ValueError(f"Invalid net R at row {i}")
        value = Decimal(str(raw_r))
        if not value.is_finite() or abs(value.as_tuple().exponent) > 500:
            raise ValueError("Invalid net R precision")
        labels = {}
        for field in FIELDS:
            val = row.get(field)
            if val is not None and str(val).strip().upper() not in ("", "UNKNOWN", "N/A", "NONE", "NULL"):
                label = str(val).strip().upper()
                if not LABEL.fullmatch(label):
                    raise ValueError(f"Unsupported {field} label at row {i}")
                labels[field] = label
        clean.append((tid, labels, value))
    groups = {}
    for field in FIELDS:
        counts = Counter(labels.get(field) for _, labels, _ in clean)
        if None not in counts and 2 <= len(counts) <= 16:
            groups[field] = dict(sorted(counts.items()))
    if not groups:
        raise ValueError("Need at least two groups in direction, session or day_of_week")
    source["trades"] = len(clean)
    return Sample(source, clean, groups)


def measure(sample, pair, prediction, minimum):
    """Exact arithmetic over recorded net R. No pricing, signal or execution model."""
    field, left, right = pair
    def group(name):
        values = [Fraction(v) for _, labels, v in sample.rows if labels[field] == name]
        mean = sum(values) / len(values)
        return mean, {"n": len(values), "mean_net_r": float(mean)}
    a, a_stats = group(left)
    b, b_stats = group(right)
    delta = a - b
    observed = "higher" if delta > 0 else "lower" if delta < 0 else "equal"
    enough = min(a_stats["n"], b_stats["n"]) >= minimum
    return {"left": a_stats, "right": b_stats, "left_minus_right_r": float(delta),
            "observed": observed, "outcome": "insufficient_sample" if not enough else
            "direction_matched" if observed == prediction else "direction_not_matched",
            "scope": "Descriptive discovery only. No causal, significance or validation claim."}
