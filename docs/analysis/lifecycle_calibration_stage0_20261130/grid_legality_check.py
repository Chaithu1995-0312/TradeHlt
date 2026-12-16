import sys, itertools, json, io, contextlib, logging
sys.path.insert(0, "src"); logging.disable(logging.CRITICAL)
import config_layer.production_config as pc
from config_layer.setup import Setup
from config_layer.crt_engine_v2 import CRTEngine
v = pc.get_active_version()
grid = {"retrace_reset_pct": [0.618, 0.786, 1.0], "max_sweep_age_candles": [20, 40, 80], "atr_min_displacement": [0.9, 1.2, 1.5]}
ok, bad = 0, []
for combo in itertools.product(*grid.values()):
    over = {f"crt_engine.{k}": x for k, x in zip(grid, combo)}
    try:
        with pc.config_overrides(v, over), contextlib.redirect_stdout(io.StringIO()):
            cfg = pc.load_prod_config_from_registry(v, "XAUUSD")
            got = tuple(getattr(cfg, k) for k in grid)
            assert got == combo, (got, combo)
            s = Setup.from_prod_config(v); assert s.retrace_reset_pct == combo[0], s.retrace_reset_pct; CRTEngine.from_setup(cfg, s)
        ok += 1
    except Exception as e:
        bad.append((combo, f"{type(e).__name__}: {e}"[:200]))
print(json.dumps({"version": v, "accepted": ok, "rejected": bad}, indent=1))
