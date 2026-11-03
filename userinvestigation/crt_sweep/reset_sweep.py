"""Reset-rule arms on two reviewed gold windows (existing knobs only, nothing activated)."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

S = Path(__file__).parent
PY = r"D:\Tradelatest\venv\Scripts\python.exe"
WINDOWS = {"A": "data/mt5/W2026-08-03_to_2026-09-23/XAUUSD_M15.csv",
           "B": "data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv"}
LOOSE = {"extension_reset_fib": 2.618, "retrace_reset_pct": 0.7,
         "__bt": {"htf_reset_exempt_sweep": True, "gap_reset_enabled": False}}
ARMS = {
    "R1_sweep_survives_h4": {"__bt": {"htf_reset_exempt_sweep": True}},
    "R2_extension_2618": {"extension_reset_fib": 2.618},
    "R3_gap_reset_off": {"__bt": {"gap_reset_enabled": False}},
    "R4_all_loose": LOOSE,
    "R5_all_loose_age40": {**LOOSE, "max_sweep_age_candles": 40},
}
out = S / "reset" / "results.jsonl"
out.parent.mkdir(exist_ok=True)


def run(job):
    w, arm = job
    tag = f"{w}_{arm}"
    p = subprocess.run([PY, str(S / "crt_arm.py"), WINDOWS[w], str(S / "reset" / tag), json.dumps(ARMS[arm])],
                       cwd=r"D:\Tradelatest", capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next((l for l in p.stdout.splitlines() if l.startswith("RESULT ")), None)
    rec = {"window": w, "arm": arm, **(json.loads(line[7:]) if line else {"error": (p.stderr or p.stdout)[-600:]})}
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(tag, rec.get("approved_trades"), rec.get("total_setups"), flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, [(w, a) for a in ARMS for w in WINDOWS]))
print("DONE")
