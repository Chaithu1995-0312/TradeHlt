"""
mlflow_mirror_tuner.py — copy auto-tuner checkpoints into MLflow so tuning runs can be compared.

Thin CLI over `src/utils/mlflow_mirror.py` (all logic lives there). The checkpoint JSON stays the
record; MLflow is an optional, disposable copy (default store: results/mlflow/mlflow.db).

USAGE:
  python scripts/training/mlflow_mirror_tuner.py results/tuner/checkpoint_multi.json
  python scripts/training/mlflow_mirror_tuner.py results/tuner/*.json --label gbpusd-xau-oos80
  mlflow ui --backend-store-uri sqlite:///results/mlflow/mlflow.db     # then open the experiment

Exit codes: 0 mirrored / already mirrored, 1 a checkpoint was not a trial list, 2 mlflow missing.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from utils.console_safe import safe_print  # noqa: E402
from utils.mlflow_mirror import (  # noqa: E402
    DEFAULT_EXPERIMENT,
    UNAVAILABLE,
    MirrorError,
    mirror_checkpoint,
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("checkpoints", nargs="+", help="checkpoint JSON file(s) written by auto_tuner*.py")
    ap.add_argument("--tracking-uri", default=None,
                    help="MLflow store (default: $MLFLOW_TRACKING_URI or sqlite results/mlflow/mlflow.db)")
    ap.add_argument("--experiment", default=DEFAULT_EXPERIMENT)
    ap.add_argument("--label", default=None, help="parent run name (default: <file stem>-<sha8>)")
    args = ap.parse_args(argv)

    code = 0
    for path in args.checkpoints:
        try:
            r = mirror_checkpoint(path, tracking_uri=args.tracking_uri,
                                  experiment=args.experiment, label=args.label)
        except MirrorError as exc:
            safe_print(f"  [FAIL] {exc}")
            code = max(code, 1)
            continue
        if r.status == UNAVAILABLE:
            safe_print(f"  [SKIP] {r.reason}")
            return 2
        best = "n/a" if r.best_score is None else f"{r.best_score:+.4f} (iter {r.best_iteration})"
        safe_print(f"  [{r.status}] {path}: {r.trials} trials, {r.valid_trials} valid, best {best}"
                   f" -> run {r.parent_run_id}")
    if code == 0:
        safe_print(f"  View: mlflow ui --backend-store-uri {r.tracking_uri}")
    return code


if __name__ == "__main__":
    sys.exit(main())
