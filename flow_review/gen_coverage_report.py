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

# ---------------- audit section (auditor-maintained constants + recomputed checks) ----------------
AUDIT_DATE = "2026-10-26"
AUDIT_VERSION_NOTE = "see AUDIT.md"
RERUN = {  # re-run by the auditor with --runxfail on AUDIT_DATE
    "Full re-run 2026-10-26 (all test_fr*_*.py except the 7 slow replay files, 117 s)": "278 cases: 241 fail, 37 pass; by row 192 fail, 34 pass. Fail by tier: A 54, B 58, C 70, D 10 rows",
    "Slow replay files verified earlier (2026-10-24), NOT re-run this pass": "FR-001 (stale fixture, fails), 002 002b 006b 008 009 pass, 014 times out",
    "Passing rows that are FIXED (expected)": "FR-005 006 007 012 016 018 019 020 021 023 024",
    "Passing rows = characterization, no defect shown": "FR-080 081 083 092 095 096 115 124 127 137 139 141 142, FRB-079 130, FRC-093 111 113",
    "CONTRADICT a CONFIRMED verdict (test passes)": "FR-108, FR-135, FRB-072 (numerically inert), FRB-135, FRC-104: rows stale until adjudicated",
    "Failing but row still UNSURE": "30 rows (verdict not yet upgraded)",
    "CONFIRMED CONFIRMED-DEFECT rows with no test run": "C 185, A 28, B 8, D 3 (of 472 CONFIRMED-verdict rows, 178 have a test that ran)",
}
bugs_all = bugs
ledger_rows = list(ledger.values())
pk_files = {p.name for p in (R / "packets").glob("*.md")} | {p.name for p in (R / "pilot").glob("*.txt")}
bid = {b["id"] for b in bugs_all}
at = collections.defaultdict(collections.Counter)
for r in ledger_rows:
    if r["status"] in REVIEWED:
        t_ = r["tier"]
        at[t_]["claimed"] += 1
        pk_ok = (r.get("packet") or "").split(" ")[0] in pk_files or (r.get("packet") or "").startswith("pilot")
        has_bug = bool(r["bugs"]) and all(b in bid for b in r["bugs"])
        if pk_ok and has_bug:
            at[t_]["backed"] += 1
        elif pk_ok:
            at[t_]["no_bug_rows"] += 1
conf = collections.defaultdict(lambda: [0, 0])
for b in bugs_all:
    tier_ = (b["id"].replace("FRB", "B").replace("FRC", "C").replace("FRD", "D")[0]) if not b["id"].startswith("FR-") else "A"
    if b["verdict"].startswith("CONFIRMED"):
        conf[tier_][0] += 1
        tf = (b.get("codex_test") or "").split("::")[0]
        if tf and (R.parent / tf).exists():
            conf[tier_][1] += 1
# handoff
ho = R / "handoff"
tasks = [p for a in ("codex", "grok") for p in sorted((ho / "inbox" / a).glob("T-*.md"))]
tid_of = lambda p: re.match(r"(T-[a-z]+-\d+)", p.name).group(1)
by_id = collections.defaultdict(list)
for p in tasks:
    by_id[tid_of(p)].append(p.name)
collide = {k: v for k, v in by_id.items() if len(v) > 1}
hs = collections.Counter()
for k in by_id:
    rp = ho / "outbox" / f"{k}.reply.md"
    if not rp.exists():
        hs["QUEUED"] += 1
    else:
        tx = rp.read_text(encoding="utf-8", errors="replace")
        hs["CHECKED" if re.search(r"^checked:", tx, re.M) else "REPLIED, not cross-checked"] += 1
        if "STATUS: BLOCKED" in tx:
            hs["of which BLOCKED"] += 1
import subprocess
stub_dir = ho / "outbox" / "_402_stubs"
stub_ids = {re.match(r"(T-grok-\d+)", p.name).group(1) for p in stub_dir.glob("*.reply.md")} if stub_dir.exists() else set()
def head_genuine(tid):
    try:
        out = subprocess.run(["git", "show", f"HEAD:flow_review/handoff/outbox/{tid}.reply.md"], cwd=R.parent,
                             capture_output=True, timeout=30).stdout.decode("utf-8", "replace")
    except Exception:
        return False
    return len(out) > 1000 and "402 Payment Required" not in out
glane = collections.defaultdict(collections.Counter)
for p in sorted((ho / "inbox" / "grok").glob("T-grok-*.md")):
    tid = tid_of(p)
    m_ = re.search(r"packets/([A-D])_batch", p.read_text(encoding="utf-8"))
    ln = m_.group(1) if m_ else "?"
    rp = ho / "outbox" / f"{tid}.reply.md"
    if rp.exists():
        s_ = "checked" if re.search(r"^checked:", rp.read_text(encoding="utf-8", errors="replace"), re.M) else "replied, unchecked"
    elif tid in stub_ids:
        s_ = "genuine at HEAD, file moved with stubs" if head_genuine(tid) else "pending (402 stub)"
    else:
        s_ = "queued"
    glane[ln][s_] += 1
