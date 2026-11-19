"""BacktestRunner on a study source: a 3-month historical window, or synthetic bars in tests.

`BacktestRunner` and `CandleLoader` read a corpus FILE. A study source is a window of one, so
the window is cut with the one window authority, `data_ingestion.corpus_window.derive_window`
(the rule the dashboard Backtest Lab and `backtest_v2 --start/--end` use): the start is pulled
back by `cfg.warmup_candles`, aligned to the HTF grid when `htf_clock_basis == "count"`, and the
rows are written in the parent's source representation with a `.parent.json` sidecar, so the
window inherits the parent's reviewed clock (corpus clock contract §13). The file is written into
the run folder (`inputs/`) and recorded as an artifact.

Synthetic bars (tests only, see sources.load_source) are written to `inputs/` as CSV; inside
pytest that folder is under the clock-declared tmp tree. Outside it the clock gate refuses the
file, which is the point.

    from research.study.backtest import run_backtest
    def body(run, data, args):
        cfg = BacktestConfig.from_prod_config(instrument=..., pip_size=..., ...)
        metrics, runner, window = run_backtest(run, data, cfg, config_version=PROD_VERSION)
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from research.study.envelope import StudyRun
from research.study.sources import StudyData, StudySourceError

INPUTS_DIR = "inputs"
BACKTEST_DIR = "backtest"


def _register(run: StudyRun, path: Path) -> None:
    run.path(path.resolve().relative_to(run.dir.resolve()).as_posix())


def backtest_window(run: StudyRun, data: StudyData, cfg: Any) -> dict:
    """Write the corpus file BacktestRunner reads for `data`; return what was written.

    `cfg` is the run's BacktestConfig: its warmup / HTF fields decide the lead-in, so the window
    always matches the runner that consumes it."""
    out_dir = run.dir / INPUTS_DIR
    kind = data.identity.get("kind")
    if kind == "CORPUS":
        from data_ingestion.corpus_store import load
        from data_ingestion.corpus_window import WindowError, derive_window

        parent = load(data.identity["path"], data.instrument, data.timeframe, sequence_check=False)
        win = data.identity["window"]
        try:
            cut = derive_window(
                parent, data.instrument, datetime.fromisoformat(win["start"]), datetime.fromisoformat(win["end"]),
                warmup_bars=int(cfg.warmup_candles), htf_bars=int(cfg.htf_candles_per_range),
                htf_clock_basis=str(cfg.htf_clock_basis), out_dir=out_dir,
                selection_rule=(f"study {run.spec.study_id} source {data.identity['spec']}; start pulled back "
                                f"{cfg.warmup_candles} warmup bars (htf_clock_basis={cfg.htf_clock_basis})"),
            )
        except WindowError as exc:
            raise StudySourceError(str(exc)) from exc
        path = Path(cut["path"])
        _register(run, path)
        _register(run, path.with_suffix(".parent.json"))
        return {"kind": "CORPUS", "path": str(path), "sha256": cut["sha256"], "rows": cut["rows"],
                "warmup_bars": cut["warmup_bars"], "first_utc": cut["first_utc"], "last_utc": cut["last_utc"],
                "parent_sha256": parent.sha256, "parent_path": data.identity["path"]}
    if kind == "SYNTHETIC":
        import hashlib

        out_dir.mkdir(parents=True, exist_ok=True)
        # Not <SYM>_M15*: that name pattern is rewritten by the XAUUSD corpus gate.
        path = out_dir / f"SYNTH_{data.timeframe}_seed{data.identity['seed']}.csv"
        frame = data.frame.copy()
        frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
        frame.to_csv(path, index=False)
        _register(run, path)
        return {"kind": "SYNTHETIC", "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "rows": int(len(frame)), "warmup_bars": 0, "first_utc": str(frame["timestamp"].iloc[0]),
                "last_utc": str(frame["timestamp"].iloc[-1])}
    raise StudySourceError(f"no backtest window for source kind {kind!r}")


def run_backtest(run: StudyRun, data: StudyData, cfg: Any, *, config_version: Optional[str] = None,
                 pinned: bool = False, overrides: Optional[dict] = None, output_subdir: str = BACKTEST_DIR):
    """Run BacktestRunner over the study window. Returns (metrics, runner, window).

    `config_version` / `pinned` say which production config built `cfg` (CLAUDE.md §4.0): a script
    that pins a historical version passes pinned=True so the manifest says so."""
    from config_layer.production_config import get_active_version
    from data_ingestion.ohlcv_schema import ClockProvenanceError
    from runtime.backtest_v2 import BacktestRunner, CandleLoader

    window = backtest_window(run, data, cfg)
    instrument = cfg.instrument
    try:
        loader = CandleLoader(window["path"], instrument)
        runner = BacktestRunner(cfg, csv_path=window["path"], overrides=overrides)
    except ClockProvenanceError as exc:
        raise StudySourceError(
            f"{window['path']}: no clock for this file ({exc}). Synthetic bars are for tests; "
            "use corpus:<path>@YYYY-MM-DD..YYYY-MM-DD") from exc
    out = run.dir / output_subdir
    out.mkdir(parents=True, exist_ok=True)
    metrics = runner.run(loader.stream(), loader.count(), output_dir=str(out))
    run.notes.setdefault("backtests", []).append({
        "instrument": instrument, "window": window, "output_dir": output_subdir,
        "active_version": get_active_version(), "config_version": config_version or get_active_version(),
        "pinned": bool(pinned), "overrides": dict(overrides or {})})
    return metrics, runner, window
