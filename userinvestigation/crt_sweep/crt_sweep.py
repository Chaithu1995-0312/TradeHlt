"""One-at-a-time CRTConfig sweep on two reviewed gold windows, 4 workers, gate as configured."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

S = Path(__file__).parent
PY = r"D:\Tradelatest\venv\Scripts\python.exe"
WINDOWS = {"A": "data/mt5/W2026-08-03_to_2026-09-23/XAUUSD_M15.csv",
           "B": "data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv"}
GRID = {  # knob: (loosen-ish, tighten-ish) around the active value
    "body_ratio_min": (0.5, 0.8),                    # 0.65
    "atr_multiplier_min": (0.7, 1.3),                # 1.0
    "expansion_atr_min_distance": (0.15, 0.5),       # 0.3
    "retest_atr_depth_fraction": (0.15, 0.5),        # 0.3
    "retest_depth_max": (0.3, 0.08),                 # 0.15
    "retest_min_depth_atr_fraction": (0.0, 0.2),     # 0.1
    "atr_min_displacement": (0.9, 1.5),              # 1.2
    "max_sweep_age_candles": (40, 10),               # 20
    "confirmation_body_min": (0.4, 0.75),            # 0.6
    "soft_conf_max_candles": (6, 1),                 # 3
    "max_displacement_strength": (3.0, 1.5),         # 2.0
    "score_threshold": (0.3, 0.6),                   # 0.45
    "retrace_reset_pct": (0.7, 0.35),                # 0.5
}
out = S / "sweep" / "results.jsonl"
jobs = [(w, k, v) for k, vs in GRID.items() for v in vs for w in WINDOWS]


def run(job):
    w, k, v = job
    tag = f"{w}_{k}_{v}"
    p = subprocess.run([PY, str(S / "crt_arm.py"), WINDOWS[w], str(S / "sweep" / tag), json.dumps({k: v})],
                       cwd=r"D:\Tradelatest", capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next((l for l in p.stdout.splitlines() if l.startswith("RESULT ")), None)
    rec = {"window": w, "knob": k, "value": v,
           **(json.loads(line[7:]) if line else {"error": (p.stderr or p.stdout)[-400:]})}
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(tag, rec.get("approved_trades"), rec.get("total_setups"), flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, jobs))
print("DONE", len(jobs))
