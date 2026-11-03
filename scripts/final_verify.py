#!/usr/bin/env python3
"""Final verification of the atlas update."""
import json, re
from pathlib import Path

ATLAS = Path("d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html")
content = ATLAS.read_text(encoding="utf-8")

# 1. Script tag present
has_tag = '<script id="atlas-data" type="application/json">' in content
has_close = '</script>' in content
print(f"1. Script tag: {'OK' if has_tag else 'MISSING'}")
print(f"2. Closing tag: {'OK' if has_close else 'MISSING'}")

# 2. JSON valid
m = re.search(r'<script id="atlas-data" type="application/json">(.*?)</script>', content, re.DOTALL)
if m:
    data = json.loads(m.group(1))
    print(f"3. JSON valid: YES")
    print(f"   built_at: {data.get('built_at')}")
    print(f"   Artifacts: {len(data.get('artifacts', []))}")
    print(f"   Sources: {len(data.get('sources', []))}")
    print(f"   Features: {len(data.get('features', []))}")
    print(f"   Source trees: {len(data.get('source_trees', []))}")
    
    # Check specific new artifacts
    artifact_paths = {a.get('path') for a in data.get('artifacts', [])}
    for name in ['HtmlArtifacts/gpu_exit_parity_design.html', 'HtmlArtifacts/strategy_business_functionality.html',
                 'docs/artifacts/2026-10-28_s15-actionable-signals.html', 'docs/artifacts/2026-10-28_s15-buy-fm-sequencing.html',
                 'docs/artifacts/2026-10-28_s15-ohlc-equations.html', 'docs/artifacts/2026-10-19_crt-lifecycle-equations.html']:
        print(f"   {'OK ' if name in artifact_paths else 'MISS'} {name}")
else:
    print("3. JSON valid: NO")

# 4. Date badge in static HTML
has_date = "28 Oct 2026" in content
has_old_date = "18 OCT 2026" in content
print(f"4. Date badge updated: {'OK' if has_date and not has_old_date else 'CHECK'}")
print(f"   New date present: {has_date}")
print(f"   Old date present: {has_old_date}")

# 5. File size
print(f"\n5. File size: {ATLAS.stat().st_size:,} bytes")
