"""Verbatim M15 window of the reviewed BTCUSDT parent + `.parent.json` clock lineage (clock_registry §13).

argv: <start UTC> <end UTC exclusive> <context bars> <out csv>
Same lineage shape as scripts/research/mode_c_btcusdt_h4_study.py::materialize_window.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, r"D:\Tradelatest\src")
from data_ingestion.corpus_store import load  # noqa: E402

PARENT = "data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv"
start, end, context, out = pd.Timestamp(sys.argv[1]), pd.Timestamp(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
parent = load(str(Path(r"D:\Tradelatest") / PARENT), "BTCUSDT", "M15")
frame = parent.frame(parse_dates=["timestamp"])
ts = pd.to_datetime(frame["timestamp"], utc=True)
pos = [i for i, t in enumerate(ts) if start <= t < end]
assert pos and pos == list(range(pos[0], pos[-1] + 1)) and pos[0] >= context, "window/context unavailable"
first, n = pos[0] - context, pos[-1] + 1 - (pos[0] - context)
lines = parent.data.splitlines(keepends=True)
assert len(lines) == parent.n_rows + 1, "one source row per candle required"
body = b"".join([lines[0], *lines[first + 1:first + 1 + n]])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(body)
prov = parent.provenance()
out.with_suffix(".parent.json").write_text(json.dumps(dict(
    derived_from=prov, derived_corpus_sha256=hashlib.sha256(body).hexdigest(), rows=n,
    source_row_offset=first, context_bars=context, eval_start=str(start), eval_end_exclusive=str(end),
    selection_rule="Fixed UTC window plus prior context; verbatim source rows"), indent=1, default=str))
print("window", out, "rows", n, "first", ts.iloc[first], "eval", ts.iloc[pos[0]], "->", ts.iloc[pos[-1]],
      "parent keys", sorted(k for k in prov if "corpus" in k))
