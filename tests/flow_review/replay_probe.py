"""Real replay with an EXPLICIT TEST-ONLY FR-014 ISOLATION STUB.

Only in this probe, omitted recent_transition_path n is supplied as 16 before
calling the original producer. This stub is necessary to reach FR-006b/FR-009;
it is NOT a production fix or evidence that FR-014 is resolved. The same stub
must be present in BASE and feature-patched comparisons to isolate FR-014.
No strategy inputs or strategy results are fabricated.
"""
import argparse
import builtins
import inspect
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import sys
import types
import traceback
import subprocess
from itertools import islice


def replay_input_fingerprint(root, source):
    """Bind reusable evidence to real source/config/model bytes and the corpus."""
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "src", "configs", "models"], cwd=root).decode("utf-8").split("\0")
    paths = {root / name for name in tracked if name}
    paths.update(path for path in (root / "models").rglob("*") if path.is_file())
    digest = hashlib.sha256()
    for path in sorted(paths):
        if path.name == ".env":
            raise RuntimeError("Cannot fingerprint .env: reading it is prohibited")
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        file_digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                file_digest.update(chunk)
        digest.update(file_digest.digest())
    scalper = source / "strategies/s06_scalping.py"
    if not scalper.is_file():
        scalper = root / "src/strategies/s06_scalping.py"
    return {
        "source_config_models_sha256": digest.hexdigest(),
        "runtime_sha256": hashlib.sha256((source / "runtime/backtest_v2.py").read_bytes()).hexdigest(),
        "scalper_sha256": hashlib.sha256(scalper.read_bytes()).hexdigest(),
        "corpus_sha256": hashlib.sha256((root / "data/mt5/XAUUSD_M15.csv").read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--start", type=int, default=13400)
    parser.add_argument("--limit", type=int, default=1400)
    parser.add_argument("--no-fr014-stub", action="store_true",
                        help="Run the real callers with NO n=16 isolation (proves the FR-014 fix)")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = Path(args.output).resolve()
    source = Path(args.source).resolve()
    output.mkdir(parents=True, exist_ok=True)
    initial_fingerprint = replay_input_fingerprint(root, source)
    original_mkdir = os.mkdir
    original_open = builtins.open
    original_io_open = io.open
    original_os_open = os.open
    original_replace = os.replace
    original_rename = os.rename

    def write_path(path):
        if isinstance(path, int):
            return path
        resolved = Path(path).resolve()
        if resolved.is_relative_to(output):
            return resolved
        if any(resolved.is_relative_to(root / name) for name in ("data", "models")):
            raise PermissionError(f"Data/model writes prohibited: {resolved}")
        if resolved.is_relative_to(root):
            return output / "runtime_outputs" / resolved.relative_to(root)
        raise PermissionError(f"Write outside replay output prohibited: {resolved}")

    def file_path(path, mode):
        if not isinstance(path, int) and Path(path).name == ".env":
            raise PermissionError("Reading .env is prohibited")
        return write_path(path) if any(flag in mode for flag in "wax+") else path

    def redirected_open(path, mode="r", *a, **kw):
        return original_open(file_path(path, mode), mode, *a, **kw)

    def redirected_io_open(path, mode="r", *a, **kw):
        return original_io_open(file_path(path, mode), mode, *a, **kw)

    def redirected_os_open(path, flags, *a, **kw):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            path = write_path(path)
        elif not isinstance(path, int) and Path(path).name == ".env":
            raise PermissionError("Reading .env is prohibited")
        return original_os_open(path, flags, *a, **kw)

    def redirected_mkdir(path, *a, **kw):
        target = write_path(path)
        if target != Path(path).resolve() and target.is_dir():
            return None
        # A mapped nested mkdir may need the mapping's own parent directory.
        if not target.parent.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
        return original_mkdir(target, *a, **kw)

    builtins.open = redirected_open
    io.open = redirected_io_open
    os.open = redirected_os_open
    os.mkdir = redirected_mkdir
    os.replace = lambda old, new, *a, **kw: original_replace(write_path(old), write_path(new), *a, **kw)
    os.rename = lambda old, new, *a, **kw: original_rename(write_path(old), write_path(new), *a, **kw)

    # Fail closed for any write API that does not use the redirections above.
    def guard(event, values):
        writing = event == "os.mkdir"
        if event == "open":
            writing = (isinstance(values[1], str) and any(c in values[1] for c in "wax+"))
            writing = writing or bool(values[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if not isinstance(values[0], int) and Path(values[0]).name == ".env":
                raise PermissionError("Reading .env is prohibited")
        if event in ("os.remove", "os.rmdir", "os.symlink", "os.link"):
            raise PermissionError(f"Prohibited replay filesystem operation: {event}")
        if event == "os.rename":
            for value in values[:2]:
                if not Path(value).resolve().is_relative_to(output):
                    raise PermissionError(f"Unredirected rename: {value}")
        if writing and not isinstance(values[0], int):
            if not Path(values[0]).resolve().is_relative_to(output):
                raise PermissionError(f"Unredirected write: {values[0]}")

    sys.addaudithook(guard)
    logging.disable(logging.CRITICAL)
    sys.path[:0] = [str(source), str(root / "src")]
    # Search copied modules first without copying the rest of src or altering it.
    # The real strategy/orchestrator modules below execute unchanged on BASE.
    for name in ("runtime", "strategies"):
        package = types.ModuleType(name)
        package.__path__ = [str(source / name), str(root / "src" / name)]
        sys.modules[name] = package

    from data_ingestion.corpus_store import load
    corpus_path = "data/mt5/XAUUSD_M15.csv"
    corpus = load(corpus_path, instrument="XAUUSD", sequence_check=False)
    print(f"CORPUS requested={corpus_path} admitted={corpus.path} rows={corpus.n_rows}", flush=True)
    print(f"SLICE start={args.start} limit={args.limit}; real loader iterator; full admitted feature frame", flush=True)
    # The first complete attempt reached this same resolver from EngineRunner
    # after building the full feature frame, then failed on a missing artifact.
    # Check the identical governed dependency before repeating that costly work.
    from config_layer.production_config import get_prod_section
    from config_layer.model_resolver import resolve_zone_gate_runtime
    resolve_zone_gate_runtime(how_path=get_prod_section("engine_runner")[
        "feature_cluster_similarity_registry_path"])
    from config_layer import crt_engine_v2 as crt_module
    original_recent_transition_path = crt_module.recent_transition_path
    isolation_calls = []

    def fr014_isolation_stub(state, n=16):
        """TEST-ONLY FR-014 STUB: supply 16 when omitted; call real producer."""
        isolation_calls.append({"n": n, "caller_line": inspect.currentframe().f_back.f_lineno})
        try:
            return original_recent_transition_path(state, n=n)
        except Exception:
            print("FR-014 ISOLATION: real transition producer raised; logging and re-raising", file=sys.stderr, flush=True)
            traceback.print_exc()
            raise

    if args.no_fr014_stub:
        print("NO FR-014 STUB: real recent_transition_path, callers must pass n themselves", flush=True)
    else:
        crt_module.recent_transition_path = fr014_isolation_stub
        print("TEST-ONLY FR-014 ISOLATION STUB ACTIVE: omitted n=16; original producer retained", flush=True)
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
    from strategies.strategy_orchestrator import StrategyOrchestrator
    from strategies.base_strategy import BaseStrategy
    import strategies.strategy_orchestrator as orchestrator_module
    import runtime.backtest_v2 as runtime_module
    orchestrator_module._AUDIT_PATH = output / "strategy_audit.jsonl"
    cfg = BacktestConfig.from_prod_config(
        "XAUUSD", 0.01, scorer_mode="static", allow_router_crt_config=False,
        strategy_id="FR-86-review")
    # The active config selects construction_route=shared_native, whose CRTRunBinding demands the
    # FULL admitted feed (47k bars). The orchestrator block under test is route-independent, so the
    # bounded slice runs on the legacy route (merged tree 2026-10-23).
    import dataclasses
    cfg = dataclasses.replace(cfg, construction_route="legacy")
    os.environ["BACKTEST_ENGINE_GATE"] = "1"
    calls = []
    original_compute = StrategyOrchestrator.compute

    def spy(self, features, candle):
        caller = inspect.currentframe().f_back
        try:
            engine = caller.f_locals["engine"]
            snapshot = {
                "features": dict(features), "candle": dict(candle),
                "atr_abs": engine.state.atr_abs,
                "atr_price": BaseStrategy._atr_price(features, candle["close"]),
                "timestamp": str(engine.candle_buffer[-1].timestamp),
                "original_called": False,
            }
            calls.append(snapshot)
        finally:
            del caller
        try:
            snapshot["original_called"] = True
            result = original_compute(self, features, candle)
            snapshot["original_returned"] = True
            return result
        except Exception as exc:
            snapshot["original_error"] = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
            raise

    StrategyOrchestrator.compute = spy
    runner = BacktestRunner(cfg, csv_path=corpus_path)
    if not runner._orch_available:
        raise RuntimeError("Real StrategyOrchestrator unavailable")
    loader = CandleLoader(corpus_path, "XAUUSD")

    def observe_swallowed_exception(frame, event, value):
        if frame.f_code.co_filename == runtime_module.__file__ and frame.f_code.co_name == "run":
            frame.f_trace_lines = False
            if event == "exception":
                kind, exception, tb = value
                print(f"BACKTEST EXCEPTION at {frame.f_lineno}: {kind.__name__}: {exception}",
                      file=sys.stderr, flush=True)
            return observe_swallowed_exception
        return None

    sys.settrace(observe_swallowed_exception)
    try:
        metrics = runner.run(islice(loader.stream(), args.start, args.start + args.limit), args.limit,
                             output_dir=str(output / "reports"))
    finally:
        sys.settrace(None)
    payload = {
        "calls": calls, "configured_spread": cfg.simulated_spread_pct,
        "runtime_source": str(runtime_module.__file__),
        "corpus_path": corpus.path, "corpus_rows": corpus.n_rows,
        "start": args.start, "limit": args.limit,
        "walked_start": metrics.corpus_start, "walked_end": metrics.corpus_end,
        "fr014_isolation": ({"test_only": False, "omitted_n": None, "calls": []} if args.no_fr014_stub
                            else {"test_only": True, "omitted_n": 16, "calls": isolation_calls}),
        "input_fingerprint": initial_fingerprint,
    }
    if replay_input_fingerprint(root, source) != initial_fingerprint:
        raise RuntimeError("Replay inputs changed while the worker was running")
    with (output / "captured.json").open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, default=str)
    first = calls[0] if calls else None
    if first is None:
        print("CAPTURED 0; FIRST=None", flush=True)
    else:
        print(f"CAPTURED {len(calls)}; FIRST_ATR_PRICE={first['atr_price']}; "
              f"FIRST_ATR_ABS={first['atr_abs']}; "
              f"SPREAD_PRESENT={'spread_pct' in first['features']}", flush=True)
    print(f"RUNTIME_SOURCE {runtime_module.__file__}", flush=True)


if __name__ == "__main__":
    main()
