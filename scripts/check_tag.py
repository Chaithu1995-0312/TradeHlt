#!/usr/bin/env python3
from pathlib import Path

ATLAS = Path("d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html")
content = ATLAS.read_text(encoding="utf-8")

idx = content.find('<script id="atlas-data"')
print("Position of atlas-data tag:", idx)
if idx >= 0:
    end = content.find("</script>", idx)
    print("Position of closing script:", end)
    print("Content around tag:", repr(content[idx:idx+120]))
    if end > 0:
        print("Content after closing tag:", repr(content[end:end+80]))
else:
    print("ERROR: atlas-data script tag NOT FOUND")
