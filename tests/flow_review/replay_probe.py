"""Real bounded replay worker, isolated by the parent test's 300-second timeout."""
import argparse
import ast
import builtins
import inspect
import io
import json
import logging
import os
from pathlib import Path
import sys
import types
from itertools import islice


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--start", type=int, default=13400)
    parser.add_argument("--limit", type=int, default=1400)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = Path(args.output).resolve()
    source = Path(args.source).resolve()
    output.mkdir(parents=True, exist_ok=True)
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
    # The three permitted slices all opened the reference trade but captured
    # no compute calls. Validate the actual pre-compute call shape before
    # spending another replay: this only observes its signature, never fixes it.
    runtime_path = source / "runtime/backtest_v2.py"
    tree = ast.parse(runtime_path.read_text(encoding="utf-8"))
    path_calls = [node.value for node in ast.walk(tree)
                  if isinstance(node, ast.Assign)
                  and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Name)
                  and node.value.func.id == "_recent_path"
                  and any(isinstance(target, ast.Subscript)
                          and isinstance(target.value, ast.Name)
                          and target.value.id == "_feat_dict"
                          and isinstance(target.slice, ast.Constant)
                          and target.slice.value == "_transition_path"
                          for target in node.targets)]
    if len(path_calls) != 1:
        raise RuntimeError("Unknown pre-compute transition-path assembly; inspect source")
    try:
        from utils.pattern_hasher import encode_crt_path, compute_pattern_hash
        from config_layer.crt_engine_v2 import recent_transition_path
    except Exception:
        pass  # Same optional-import condition as backtest_v2's Phase-D block.
    else:
        call = path_calls[0]
        try:
            inspect.signature(recent_transition_path).bind(
                *[None for _ in call.args], **{kw.arg: None for kw in call.keywords})
        except TypeError as exc:
            raise RuntimeError(
                f"REPLAY_PREFLIGHT_BLOCKED: {runtime_path.name}:{call.lineno}: "
                f"recent_transition_path: {exc}") from exc
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
    from strategies.strategy_orchestrator import StrategyOrchestrator
    from strategies.base_strategy import BaseStrategy
    import strategies.strategy_orchestrator as orchestrator_module
    import runtime.backtest_v2 as runtime_module
    orchestrator_module._AUDIT_PATH = output / "strategy_audit.jsonl"
    cfg = BacktestConfig.from_prod_config(
        "XAUUSD", 0.01, scorer_mode="static", allow_router_crt_config=False,
        strategy_id="FR-86-review")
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
            raise

    StrategyOrchestrator.compute = spy
    runner = BacktestRunner(cfg, csv_path=corpus_path)
    if not runner._orch_available:
        raise RuntimeError("Real StrategyOrchestrator unavailable")
    loader = CandleLoader(corpus_path, "XAUUSD")
    metrics = runner.run(islice(loader.stream(), args.start, args.start + args.limit), args.limit,
                         output_dir=str(output / "reports"))
    payload = {
        "calls": calls, "configured_spread": cfg.simulated_spread_pct,
        "runtime_source": str(runtime_module.__file__),
        "corpus_path": corpus.path, "corpus_rows": corpus.n_rows,
        "start": args.start, "limit": args.limit,
        "walked_start": metrics.corpus_start, "walked_end": metrics.corpus_end,
    }
    with (output / "captured.json").open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, default=str)
    first = calls[0] if calls else None
    print(f"CAPTURED {len(calls)}; FIRST={first}", flush=True)
    print(f"RUNTIME_SOURCE {runtime_module.__file__}", flush=True)


if __name__ == "__main__":
    main()
