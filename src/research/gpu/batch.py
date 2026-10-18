"""G2 fixture executor: independent complete CPU engines, parameter-level batching.

One subprocess per set isolates runtime globals, calendars, journals and loggers.
No grid generator, ranking, optimisation or cell-result aggregation is provided.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
import sys


@dataclass(frozen=True)
class EngineFixture:
    fixture_id: str
    crt_overrides: dict

    def __post_init__(self):
        if not self.fixture_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in self.fixture_id):
            raise ValueError("fixture_id must be a safe directory component")


def batch_size_from_timing(seconds_per_set, budget_seconds, *, max_workers):
    """Bound scheduling by a measured CPU duration and explicit resource budget."""
    if not math.isfinite(seconds_per_set) or seconds_per_set <= 0:
        raise ValueError("positive measured seconds_per_set required")
    if not math.isfinite(budget_seconds) or budget_seconds <= 0 or max_workers < 1:
        raise ValueError("positive budget and worker limit required")
    return min(max_workers, max(1, math.floor(budget_seconds / seconds_per_set)))


def run_single(fixture, output_dir, *, repository, csv_path, parity_timestamp=None):
    """Run only the authorized XAUUSD slice; return timings and trace locations.

    parity_timestamp fixes incidental clock/UUID stamps for reproducible fixture
    artifacts. It is not a historic run identity and grants no economic authority.
    No decision value, event or ledger column is filtered for comparison.
    """
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    request = dict(fixture_id=fixture.fixture_id, crt_overrides=fixture.crt_overrides,
                   repository=str(Path(repository).resolve()), csv_path=str(Path(csv_path).resolve()),
                   parity_timestamp=parity_timestamp)
    request_path = root / "request.json"
    request_path.write_text(json.dumps(request, allow_nan=False), encoding="utf-8")
    worker = Path(__file__).with_name("engine_worker.py")
    with (root / "worker.log").open("x", encoding="utf-8") as log:
        subprocess.run([sys.executable, str(worker), str(request_path)], cwd=root,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    return json.loads((root / "result.json").read_text(encoding="utf-8"))


def run_batch(fixtures, output_dir, *, repository, csv_path, batch_size, parity_timestamp=None):
    fixtures = tuple(fixtures)
    if len({f.fixture_id for f in fixtures}) != len(fixtures):
        raise ValueError("duplicate fixture ids")
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
        raise ValueError("positive batch_size required; measure single-run CPU timing first")
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    def execute(f):
        return run_single(f, root / f.fixture_id, repository=repository, csv_path=csv_path,
                          parity_timestamp=parity_timestamp)
    with ThreadPoolExecutor(max_workers=batch_size) as pool:
        return tuple(pool.map(execute, fixtures))


def assert_artifact_parity(single, batched):
    """Compare original bytes, including all provenance stamps; no normalization."""
    for key in ("events", "trades_csv"):
        if Path(single[key]).read_bytes() != Path(batched[key]).read_bytes():
            raise AssertionError(f"{key} differs for {single['fixture_id']}")
