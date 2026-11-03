#!/usr/bin/env python3
"""Verify the atlas update."""
import re
from pathlib import Path

ATLAS = Path("d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html")
content = ATLAS.read_text(encoding="utf-8")

# Check date badge
if "28 Oct 2026" in content:
    print("Date badge: UPDATED to 28 Oct 2026")
elif "18 OCT 2026" in content:
    print("Date badge: STILL 18 OCT 2026 (not updated)")
else:
    print("Date badge: not found in either form")

# Check built_at in JSON
m = re.search(r'"built_at":\s*"([^"]+)"', content)
if m:
    print("built_at:", m.group(1))

# Check artifact presence
for name in ["gpu_exit_parity_design.html", "strategy_business_functionality.html",
             "s15-actionable-signals.html", "s15-buy-fm-sequencing.html",
             "s15-ohlc-equations.html", "crt-lifecycle-equations.html"]:
    print(f"  {name}: {'PRESENT' if name in content else 'MISSING'}")

# Count artifact entries
count = content.count('"sha256":')
print(f"\nSHA-256 entries in JSON: {count}")

# File size
print(f"\nFile size: {ATLAS.stat().st_size:,} bytes")
