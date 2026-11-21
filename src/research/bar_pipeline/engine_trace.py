"""engine_trace.py — run the CRT engine once over a corpus so its own per-bar state exists.

`build_bar_matrix` takes `engine_state_after` from the L3 rows of a layer-trace run and
never mints it (CH-oracle-join-spine). For a corpus that has never been backtested there is
no such run, so this stage makes one: a plain `BacktestRunner` pass with the registry
version's own `layer_trace` section. It returns the run's `lt_id` and trace path; the
trade ledger it also writes is a by-product, not a pipeline output.

Mirrors `research.adapters.spine_signal_source` (config built from the registry with
`allow_router_crt_config=False`, so a missing instrument identity raises instead of
falling back to a router default — F-057).
"""
from __future__ import annotations

import logging
from pathlib import Path

from research.bar_pipeline.config_scope import registry_version


def run_engine_trace(csv_path: Path, *, instrument: str, version: str | None,
                     out_dir: Path) -> dict:
    """Backtest `csv_path` under `version`; return {lt_id, layer_trace_path, out_dir}."""
    import config_layer.production_config as _pc
    import runtime.backtest_v2 as _bt
    from runtime.layer_trace import LayerTraceConfig

    out_dir.mkdir(parents=True, exist_ok=True)
    crt_log = logging.getLogger("CRT")
    crt_prev = crt_log.level
    crt_log.setLevel(logging.ERROR)
    trace_dir = (out_dir / "layer_trace").resolve()
    try:
        with registry_version(version) as resolved, \
                _pc.config_overrides(resolved, {"layer_trace.output_dir": str(trace_dir)}):
            # The trace is written under THIS run's folder, never the shared
            # results/layer_trace/<SYM>_layer_trace.jsonl (concurrent runs corrupted it, 2026-11-21).
            lt_cfg = LayerTraceConfig.from_prod_config()
            if lt_cfg is None:
                raise RuntimeError(
                    f"engine_trace: layer_trace is disabled in {resolved}; the engine's "
                    "per-bar state cannot be recorded")
            crt_cfg = _pc.load_prod_config_from_registry(resolved, instrument)
            cfg = _bt.BacktestConfig.from_prod_config(
                instrument=instrument,
                pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
                crt_config=crt_cfg,
                scorer_mode="calibrated",
                allow_router_crt_config=False,
                strategy_id="",
            )
            loader = _bt.CandleLoader(str(csv_path), instrument)
            runner = _bt.BacktestRunner(cfg, csv_path=str(csv_path))
            runner.run(loader.stream(), loader.count(), str(out_dir))
            emitter = getattr(runner, "_layer_trace", None)
            if emitter is None:
                raise RuntimeError("engine_trace: the backtest ran without a layer-trace emitter")
            return {
                "lt_id": emitter.run_id,
                "layer_trace_path": emitter.path,
                "registry_version": resolved,
                "out_dir": out_dir,
            }
    finally:
        crt_log.setLevel(crt_prev)
