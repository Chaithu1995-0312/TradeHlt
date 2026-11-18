"""
build_context.py  —  the Context Compiler ("Compile" trigger)
=============================================================
Regenerate the **Portable Mind**: a small set of derived context files under context/ that you
paste into any external model (DeepSeek / Gemini / ChatGPT / Claude) so they share one reality.

WHY (MULTI_LLM_PROTOCOL.md §5 rule 1): context/*.md are a DERIVED VIEW, never a source of truth.
The truth lives in CLAUDE.md, docs/current-findings.md, configs/production/ACTIVE_VERSION, and the
queue. This script reads those canonical sources and renders the views. It does not duplicate or
fork them — edit the source, then re-Compile. context/*.md is gitignored (a disposable export).

Mirrors scripts/analysis/gen_citation_map.py: stdlib only, deterministic (no timestamps; same
inputs -> byte-identical output), GENERATED header stamped on every file, `--check` mode.

Outputs (context/):
  01_GLOBAL_CONTEXT.md       <- docs/architecture/goal.md + CLAUDE.md Project Summary + doctrine map
  02_CURRENT_STATE.md        <- ACTIVE_VERSION + branch + latest SESSION LOG + NEXT_10 from the queue
  03_FINDINGS.md             <- docs/current-findings.md (non-terminal) + Repository Truths Index
  04_DEPENDENCY_AND_INTENT.md<- docs/intent/* titles + pointers to the generated maps
  05_HANDOFF.md              <- protocol summary + role one-liners + HANDOFF.md live state

Usage:
  python scripts/context/build_context.py            # write context/*.md
  python scripts/context/build_context.py --check     # print all files to stdout, write nothing
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OUT_DIR = _REPO_ROOT / "context"

# Optional: the multi-LLM discussion digest (context/06). Guarded so the compiler still runs
# even if src/ is unavailable (e.g. the script copied elsewhere) — falls back to a placeholder.
sys.path.insert(0, str(_REPO_ROOT / "src"))
try:
    from multi_llm.discussion import render_digest_from_ledger as _discussion_digest
except Exception:  # noqa: BLE001
    _discussion_digest = None

_CLAUDE_MD = _REPO_ROOT / "CLAUDE.md"
_GOAL = _REPO_ROOT / "docs" / "architecture" / "goal.md"
_FINDINGS = _REPO_ROOT / "docs" / "current-findings.md"
_ACTIVE_VERSION = _REPO_ROOT / "configs" / "production" / "ACTIVE_VERSION"
_SESSION_LOG = _REPO_ROOT / "assistant_project.md"
_QUEUE = _REPO_ROOT / "multi_llm" / "build_queue.jsonl"
_HANDOFF = _REPO_ROOT / "HANDOFF.md"
_INTENT_DIR = _REPO_ROOT / "docs" / "intent"
_ROLES_DIR = _REPO_ROOT / "multi_llm" / "roles"
_LEDGER = _REPO_ROOT / "multi_llm" / "turn_ledger.jsonl"

_SESSION_ENTRIES = 5      # how many recent SESSION LOG entries to surface
_NEXT_STEPS = 10          # NEXT_10_STEPS


# --------------------------------------------------------------------------- helpers
def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _between(text: str, start_contains: str, stop_prefixes: tuple[str, ...]) -> str:
    """Lines from the one containing `start_contains` up to (excluding) the next line that
    startswith any of `stop_prefixes`. Empty string if the start marker is absent."""
    lines = text.splitlines()
    out: list[str] = []
    capturing = False
    for ln in lines:
        if not capturing:
            if start_contains in ln:
                capturing = True
                out.append(ln)
            continue
        if any(ln.startswith(p) for p in stop_prefixes):
            break
        out.append(ln)
    return "\n".join(out).strip()


def _git_branch() -> str:
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=_REPO_ROOT, capture_output=True, text=True, timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _header(title: str, sources: list[Path]) -> str:
    src = ", ".join(p.relative_to(_REPO_ROOT).as_posix() for p in sources)
    return (
        f"# {title}\n\n"
        "> **GENERATED — do not edit by hand.** Regenerate with "
        "`python scripts/context/build_context.py` (the `Compile` trigger).\n"
        ">\n"
        "> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is "
        "never authoritative on conflict). Edit the source, then re-Compile.\n"
        f">\n> **Sources:** {src}\n"
    )


def _recent_session_entries(n: int) -> list[dict]:
    text = _read(_SESSION_LOG)
    if not text:
        return []
    blocks = [b for b in re.split(r"^---\s*$", text, flags=re.MULTILINE)
              if "SESSION LOG ENTRY" in b]
    out: list[dict] = []
    for b in blocks:
        def _field(label: str) -> str:
            m = re.search(rf"^{label}:\s*(.+)$", b, flags=re.MULTILINE)
            return m.group(1).strip() if m else ""
        out.append({"date": _field("Date"), "topic": _field("Topic"),
                    "next": _field("Next Step")})
    # The log is not in date order (merged worktrees append older blocks below newer ones), so
    # take the newest n by the Date field: day, then a clock time when one is written. The sort
    # is stable, so same-day entries without a time keep their file order.
    def _key(e: dict) -> tuple:
        d = e["date"]
        t = re.search(r"\b(\d{1,2}:\d{2})\b", d)
        return (d[:10], t.group(1).zfill(5) if t else "")
    return sorted(out, key=_key)[-n:]


_RESULTS = _REPO_ROOT / "results"
_RECENT_RUNS = 5          # newest backtest runs (by run folder name) to surface


def _active_config_path() -> Path | None:
    version = _read(_ACTIVE_VERSION).strip()
    p = _REPO_ROOT / "configs" / "production" / f"{version}.json"
    return p if version and p.exists() else None


def _active_account_lines() -> list[str]:
    """The active account and the firm rules it is judged by, read from the active config."""
    p = _active_config_path()
    if p is None:
        return ["[active config not found]"]
    cm = json.loads(p.read_text(encoding="utf-8")).get("capital_management") or {}
    acc_id = cm.get("active_account")
    acc = (cm.get("accounts") or {}).get(acc_id) if acc_id else None
    if not acc:
        return [f"- **active account:** `{acc_id}` [not declared under capital_management.accounts]"]
    lines = [f"- **active account:** `{acc_id}` — {acc.get('label', '')}",
             f"- **capital:** {acc.get('total_capital_inr')} INR"]
    fr = acc.get("firm_rules")
    if fr:
        lines.append(f"- **firm rules:** {fr.get('firm')} {fr.get('program')}: target ${fr.get('profit_target_usd')}, "
                     f"daily loss ${fr.get('daily_loss_limit_usd')}, max loss ${fr.get('max_loss_usd')}, "
                     f"min trading days {fr.get('min_trading_days')}, period {fr.get('period_calendar_days')} days")
    own = {k: acc[k] for k in ("max_sl_fraction_of_trade", "max_daily_loss_pct", "max_portfolio_risk_pct")
           if k in acc}
    if own:
        lines.append("- **own limits:** " + ", ".join(f"{k} {v}" for k, v in own.items()))
    return lines


def _queue_counts() -> dict:
    text = _read(_QUEUE)
    counts: dict = {}
    active: list[dict] = []
    for ln in text.splitlines():
        if ln.strip():
            r = json.loads(ln)
            counts[r.get("status")] = counts.get(r.get("status"), 0) + 1
            if r.get("status") in ("in_progress", "testing", "open"):
                active.append(r)
    return {"counts": dict(sorted(counts.items(), key=lambda kv: str(kv[0]))), "active": active}


def _recent_runs(n: int) -> list[dict]:
    """Newest backtest runs under results/ (run_* folders at the top level or one folder down,
    ordered by folder name = run id) from their run manifests. results/ is not tracked, so this
    section reflects the machine that compiled it."""
    if not _RESULTS.is_dir():
        return []
    found = [p for pattern in ("run_*", "*/run_*") for p in _RESULTS.glob(pattern)
             if (p / "run_manifest.json").is_file()]
    out = []
    for d in sorted(found, key=lambda p: (p.name, p.as_posix()), reverse=True)[:n]:
        try:
            m = json.loads((d / "run_manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        corpus = m.get("corpus") or {}
        prov = m.get("provenance") or {}
        window = prov.get("window") or {}
        code = prov.get("code") or {}
        trades = None
        summ = d / f"{m.get('instrument', '')}_summary.json"
        if summ.is_file():
            try:
                trades = json.loads(summ.read_text(encoding="utf-8")).get("approved_trades")
            except (OSError, ValueError):
                trades = None
        out.append({"run_id": m.get("run_id"), "instrument": m.get("instrument"),
                    "config": (m.get("fingerprint") or {}).get("config_version"),
                    "start": str(corpus.get("start", ""))[:10], "end": str(corpus.get("end", ""))[:10],
                    "trades": trades, "git": (code.get("git_head") or "")[:8] or "not recorded",
                    "dirty": code.get("tree_dirty"),
                    "parent": window.get("parent_corpus_identity")})
    return out


def _queue_pending(n: int) -> list[dict]:
    text = _read(_QUEUE)
    if not text:
        return []
    rows = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    pending = [r for r in rows if r.get("status") == "pending"]
    return pending[:n]


def _first_heading(text: str) -> str:
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("#"):
            return s.lstrip("# ").strip()
    return ""


# --------------------------------------------------------------------------- renderers
def _render_global() -> str:
    goal = _between(_read(_GOAL), "## 1. The goal in one paragraph",
                    ("## 2.", "## 1.1", "---")) or "[goal.md §1 not found]"
    summary = _between(_read(_CLAUDE_MD), "## 1. Project Summary",
                       ("## 2.", "---")) or "[CLAUDE.md §1 not found]"
    parts = [_header("01 · Global Context", [_GOAL, _CLAUDE_MD])]
    parts.append("## Goal (plain language)\n\n" + goal)
    parts.append("## What the system is\n\n" + summary)
    parts.append(
        "## Operating doctrines (full text in CLAUDE.md — read there, do not re-derive)\n\n"
        "- §4.0 ORIENT_RUNTIME + Runtime Truth Precedence (branch-scoped, file-driven)\n"
        "- §6.1 Intelligence Compounding (zero intelligence loss; goal-first ROI)\n"
        "- §6.2 Repository Truth Maintenance (zero silent truth divergence)\n"
        "- §6.5 Config-First + Authority Ladder (evidence > doctrine; authority is earned)\n"
        "- §12 Trigger Vocabulary · §13 Multi-LLM Layer\n"
    )
    return "\n\n".join(parts).rstrip() + "\n"


def _render_current_state() -> str:
    active = _read(_ACTIVE_VERSION).strip() or "[ACTIVE_VERSION not found]"
    branch = _git_branch()
    cfg_path = _active_config_path()
    parts = [_header("02 · Current State",
                     [_ACTIVE_VERSION] + ([cfg_path] if cfg_path else []) + [_SESSION_LOG, _QUEUE])]
    parts.append(
        "## Runtime truth (Tier 0)\n\n"
        f"- **ACTIVE_VERSION:** `{active}`  (branch-scoped — see CLAUDE.md §4.0)\n"
        f"- **git branch:** `{branch}`\n"
    )
    parts.append("## Account the goal is judged on\n\n" + "\n".join(_active_account_lines()))

    q = _queue_counts()
    if q["counts"]:
        lines = ["## Queue status (multi_llm/build_queue.jsonl)", "",
                 "- " + ", ".join(f"{k}: {v}" for k, v in q["counts"].items())]
        if q["active"]:
            lines += ["", "In progress / testing / open:", ""]
            lines += [f"- `{r['id']}` [{r.get('status')}] {r.get('title', '')}" for r in q["active"]]
        parts.append("\n".join(lines))

    runs = _recent_runs(_RECENT_RUNS)
    lines = [f"## Latest backtest runs (newest {_RECENT_RUNS} run folders under results/; results/ is not tracked)", "",
             "git / dirty read `not recorded` / `None` for runs made before the manifest's provenance "
             "block (2026-11-16).", ""]
    if runs:
        lines += ["| run | instrument | bars from | to | trades | config | git | dirty | window of |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in runs:
            lines.append(f"| {r['run_id']} | {r['instrument']} | {r['start']} | {r['end']} | {r['trades']} | "
                         f"{r['config']} | {r['git']} | {r['dirty']} | {r['parent'] or 'whole corpus'} |")
    else:
        lines.append("[no run manifests under results/]")
    parts.append("\n".join(lines))

    entries = _recent_session_entries(_SESSION_ENTRIES)
    if entries:
        lines = [f"## Recent SESSION LOG (last {len(entries)})", ""]
        for e in entries:
            lines.append(f"- **{e['date']}** — {e['topic']}")
            if e["next"]:
                lines.append(f"  - next: {e['next']}")
        parts.append("\n".join(lines))
    else:
        parts.append("## Recent SESSION LOG\n\n[assistant_project.md not found]")

    pending = _queue_pending(_NEXT_STEPS)
    if pending:
        lines = [f"## NEXT_10_STEPS (from multi_llm/build_queue.jsonl)", "",
                 "The first pending stories in queue order. Status is as recorded in the queue; "
                 "it is not checked against the code.", ""]
        for r in pending:
            conf = f" · conf {r['confidence']}%" if r.get("confidence") is not None else ""
            lines.append(f"- `{r['id']}` (Epic {r.get('epic')}) {r.get('title','')}{conf}")
        parts.append("\n".join(lines))
    else:
        parts.append("## NEXT_10_STEPS\n\n[build_queue.jsonl empty — run "
                     "`python scripts/context/seed_build_queue.py`]")
    return "\n\n".join(parts).rstrip() + "\n"


def _render_findings() -> str:
    findings = _between(_read(_FINDINGS), "## Findings (non-terminal)",
                        ("## Terminal", "## Funding", "## Schema")) \
        or "[current-findings.md non-terminal section not found]"
    # The index table moved from CLAUDE.md into the findings doc on 2026-11-18; the Closure &
    # Authority Index stays in CLAUDE.md. Render both, as before.
    index = _between(_read(_FINDINGS), "## Repository Truths Index",
                     ("## Schema", "---")) \
        or "[current-findings.md Repository Truths Index not found]"
    closure = _between(_read(_CLAUDE_MD), "### Closure & Authority Index",
                       ("## 6.3", "---\n\n## 6.3")) \
        or "[CLAUDE.md Closure & Authority Index not found]"
    truths = index.rstrip() + "\n\n" + closure
    parts = [_header("03 · Findings & Evidence", [_FINDINGS, _CLAUDE_MD])]
    parts.append("## Repository Truths Index (thin)\n\n" + truths)
    parts.append("## Findings — full record (non-terminal)\n\n" + findings)
    return "\n\n".join(parts).rstrip() + "\n"


def _render_dependency_intent() -> str:
    ontology_path = _REPO_ROOT / "configs/formulas/market_ontology.yaml"
    trace_path = _REPO_ROOT / "src/research/trade_trace/trade_trace.schema.json"
    parts = [_header("04 · Dependency & Intent", [_INTENT_DIR, ontology_path, trace_path])]
    intents = sorted(_INTENT_DIR.glob("*.md")) if _INTENT_DIR.exists() else []
    if intents:
        lines = ["## Intent contracts (docs/intent/)", ""]
        for p in intents:
            lines.append(f"- `{p.name}` — {_first_heading(_read(p)) or '(no heading)'}")
        parts.append("\n".join(lines))
    else:
        parts.append("## Intent contracts\n\n[docs/intent/ not found]")
    parts.append(
        "## Dependency & flow maps (authoritative — load on demand, not inlined)\n\n"
        "- `docs/architecture/code-map.generated.md` — module dependency map\n"
        "- `docs/architecture/signal-flow.md` — candle→order end-to-end flow\n"
        "- `docs/architecture/service-boundary-map.md` — service contracts\n"
        "- `docs/architecture/citation-map.generated.md` — symbol → citing docs\n"
    )
    # These are derived identity declarations, never runtime or equality authority.
    import yaml
    ontology = yaml.safe_load(_read(ontology_path))
    inventory = ontology.get("decision_chain_inventory") or {}
    if inventory:
        lines = ["## Decision-chain identity registry", "",
                 "Registration and equality are separate. EQUAL is scoped to the cited dual proof.",
                 "Unverified quantities do not acquire a proof through this digest.", "",
                 "| Step | Identity | Unit | Verdict | Producer |",
                 "|---|---|---|---|---|"]
        for name, row in inventory.items():
            lines.append(f"| {name} | {row['formula_id']} | {row['unit']} | {row['verdict']} | {row['producer']['reference']} |")
        parts.append("\n".join(lines))
    thresholds = ontology.get("decision_chain_thresholds") or {}
    if thresholds:
        lines = ["## Registered threshold catalog", "",
                 "All search ranges remain UNDECLARED. No grid is authorized.", "",
                 "| Knob group | Identity | Owning formula | Unit | Current value |",
                 "|---|---|---|---|---|"]
        for row in thresholds.values():
            lines.append(f"| {row['knob_group']} | {row['id']} | {row['owning_formula_id']} | {row['units']} | {row['active_value']} |")
        parts.append("\n".join(lines))
    if trace_path.is_file():
        trace = json.loads(_read(trace_path))
        fields = sorted(trace.get("properties") or {})
        parts.append("## Trade trace schema\n\nSource: " + trace_path.relative_to(_REPO_ROOT).as_posix()
                     + "\n\nFields: " + ", ".join(fields)
                     + "\n\nREPORTED values and registry membership do not certify semantic equality or source identity.")
    return "\n\n".join(parts).rstrip() + "\n"


def _render_handoff() -> str:
    parts = [_header("05 · Handoff & Protocol", [_ROLES_DIR, _HANDOFF])]
    roles = sorted(_ROLES_DIR.glob("ROLE_*.md")) if _ROLES_DIR.exists() else []
    if roles:
        lines = ["## Roles (frozen — multi_llm/roles/)", ""]
        for p in roles:
            lines.append(f"- `{p.name}` — {_first_heading(_read(p)) or '(no heading)'}")
        parts.append("\n".join(lines))
    parts.append(
        "## Mandatory response block (every model, every turn)\n\n"
        "```\nCURRENT_TASK:\nNEXT_10_STEPS:\nCONTEXT_DELTA:\nFOR_NEXT_MODEL:\n"
        "PROMPT_FOR_NEXT_MODEL:\nCONFIRMATION:\n```\n\n"
        "Flow: DeepSeek→Gemini→ChatGPT→Claude→Tests/Findings→Gemini. "
        "Full mandate: `multi_llm/MULTI_LLM_PROTOCOL.md`."
    )
    handoff = _read(_HANDOFF).strip()
    parts.append("## Live handoff state (HANDOFF.md)\n\n"
                 + (handoff if handoff else "[HANDOFF.md not found]"))
    return "\n\n".join(parts).rstrip() + "\n"


def _render_discussion() -> str:
    parts = [_header("06 · Multi-LLM Discussion (so far)", [_LEDGER])]
    if _discussion_digest is None:
        parts.append("_[discussion module unavailable]_")
    else:
        parts.append("## Discussion so far (rewind with "
                     "`python scripts/context/discussion.py --full`)\n\n" + _discussion_digest())
    return "\n\n".join(parts).rstrip() + "\n"


def build() -> dict[str, str]:
    """Pure: source files -> {filename: content}. No writes, no timestamps (deterministic)."""
    return {
        "01_GLOBAL_CONTEXT.md": _render_global(),
        "02_CURRENT_STATE.md": _render_current_state(),
        "03_FINDINGS.md": _render_findings(),
        "04_DEPENDENCY_AND_INTENT.md": _render_dependency_intent(),
        "05_HANDOFF.md": _render_handoff(),
        "06_DISCUSSION.md": _render_discussion(),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="print to stdout, write nothing")
    args = ap.parse_args()

    files = build()
    if args.check:
        for name, content in files.items():
            print(f"\n===== context/{name} =====\n")
            print(content)
        return
    _OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (_OUT_DIR / name).write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} files -> {_OUT_DIR.relative_to(_REPO_ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
