"""Private fresh-process G2 worker. Relative runtime writes stay in its run dir."""
import json
from pathlib import Path
import sys


def main(request_path):
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    repo = Path(request["repository"])
    # Read-through junctions preserve canonical relative readers without copying
    # configs or moving runtime writes into the real repository/corpus.
    import os
    import shutil
    import subprocess
    for name in ("configs", "data", "docs", "models"):
        source = repo / name
        if source.is_dir():
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "mklink", "/J", str(Path.cwd() / name), str(source)], check=True,
                               stdout=subprocess.DEVNULL)
            else:
                (Path.cwd() / name).symlink_to(source, target_is_directory=True)
    if (repo / "active_models.yaml").exists():
        shutil.copyfile(repo / "active_models.yaml", "active_models.yaml")
    from contextlib import ExitStack
    from datetime import datetime
    from unittest.mock import patch
    import uuid
    import itertools
    from time import perf_counter
    import numpy as np
    import pandas as pd
    from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
    from features.feature_pipeline import FeaturePipeline
    from research.trade_trace import write_trace
    from dataclasses import replace
    loader = CandleLoader(request["csv_path"], "XAUUSD")
    candles = []
    for i, bar in enumerate(loader.stream()):
        if str(bar.timestamp) >= "2024-12-01":
            break
        if i >= 8624:
            candles.append(bar)
    if not candles:
        raise ValueError("authorized XAUUSD slice is empty")
    print("REAL_SOURCE", loader.filepath, "rows", len(candles), "corpus_sha256", loader.corpus.sha256, flush=True)
    crt = load_prod_config_from_registry(PROD_VERSION, "XAUUSD")
    overrides = request["crt_overrides"]
    if any(not hasattr(crt, name) for name in overrides):
        raise ValueError("fixture override is not an existing CRTConfig field")
    if overrides:
        from config_layer.crt_config_provenance import mark_explicit
        crt = replace(crt, **overrides)
        mark_explicit(crt, instrument="XAUUSD", note="STORY-85.6 fixed parity fixture; not production")
    cfg = BacktestConfig.from_prod_config("XAUUSD", .01, crt, scorer_mode="calibrated",
                                         allow_router_crt_config=False, strategy_id="")
    frame = loader.corpus.frame().iloc[8624:8624 + len(candles)].copy()
    frame.columns = [str(c).strip().lower() for c in frame.columns]
    enriched, vectors = FeaturePipeline(frame, calendar=loader.corpus.calendar,
                                        timeframe=cfg.timeframe).run()
    mapping = {ts.strftime("%Y-%m-%d %H:%M:%S"): i
               for i, ts in enumerate(pd.to_datetime(enriched["timestamp"]))}
    extras = {name: enriched[name].to_numpy() if name in enriched else None
              for name in ("displacement_flag", "retest_flag", "rsi_state")}
    with ExitStack() as context:
        if request["parity_timestamp"] is not None:
            frozen = datetime.fromisoformat(request["parity_timestamp"])
            class FixtureDatetime(datetime):
                @classmethod
                def now(cls, tz=None):
                    return frozen.astimezone(tz) if tz is not None else frozen.replace(tzinfo=None)
            context.enter_context(patch("runtime.backtest_v2.datetime", FixtureDatetime))
            context.enter_context(patch("governance.run_identity.datetime", FixtureDatetime))
            counter = itertools.count(1)
            context.enter_context(patch("uuid.uuid4", lambda: uuid.UUID(int=next(counter))))
        start = perf_counter()
        runner = BacktestRunner(cfg, csv_path=loader.filepath,
                                prebuilt_features=(vectors, mapping, extras))
        runner.run(iter(candles), len(candles), output_dir=str(Path("run").resolve()))
        seconds = perf_counter() - start
    manifests = list(Path("run").rglob("run_manifest.json"))
    if len(manifests) != 1:
        raise ValueError("expected exactly one complete backtest manifest")
    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    directory = manifests[0].parent.resolve()
    records = write_trace(directory, Path("trace.jsonl"))
    result = dict(fixture_id=request["fixture_id"], seconds_per_set=seconds,
                  rows=len(candles), trace=str(Path("trace.jsonl").resolve()), trace_rows=len(records),
                  economic_claims_allowed=False, parity_timestamp=request["parity_timestamp"],
                  BTCUSD="DEFERRED")
    for key in ("events", "trades_csv"):
        path = Path(manifest["artifacts"][key])
        result[key] = str(path if path.is_absolute() else directory / path)
    Path("result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
