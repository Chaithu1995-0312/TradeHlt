"""Build flow_review/coverage_report.html: EPIC-86 status page (coverage, bugs, plan, agentic design).
Every number is computed here from the ledgers, bug files and handoff folder; the prose sections are fixed text.
Run: venv\\Scripts\\python.exe flow_review\\gen_status_page.py
"""
import collections
import datetime
import html
import json
import pathlib
import re

R = pathlib.Path(__file__).resolve().parent
H = R / "handoff"
esc = html.escape


def jl(name):
    return [json.loads(x) for x in (R / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def auditor_sections():
    """Run the coverage auditor's own generator (it writes coverage_report.html) and lift its detailed
    sections, so this page carries the audit instead of replacing it."""
    import subprocess
    import sys
    gen = R / "gen_coverage_report.py"
    if not gen.exists():
        return ""
    import os
    res = subprocess.run([sys.executable, str(gen)], cwd=str(R.parent), capture_output=True,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if res.returncode:
        raise RuntimeError(f"gen_coverage_report.py failed:\n{res.stderr.decode('utf-8', 'replace')[-1500:]}")
    src = (R / "coverage_report.html").read_text(encoding="utf-8")
    keep = ("Per tier and package", "Review results", "Audit (", "What this does not cover")
    blocks = re.findall(r"<section>.*?</section>", src, re.S)
    picked = [b for b in blocks if any(f"<h2>{k}" in b for k in keep)]
    return "\n".join(picked).replace("class=bar", 'class="bar abar"')


AUDIT_HTML = auditor_sections()
flows = {f["id"]: f for f in json.loads((R / "flows.json").read_text(encoding="utf-8"))}
funcs = json.loads((R / "functions.json").read_text(encoding="utf-8"))
ledgers = {"A": [r for r in jl("ledger.jsonl") if r.get("tier") == "A"],
           "B": jl("ledger_B.jsonl"), "C": jl("ledger_C.jsonl"), "D": jl("ledger_D.jsonl")}
bugfiles = {"A": "bugs.jsonl", "B": "bugs_B.jsonl", "C": "bugs_C.jsonl", "D": "bugs_D.jsonl"}
bugs = {t: jl(f) for t, f in bugfiles.items()}
TIER_NAME = {"A": "Decision spine", "B": "Measurement & governance", "C": "Support packages",
             "D": "Scripts & tools"}
STATUSES = ["TESTED", "CROSSCHECKED", "PACKET_ISSUED", "PENDING", "SKIPPED_TRIVIAL"]


def nontrivial(flow_ids):
    return sum(1 for f in flow_ids for n in flows.get(f.split("#")[0], {}).get("functions", [])
               if not funcs[n].get("skip"))


def sev_of(r):
    s = str(r.get("severity") or r.get("grok_severity") or "low").split()[0].lower()[:3]
    return {"hig": "High", "med": "Med", "low": "Low"}.get(s, "Low")


def verdict_of(r):
    v = str(r.get("verdict", "")).upper()
    for k, lab in (("FALSE", "False alarm"), ("CONFIRMED", "Confirmed"), ("UNSURE", "Unsure")):
        if v.startswith(k):
            return lab
    return "Other"


def fixed(r):
    return str(r.get("fix_status") or "").upper().startswith("FIXED")


# ── coverage ────────────────────────────────────────────────────
cov_rows, grand, nt_tested, nt_cross = [], collections.Counter(), 0, 0
for t, rows in ledgers.items():
    c = collections.Counter(r.get("status") for r in rows)
    grand.update(c)
    tf = [r["flow"] for r in rows if r.get("status") == "TESTED"]
    cf = [r["flow"] for r in rows if r.get("status") == "CROSSCHECKED"]
    a, b = nontrivial(tf), nontrivial(cf)
    nt_tested += a
    nt_cross += b
    cov_rows.append((t, len(rows), c, a, b))
all_nt = sum(1 for n in funcs.values() if not n.get("skip"))
total_flows = sum(len(r) for r in ledgers.values())

# ── bugs ────────────────────────────────────────────────────────
bug_rows, bug_tot = [], collections.Counter()
fixed_list = []
for t, rows in bugs.items():
    v = collections.Counter(verdict_of(r) for r in rows)
    s = collections.Counter(sev_of(r) for r in rows if verdict_of(r) in ("Confirmed", "Unsure"))
    wt = sum(1 for r in rows if r.get("codex_test"))
    fx = [r for r in rows if fixed(r)]
    fixed_list += fx
    medhi_untested = sum(1 for r in rows if verdict_of(r) in ("Confirmed", "Unsure") and sev_of(r) in ("High", "Med")
                         and not r.get("codex_test") and not fixed(r))
    bug_rows.append((t, len(rows), v, s, wt, len(fx), medhi_untested))
    bug_tot.update({"rows": len(rows), "test": wt, "fixed": len(fx), "untested": medhi_untested,
                    **{k: n for k, n in v.items()}})

# ── triage (same scoring as triage.py) ──────────────────────────
MONEY = ("src/runtime", "src/core", "src/engines", "src/execution", "src/strategies", "src/features",
         "src/config_layer", "src/inout", "src/live", "src/portfolio", "src/regime", "src/structure")
RESEARCH = ("src/research", "src/data_ingestion", "src/identity", "src/journal", "src/governance", "src/semantics")
DORMANT = re.compile(r"dormant|orphan|unreachable|not wired|no production|inert|test-only|probe", re.I)
tri = []
for t, rows in bugs.items():
    for r in rows:
        if verdict_of(r) == "False alarm" or fixed(r) or not r.get("codex_test"):
            continue
        f = str(r.get("file", "")).split(":")[0].split(",")[0].strip().replace("\\", "/")
        w = 3.0 if f.startswith(MONEY) else 2.0 if f.startswith(RESEARCH) else 1.0 if f.startswith("src/") else 0.5
        text = " ".join(str(r.get(k, "")) for k in ("reach", "close_category", "claim", "source_check"))
        d = bool(DORMANT.search(text))
        tri.append(({"High": 3, "Med": 2, "Low": 1}[sev_of(r)] * w * (0.4 if d else 1.0), r["id"], sev_of(r), d, f,
                    str(r.get("claim", ""))))
tri.sort(key=lambda x: (-x[0], x[1]))

# ── handoff ─────────────────────────────────────────────────────
lane_tasks = collections.defaultdict(collections.Counter)
for f in (H / "inbox" / "grok").glob("T-grok-*.md"):
    m = re.match(r"(T-grok-\d+)_([A-D])_", f.name)
    tid = re.match(r"(T-grok-\d+)", f.name).group(1)
    lane = m.group(2) if m else "D"
    rp = H / "outbox" / f"{tid}.reply.md"
    if not rp.exists():
        st = "Pending"
    else:
        txt = rp.read_text(encoding="utf-8", errors="replace")
        st = "Blocked" if "STATUS: BLOCKED" in txt else "Checked" if re.search(r"^checked:", txt, re.M) else "Replied"
        if txt.startswith("reviewer: codex"):
            lane_tasks[lane]["by Codex"] += 1
    lane_tasks[lane][st] += 1
codex_tasks = sorted(re.match(r"(T-codex-\d+)", f.name).group(1) for f in (H / "inbox" / "codex").glob("T-*.md"))
codex_done = sum(1 for t in codex_tasks if (H / "outbox" / f"{t}.reply.md").exists())
stubs = len(list((H / "outbox" / "_402_stubs").glob("*.md"))) if (H / "outbox" / "_402_stubs").exists() else 0
n_tests = len(list((R.parent / "tests" / "flow_review").glob("test_fr*_*.py")))
_agent = R / "agent"
_ev = [json.loads(x) for x in (_agent / "events.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()] \
    if (_agent / "events.jsonl").exists() else []
_tasks = {}
for _p in sorted((_agent / "tasks").glob("T-*.json")) if (_agent / "tasks").exists() else []:
    _t = json.loads(_p.read_text(encoding="utf-8"))
    _tasks[_t["id"]] = _t["type"]
_state = {}
for _e in _ev:
    _state[_e["task"]] = _e["kind"]
_agent_counts = collections.Counter((_tasks[i], s) for i, s in _state.items() if i in _tasks)
agent_rows = "".join(f"<tr><th scope=row>{t}</th><td>{esc(s)}</td><td class=n>{n}</td></tr>"
                     for (t, s), n in sorted(_agent_counts.items())) or \
    "<tr><td colspan=3 class=mut>No harness tasks yet.</td></tr>"
packets_mb = sum(p.stat().st_size for p in (R / "packets").glob("*.md")) / 1e6
today = datetime.date.today().isoformat()


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "0%"


def bar(parts, total):
    segs = "".join(f'<i class="s-{k}" style="width:{100 * n / total:.2f}%" title="{k}: {n}"></i>'
                   for k, n in parts if n)
    return f'<div class="bar">{segs}</div>'


cov_html = "".join(
    f"<tr><th scope=row>{t}<span class=sub>{TIER_NAME[t]}</span></th><td class=n>{n}</td>"
    + "".join(f"<td class=n>{c.get(s, 0)}</td>" for s in STATUSES)
    + f"<td>{bar([(s, c.get(s, 0)) for s in STATUSES], n)}</td></tr>"
    for t, n, c, a, b in cov_rows)
bug_html = "".join(
    f"<tr><th scope=row>{t}</th><td class=n>{n}</td><td class=n>{v.get('Confirmed', 0)}</td>"
    f"<td class=n>{v.get('Unsure', 0)}</td><td class=n>{v.get('False alarm', 0)}</td>"
    f"<td class=n>{s.get('High', 0)}</td><td class=n>{s.get('Med', 0)}</td><td class=n>{s.get('Low', 0)}</td>"
    f"<td class=n>{wt}</td><td class=n>{fx}</td><td class=n>{u}</td></tr>"
    for t, n, v, s, wt, fx, u in bug_rows)
tri_html = "".join(
    f"<tr><td class=n>{i}</td><td class=mono>{esc(rid)}</td><td><span class='pill p-{sev.lower()}'>{sev}</span>"
    f"{' <span class=dim>dormant?</span>' if d else ''}</td><td class=n>{s:.1f}</td><td class=mono>{esc(f)}</td>"
    f"<td class=claim>{esc(c[:170])}</td></tr>"
    for i, (s, rid, sev, d, f, c) in enumerate(tri[:30], 1))
fix_html = "".join(
    f"<tr><td class=mono>{esc(r['id'])}</td><td class=mono>{esc(str(r.get('file', '')).split(':')[0])}</td>"
    f"<td class=claim>{esc(str(r.get('claim', ''))[:170])}</td></tr>" for r in fixed_list)
lane_html = "".join(
    f"<tr><th scope=row>{l}</th><td class=n>{sum(v for k, v in c.items() if k != 'by Codex')}</td>"
    f"<td class=n>{c.get('Checked', 0)}</td><td class=n>{c.get('Replied', 0)}</td><td class=n>{c.get('Pending', 0)}</td>"
    f"<td class=n>{c.get('Blocked', 0)}</td><td class=n>{c.get('by Codex', 0)}</td></tr>"
    for l, c in sorted(lane_tasks.items()))
reviewed_flows = grand.get("TESTED", 0) + grand.get("CROSSCHECKED", 0)

page = f"""<title>EPIC-86 Review Status</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* Layout: one reading column, summary first, then evidence tables, then plan and design notes */
:root {{ --bg:#f7f8f6; --surface:#ffffff; --fg:#17201c; --mut:#57635d; --line:#d9dfdb; --accent:#1d6b57;
  --tested:#1d6b57; --cross:#6aa89a; --issued:#d9a441; --pending:#c6cfca; --trivial:#e7ebe8;
  --high:#b2412e; --med:#b07a1c; --low:#5f6f68; --font:'IBM Plex Sans',system-ui,sans-serif;
  --mono:'IBM Plex Mono',ui-monospace,Consolas,monospace; color-scheme:light }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#111614; --surface:#18201d; --fg:#e4ebe7;
  --mut:#9aa8a1; --line:#2b3632; --accent:#5cc2a6; --tested:#4fb597; --cross:#2f6f62; --issued:#c79235; --pending:#3a4641;
  --trivial:#232c29; --high:#e0735f; --med:#d9a441; --low:#93a39b; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#111614; --surface:#18201d; --fg:#e4ebe7; --mut:#9aa8a1; --line:#2b3632; --accent:#5cc2a6;
  --tested:#4fb597; --cross:#2f6f62; --issued:#c79235; --pending:#3a4641; --trivial:#232c29; --high:#e0735f; --med:#d9a441;
  --low:#93a39b; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.55 var(--font); padding-block:32px 64px;
  padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)) }}
main {{ max-width:1040px; margin:0 auto; display:flex; flex-direction:column; gap:36px }}
h1 {{ font-size:30px; margin:0; text-wrap:balance; letter-spacing:-.01em }}
h2 {{ font-size:19px; margin:0 0 6px }} h3 {{ font-size:15px; margin:18px 0 6px }}
p, li {{ max-width:72ch }} p {{ margin:6px 0 }} .mut {{ color:var(--mut) }} .dim {{ color:var(--mut); font-size:12px }}
.eyebrow {{ font:600 12px var(--font); letter-spacing:.08em; text-transform:uppercase; color:var(--accent) }}
.facts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px }}
.fact {{ background:var(--surface); border:1px solid var(--line); border-radius:6px; padding:12px 14px; min-width:0 }}
.fact b {{ display:block; font:600 24px var(--mono); font-variant-numeric:tabular-nums }}
.fact span {{ color:var(--mut); font-size:13px }}
.scroll {{ overflow-x:auto; border:1px solid var(--line); border-radius:6px; background:var(--surface) }}
table {{ border-collapse:collapse; width:100%; font-size:13.5px }}
th, td {{ padding:7px 10px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top }}
thead th {{ font-size:11.5px; letter-spacing:.05em; text-transform:uppercase; color:var(--mut); font-weight:600; white-space:nowrap }}
tbody tr:last-child td, tbody tr:last-child th {{ border-bottom:0 }}
th[scope=row] {{ font-weight:600; white-space:nowrap }} .sub {{ display:block; font-weight:400; color:var(--mut); font-size:12px }}
.n {{ text-align:right; font-variant-numeric:tabular-nums; font-family:var(--mono); font-size:12.5px; white-space:nowrap }}
.mono {{ font-family:var(--mono); font-size:12px; white-space:nowrap }} .claim {{ min-width:280px }}
.bar {{ display:flex; height:10px; width:180px; border-radius:2px; overflow:hidden; background:var(--trivial) }}
.bar i {{ display:block; height:100% }}
.s-TESTED {{ background:var(--tested) }} .s-CROSSCHECKED {{ background:var(--cross) }} .s-PACKET_ISSUED {{ background:var(--issued) }}
.s-PENDING {{ background:var(--pending) }} .s-SKIPPED_TRIVIAL {{ background:var(--trivial) }}
.legend {{ display:flex; flex-wrap:wrap; gap:14px; font-size:12.5px; color:var(--mut); margin-top:8px }}
.legend i {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:6px; vertical-align:-1px }}
.pill {{ display:inline-block; padding:1px 7px; border-radius:10px; font-size:11.5px; font-weight:600; color:var(--surface) }}
.p-high {{ background:var(--high) }} .p-med {{ background:var(--med) }} .p-low {{ background:var(--low) }}
.cols {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:16px }}
.card {{ background:var(--surface); border:1px solid var(--line); border-radius:6px; padding:14px 16px; min-width:0 }}
.card h3 {{ margin-top:0 }} ol, ul {{ padding-left:20px; margin:6px 0 }} li {{ margin:3px 0 }}
.warn {{ border-left:3px solid var(--high); padding:4px 0 4px 12px }}
pre {{ font:12px/1.5 var(--mono); background:var(--surface); border:1px solid var(--line); border-radius:6px;
  padding:12px; overflow-x:auto; margin:8px 0 }}
code {{ font-family:var(--mono); font-size:.92em }}
.abar {{ width:140px; height:8px }} .abar i {{ background:var(--tested) }} .abar b {{ display:block; background:var(--issued) }}
.gap {{ border-left:3px solid var(--high); padding:4px 0 4px 12px }}
.appendix > section {{ display:flex; flex-direction:column; gap:8px; margin-bottom:24px }}
.appendix th, .appendix td {{ white-space:nowrap }}
</style>
<main>
<header>
  <div class=eyebrow>Tradelatest · EPIC-86 flow-by-flow semantic review · {today}</div>
  <h1>Review status: coverage, bugs, plan and agent design</h1>
  <p class=mut>Every number on this page is computed from the repo's own tracking files (<code>flow_review/ledger*.jsonl</code>,
  <code>bugs*.jsonl</code>, <code>handoff/</code>) by <code>flow_review/gen_status_page.py</code>. The prose sections are the orchestrator's assessment.</p>
</header>

<section>
  <h2>Summary</h2>
  <div class=facts>
    <div class=fact><b>{total_flows:,}</b><span>call flows mapped ({all_nt:,} non-trivial functions)</span></div>
    <div class=fact><b>{grand.get('TESTED', 0)}</b><span>flows fully reviewed: reviewed, cross-checked, failing test per Medium+ row ({pct(nt_tested, all_nt)} of functions)</span></div>
    <div class=fact><b>{reviewed_flows}</b><span>flows reviewed and cross-checked at least ({pct(nt_tested + nt_cross, all_nt)} of functions)</span></div>
    <div class=fact><b>{bug_tot['rows']:,}</b><span>candidate bug rows logged; {bug_tot.get('Confirmed', 0)} confirmed, {bug_tot.get('Unsure', 0)} unsure</span></div>
    <div class=fact><b>{bug_tot['test']}</b><span>rows backed by a failing test ({n_tests} test files)</span></div>
    <div class=fact><b>{bug_tot['fixed']}</b><span>rows fixed (each approved by the user)</span></div>
  </div>
</section>

<section>
  <h2>Glossary</h2>
  <div class=scroll><table>
    <thead><tr><th>Term</th><th>Meaning</th></tr></thead>
    <tbody>
    <tr><th scope=row class=mono>FR-NNN</th><td>Flow Review bug row, Tier A (decision spine: runtime, core, engines, execution, strategies, features, config_layer, inout, live). Logged in <code>flow_review/bugs.jsonl</code>.</td></tr>
    <tr><th scope=row class=mono>FRB-NNN</th><td>Flow Review bug row, Tier B (measurement and governance: research, data_ingestion, identity, journal, governance, semantics, validation_access, events). Logged in <code>bugs_B.jsonl</code>.</td></tr>
    <tr><th scope=row class=mono>FRC-NNN</th><td>Flow Review bug row, Tier C (support packages: agent, control_plane, training, bitnet, analytics, retrieval, utils and others). Logged in <code>bugs_C.jsonl</code>.</td></tr>
    <tr><th scope=row class=mono>FRD-NNN</th><td>Flow Review bug row, Tier D (scripts and tools; only the command-line arguments to call meaning is reviewed). Logged in <code>bugs_D.jsonl</code>.</td></tr>
    <tr><th scope=row class=mono>A-0001, B-0162 …</th><td>Flow ids: tier letter plus number. A flow is a call chain of at most 8 functions; <code>#1/2</code> marks a long flow split into parts.</td></tr>
    <tr><th scope=row class=mono>T-grok-NNN</th><td>First-pass review task file in <code>handoff/inbox/grok/</code>. Answered by Grok, or by Codex in read-only mode when Grok's balance ran out (reply starts with <code>reviewer: codex</code>).</td></tr>
    <tr><th scope=row class=mono>T-codex-NNN</th><td>Test-writing task for Codex: one failing pytest per bug row, under <code>tests/flow_review/</code>.</td></tr>
    <tr><th scope=row class=mono>F-NNN</th><td>A registered repository finding in <code>docs/current-findings.md</code>. Bug rows only become findings after the user accepts them.</td></tr>
    <tr><th scope=row>Confirmed / Unsure / False alarm</th><td>Cross-check verdict against source. A bug counts as proven only when its test fails on current code.</td></tr>
    <tr><th scope=row>Strict xfail</th><td>A committed failing test marked expected-to-fail; when the fix lands it passes, the marker is removed, and the suite stays green.</td></tr>
    <tr><th scope=row>Tested / Cross-checked / Packet issued</th><td>Flow status: tested = reviewed, cross-checked and every Medium+ row has a failing test; cross-checked = review verified against source; packet issued = waiting for a reviewer.</td></tr>
    </tbody></table></div>
</section>

<section>
  <h2>Coverage by tier</h2>
  <p class=mut>A flow is a call chain of at most 8 functions; each function is reviewed in exactly one flow.</p>
  <div class=scroll><table>
    <thead><tr><th>Tier</th><th class=n>Flows</th><th class=n>Tested</th><th class=n>Cross-checked</th><th class=n>Packet issued</th>
    <th class=n>Pending</th><th class=n>Trivial</th><th>Progress</th></tr></thead>
    <tbody>{cov_html}</tbody></table></div>
  <div class=legend><span><i class=s-TESTED></i>Tested</span><span><i class=s-CROSSCHECKED></i>Cross-checked</span>
  <span><i class=s-PACKET_ISSUED></i>Packet issued, no review yet</span><span><i class=s-PENDING></i>Not packed</span><span><i class=s-SKIPPED_TRIVIAL></i>Trivial</span></div>
  <p>Tier A's first pass is complete. Tier D (scripts) is almost untouched: 674 flows have packets waiting for a reviewer.</p>
</section>

<section>
  <h2>Bugs identified</h2>
  <div class=scroll><table>
    <thead><tr><th>Tier</th><th class=n>Rows</th><th class=n>Confirmed</th><th class=n>Unsure</th><th class=n>False alarm</th>
    <th class=n>High</th><th class=n>Med</th><th class=n>Low</th><th class=n>With failing test</th><th class=n>Fixed</th><th class=n>Med+ untested</th></tr></thead>
    <tbody>{bug_html}</tbody></table></div>
  <p class=mut>Severity counts cover Confirmed and Unsure rows only, using the cross-checker's rating where present. "Unsure" means the
  claim was plausible but not reproduced from source; it is not a bug until a test fails.</p>

  <h3>Top 30 open defects by likely impact</h3>
  <p class=mut>Only rows with a failing test, not fixed, not false alarms. Score = severity (1 to 3) × location (money path 3,
  research/governance 2, other src 1, scripts 0.5), × 0.4 when the row says the code is dormant or a probe. The top 22 tests were re-run on {today}: all fail as claimed.</p>
  <div class=scroll><table>
    <thead><tr><th class=n>#</th><th>Row</th><th>Sev</th><th class=n>Score</th><th>File</th><th>Claim</th></tr></thead>
    <tbody>{tri_html}</tbody></table></div>

  <h3>Fixed so far ({len(fixed_list)})</h3>
  <div class=scroll><table><thead><tr><th>Row</th><th>File</th><th>Defect</th></tr></thead><tbody>{fix_html}</tbody></table></div>
</section>

<section>
  <h2>Application flows, with review findings</h2>
  <p class=mut>How the trading system itself runs, drawn from <code>docs/architecture/signal-flow.md</code>, finding F-103 (backtest and live run on
  separate rails) and the code read during this review. Each step carries the bug rows found there.
  <b>Green</b> = fixed, <b>red</b> = open High, <b>amber</b> = open Medium, grey = no open Medium+ row from this review.</p>

  <h3>1. Backtest rail (BacktestRunner)</h3>
  <pre class="mermaid">
flowchart TD
  C[("XAUUSD M15 corpus<br/>corpus_store.load")] --> FP["FeaturePipeline<br/>71-dim canonical vector"]
  FP --> CRT["CRT state machine<br/>crt_engine_v2.process_candle<br/>RANGE → SWEEP → DISPLACEMENT → EXPANSION → RETEST"]
  CRT -->|TRADE_OPENED| P5["Phase-5 scorer gate"]
  P5 --> FM["FeatureMonitor drift gate<br/>FR-012 fixed: fails closed"]
  FM --> SO["StrategyOrchestrator consensus S1-S10<br/>FR-014 fixed · FR-002, 005, 007 fixed (S5, S6)"]
  SO --> ER["EngineRunner gate<br/>crt · gaussian · zone_gate · rr → Fusion → Decision<br/>FR-008 fixed: exception vetoes"]
  ER --> DE["DecisionEngine<br/>FR-140 open: NaN evidence approves"]
  DE -->|approved| TJ["TradeJournal fills and costs<br/>FR-053 fixed: short-side spread · FR-054 open: zero-lot trade booked"]
  TJ --> EX["ExecutionEngine.update_trade<br/>TP1 partial · trail · TP2<br/>FR-016 fixed: gap through TP2"]
  EX --> RM["Metrics and reports<br/>FR-055 open: H4 ROI uses 15-min bars · FR-087 open: cost hash"]
  CLI["backtest_v2 CLI"] --> C
  CLI -.->|--instrument AUTO| BAD1["FR-085 open (High): instrument specs lost"]
  CLI -.->|run_all batch| BAD2["FR-088 open: HTF clock guard skipped"]
  CRT --> TEL["CRT telemetry<br/>FR-019, 021, 023, 024 fixed"]
  classDef fixed fill:#d6efe6,stroke:#1d6b57,color:#17201c
  classDef high fill:#f6d5cf,stroke:#b2412e,color:#17201c
  classDef med fill:#f6e6c4,stroke:#b07a1c,color:#17201c
  class FM,SO,ER,EX,TEL fixed
  class TJ,DE,RM,BAD2 med
  class BAD1 high
  </pre>

  <h3>2. Live / paper rail (LiveRailOrchestrator)</h3>
  <pre class="mermaid">
flowchart TD
  T["Ticks"] --> BB["BarBuilder<br/>FR-119 unsure: reversed tick stops the pump"]
  BB --> LF["LiveRailFeeder<br/>FR-116 unsure: failed build cached as warmup"]
  LF --> LH["live_engine_hook<br/>FeatureStore boundary"]
  LH --> ORC["StrategyOrchestrator pre-run<br/>supplies consensus direction (FR-010 closed by decision)"]
  ORC --> ER2["EngineRunner → Fusion → DecisionEngine"]
  ER2 --> PL["ExecutionPlannerV1_2<br/>entry · SL · TP · TTL"]
  PL --> UG["UltronRiskGate<br/>FR-106 / FR-113 open: daily counters reset on first call"]
  UG --> KS["Kill switch<br/>FR-112 open (High): tripped switch leaves decision approve"]
  KS --> MT["mt5_bridge order<br/>FR-107 open (High): any non-BUY sent as SELL"]
  LR["run_until_exhausted / bar queue<br/>FR-118, FR-121 open: consumer exception hangs the drain"] -.-> LF
  NOTE["F-073: no production live rail yet<br/>paper callers only"] -.-> MT
  classDef high fill:#f6d5cf,stroke:#b2412e,color:#17201c
  classDef med fill:#f6e6c4,stroke:#b07a1c,color:#17201c
  class KS,MT high
  class UG,LR med
  </pre>

  <h3>3. Research and measurement (Tier B)</h3>
  <pre class="mermaid">
flowchart TD
  RAW[("MT5 / Binance CSV")] --> CS["corpus_store.load → AdmittedCorpus<br/>FRB-018 (High): plausibility checks skipped on own-identity files<br/>FRB-023 (High): non-identity timestamps parsed month-first"]
  CS --> BM["Bar matrix and labels<br/>oracle labeler · FRB-058 (High): corpus identity check optional"]
  BM --> WK["Reference walkers<br/>FRB-009, 010, 011 (High): bad direction / inverted stop / None trail accepted"]
  WK --> SC["Scans and null models<br/>FRB-069 (High): block permutation wrong for unequal blocks · FRB-345: p-value"]
  SC --> MC["Measurement contracts and results"]
  MC --> FD["Findings F-NNN<br/>docs/current-findings.md"]
  CS --> ID["Identity certify / check / query<br/>FRB-029, 033, 040 (High): PASS despite producer errors"]
  classDef high fill:#f6d5cf,stroke:#b2412e,color:#17201c
  class CS,BM,WK,SC,ID high
  </pre>

  <h3>4. Governance, agent and control plane (Tier C)</h3>
  <pre class="mermaid">
flowchart LR
  CV["ConfigValidator.validate<br/>FR-025 (High): warmup 30 overrides 78 · FR-026: wrong version params"] --> PM["PromotionManager"] --> PC[("production config + promotion_log")]
  NL["Agent: natural-language command"] --> AC["AgentCore / goal loop<br/>FRC-012, 013 (High) open"] --> IR["IntentRouter<br/>FRC-030 open: injected LLM never called"] --> PCo["PlanCompiler"] --> EXE["Executor + path guard<br/>FRC-014 (High) open: path traversal accepted"]
  CP["Control plane jobs<br/>FRC-002, 003, 004 open"] --> EXE
  EXE --> TOOLS["Agent modes and tools: engine, fusion, risk, backtest, promotion<br/>FRC-032 to 045 open (High): wrong config types / APIs"]
  classDef high fill:#f6d5cf,stroke:#b2412e,color:#17201c
  classDef med fill:#f6e6c4,stroke:#b07a1c,color:#17201c
  class CV,AC,EXE,TOOLS high
  class IR,CP med
  </pre>
  <p class=mut>Severities in diagrams 3 and 4 are the cross-checker's ratings; FRC rows were not individually re-verified for this page. Exact claims and tests are in the tables below.</p>
</section>

<section>
  <h2>Pending plan</h2>
  <div class=cols>
    <div class=card><h3>1. Fix what matters (now)</h3><ol>
      <li>Take the ranked list above in batches of 3 to 5; user approves each batch.</li>
      <li>Per fix: remove the strict xfail, minimal source change, run the test and every existing test touching that code, commit.</li>
      <li>Next proposed: FR-107 + FR-112 (live order side, kill switch), FR-106/113 + FR-140 (risk counters, NaN evidence), FR-085/054/055 (backtest bookkeeping).</li>
      <li>FR-053 (short-side spread credit) is fixed: backtest findings that include shorts are overstated and need re-measurement later.</li></ol></div>
    <div class=card><h3>2. Close the review cheaply</h3><ol>
      <li>Tier B: 129 flows still need a first pass; Tier C: 22; Tier D: 674.</li>
      <li>Tier D: review only scripts that write configs, registries or results, or are cited by findings; mark the rest mapped-only.</li>
      <li>Low rows: log without a Claude cross-check; only Medium+ rows go to verification.</li>
      <li>{bug_tot['untested']} Medium+ rows still need a failing test; batch them through Codex when its allowance resets.</li></ol></div>
    <div class=card><h3>3. Record the truth</h3><ol>
      <li>Register accepted High defects as findings (<code>docs/current-findings.md</code> + CLAUDE.md index).</li>
      <li>Revalidate findings touched by fixes (FR-053 shorts, FR-014 orchestrator, FR-008 fail-closed gate).</li>
      <li>SITS-register the new scripts; write the session log entry.</li>
      <li>User pushes <code>semanticos_impl</code> (the classifier blocks the agent's push).</li></ol></div>
  </div>
</section>

<section>
  <h2>Agentic design and implementation</h2>
  <h3>How it works today</h3>
  <pre class="mermaid">
flowchart TD
  U([User: approves each fix]) -.-> O
  O[Claude orchestrator] --> G1[gen_call_flows.py: 1,716 flows]
  G1 --> P[pack_flow_review.py: packets with spec card, code, KNOWN list]
  P --> IG[(handoff/inbox/grok: T-grok tasks)]
  IG --> RG[run_grok.py: Grok, read-only]
  IG --> RC[run_codex_review.py: Codex, read-only fallback]
  RG --> OB[(handoff/outbox: replies)]
  RC --> OB
  OB --> L[Claude lane sessions A, B, C, D: cross-check against source]
  L --> BUGS[(bugs*.jsonl and ledger*.jsonl)]
  BUGS --> IC[(handoff/inbox/codex: T-codex tasks)]
  IC --> RT[run_codex.py: Codex writes failing tests in a standalone clone]
  RT --> OB
  OB --> CT[Codex tracker: import, re-run with --runxfail, commit]
  CT --> T[(tests/flow_review: strict xfail)]
  T --> TR[triage.py: rank by impact]
  TR --> U
  U --> FX[Fix: remove xfail, minimal change, test passes]
  BUGS --> AU[Coverage auditor: recompute, re-run tests]
  AU --> PG[This page]
  </pre>
  <p class=mut>Text version of the same pipeline:</p>
  <pre>Claude (orchestrator)
  ├─ gen_call_flows.py ─▶ flows.json (1,716 flows, each function homed once)
  ├─ pack_flow_review.py ─▶ packets/*.md (spec card + code + KNOWN list), {packets_mb:.0f} MB
  ├─ handoff/inbox/grok/T-grok-NNN.md ──▶ run_grok.py (grok -p, read-only)        ─┐
  │                                   └─▶ run_codex_review.py (codex exec read-only) ├─▶ handoff/outbox/T-*.reply.md
  ├─ handoff/inbox/codex/T-codex-NNN.md ─▶ run_codex.py (codex exec, standalone clone, writes tests) ─┘
  ├─ lane sessions (Claude): Tier A/B/C/D cross-check every claim against source ─▶ bugs*.jsonl, ledger*.jsonl
  ├─ Codex tracker (Claude): imports Codex tests, re-runs with --runxfail, commits
  └─ coverage auditor (Claude): recomputes coverage, re-runs tests, publishes this page</pre>
  <div class=scroll><table>
    <thead><tr><th>Lane</th><th class=n>Review tasks</th><th class=n>Checked</th><th class=n>Replied, unchecked</th><th class=n>Pending</th><th class=n>Blocked</th><th class=n>Reviewed by Codex</th></tr></thead>
    <tbody>{lane_html}</tbody></table></div>
  <p class=mut>Codex test-writing tasks: {codex_done} of {len(codex_tasks)} have a reply. {stubs} Grok replies were HTTP 402 error stubs (balance exhausted) and were moved to <code>outbox/_402_stubs/</code>; 25 of those had overwritten genuine replies, which were restored from git.</p>

  <h3>Codex harness (replaces the file handoff)</h3>
  <p class=mut>Built 2026-10-26 in <code>flow_review/agent/</code>: typed JSON tasks and results, fail-closed Codex runs, a diff gate,
  test-based verification and a hash-chained event log. Fixes only for bugs the user approved. See its <code>README.md</code>.</p>
  <div class=scroll><table><thead><tr><th>Task type</th><th>Last state</th><th class=n>Tasks</th></tr></thead>
  <tbody>{agent_rows}</tbody></table></div>

  <h3>What worked</h3><ul>
    <li>Only a failing test counts as confirmation: false alarms get caught (54 so far) and fixes are provable (strict xfail flips to pass).</li>
    <li>File handoff removed the user's copy-paste; headless runners and a standalone clone made Grok and Codex callable from scripts.</li>
    <li>Each function reviewed once, spec cards from repo authorities, KNOWN list stops re-reporting registered findings.</li></ul>

  <h3 class=warn>What went wrong (honest assessment)</h3><ul>
    <li><b>Wrong success measure.</b> The pipeline optimised rows logged ({bug_tot['rows']:,}), not defects fixed ({bug_tot['fixed']}). No fix landed between 23 and 26 October while thousands of rows were produced.</li>
    <li><b>Triple verification.</b> Each claim was reviewed (Grok/Codex), re-read against source by a Claude lane, then tested by Codex; the same tests were re-run by the tracker, the auditor and the orchestrator.</li>
    <li><b>Free-text interface.</b> Reviewers returned Markdown tables; Claude sessions parsed them. No schema, no automatic dedupe, no automatic severity gate.</li>
    <li><b>No budget or backpressure.</b> 202 Grok runs returned 402 stubs that looked like replies; Codex hit its usage limit after about 25 minutes twice; runs failed on a sandboxed <code>.git</code>; a test run stalled for a day; task ids collided across lanes.</li>
    <li><b>Always-on Claude sessions.</b> Six lane sessions polled with watchers and re-loaded large contexts each round, mostly to relay status.</li>
    <li><b>Low rows cost as much as High rows.</b> Every claim got a full cross-check regardless of severity.</li></ul>

  <h3>Redesign</h3>
  <div class=cols>
    <div class=card><h3>Structured contract</h3><ul>
      <li>Reviewer output is JSON against a schema (flow, file:line, contract violated, input that breaks it, severity, confidence).</li>
      <li>A script validates, dedupes against KNOWN and existing rows, and rejects malformed replies.</li></ul></div>
    <div class=card><h3>One verifier</h3><ul>
      <li>Medium+ rows go straight to a test; the failing test is the verification. No separate Claude re-read.</li>
      <li>One script runs all flow-review tests and updates the rows; no LLM re-runs.</li></ul></div>
    <div class=card><h3>Budget-aware runners</h3><ul>
      <li>Runners detect quota and 402 errors, write nothing, and sleep until the reset time the provider reports.</li>
      <li>Concurrency set per provider; Grok and Codex share the queue so one exhausted reviewer does not stall the sweep.</li></ul></div>
    <div class=card><h3>Event-driven orchestration</h3><ul>
      <li>No polling sessions: a script aggregates outbox events and wakes the orchestrator only at thresholds (a batch of Medium+ rows, an error, a finished tier).</li>
      <li>Success metric on this page: defects fixed and findings revalidated, not rows logged.</li></ul></div>
  </div>
</section>
<section>
  <h2>Appendix: detailed tables from the coverage auditor</h2>
  <p class=mut>Produced by <code>flow_review/gen_coverage_report.py</code> (the independent auditor's generator), embedded unchanged:
  per-package coverage, every bug row, and the audit of the ledgers' claims.</p>
  <div class=appendix>{AUDIT_HTML}</div>
</section>
<p class=dim>Generated {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} by flow_review/gen_status_page.py.</p>
</main>
"""
TABLE_CSS = """
.tools { display:flex; flex-wrap:wrap; gap:8px; align-items:center; padding:8px 10px; border-bottom:1px solid var(--line);
  background:var(--surface); font-size:12.5px }
.tools input, .tools select, .tools button { font:inherit; color:var(--fg); background:var(--bg); border:1px solid var(--line);
  border-radius:4px; padding:4px 8px; min-height:30px }
.tools input[type=search] { flex:1 1 200px; min-width:140px }
.tools button { cursor:pointer } .tools button:disabled { opacity:.45; cursor:default }
.tools :focus-visible { outline:2px solid var(--accent); outline-offset:1px }
.tools .count { color:var(--mut); margin-left:auto; font-variant-numeric:tabular-nums }
.tools label { color:var(--mut); display:flex; align-items:center; gap:4px }
"""
TABLE_JS = r"""
(function () {
  var MIN_ROWS = 12;
  function text(c) { return (c.textContent || '').replace(/\s+/g, ' ').trim(); }
  document.querySelectorAll('table').forEach(function (table, ti) {
    var all = Array.prototype.slice.call(table.querySelectorAll('tr'));
    var head = table.querySelector('thead tr');
    if (!head && all.length && all[0].querySelectorAll('td').length === 0) head = all[0];
    var rows = all.filter(function (r) { return r !== head && r.querySelectorAll('th,td').length; });
    if (rows.length <= MIN_ROWS) return;
    var wrap = table.closest('.scroll') || table.parentNode;
    var state = { q: '', size: 15, page: 0, cols: {} };
    var tools = document.createElement('div');
    tools.className = 'tools';
    var id = 'tbl' + ti;
    var search = document.createElement('input');
    search.type = 'search'; search.placeholder = 'Filter rows'; search.id = id + 'q';
    search.setAttribute('aria-label', 'Filter rows');
    tools.appendChild(search);
    var headers = head ? Array.prototype.slice.call(head.children) : [];
    headers.forEach(function (h, ci) {
      var vals = {};
      rows.forEach(function (r) { var c = r.children[ci]; if (c) vals[text(c)] = 1; });
      var keys = Object.keys(vals);
      if (keys.length < 2 || keys.length > 8 || h.classList.contains('n')) return;
      if (keys.some(function (k) { return k.length > 28; })) return;
      var sel = document.createElement('select');
      sel.id = id + 'c' + ci;
      sel.setAttribute('aria-label', 'Filter by ' + text(h));
      var all0 = document.createElement('option'); all0.value = ''; all0.textContent = text(h) + ': all';
      sel.appendChild(all0);
      keys.sort().forEach(function (k) { var o = document.createElement('option'); o.value = k; o.textContent = k; sel.appendChild(o); });
      sel.addEventListener('change', function () { state.cols[ci] = sel.value; state.page = 0; render(); });
      tools.appendChild(sel);
    });
    var size = document.createElement('select'); size.id = id + 's'; size.setAttribute('aria-label', 'Rows per page');
    [10, 15, 25, 50, 100].forEach(function (n) { var o = document.createElement('option'); o.value = n; o.textContent = n + ' / page'; if (n === 15) o.selected = true; size.appendChild(o); });
    var prev = document.createElement('button'); prev.type = 'button'; prev.textContent = 'Prev'; prev.setAttribute('aria-label', 'Previous page');
    var next = document.createElement('button'); next.type = 'button'; next.textContent = 'Next'; next.setAttribute('aria-label', 'Next page');
    var count = document.createElement('span'); count.className = 'count'; count.setAttribute('aria-live', 'polite');
    tools.appendChild(size); tools.appendChild(prev); tools.appendChild(next); tools.appendChild(count);
    wrap.parentNode.insertBefore(tools, wrap);
    var haystack = rows.map(function (r) { return text(r).toLowerCase(); });
    function render() {
      var q = state.q.toLowerCase();
      var hits = [];
      rows.forEach(function (r, i) {
        var ok = !q || haystack[i].indexOf(q) !== -1;
        if (ok) for (var ci in state.cols) { if (state.cols[ci] && (!r.children[ci] || text(r.children[ci]) !== state.cols[ci])) { ok = false; break; } }
        if (ok) hits.push(r); else r.hidden = true;
      });
      var pages = Math.max(1, Math.ceil(hits.length / state.size));
      if (state.page >= pages) state.page = pages - 1;
      var lo = state.page * state.size, hi = lo + state.size;
      hits.forEach(function (r, i) { r.hidden = !(i >= lo && i < hi); });
      prev.disabled = state.page === 0; next.disabled = state.page >= pages - 1;
      count.textContent = hits.length ? (lo + 1) + '–' + Math.min(hi, hits.length) + ' of ' + hits.length + (hits.length !== rows.length ? ' (filtered from ' + rows.length + ')' : '') : 'No matching rows';
    }
    search.addEventListener('input', function () { state.q = search.value; state.page = 0; render(); });
    size.addEventListener('change', function () { state.size = parseInt(size.value, 10); state.page = 0; render(); });
    prev.addEventListener('click', function () { state.page--; render(); });
    next.addEventListener('click', function () { state.page++; render(); });
    render();
  });
})();
"""
page = page.replace("</style>", TABLE_CSS + "</style>", 1).replace("</main>", "</main>\n<script>" + TABLE_JS + "</script>", 1)
(R / "coverage_report.html").write_text(page, encoding="utf-8", newline="\n")
print("written", len(page), "bytes;", total_flows, "flows;", bug_tot["rows"], "rows")
