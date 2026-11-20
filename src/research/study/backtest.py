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


STRICT_WINDOW_ROOT = Path(__file__).resolve().parents[3] / "data" / "study_windows"


def backtest_window(run: StudyRun, data: StudyData, cfg: Any, *, strict_corpus: bool = False) -> dict:
    """Write the corpus file BacktestRunner reads for `data`; return what was written.

    `cfg` is the run's BacktestConfig: its warmup / HTF fields decide the lead-in, so the window
    always matches the runner that consumes it.

    `strict_corpus=True` is for scripts that load the window through `corpus_store.load` (full corpus
    admission: the file must sit under a `data/` root and be named `{SYMBOL}_{TF}.csv`). The window is
    then written to `data/study_windows/<study>/<run>/<SYMBOL>_<TF>.csv` (gitignored) with its
    `.parent.json` sidecar; the run folder records its path and sha256 instead of copying it."""
    out_dir = run.dir / INPUTS_DIR
    if strict_corpus:
        out_dir = Path(STRICT_WINDOW_ROOT) / run.spec.study_id / run.run_id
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
        if strict_corpus:
            named = path.with_name(f"{data.instrument}_{data.timeframe}.csv")
            side, named_side = path.with_suffix(".parent.json"), named.with_suffix(".parent.json")
            path.replace(named)
            side.replace(named_side)
            path = named
        else:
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


# --------------------------------------------------------------------------------------------
# Legacy BacktestRunner scripts
# --------------------------------------------------------------------------------------------
def default_window_cfg(instrument: str):
    """The production-default BacktestConfig for `instrument`, used only to size the window lead-in
    (warmup / HTF fields come from the active config's `backtest` section, not from a script's
    sweep variants)."""
    from runtime.backtest_v2 import BacktestConfig, MultiInstrumentRunner

    return BacktestConfig.from_prod_config(
        instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
        scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")


def run_legacy_backtest_script(spec, legacy_main, argv=None, *, default_instrument: Optional[str] = None,
                               csv_flag: Optional[str] = "--csv", instrument_flag: Optional[str] = "--instrument",
                               output_flag: Optional[str] = None, run_dir_flag: str = "--out",
                               description: Optional[str] = None, pin_spine: bool = False,
                               instruments_flag: Optional[str] = None, output_name: Optional[str] = None,
                               months_flag: Optional[str] = None, parent_flag: Optional[str] = None,
                               strict_corpus: bool = False) -> int:
    """Put a script that builds its own BacktestRunner(s) on the study envelope.

    The envelope owns the data: `--source corpus:<path>@YYYY-MM-DD..YYYY-MM-DD` is cut into one
    3-month window (plus warmup) in the run folder, and `legacy_main(argv)` runs unchanged on that
    file via its own `csv_flag`. Everything else on the command line goes to the script as before.
    `output_flag` redirects the script's output directory into the run folder; its files are
    recorded in the manifest. `run_dir_flag` renames the envelope's `--out` when the script has its
    own `--out`.

    Scripts that read their data through `ProductionSpineSource` (no CSV flag) set `csv_flag=None`
    and `pin_spine=True`: the window is pinned as that instrument's corpus for the whole call, and
    the instrument goes to the script's `instruments_flag` (one source per run, no universe
    fallback). `output_name` makes `output_flag` a FILE inside the run folder instead of a
    directory; `months_flag` passes the source window's length in months (e.g. model_shadow_protocol
    `--months`), so a script that took an observation window now takes the study's. `parent_flag`
    passes the admitted parent corpus path to a script that gates its input itself (the L3
    pre-flight only accepts files under data/, which a run-folder window is not). `strict_corpus`
    is for scripts that admit the window through `corpus_store.load`: see `backtest_window`.
    """
    import argparse

    from research.study.envelope import run_study, study_parser

    if run_dir_flag == "--out":
        parser = study_parser(spec, description)
    else:                                                       # the script owns --out: envelope uses another flag
        parser = argparse.ArgumentParser(description=description or spec.title)
        parser.add_argument("--source", required=True,
                            help="corpus:<path>@YYYY-MM-DD..YYYY-MM-DD (at most max_window_months)")
        parser.add_argument(run_dir_flag, dest="out", default=None, help="run folder")
        parser.add_argument("--run-id", default=None)
    parser.add_argument("--instrument", default=default_instrument,
                        help="instrument (config key; default the source's instrument)")
    args, rest = parser.parse_known_args(list(argv) if argv is not None else None)
    study_argv = ["--source", args.source]
    if args.out:
        study_argv += [run_dir_flag, args.out]
    if args.run_id:
        study_argv += ["--run-id", args.run_id]
    if args.instrument:
        study_argv += ["--instrument", args.instrument]

    def body(run: StudyRun, data: StudyData, a) -> dict:
        instrument = (a.instrument or data.instrument).upper()
        window = backtest_window(run, data, default_window_cfg(instrument), strict_corpus=strict_corpus)
        legacy_argv = list(rest)
        if csv_flag:
            legacy_argv += [csv_flag, window["path"]]
        if instrument_flag:
            legacy_argv += [instrument_flag, instrument]
        if instruments_flag:
            legacy_argv += [instruments_flag, instrument]
        if parent_flag and window.get("parent_path"):
            legacy_argv += [parent_flag, window["parent_path"]]
        if output_flag:
            out_dir = run.dir / BACKTEST_DIR
            out_dir.mkdir(parents=True, exist_ok=True)
            legacy_argv += [output_flag, str(out_dir / output_name) if output_name else str(out_dir)]
        if months_flag:
            win = data.identity["window"]
            span_days = (datetime.fromisoformat(win["end"]) - datetime.fromisoformat(win["start"])).days + 1
            legacy_argv += [months_flag, f"{span_days / 30.4375:.4f}"]
        print(f"[study] {spec.study_id}: window {window['first_utc']} .. {window['last_utc']} "
              f"({window['rows']} rows, {window['warmup_bars']} warmup) -> {window['path']}", flush=True)
        try:
            if pin_spine:
                from research.adapters.spine_signal_source import pinned_spine_csv
                with pinned_spine_csv({instrument: window["path"]}):
                    rc = legacy_main(legacy_argv)
            else:
                rc = legacy_main(legacy_argv)
        except SystemExit as exc:                                   # a script's own sys.exit
            rc = exc.code if isinstance(exc.code, int) else (0 if exc.code in (None, 0) else 1)
            if rc != 0:
                raise StudySourceError(f"{spec.study_id}: script exited: {exc.code}") from exc
        if rc not in (None, 0):
            raise RuntimeError(f"{spec.study_id}: script returned {rc}")
        bt_dir = run.dir / BACKTEST_DIR
        if bt_dir.exists():
            for p in sorted(bt_dir.rglob("*")):
                if p.is_file():
                    _register(run, p)
        from config_layer.production_config import get_active_version
        run.notes.setdefault("backtests", []).append({
            "instrument": instrument, "window": window, "output_dir": BACKTEST_DIR,
            "active_version": get_active_version(), "config_version": get_active_version(),
            "pinned": False, "overrides": {}, "legacy_argv": rest})
        return {"instrument": instrument, "window_rows": window["rows"], "warmup_bars": window["warmup_bars"],
                "first_utc": window["first_utc"], "last_utc": window["last_utc"]}

    return run_study(spec, body, study_argv, parser)
