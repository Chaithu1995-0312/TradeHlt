"""Command line for the honesty gate.

    PYTHONPATH=src python -m research.honesty_gate run INPUT.json module:function CORPUS_M15.csv OUT_DIR
    PYTHONPATH=src python -m research.honesty_gate run INPUT.json english:RULE[,RULE] CORPUS_M15.csv OUT_DIR
    PYTHONPATH=src python -m research.honesty_gate check OUT_DIR/evidence.json
    PYTHONPATH=src python -m research.honesty_gate count

`english:` takes rules by name from configs/research/rules_in_english.txt (research.english_family).
`check` exits 1 unless the evidence passes. `run` exits 0 whenever the run itself worked: a rule that
fails is a result. It exits 2, before scoring anything, when rules_tried_total does not match the count.
`count` prints how many rules were tried on each set of candles.
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

from .contracts import BacktestInput, Evidence
from .gate import judge

ROOT = Path(__file__).resolve().parents[3]


def load_candles(path: Path, inp: BacktestInput) -> tuple[list, str, str]:
    """UTC candles from the repository's admitted loader, the file it really read and that file's hash.

    The loader may send a request to another file (every XAUUSD_M15* name goes to the registered one)."""
    from features.market_calendar import get_calendar
    from research.resample import resample
    from runtime.backtest_v2 import CandleLoader

    loader = CandleLoader(str(path), inp.instrument)
    candles = list(loader.stream())
    if inp.timeframe != "M15":
        candles = resample(candles, inp.timeframe, get_calendar(inp.calendar))
    for i, c in enumerate(candles):
        c.index = i
    return candles, loader.filepath, loader.corpus.sha256


def describe(ev: Evidence, verdict) -> str:
    lines = [f"{ev.input.strategy_id}: {verdict.status} ({verdict.evidence_kind})"]
    for f in ev.folds:
        score = "no trades" if f.oos_mean_r is None else f"{f.oos_mean_r:+.3f} R over {f.oos_trades}"
        before = "-" if f.is_mean_r is None else f"{f.is_mean_r:+.3f} R over {f.is_trades}"
        lines.append(f"  {f.test_from:%Y-%m-%d} to {f.test_to:%Y-%m-%d}: {score} (training {before}) {f.picked}")
    if ev.output is not None:
        o, s = ev.output, ev.output.significance
        even = "none, it loses even without slippage" if o.breakeven_slippage_bps is None else f"{o.breakeven_slippage_bps:.2f} bps"
        lines.append(f"  mean R {o.mean_r:+.3f} over {o.n_trades} trades, optimistic {o.optimistic_mean_r:+.3f} "
                     f"({o.ambiguous_bar_count} ties), break-even slippage {even}")
        if s.ci_low is not None:
            lines.append(f"  two-sided backtest interval {s.ci_low:+.3f} to {s.ci_high:+.3f}, t-test p {s.ttest_p:.3f}, "
                         f"Deflated Sharpe {s.deflated_sharpe:.2f} correcting for {s.rules_counted} rules")
    return "\n".join(lines + [f"  - {x}" for x in (*verdict.reasons, *verdict.warnings)])


def record(path: Path) -> str:
    """Add the run to the review log, whatever its verdict, so a failed run is not forgotten."""
    try:
        from tradehlt_research.review import gate_run
        return f"recorded as {gate_run(ROOT, path)['record_sha256'][:12]} in the review log"
    except (ImportError, OSError, ValueError) as exc:
        return f"NOT in the review log ({exc}); from the checkout run: python -m tradehlt_research gate-record --evidence {path}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m research.honesty_gate")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("input", type=Path)
    p.add_argument("family", help="module:function returning the rules' signals, or english:RULE[,RULE]")
    p.add_argument("corpus", type=Path)
    p.add_argument("out", type=Path, help="new or empty directory")
    p.add_argument("--extra-tries", metavar="WHAT", help="rules tried outside the gate that rules_tried_total includes")
    sub.add_parser("count")
    sub.add_parser("check").add_argument("evidence", type=Path)
    args = parser.parse_args(argv)

    # The rule count is not optional: without the review step's package nothing runs.
    from tradehlt_research import rule_count

    if args.command == "count":
        for t in rule_count.totals(ROOT):
            print(f"{t['data_set']}: {t['rules_tried_total']} rules tried, {t['before_counting']} of them before counting "
                  f"began. Not included: {t['not_included']}")
        return 0
    if args.command == "check":
        raw = args.evidence.read_bytes()
        ev = Evidence.model_validate_json(raw)
        verdict = rule_count.checked(ROOT, judge(ev), ev, raw)
        print(describe(ev, verdict))
        return 0 if verdict.status == "PASS" else 1

    from .walk_forward import run

    inp = BacktestInput.model_validate_json(args.input.read_text(encoding="utf-8"))
    module, _, name = args.family.partition(":")
    if module == "english":
        from research.english_family import EnglishFamily
        family = EnglishFamily(name.split(","), inp)
    else:
        family = getattr(importlib.import_module(module), name)
    candles, used, sha = load_candles(args.corpus, inp)
    print(f"{used}: {len(candles)} {inp.timeframe} candles, sha256 {sha[:12]}")
    def count(rules: list[str], code_sha256: str) -> None:
        rule_count.claim(ROOT, corpus_sha256=sha, input_id=inp.fingerprint, code_sha256=code_sha256,
                         declared=inp.search.rules_tried_total, rules=rules, extra_tries=args.extra_tries)

    try:
        result = run(candles, family, inp, corpus_sha256=sha, out_dir=args.out,
                     before_scoring=count)
    except rule_count.RuleCountError as exc:
        print(f"NOT RUN: {exc}", file=sys.stderr)
        return 2
    print(describe(result.evidence, result.verdict))
    print(f"  evidence: {result.path}   MLflow: {result.mlflow.status} {result.mlflow.reason}")
    print(f"  {record(result.path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
