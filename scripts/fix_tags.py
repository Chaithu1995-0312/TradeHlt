#!/usr/bin/env python3
"""Restore the missing <script id="atlas-data"> wrapper tags."""
from pathlib import Path

ATLAS = Path("d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html")
content = ATLAS.read_text(encoding="utf-8")

# The JSON now sits bare between the end of the static HTML and the <script> JS block
# Find where the JSON starts: it begins with {"title": right after the drawer/footer div
# Find where it ends: right before <script>\n'use strict'

import re

# Pattern: the JSON data is between the drawer div close and the <script> JS block
# Look for: ...</div>\n{...json...}\n<script>
# We need to wrap the JSON in <script id="atlas-data" type="application/json">...</script>

# Find the start of JSON: look for {"title": that follows </div> at the start of a line
# Find the end: look for }\n<script>
pattern = r'(</div>\n)(\{.*?\})(\n<script>\n)'
match = re.search(pattern, content, re.DOTALL)
if match:
    before = match.group(1)
    json_data = match.group(2)
    after = match.group(3)
    
    wrapped = before + '<script id="atlas-data" type="application/json">' + json_data + '</script>' + after
    new_content = content[:match.start()] + wrapped + content[match.end():]
    
    ATLAS.write_text(new_content, encoding="utf-8")
    print("Tags restored successfully")
else:
    print("Pattern not found, trying alternative...")
    # Try simpler: find the bare JSON start and end
    idx = content.find('{"title":"Tradelatest')
    if idx >= 0:
        # Find the matching </script> or <script> after the JSON
        # The JSON ends right before <script>\n'use strict'
        end_idx = content.find('\n<script>\n', idx)
        if end_idx >= 0:
            json_data = content[idx:end_idx]
            before = content[:idx]
            after = content[end_idx:]
            wrapped = before + '<script id="atlas-data" type="application/json">' + json_data + '</script>' + after
            ATLAS.write_text(wrapped, encoding="utf-8")
            print("Tags restored (alternative method)")
        else:
            print("Could not find JSON end")
    else:
        print("Could not find JSON start")
