"""
hand_execution_sheet.py — print the hand-execution sheet for one finished backtest_v2 run.

Thin wrapper over `research.hand_execution`: reads the run folder, sizes and gates the run's
open trade for the active account, and prints (or writes) the sheet. It places no order.

  venv/Scripts/python.exe scripts/live/hand_execution_sheet.py --run-dir results/<run folder>
      --equity-usd 6000 --closed-today-usd 0

Make the run first with a dated window that ends on the latest closed bar, for example:
  venv/Scripts/python.exe src/runtime/backtest_v2.py --csv <corpus> --instrument XAUUSD
      --start 2026-10-16 --end 2026-11-16
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True, help="a finished backtest_v2 run folder")
    ap.add_argument("--equity-usd", type=float, default=None, help="the account's current equity")
    ap.add_argument("--closed-today-usd", type=float, default=None,
                    help="net closed result of the firm's current trading day")
    ap.add_argument("--now", default=None, help="UTC time to judge data age from (YYYY-MM-DDTHH:MM); default: now")
    ap.add_argument("--json", action="store_true", help="print the sheet as JSON instead of text")
    ap.add_argument("--out", default=None, help="also write the sheet to this file")
    args = ap.parse_args()

    from config_layer.production_config import get_full_config_dict
    from research.hand_execution import SheetError, build_sheet, render_markdown

    now = (datetime.strptime(args.now, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
           if args.now else datetime.now(timezone.utc))
    try:
        sheet = build_sheet(Path(args.run_dir), get_full_config_dict(), now=now,
                            equity_usd=args.equity_usd, closed_today_usd=args.closed_today_usd)
    except SheetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(sheet, indent=2, default=str) if args.json else render_markdown(sheet)
    sys.stdout.buffer.write(text.encode("utf-8"))
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
