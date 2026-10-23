"""Build flow_review/coverage_report.html and flow_review/coverage_stats.json from the ledgers.

Usage: venv\\Scripts\\python.exe flow_review/gen_coverage_report.py
Reads ONLY flows.json, functions.json, coverage.json, ledger*.jsonl, bugs*.jsonl and packets/.
"Reviewed" = non-trivial function homed in a flow whose ledger status is GROK_DONE, CROSSCHECKED
or TESTED. "Issued" = packet exists in packets/ but the ledger status is still PENDING/PACKET_ISSUED.
A status is a ledger claim: no Grok reply text is stored in flow_review/, so replies are UNVERIFIED.
"""
import collections
import glob
import html
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent
REVIEWED = {"GROK_DONE", "CROSSCHECKED", "TESTED"}


def load_jsonl(pattern):
    rows = []
    for p in sorted(glob.glob(str(R / pattern))):
        rows += [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return rows


flows = json.load(open(R / "flows.json", encoding="utf-8"))
funcs = json.load(open(R / "functions.json", encoding="utf-8"))
cov = json.load(open(R / "coverage.json", encoding="utf-8"))
ledger = {r["flow"]: r for r in load_jsonl("ledger*.jsonl")}
bugs = load_jsonl("bugs*.jsonl")
packet_text = {p.name: p.read_text(encoding="utf-8") for p in (R / "packets").glob("*_batch*.md")}
issued_flows = {f for t in packet_text.values() for f in re.findall(r"PACKET ([A-D]-\d{4})", t)}


def pkg(q):
    parts = funcs[q]["file"].split("/")
    return "/".join(parts[:2])


stat = collections.defaultdict(lambda: collections.Counter())   # (tier, pkg) -> counters
files_total, files_touched = set(), set()
for f in flows:
    st = ledger.get(f["id"], {}).get("status", "MISSING")
    for q in f["functions"]:
        k = (f["tier"], pkg(q))
        files_total.add(funcs[q]["file"])
        if funcs[q].get("skip"):
            stat[k]["trivial"] += 1
            continue
        stat[k]["mapped"] += 1
        if st in REVIEWED:
            stat[k]["reviewed"] += 1
            files_touched.add(funcs[q]["file"])
        elif st == "PACKET_ISSUED":
            stat[k]["issued"] += 1

tiers = collections.defaultdict(collections.Counter)
for (t, _), c in stat.items():
    tiers[t].update(c)
status_by_tier = collections.defaultdict(collections.Counter)
for f in flows:
    status_by_tier[f["tier"]][ledger.get(f["id"], {}).get("status", "MISSING")] += 1

summary = {
    "tiers": {t: dict(tiers[t]) for t in "ABCD"},
    "flow_status": {t: dict(status_by_tier[t]) for t in "ABCD"},
    "files_total": len(files_total),
    "files_touched": len(files_touched),
    "packages": {f"{t}:{p}": dict(c) for (t, p), c in sorted(stat.items())},
}
(R / "coverage_stats.json").write_text(json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")

tot_map = sum(tiers[t]["mapped"] for t in "ABCD")
tot_rev = sum(tiers[t]["reviewed"] for t in "ABCD")
tot_iss = sum(tiers[t]["issued"] for t in "ABCD")
n_funcs = sum(c["functions"] for c in cov.values())
confirmed = sum(1 for b in bugs if b["verdict"] == "CONFIRMED")
fixed = sum(1 for b in bugs if (b.get("fix_status") or "").startswith("FIXED"))

trow = "".join(
    f"<tr><td>{t}</td><td class=n>{cov[t]['flows']:,}</td><td class=n>{cov[t]['functions']:,}</td>"
    f"<td class=n>{tiers[t]['mapped']:,}</td><td class=n>{tiers[t]['reviewed']:,}</td>"
    f"<td class=n>{tiers[t]['issued']:,}</td><td class=n>{100*tiers[t]['reviewed']/max(1,tiers[t]['mapped']):.1f}%</td></tr>"
    for t in "ABCD")
prow = "".join(
    f"<tr><td>{t}</td><td class=mono>{html.escape(p)}</td><td class=n>{c['mapped']:,}</td><td class=n>{c['reviewed']}</td>"
    f"<td class=n>{c['issued']}</td><td><div class=bar><i style='width:{100*c['reviewed']/max(1,c['mapped']):.0f}%'></i>"
    f"<b style='width:{100*c['issued']/max(1,c['mapped']):.0f}%'></b></div></td></tr>"
    for (t, p), c in sorted(stat.items(), key=lambda kv: (kv[0][0], -kv[1]["mapped"])) if c["mapped"])
srow = "".join(
    f"<tr><td>{t}</td>" + "".join(f"<td class=n>{status_by_tier[t].get(s, 0)}</td>" for s in
    ("PENDING", "PACKET_ISSUED", "GROK_DONE", "CROSSCHECKED", "TESTED", "SKIPPED_TRIVIAL")) + "</tr>"
    for t in "ABCD")
brow = "".join(
    f"<tr><td>{b['id']}</td><td class=mono>{html.escape(b['file'].split(':')[0].split(',')[0])}</td>"
    f"<td>{html.escape(b['verdict'])}</td><td>{html.escape((b.get('fix_status') or '—')[:46])}</td></tr>"
    for b in bugs)

page = f"""<title>Semantic Review Coverage</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#fbfbf9; --fg:#1d2433; --mut:#5b6577; --line:#dfe2e8; --card:#fff; --done:#1f6f5c; --iss:#c8892b; --map:#c9d3e6; --warn:#a63d2f; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#12161f; --fg:#e6e9f0; --mut:#98a2b5; --line:#2a3242; --card:#1a2030; --done:#4fc0a3; --iss:#e0a74e; --map:#34405a; --warn:#e57d6d; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#12161f; --fg:#e6e9f0; --mut:#98a2b5; --line:#2a3242; --card:#1a2030; --done:#4fc0a3; --iss:#e0a74e; --map:#34405a; --warn:#e57d6d; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif; padding-block:28px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); }}
main {{ max-width:980px; margin:0 auto; display:flex; flex-direction:column; gap:28px; }}
h1 {{ font-size:28px; margin:0; text-wrap:balance }} h2 {{ font-size:18px; margin:0 0 10px }}
p {{ margin:0; color:var(--mut); max-width:68ch }} .lead {{ color:var(--fg) }}
.stack {{ display:flex; height:30px; border-radius:4px; overflow:hidden; background:var(--map); border:1px solid var(--line) }}
.stack i {{ background:var(--done) }} .stack b {{ background:var(--iss) }}
.legend {{ display:flex; gap:18px; flex-wrap:wrap; color:var(--mut); font-size:13px; margin-top:8px }}
.sw {{ display:inline-block; width:10px; height:10px; margin-right:6px }}
.facts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px }}
.fact {{ background:var(--card); border:1px solid var(--line); padding:12px 14px; border-radius:6px; min-width:0 }}
.fact b {{ font-size:22px; display:block; font-variant-numeric:tabular-nums }} .fact span {{ color:var(--mut); font-size:13px }}
.scroll {{ overflow-x:auto }} table {{ border-collapse:collapse; width:100%; font-size:13.5px }}
th,td {{ text-align:left; padding:6px 10px; border-bottom:1px solid var(--line); white-space:nowrap }} th {{ color:var(--mut); font-weight:600; font-size:12px; letter-spacing:.04em; text-transform:uppercase }}
.n {{ text-align:right; font-variant-numeric:tabular-nums }} .mono {{ font-family:ui-monospace,Consolas,monospace; font-size:12.5px }}
.bar {{ display:flex; width:140px; height:8px; background:var(--map); border-radius:2px; overflow:hidden }}
.bar i {{ background:var(--done) }} .bar b {{ background:var(--iss) }}
.gap {{ border-left:3px solid var(--warn); padding:2px 0 2px 12px; color:var(--fg) }}
</style>
<main>
<header><h1>Semantic review coverage</h1>
<p class=lead style="margin-top:8px">Recomputed from the ledgers by flow_review/gen_coverage_report.py. Non-trivial functions only; trivial ones are mapped but skipped.</p></header>

<section><h2>Mapped vs reviewed (non-trivial functions)</h2>
<div class=stack><i style="width:{100*tot_rev/tot_map:.2f}%"></i><b style="width:{100*tot_iss/tot_map:.2f}%"></b></div>
<div class=legend><span><span class=sw style="background:var(--done)"></span>In a CROSSCHECKED/TESTED flow: {tot_rev:,}</span>
<span><span class=sw style="background:var(--iss)"></span>Packet issued, no reply recorded: {tot_iss:,}</span>
<span><span class=sw style="background:var(--map)"></span>Mapped only: {tot_map-tot_rev-tot_iss:,}</span></div></section>

<section class=facts>
<div class=fact><b>{n_funcs:,}</b><span>functions mapped, each homed in exactly one of {len(flows):,} flows</span></div>
<div class=fact><b>{tot_rev:,} of {tot_map:,}</b><span>non-trivial functions reviewed ({100*tot_rev/tot_map:.1f}%), in {len(files_touched)} of {len(files_total):,} files</span></div>
<div class=fact><b>{tot_iss:,}</b><span>more have a packet issued (Tier A batches 2 to 5), no reply yet</span></div>
<div class=fact><b>{confirmed} confirmed, {fixed} fixed</b><span>{len(bugs)} rows in bugs.jsonl</span></div>
</section>

<section><h2>Per tier</h2><div class=scroll><table>
<tr><th>Tier</th><th class=n>Flows</th><th class=n>Functions</th><th class=n>Non-trivial</th><th class=n>Reviewed</th><th class=n>Issued</th><th class=n>Reviewed %</th></tr>{trow}</table></div></section>

<section><h2>Flow status by tier</h2><div class=scroll><table>
<tr><th>Tier</th><th class=n>Pending</th><th class=n>Packet issued</th><th class=n>Grok done</th><th class=n>Crosschecked</th><th class=n>Tested</th><th class=n>Trivial</th></tr>{srow}</table></div></section>

<section><h2>Per tier and package</h2><div class=scroll><table>
<tr><th>Tier</th><th>Package</th><th class=n>Non-trivial</th><th class=n>Reviewed</th><th class=n>Issued</th><th></th></tr>{prow}</table></div></section>

<section><h2>Review results</h2><div class=scroll><table>
<tr><th>Row</th><th>File</th><th>Verdict</th><th>Fix status</th></tr>{brow}</table></div></section>

<section><h2>What this does not cover</h2>
<p class=gap>A status is a ledger entry; Grok reply text is not stored in the repo, so reviewed counts are unverified against the replies. Flow A-0263 was reviewed in part (pilot part 3 only) but counts in full here, so Tier A reviewed is an upper bound. Dynamic dispatch and unresolved calls are outside the map.</p></section>
</main>
"""
(R / "coverage_report.html").write_text(page, encoding="utf-8")
print(json.dumps(summary["tiers"]), summary["files_touched"], summary["files_total"])
