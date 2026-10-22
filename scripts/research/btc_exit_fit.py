"""btc_exit_fit.py — thin CLI over `research.btc_exit_fit.run.run` (one-month BTC stop/target fit,
H4 signals, entry features). Writes results/btc_exit_fit/month_<utc>/. Research only.

    python scripts/research/btc_exit_fit.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from research.btc_exit_fit.run import run  # noqa: E402


def main() -> int:
    out, summary = run()
    print(f"\n  run dir : {out}")
    print(f"  cells   : {summary['cells_tested']}  fits: {len(summary['fits'])}")
    print(json.dumps(summary["b3"], indent=1, default=float)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