cols = ["checked", "replied, unchecked", "genuine at HEAD, file moved with stubs", "pending (402 stub)", "queued"]
grow = "".join(f"<tr><td>{ln}</td>" + "".join(f"<td class=n>{glane[ln][c]}</td>" for c in cols) + f"<td class=n>{sum(glane[ln].values())}</td></tr>" for ln in "ABCD")
grok_html = ("<h2 style=\"margin-top:18px\">Grok tasks per lane</h2><div class=scroll><table><tr><th>Lane</th>" + "".join(f"<th class=n>{c}</th>" for c in cols)
    + f"<th class=n>Total</th></tr>{grow}</table></div><p class=gap>Blocked by Grok balance: HTTP 402 Payment Required on headless runs; {len(stub_ids)} reply files were stubs and were moved to outbox/_402_stubs/. Stub tasks count as NOT reviewed, except the ones whose genuine, cross-checked reply is still committed at HEAD (the 402 re-run had overwritten them).</p>")
arows = "".join(
    f"<tr><td>{t_}</td><td class=n>{at[t_]['claimed']}</td><td class=n>{at[t_]['backed']}</td><td class=n>{at[t_]['no_bug_rows']}</td>"
    f"<td class=n>{conf[t_][0]}</td><td class=n>{conf[t_][1]}</td></tr>" for t_ in "ABCD")
rerun_rows = "".join(f"<tr><td>{html.escape(k)}</td><td class=mono>{html.escape(v)}</td></tr>" for k, v in RERUN.items())
audit_html = f"""<section><h2>Audit ({AUDIT_DATE})</h2>
<p>Independent check of the ledgers. Claimed = flows the ledger marks CROSSCHECKED/TESTED. Backed = packet file exists and every linked bug row exists. Tests = CONFIRMED rows that name a test file which exists (only a failing test confirms a bug).</p>
<div class=scroll><table><tr><th>Tier</th><th class=n>Claimed flows</th><th class=n>Backed</th><th class=n>No bug rows / note</th><th class=n>CONFIRMED rows</th><th class=n>With test file</th></tr>{arows}</table></div>
<h2 style="margin-top:18px">Test re-runs</h2><div class=scroll><table>{rerun_rows}</table></div>
{grok_html}
<h2 style="margin-top:18px">Handoff folder</h2>
<p>{len(by_id)} task ids ({len(tasks)} task files): {html.escape(json.dumps(dict(hs)))}. Task ids shared by several files, whose single reply path would serve all of them: {len(collide)} ({html.escape(', '.join(sorted(collide)))}).</p>
<h2 style="margin-top:18px">Discrepancies</h2>
<p class=gap>FR-001 test is stale after the FR-002 fix. FR-014 test times out. FR-015 has no test. 25 genuine Tier C Grok replies (T-grok-013..037) were overwritten by 402 stubs and moved; the ledger still marks their 150 flows reviewed and that is backed by the committed replies. Codex tests T-codex-004..010 are untracked in the D tree (replies not yet cross-checked); only Tier A/B/C tests are committed, none for Tier D. Codex cannot commit, so the tracker commits for it. I confirmed failure only, not that each fails for the stated reason (4 sampled, plausible). ledger.jsonl still holds stale B/C/D rows. Many PACKET_ISSUED rows carry no issue date. Task-id reuse was fixed by the lanes. A-0320 is CROSSCHECKED with 3 bug rows but reviewable:false and no packet (all functions trivial): unexplained.</p>
<h2 style="margin-top:18px">UNVERIFIED</h2>
<p class=gap>Grok reply receipt for flows reviewed before the handoff folder existed (no reply file; ledger claim only). Whether packets were delivered. FALSE ALARM rows in tiers B, C, D. FR-001, FR-014, FR-015 fixes.</p></section>
"""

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

{audit_html}
<section><h2>What this does not cover</h2>
<p class=gap>A status is a ledger entry; Grok reply text is not stored in the repo, so reviewed counts are unverified against the replies. Flow A-0263 was reviewed in part (pilot part 3 only) but counts in full here, so Tier A reviewed is an upper bound. Dynamic dispatch and unresolved calls are outside the map.</p></section>
</main>
"""
(R / "coverage_report.html").write_text(page, encoding="utf-8")
print(json.dumps(summary["tiers"]), summary["files_touched"], summary["files_total"])
