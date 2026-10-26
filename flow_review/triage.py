"""Rank confirmed bug rows by likely impact. Deterministic, no LLM. Writes flow_review/TRIAGE.md.
Score = severity x path weight, only rows with a failing test (codex_test) that are not fixed / false alarm,
penalised when the row says the code is dormant, orphaned or unreachable."""
import json
import pathlib
import re

R = pathlib.Path(__file__).resolve().parent
SEV = {"high": 3, "med": 2, "low": 1}
MONEY = ("src/runtime", "src/core", "src/engines", "src/execution", "src/strategies", "src/features",
         "src/config_layer", "src/inout", "src/live", "src/portfolio", "src/regime", "src/structure")
RESEARCH = ("src/research", "src/data_ingestion", "src/identity", "src/journal", "src/governance", "src/semantics")
DORMANT = re.compile(r"dormant|orphan|unreachable|not wired|no production|inert|test-only|probe", re.I)


def weight(path: str) -> float:
    p = path.replace("\\", "/")
    if p.startswith(MONEY):
        return 3.0
    if p.startswith(RESEARCH):
        return 2.0
    if p.startswith("src/"):
        return 1.0
    return 0.5


rows = []
for name in ("bugs", "bugs_B", "bugs_C", "bugs_D"):
    for line in (R / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        v = str(r.get("verdict", "")).upper()
        if v.startswith("FALSE") or str(r.get("fix_status") or "").upper().startswith(("FIXED", "CLOSED")):
            continue
        if not r.get("codex_test"):
            continue
        sev = str(r.get("severity") or r.get("grok_severity") or "low").split()[0].lower()[:3]
        sev = {"hig": "high", "med": "med", "low": "low"}.get(sev, "low")
        f = str(r.get("file", "")).split(":")[0].split(",")[0].strip()
        text = " ".join(str(r.get(k, "")) for k in ("reach", "close_category", "claim", "source_check"))
        s = SEV[sev] * weight(f) * (0.4 if DORMANT.search(text) else 1.0)
        rows.append((s, r["id"], sev, f, str(r.get("claim", ""))[:150], str(r.get("codex_test"))[:70], bool(DORMANT.search(text))))
rows.sort(key=lambda t: (-t[0], t[1]))
out = ["# EPIC-86 triage: confirmed rows with a failing test, ranked by impact\n",
       f"{len(rows)} rows. Score = severity (1-3) x path weight (money path 3, research/governance 2, other src 1, scripts 0.5), x0.4 if the row says dormant/orphaned/probe.\n",
       "| # | Row | Sev | Score | File | Claim | Test |", "|---|---|---|---|---|---|---|"]
for i, (s, rid, sev, f, c, t, d) in enumerate(rows[:60], 1):
    out.append(f"| {i} | {rid} | {sev}{' (dormant?)' if d else ''} | {s:.1f} | `{f}` | {c.replace('|', '/')} | `{t}` |")
(R / "TRIAGE.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(rows), "ranked; top 60 in TRIAGE.md")
import collections
print(collections.Counter(round(t[0]) for t in rows).most_common(6))
