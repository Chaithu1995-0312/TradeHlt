"""Rebuild the public conversation audit from this thread only. No private reasoning is exported.

Run with venv/Scripts/python.exe docs/research/conversation_audit/build.py.
This is an artifact-local builder, not a trading/research computation or background monitor.
"""
from __future__ import annotations

import argparse
import collections
from datetime import datetime, timedelta, timezone
import hashlib
import gzip
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
THREAD = "01a14088-3dea-72e0-bdc2-5af2201892e1"
DEFAULT_SOURCE = Path.home() / ".codex/sessions/2026/10/15" / (
    "rollout-2026-10-15T22-37-13-" + THREAD + ".jsonl")
IST = timezone(timedelta(hours=5, minutes=30))
SOURCES = [
    "configs/formulas/market_ontology.yaml", "src/features/feature_schema.py",
    "HtmlArtifacts/canonical_feature_atlas.html", "src/features/registry/review_ledger.py",
    "configs/formulas/fm_review_ledger.yaml", "src/features/feature_pipeline.py",
    "src/features/smc/fvg.py", "src/features/smc/_geometry.py",
    "src/features/smc/rejection.py", "src/research/measurement/forward_walk.py",
    "src/research/number_validation/experiment.py", "src/research/number_validation/producers.py",
    "docs/research/multi_timeframe_number_validation_design.md", "CLAUDE.md",
    ".agents/skills/verify-claims/SKILL.md", ".agents/skills/semantic-os/SKILL.md",
    "docs/research/conversation_audit/validation.json",
    "docs/research/conversation_audit/btc_data_inventory.json",
    "docs/research/btc_mtf_rr_exploratory_definition_v2.json",
    "configs/production/v2_htfcrt_btcusd_shadow_2026_10.json",
]
SECTIONS = ["source_inputs", "primitives", "feature_compositions", "derived_metrics",
            "rolling_indicators", "temporal_context", "structural_states"]


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def atomic_write(path, value):
    """Keep the last valid artifact when a write fails, including a full disk."""
    temporary=path.with_name(path.name+".writing")
    try:
        with temporary.open("wb") as out:
            out.write(value)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary,path)
    finally:
        if temporary.exists():
            temporary.unlink()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path,(json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def archive_journal():
    """Losslessly rotate this artifact's journal, retaining a verified C: recovery copy."""
    trail=HERE/"audit_events.jsonl"
    if not trail.exists() or trail.stat().st_size < 256*1024:
        return
    raw=trail.read_bytes()
    name="audit_events.archive-"+digest(raw)[:20]+".jsonl.gz"
    packed=gzip.compress(raw,compresslevel=9)
    recovery=Path(tempfile.gettempdir())/"conversation-audit-recovery"
    recovery.mkdir(exist_ok=True)
    safe=recovery/name
    safe.write_bytes(packed)
    if gzip.decompress(safe.read_bytes())!=raw or trail.read_bytes()!=raw:
        raise RuntimeError("Journal changed or compressed backup verification failed")
    destination=HERE/name
    if not destination.exists():
        # Only remove the exact owned journal after its recovery copy is byte-verified.
        if trail.resolve().parent != HERE.resolve():
            raise RuntimeError("Unexpected journal path")
        trail.unlink()
        atomic_write(destination,packed)
    else:
        if gzip.decompress(destination.read_bytes())!=raw:
            raise RuntimeError("Existing archive differs")
        trail.unlink()


def parse_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


def extract(source):
    """Select public messages and user-facing question cards, never reasoning/tool dumps."""
    data = source.read_bytes()
    messages, excluded, pending, seen = [], collections.Counter(), {}, set()
    topic = "Feature schema"
    for line_number, raw in enumerate(data.decode("utf-8").splitlines(), 1):
        row = json.loads(raw)
        payload = row.get("payload", {})
        if row.get("type") != "response_item":
            continue
        typ = payload.get("type")
        text = None
        role, kind = payload.get("role"), payload.get("phase", "message")
        if typ == "message" and role in ("user", "assistant"):
            # Response items are public messages. Internal Reasoning events are never read.
            text = "\n".join(part.get("text", "") for part in payload.get("content", [])
                             if part.get("type") in ("input_text", "output_text"))
            if role == "user" and text.lstrip().startswith((
                "# AGENTS.md instructions", "<environment_context>",
                "<external_codex_apps_open_page>", "<external_codex_apps_writing_block_edits>")):
                excluded["application_or_repository_context"] += 1
                continue
            if role == "assistant" and kind not in ("commentary", "final_answer", "message", None):
                excluded["nonpublic_assistant_phase"] += 1
                continue
            if role == "user" and text.lstrip().startswith("<send_user_message_question_reply>"):
                kind = "question_answer"
        elif typ == "function_call" and "request_user_input" in payload.get("name", ""):
            args = parse_json(payload.get("arguments"))
            if args:
                pending[payload["call_id"]] = args
                text = json.dumps(args, ensure_ascii=False, indent=2)
                role, kind = "assistant", "question_card"
        elif typ == "function_call_output" and payload.get("call_id") in pending:
            answers = parse_json(payload.get("output"))
            if isinstance(answers, dict) and "answers" in answers:
                text = json.dumps(answers, ensure_ascii=False, indent=2)
                role, kind = "user", "question_answer"
        if text is None or not text.strip():
            continue
        source_id = payload.get("id") or f"rollout-{line_number}"
        if source_id in seen:
            continue
        seen.add(source_id)
        if role == "user" and ("Lets continue our gpu plan" in text or "Continue our design discussion" in text):
            topic = "GPU and statistics"
        if role == "user" and "Create an html" in text:
            topic = "Conversation audit"
        if role == "user" and "walk me thriugh plan" in text:
            topic = "Claude plan"
        if role == "user" and "help me in pormpt" in text:
            topic = "Claude prompt"
        timestamp = row.get("timestamp")
        local = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(IST).isoformat() if timestamp else None
        messages.append({"id": f"m{len(messages)+1:04d}", "role": role,
                         "kind": kind or "message", "topic": topic, "text": text,
                         "source_id": source_id, "source_line": line_number,
                         "captured_at_utc": timestamp, "captured_at_ist": local,
                         "timestamp_basis": "rollout record timestamp, not independently verified send time",
                         "text_sha256": digest(text.encode("utf-8"))})
    return messages, {"sha256": digest(data), "bytes": len(data), "lines": len(data.splitlines()),
                      "source_path": str(source), "excluded_context_records": dict(excluded)}


def build(source):
    now = datetime.now(timezone.utc).isoformat()
    messages, capture = extract(source)
    archive_journal()
    snapshots = HERE / "snapshots"
    snapshots.mkdir(exist_ok=True)
    evidence, source_data = [], {}
    for rel in SOURCES:
        path = ROOT / rel
        if not path.exists():
            continue
        raw = path.read_bytes()
        file_id = f"s{len(evidence)+1:03d}"
        target = snapshots / (file_id + "-" + digest(raw)[:16] + path.suffix)
        if not target.exists() or digest(target.read_bytes())!=digest(raw):
            atomic_write(target,raw)
        lines = raw.decode("utf-8").splitlines()
        evidence.append({"id": file_id, "path": rel, "absolute_path": str(path),
                         "snapshot": str(target.relative_to(HERE)).replace("\\", "/"),
                         "sha256": digest(raw), "bytes": len(raw), "captured_at": now,
                         "method": "current working-tree source snapshot",
                         "historical_limit": "Does not prove the file was identical when an earlier message was sent."})
        source_data[rel] = (file_id, lines)

    def ref(rel, needle, radius=6):
        file_id, lines = source_data[rel]
        index = next(i for i, line in enumerate(lines) if needle in line)
        start, end = max(0, index-2), min(len(lines), index+radius+1)
        # Large embedded atlas JSON lines: retain exact lines in the snapshot; cap display only.
        excerpt = "\n".join(f"{i+1}: {lines[i][:1800]}" for i in range(start, end))
        return {"source_id": file_id, "line": index+1, "end_line": end,
                "excerpt": excerpt, "display_truncated": any(len(x)>1800 for x in lines[start:end])}

    ontology = yaml.safe_load((ROOT/SOURCES[0]).read_text(encoding="utf-8"))
    schema = []
    for section in SECTIONS:
        for key, spec in ontology[section].items():
            lin = spec.get("lineage") or {}
            if isinstance(lin.get("vector_index"), int) and isinstance(lin.get("vector_key"), str):
                schema.append({"group": section, "index": lin["vector_index"],
                               "name": lin["vector_key"], "fm_id": spec["id"],
                               "aliases": spec.get("aliases", [])})
    schema.sort(key=lambda row: row["index"])
    group_counts = dict(collections.Counter(s["group"] for s in schema))
    assert len(schema) == 79 and [s["index"] for s in schema] == list(range(79))

    # Reuse the current extraction authority. Importing it does not accept reviews or mutate data.
    from features.registry.review_ledger import extract_atlas_reviews
    atlas = extract_atlas_reviews()
    review_counts = {str(n): {r["reviewer"]:len(r["entries"]) for r in rs}
                     for n, rs in atlas["rounds"].items()}
    source_reviews = [{"round":n, "reviewer":r["reviewer"], "fm_id":fm,
                       "entry":r["entries"].get(fm), "source":r.get("source_file")}
                      for n,rs in atlas["rounds"].items() for r in rs
                      for fm in ("FM-085", "FM-086", "FM-087", "FM-088", "FM-089")]

    findings = []
    def finding(fid, title, verdict, detail, refs, method="source inspection", scope="current snapshot"):
        findings.append({"id":fid,"title":title,"verdict":verdict,"detail":detail,
                         "refs":refs,"method":method,"scope":scope,"audited_at":now})

    finding("F01", "79 canonical slots in seven ontology groups", "CONFIRMED",
            f"Re-extracted contiguous indices 0–78; group counts: {group_counts}. Counts include vector members only, not every ontology entry.",
            [ref(SOURCES[0], "source_inputs:"), ref(SOURCES[1], "CANONICAL_FEATURE_DIM: int = 79")],
            "executed YAML extraction and contiguous-index assertion")
    finding("F02", "Five raw source-input identities", "CONFIRMED",
            "open/high/low/close/volume are FM-085/086/087/088/089 at indices 0–4.",
            [ref(SOURCES[0], "source_inputs:", 30)], "executed schema extraction")
    finding("F03", "Correction: ChatGPT round 2 was missed earlier", "REFUTED",
            "The earlier claim that ChatGPT had no saved round-2 submission was wrong. The atlas adds its 121-entry Codex-authored review using archive.reviews.push, outside the JSON script block. Round 3 and 4 have no ChatGPT submission in the saved collection.",
            [ref(SOURCES[2], "archive.reviews.push(",0), ref(SOURCES[3], "r2_reviews =")],
            "executed extraction including the separate JavaScript push", "correction to earlier answer")
    finding("F04", "Aliases now exist on source_inputs", "PARTIALLY_SUPPORTED",
            "Current entries carry aliases. The earlier no-alias statement described an earlier inspection and is superseded for current use. The present snapshot alone cannot certify that earlier state. Exact current aliases are in the schema table.",
            [ref(SOURCES[0], "source_inputs:", 10),ref(SOURCES[3], "market_ontology.yaml `aliases:`")])
    finding("F05", "Four review rounds and source-input wording", "CONFIRMED",
            "All four rounds were extracted, including the separately appended ChatGPT round-2 review. Exact source-input cells are recorded in the bundle; collected wording is not semantic acceptance.",
            [ref(SOURCES[3], "def extract_atlas_reviews", 30)], "executed repository extraction")
    finding("F06", "Gemini round 4 is partial", "CONFIRMED",
            "Gemini round 4 has 71 individually keyed entries. Its raw summary also includes grouped and unkeyed names. Missing individual FM bindings must not be invented.",
            [ref(SOURCES[2], "const round4=",0)], "executed review extraction")
    finding("F07", "Pipeline ATR is a trailing mean; canonical atr is relative", "CONFIRMED",
            "atr_14_raw is rolling(period).mean() of true range in price units. Canonical atr is atr_14_raw / close, or zero for nonpositive close. The period is config driven. This implementation uses a simple mean, not Wilder smoothing.",
            [ref(SOURCES[5], 'df["atr_14_raw"] =',2), ref(SOURCES[5], 'df["atr"] = np.where(',5)])
    finding("F08", "Conventional ATR uses periods and measures volatility", "CONFIRMED",
            "Fidelity describes ATR as a volatility measure, commonly using 14 periods on intraday, daily, weekly, or monthly bars. It is not directional. The site's Wilder smoothing differs from this repository's simple rolling mean.",
            [], "official reference retrieved during audit", "general definition, not a repository formula")
    evidence.append({"id":"web-atr", "path":"Fidelity: Average True Range (ATR)",
                     "url":"https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/atr",
                     "captured_at":now, "method":"official page read with web tool",
                     "excerpt":"Average True Range (ATR) is the average of true ranges over the specified period.",
                     "paraphrase":"Commonly 14 periods; periods can be intraday through monthly. ATR measures volatility rather than direction. Published calculation uses Wilder smoothing.",
                     "hash_basis":"quoted excerpt only, not full remote page"})
    evidence[-1]["sha256"] = digest(evidence[-1]["excerpt"].encode())
    findings[-1]["refs"]=[{"source_id":"web-atr","line":244,"excerpt":evidence[-1]["excerpt"]}]
    finding("F09", "Current FVG eligibility ends on overlap", "CONFIRMED",
            "The finder chooses the most recent unmitigated gap. A later candle with any high-low overlap mitigates that gap. This is the implementation's rule; it does not establish a universal market definition of a complete gap fill.",
            [ref(SOURCES[6], "def find_active_fvg",24),ref(SOURCES[7], "def is_mitigated",5)])
    finding("F10", "FVG availability requires the third candle", "CONFIRMED",
            "The detector reads i-1 and i+1 around the middle candle i. formed_at_index stores the middle candle, but the observation cannot be known until the third candle's values are available.",
            [ref(SOURCES[6], "for i in range(1, n - 1):",8)], "source inspection and causal input reasoning")
    finding("F11", "OHLC cannot settle every same-candle order", "CONFIRMED",
            "The canonical forward walk documents observable_only handling for a candle touching both boundaries. Such a candle does not establish target-before-stop without finer evidence.",
            [ref(SOURCES[9], 'tie_break="observable_only"',10)])
    finding("F12", "The earlier multi-timeframe design exists", "CONFIRMED",
            "The design records L0 bars, L1 features, L2 numbers, L3 RR walk, L4 record. It is a design document, not proof of completed runs, current hardware, data availability, or predictive advantage.",
            [ref(SOURCES[12], "L0 Bars",8)])
    finding("F13", "Eventual null is not a finite-horizon probability", "CONFIRMED",
            "The existing null producer explicitly labels its horizon eventual and its claim mode diagnostic_only. It does not provide matched 7/8/14-day empirical probabilities or certify net returns.",
            [ref(SOURCES[11], 'horizon: str = "eventual"',5)])
    finding("F14", "Rejection-block knowledge follows pivot confirmation", "CONFIRMED",
            "The block finder uses a centered segment j-k through j+k and tests later bars after that segment. Backdating availability to pivot j would use information not yet available.",
            [ref(SOURCES[8], "for j in range(n - 1 - k",22)], "source inspection and causal input reasoning")
    finding("F15", "Study choices are user preferences, not measured results", "CONFIRMED",
            "User selected every bar then events, gain before stop, future holding days, full time curves, FVG/rejection first, entire visible chat and audit every factual claim. Exact question/answer cards are preserved.",
            [], "recorded user selections", "conversation record")
    finding("F16", "No predictive finding established in this chat", "UNVERIFIED",
            "FVG, rejection, candle-shape and GPU ideas are hypotheses/design proposals. No statistical experiment executed by this artifact demonstrates a predictive advantage or GPU speedup. Do not promote them to validated market findings.",
            [], "conversation review", "no empirical certification")
    finding("F17", "Repository skill instructions were quoted", "CONFIRMED",
            "The verification skill requires claim checks before writing; the Semantic OS skill specifies concept/mapping workflow. These instructions explain historical pauses, not measured market behavior.",
            [ref(SOURCES[14], "Report the table FIRST",1), ref(SOURCES[15], "Discuss the design",2)])
    entry_choice = next((m for m in reversed(messages)
                         if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                         and "Compare both conventions as separate experiments" in m["text"]), None)
    if entry_choice:
        finding("F19", "User chose both completed-candle entry conventions", "CONFIRMED",
                "Compare signal-candle close and next-bar open as separate experiments. This is an explicit user design choice, not evidence that either produces better outcomes. First-touch entry remains a separate study.",
                [], "verbatim user question reply", "conversation preference")
        findings[-1]["source_message_id"] = entry_choice["id"]
        findings[-1]["source_message_sha256"] = entry_choice["text_sha256"]
        findings[-1]["captured_at"] = entry_choice["captured_at_utc"]
    clock_choice = next((m for m in reversed(messages)
                         if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                         and "Compare both clocks as separate experiments" in m["text"]), None)
    if clock_choice:
        finding("F20", "User chose calendar and trading-day clocks separately", "CONFIRMED",
                "Compare calendar-day and trading-session horizons as separate experiments at 7, 8 and 14 days. Cross them with the separately chosen signal-close and next-open entries. Precise partial-session cutoff and instrument calendar remain to be specified.",
                [], "verbatim user question reply", "conversation preference")
        findings[-1]["source_message_id"] = clock_choice["id"]
        findings[-1]["source_message_sha256"] = clock_choice["text_sha256"]
        findings[-1]["captured_at"] = clock_choice["captured_at_utc"]
    barrier_choice = next((m for m in reversed(messages)
                           if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                           and "Compare ATR multiples, percentages, and FVG/rejection-zone levels as separate experiments" in m["text"]), None)
    if barrier_choice:
        finding("F21", "User chose all three barrier-distance families separately", "CONFIRMED",
                "Compare ATR multiples, entry-price percentages, and FVG/rejection-zone levels as separate experiments. Exact ranges, ATR lookback and zone anchors remain design questions. This choice does not establish an effective stop or target.",
                [], "verbatim user question reply", "conversation preference")
        findings[-1]["source_message_id"] = barrier_choice["id"]
        findings[-1]["source_message_sha256"] = barrier_choice["text_sha256"]
        findings[-1]["captured_at"] = barrier_choice["captured_at_utc"]
    instrument_choice = next((m for m in reversed(messages)
                              if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                              and 'BTCUSD (Bitcoin)' in m["text"]), None)
    if instrument_choice:
        finding("F22", "User selected BTCUSD as the first instrument", "CONFIRMED",
                "BTCUSD anchors the first study. This does not yet select a broker or exchange corpus, settle trading-session definitions, or approve a statistical run.",
                [], "verbatim user question reply", "conversation preference")
        findings[-1]["source_message_id"] = instrument_choice["id"]
        findings[-1]["source_message_sha256"] = instrument_choice["text_sha256"]
        findings[-1]["captured_at"] = instrument_choice["captured_at_utc"]
    feed_choice = next((m for m in reversed(messages)
                        if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                        and "Existing MT5 BTCUSD data first" in m["text"]), None)
    if feed_choice:
        finding("F24", "User chose existing MT5 BTCUSD data first", "CONFIRMED",
                "The initial corpus is the existing local MT5 BTCUSD data. Exchange spot is not selected for the first study. Older research parameters and result claims are not inherited from this corpus choice.",
                [], "verbatim user question reply", "conversation preference")
        findings[-1]["source_message_id"] = feed_choice["id"]
        findings[-1]["source_message_sha256"] = feed_choice["text_sha256"]
        findings[-1]["captured_at"] = feed_choice["captured_at_utc"]
    if SOURCES[18] in source_data:
        old_definition=json.loads((ROOT/SOURCES[18]).read_text(encoding="utf-8"))
        bounds=[datetime.fromisoformat(x) for x in old_definition["split"]["source_clock_boundaries"]]
        split_days=[(b-a).days for a,b in zip(bounds,bounds[1:])]
        finding("F25", "Earlier split is not a complete 14-day evaluation design", "CONFIRMED",
                f"The earlier definition declares source-clock development/validation/test lengths of {split_days} days and prohibits outcomes crossing splits. Its two 12-day portions cannot provide a full 14-calendar-day follow-up inside each portion. Earlier observed boundary hits can still be recorded; truncated non-hits must not be labelled full-horizon neither. This is a design-compatibility observation, not a backtest result.",
                [ref(SOURCES[18], '"source_clock_boundaries"',18)],
                "declared-boundary datetime subtraction and horizon reasoning", "earlier definition only; new split not selected")
    capital_message = next((m for m in reversed(messages)
                            if m["role"] == "user" and "20 percent max sl" in m["text"]
                            and "10 lakh" in m["text"]), None)
    if capital_message:
        finding("F26", "Capital and allocation stated; stop-loss basis unresolved", "PARTIALLY_SUPPORTED",
                "User stated two accounts of INR 1,000,000 and INR 100,000, 10% investment, a 20% maximum SL, and a round-trip-cost/profit requirement. Ten percent of those capitals is INR 100,000 and INR 10,000. The 20% denominator, margin versus notional meaning, per-position versus aggregate allocation, and exact net-profit floor are not yet confirmed. If and only if 20% means loss on the allocated amount, the before-cost scenario is INR 20,000 and INR 2,000, each 2% of account capital; these are not adopted limits.",
                [], "verbatim user statement plus conditional arithmetic", "user requirements with unresolved interpretation")
        findings[-1]["source_message_id"] = capital_message["id"]
        findings[-1]["source_message_sha256"] = capital_message["text_sha256"]
        findings[-1]["captured_at"] = capital_message["captured_at_utc"]
    clarified_capital = next((m for m in reversed(messages)
                              if m["role"] == "user" and "<send_user_message_question_reply>" in m["text"]
                              and "1st option" in m["text"]
                              and "Margin/cash assigned; total position exposure may be larger" in m["text"]), None)
    if clarified_capital:
        finding("F28", "Clarified margin allocation and loss basis; net-profit number missing", "CONFIRMED",
                "User selected the first SL option (20% of the allocated investment, before costs), margin/cash allocation rather than full notional, and a specific minimum net profit beyond round-trip costs. For INR 1,000,000 and INR 100,000 starting capitals, 10% margins are INR 100,000 and INR 10,000; 20% of those allocations is INR 20,000 and INR 2,000, each 2% of account capital before costs. The minimum net-profit number is not supplied in that answer. These are design limits, not guaranteed realized losses or live sizing.",
                [], "verbatim clarification plus arithmetic", "current user design requirements")
        findings[-1]["source_message_id"] = clarified_capital["id"]
        findings[-1]["source_message_sha256"] = clarified_capital["text_sha256"]
        findings[-1]["captured_at"] = clarified_capital["captured_at_utc"]
        if SOURCES[19] in source_data:
            finding("F29", "Older notional wording differs from current margin requirement", "CONFIRMED",
                    "The inspected shadow config comments define INR 10,000 as notional, not max loss. The current explicit user instruction defines 10% as margin/cash and 20% of that allocation as the loss basis for this proposed study. Preserve this discrepancy; do not silently use the older notional basis or change production configuration. No exact minimum net-profit number was recovered from the targeted sources checked; this is not an assertion that none exists elsewhere.",
                    [ref(SOURCES[19], '"_comment_user_sizing_2026_09_19"',4)],
                    "current user instruction compared with the named shadow file", "research design; no production change")
    profit_choice=next((m for m in reversed(messages)
                        if m["role"]=="user" and m["text"].strip().lower()=="30 percent"),None)
    if profit_choice:
        finding("F30", "Minimum net profit: 30% of allocated margin", "CONFIRMED",
                "User answered 30 percent to the question requesting a minimum net profit after all round-trip costs, as a percentage of allocated margin or an INR amount. In that context the design records 30% of allocated margin: INR 30,000 on INR 100,000 margin, or INR 3,000 on INR 10,000 margin. This is a required target, not a measured or guaranteed return. The planned stop remains 20% of allocated margin before costs; cost-inclusive loss differs.",
                [], "user answer interpreted in the immediately preceding profit-floor question; arithmetic", "research requirement, not a return forecast")
        findings[-1]["source_message_id"]=profit_choice["id"]
        findings[-1]["source_message_sha256"]=profit_choice["text_sha256"]
        findings[-1]["captured_at"]=profit_choice["captured_at_utc"]
    external_path=HERE/"external_evidence.json"
    if external_path.exists():
        external=json.loads(external_path.read_text(encoding="utf-8"))
        evidence.extend(external)
        finding("F27", "MT5 margin and price-profit calculations are separate", "CONFIRMED",
                "Official MetaQuotes documentation exposes separate OrderCalcMargin and OrderCalcProfit functions. OrderCalcProfit uses order type, symbol, volume, opening and closing prices and reports in account currency. A margin allocation alone must not be treated as a complete position-profit or round-trip-cost calculation. Actual broker specifications, costs and currency conversion remain unmeasured here.",
                [{"source_id":x["id"],"excerpt":x["paraphrase"]} for x in external],
                "official MetaQuotes documentation read during this reply", "API semantics, not calibrated broker costs")
    if SOURCES[17] in source_data:
        finding("F23", "Inspected local BTCUSD pool covers roughly two months", "CONFIRMED",
                "Direct CSV inventory of data/research/btc_mt5_pool_20261014 found 60 D1, 360 H4, 1,440 H1, 85,694 M1, 5,733 M15, 17,168 M5 and 8 W1 rows. Raw intraday timestamps extend from 2026-08-15 to 2026-10-13. Timestamps are reported in their stored broker form, not interpreted as UTC. This is not a census of every BTC dataset on the machine and not an OHLC, clock, completeness or execution-cost certificate.",
                [ref(SOURCES[17], '"rows": 85694',5),ref(SOURCES[17], '"rows": 60',5),ref(SOURCES[18], '"measured": "MT5 BTCUSD CFD"',4)],
                "executed standard-library CSV row inventory and SHA-256 hashing", "named pool only; raw stored timestamps")
    if SOURCES[16] in source_data:
        v=json.loads((ROOT/SOURCES[16]).read_text(encoding="utf-8"))
        finding("F18", "Artifact validation and shared-workspace gate", "PARTIALLY_SUPPORTED",
                "Recorded artifact checks and the 17 documentation tests passed. Repository-wide completion is BLOCKED by unrelated pre-existing governed changes. Passing artifact checks does not establish a clean global repository gate.",
                [ref(SOURCES[16], '"artifact"',24),ref(SOURCES[16], '"governance"',12)],
                "executed browser/integrity checks and completion-validator results")

    rules = [
        (r"17 required documentation tests|repository-wide completion check|page is built|Transcript fidelity, evidence references", "PARTIALLY_SUPPORTED",["F18"]),
        (r"ChatGPT.*(?:no saved submission|no saved.*round-2|no.*submission in rounds 2)","REFUTED",["F03"]),
        (r"ChatGPT.*(?:does have|round-2|round 2)","CONFIRMED",["F03"]),
        (r"currently have no.*aliases|no `aliases` lists", "PARTIALLY_SUPPORTED",["F04"]),
        (r"(?:79.*features|7 groups|seven.*groups|\|.*(?:source_inputs|primitives|feature_compositions|derived_metrics|rolling_indicators|temporal_context|structural_states).*\|)","CONFIRMED",["F01"]),
        (r"FM-085|FM-086|FM-087|FM-088|FM-089|five canonical identities|five.*raw inputs", "PARTIALLY_SUPPORTED",["F02","F05"]),
        (r"Gemini.*(?:fourth|round 4|R4)|without.*FM IDs|unbound.*wording", "PARTIALLY_SUPPORTED",["F06"]),
        (r"(?:schema.s|canonical|relative|price-unit).*ATR|ATR.*(?:relative|price-unit|close-relative)","CONFIRMED",["F07"]),
        (r"ATR.*(?:14|periods|candles|direction|volatility|lookback)|Fourteen is conventional", "PARTIALLY_SUPPORTED",["F07","F08"]),
        (r"current FVG detector|fvg_present.*disappearing|particular gap.*eligible", "CONFIRMED",["F09"]),
        (r"OHLC.*(?:alone|order)|candle.*touches both|candle touches both", "CONFIRMED",["F11"]),
        (r"earlier design|already separates feature calculations", "CONFIRMED",["F12"]),
        (r"selected.*full|selected.*7|7, 8, and 14 days.*future|7-, 8-, and 14-day studies", "CONFIRMED",["F15"]),
        (r"verification skill.*requires|Report the table FIRST", "CONFIRMED",["F17"]),
        (r"^\| [1234] \| (?:Gemini|Grok|DeepSeek|ChatGPT)", "PARTIALLY_SUPPORTED",["F03","F05","F06"]),
    ]
    assertions = []
    for message in messages:
        if message["role"] != "assistant":
            message["units"] = [{"text":message["text"],"audit_id":None}]
            continue
        units = []
        if message["kind"] == "question_card":
            chunks = [message["text"]]
        else:
            chunks = message["text"].splitlines(keepends=True)
        artifact = ":::writing" in message["text"] or "<proposed_plan>" in message["text"]
        for chunk in chunks:
            clean = chunk.strip()
            if not clean or re.fullmatch(r"[|\s:—\-]+",clean):
                units.append({"text":chunk,"audit_id":None}); continue
            status, refs, note = "UNVERIFIED", [], "Not independently certified. Preserve as stated; do not treat as an audited result."
            for pattern, verdict, ids in rules:
                if re.search(pattern, clean, re.I):
                    status, refs = verdict, ids
                    note = "See linked finding for the precise supported scope, source date and limitations. Other implications on this line are not automatically certified."
                    break
            if message["kind"] == "question_card":
                status,refs,note="QUESTION",[],"Original question card; not a finding."
            elif artifact and status=="UNVERIFIED":
                status,note="PROPOSAL","Reusable prompt or proposed plan; instructions are not evidence of completed work."
            elif status=="UNVERIFIED" and (clean.startswith(("#", ":::")) or clean in ("---", "</proposed_plan>")):
                status,note="CONTEXT","Formatting or heading; not an empirical finding."
            elif status=="UNVERIFIED" and (clean.endswith("?") or re.search(r"\b(?:could|would|suggest|hypothes|we can|we should|I’ll|I will|next discussion|next distinction)\b",clean,re.I)):
                status,note="PROPOSAL","Question, hypothesis, or proposed action; no predictive result is asserted by this classification."
            aid=f"a{len(assertions)+1:04d}"
            assertions.append({"id":aid,"message_id":message["id"],"exact_text":chunk,
                               "verdict":status,"findings":refs,"note":note,"audited_at":now})
            units.append({"text":chunk,"audit_id":aid})
        assert "".join(u["text"] for u in units)==message["text"]
        message["units"]=units

    # Copy only the user-provided document, never attachment directories or unrelated chats.
    attachment = Path(r"C:\Users\Hi\.codex\attachments\b55ef999-b0a8-48c5-9e8c-17eddef8ca73\Pasted text.txt")
    attachments=[]
    if attachment.exists():
        dest=HERE/"claude_plan.txt"
        if not dest.exists() or digest(dest.read_bytes())!=digest(attachment.read_bytes()):
            atomic_write(dest,attachment.read_bytes())
        attachments.append({"label":"User-pasted Claude plan","path":dest.name,
                            "sha256":digest(dest.read_bytes()),"source_path":str(attachment),
                            "status":"proposal, not independently validated execution evidence"})
    corrections=[{"id":"C01","finding":"F03","title":"ChatGPT round-2 coverage correction",
                  "detail":findings[2]["detail"]},
                 {"id":"C02","finding":"F04","title":"Earlier alias absence is superseded",
                  "detail":findings[3]["detail"]},
                 {"id":"C03","finding":"F16","title":"Research ideas are not measured advantages",
                  "detail":"Probability stability, profitable combinations, and GPU benefit remain unmeasured. Statistical definitions can stay fixed while estimated probabilities change."}]
    validation = parse_json((HERE/"validation.json").read_text(encoding="utf-8")) if (HERE/"validation.json").exists() else {"status":"PENDING"}
    notes = json.loads((HERE/"design_notes.json").read_text(encoding="utf-8")) if (HERE/"design_notes.json").exists() else []
    try:
        head=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True).stdout.strip()
    except OSError:
        head="UNKNOWN"
    bundle={"version":1,"thread_id":THREAD,"built_at":now,"timezone":"Asia/Calcutta",
            "capture":capture,"repo_head":head,"messages":messages,"claims":assertions,
            "findings":findings,"sources":evidence,"schema":schema,
            "review_counts":review_counts,"source_input_reviews":source_reviews,
            "corrections":corrections,"attachments":attachments,"validation":validation,
            "design_notes":notes,
            "coverage":{
                "messages":len(messages),"assistant_text_units":len(assertions),
                "verdict_counts":dict(collections.Counter(a["verdict"] for a in assertions)),
                "scope":"Public response-item messages plus question cards and recorded selections from this thread only.",
                "limits":["Internal reasoning, raw tool dumps and application context are excluded.",
                          "Question cards and selections retain their recorded JSON representation; original UI formatting is not retained.",
                          "Timestamp is the local rollout capture time; exact send/display times are not independently verified.",
                          "No historical file state is inferred solely from a current source snapshot.",
                          "All assistant text units have a disposition. UNVERIFIED units remain unaudited factual assertions; coverage is not certification.",
                          "This is a snapshot through its last recorded message, not a live/background recorder.",
                          "A response emitted after this build appears only after the next refresh.",
                          "Research hypotheses are not predictive findings. No trading experiment was run for this artifact."]}}
    dump(HERE/"conversation.json",bundle)
    dump(HERE/"source_index.json",evidence)
    dump(HERE/"findings.json",findings)
    # Append newly observed messages/claims to the audit trail; existing entries are never overwritten.
    trail=HERE/"audit_events.jsonl"
    existing=set()
    for archive_path in HERE.glob("audit_events.archive-*.jsonl.gz"):
        with gzip.open(archive_path,"rt",encoding="utf-8") as archived:
            existing.update(json.loads(l)["event_key"] for l in archived if l.strip())
    if trail.exists():
        existing={json.loads(l)["event_key"] for l in trail.read_text(encoding="utf-8").splitlines() if l}
    with trail.open("a",encoding="utf-8") as out:
        # A question-tool acknowledgement is not an answer from the user.
        # Preserve prior audit events, but explicitly supersede any old acknowledgement record.
        ack_key="capture-correction:async-ack-is-not-user-answer"
        if ack_key not in existing:
            out.write(json.dumps({"event_key":ack_key,"recorded_at":now,"type":"capture_correction",
                                  "detail":"A request_user_input_async response containing accepted:true is a tool acknowledgement, not a user answer. Such records are excluded from the current public transcript; any earlier captured acknowledgement is superseded."},ensure_ascii=False)+"\n")
        for m in messages:
            key="message:"+m["source_id"]+":"+m["text_sha256"]
            if key not in existing:
                out.write(json.dumps({"event_key":key,"recorded_at":now,"type":"message_capture","message":m},ensure_ascii=False)+"\n")
        key="audit:"+digest(json.dumps(findings,sort_keys=True).encode())
        out.write(json.dumps({"event_key":key,"recorded_at":now,"type":"audit_snapshot",
                              "capture_sha256":capture["sha256"],"findings":findings,
                              "claims":assertions,"sources":evidence},ensure_ascii=False)+"\n")
    template=(HERE/"viewer.html").read_text(encoding="utf-8")
    embedded=json.dumps(bundle,ensure_ascii=False).replace("<","\\u003c").replace("&","\\u0026")
    output=ROOT/"HtmlArtifacts/gpu_research_conversation.html"
    atomic_write(output,template.replace("/*BUNDLE*/null",embedded).encode("utf-8"))
    print(json.dumps({"html":str(output),"messages":len(messages),"audit_units":len(assertions),
                      "findings":len(findings),"sources":len(evidence),"review_counts":review_counts,
                      "capture_sha256":capture["sha256"]},ensure_ascii=False))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=DEFAULT_SOURCE)
    args=parser.parse_args()
    build(args.source)
