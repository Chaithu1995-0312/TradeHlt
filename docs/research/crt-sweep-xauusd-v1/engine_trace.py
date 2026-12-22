"""Run TradeHlt's backtest on a synthetic corpus and record, per bar, the CRT guards that failed,
the state change, engine reason, range, ATR and any trade. Observation only (same hooks the
engine's own construction trace uses). Usage: hlt_cases.py <csv under TradeHlt/data> <out.jsonl>"""
import sys, json, logging
import data_ingestion.dataset_registry as dr
dr.load_bound_datasets = lambda **_: {}          # synthetic corpus: same isolation TradeHlt's tests use
from data_ingestion.clock_registry import declare_in_process
CSV, OUT = sys.argv[1], sys.argv[2]
declare_in_process(CSV, "mt5_icmarkets_xau", reason="synthetic trace corpus, MT5 server clock")
from runtime import backtest_v2 as bt
from runtime.crt_baseline_trace import CRTBaselineTraceHooks
from config_layer.production_config import PROD_VERSION
logging.basicConfig(level=logging.ERROR)

rows = []
class Rec:
    class cfg:
        record_resolver_engine = False
        schema_version = "observation-only"
    def __init__(self): self.hooks = CRTBaselineTraceHooks(); self.hooks.enabled = True
    def new_gate_hooks(self): return self.hooks
    def emit_warmup(self, *a, **k): pass
    def close(self): return {"rows": len(rows), "agreement_rate": None, "path": "(in-memory)"}
    def emit(self, *, bar_index, timestamp, engine_state_before, engine_state_after, engine_action,
             engine_reason, gate_hooks, engine, transitions, **_):
        st = engine.state; r = st.active_range
        fails = [f"{g.from_state}->{g.candidate_to_state}:{g.failure_reason or g.guard_name}"
                 for g in gate_hooks.guards if not g.result]
        rows.append({"i": bar_index, "utc": timestamp.isoformat()[5:16], "before": engine_state_before,
                     "after": engine_state_after, "action": engine_action, "reason": engine_reason,
                     "fails": fails, "h_ref": getattr(r, "h_ref", None), "l_ref": getattr(r, "l_ref", None),
                     "atr": round(st.atr_abs or 0, 3), "transitions": [t.get("reason") or t.get("to") for t in transitions]})
bt.BacktestRunner._build_construction_trace_emitter = lambda self, run_id: Rec()


# capture what the EngineRunner saw on each CRT trade (per-engine scores, fusion, decision)
import core.engine_runner as _er, core.decision_engine as _de
er_log = []
_orig_vote = _er.EngineRunner._compute_weighted_vote
def _vote(self, engine_results):
    er_log[-1:] = [dict(er_log[-1] if er_log and "engines" not in er_log[-1] else {}, **{"engines": {k: {kk: vv for kk, vv in (v or {}).items() if isinstance(vv, (int, float, str, bool))}
                               for k, v in engine_results.items()}})]
    return _orig_vote(self, engine_results)
_er.EngineRunner._compute_weighted_vote = _vote

from engines.scoring_engine import compute_scores as _cs
_orig_crt = _er.crt_compute
def _crt(trade_id, features, context):
    out = _orig_crt(trade_id, features, context)
    keys = ("body_ratio", "disp_strength", "atr_relative", "retest_depth", "candles_since_sweep", "sweep_detected", "double_sweep")
    f = {k: features.get(k) for k in keys}
    try:
        parts = _cs(body_ratio=float(f["body_ratio"]), move=float(f["disp_strength"]), atr=float(f["atr_relative"]),
                    retest_depth=float(f["retest_depth"]), candles_since_sweep=int(f["candles_since_sweep"]),
                    sweep_detected=bool(f["sweep_detected"]), double_sweep=bool(f["double_sweep"]),
                    score_weights=tuple(context["score_component_weights"]))
    except Exception as e:
        parts = {"error": str(e)}
    er_log.append({"crt_features": f, "crt_parts": parts, "weights": list(context["score_component_weights"])})
    return out
_er.crt_compute = _crt
_orig_eval = _de.DecisionEngine.evaluate
def _eval(self, score, p_win, feature_cluster_similarity, fusion, config):
    out = _orig_eval(self, score, p_win, feature_cluster_similarity, fusion, config)
    if er_log: er_log[-1].update(final_score=score, p_win=p_win, zone=feature_cluster_similarity, weak=fusion.get("weak_component"), decision=out)
    return out
_de.DecisionEngine.evaluate = _eval

crt_cfg = bt.load_prod_config_from_registry(PROD_VERSION, "XAUUSD")
cfg = bt.BacktestConfig.from_prod_config(instrument="XAUUSD", pip_size=bt.MultiInstrumentRunner.INSTRUMENT_PIP["XAUUSD"],
      crt_config=crt_cfg, scorer_mode=bt.DEFAULT_SCORER_MODE, allow_router_crt_config=False, strategy_id="")
assert bt._preflight_dataset(CSV, "XAUUSD", bt.bt_log), "preflight rejected"
loader = bt.CandleLoader(CSV, "XAUUSD")
candles = list(loader.stream())
runner = bt.BacktestRunner(cfg, csv_path=CSV)
out_dir = OUT.rsplit("/", 1)[0] + "/bt"
m = runner.run(iter(candles), len(candles), out_dir)
with open(OUT, "w") as f:
    for r in rows: f.write(json.dumps(r, default=str) + "\n")
json.dump(er_log, open(OUT.replace(".jsonl", "_engine_runner.json"), "w"), indent=1, default=str)
d = m.to_dict()
print(json.dumps({k: d.get(k) for k in ("total_candles", "total_setups", "approved_trades", "rejected_trades", "rejection_reasons", "funnel_counts", "total_pnl_rr_net")}, default=str))
