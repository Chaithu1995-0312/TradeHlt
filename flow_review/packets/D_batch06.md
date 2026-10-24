EPIC-86 TIER D batch 06 (wave D1): 6 flows, ~1494 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0305 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0305 (tier D) - root scripts.governance.nav_reconcile:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_index -> _utcnow -> _read_doc_tracking -> _sha256_file -> _first_present_sheet -> _iter_sheet -> _clean
- Called from: scripts.governance.nav_reconcile:_attach_confidence, scripts.governance.nav_reconcile:_compare_intent_xlsx, scripts.governance.nav_reconcile:_preserve_sheet, scripts.governance.nav_reconcile:_read_business, scripts.governance.nav_reconcile:_read_crt_constructors

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.nav_reconcile:main  (scripts/governance/nav_reconcile.py:963-998)
  963| def main(argv: list[str] | None = None) -> int:
  964|     ap = argparse.ArgumentParser(description="Research Navigator Phase-1 reconciler (read-only)")
  965|     ap.add_argument("--root", default=None, help="repo root (default: this file's parents[2])")
  966|     ap.add_argument("--out-dir", default=None, help="output dir (default: <root>/data/nav_index)")
  967|     ap.add_argument("--ssot-inventory", default=None,
  968|                     help="optional path to research_ssot_framework inventory.jsonl")
  969|     args = ap.parse_args(argv)
  970| 
  971|     if openpyxl is None:
  972|         print("FATAL: openpyxl is required to read the workbook sources", file=sys.stderr)
  973|         return 3
  974|     root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
  975|     out_dir = (Path(args.out_dir).resolve() if args.out_dir
  976|                else root / "data" / "nav_index")
  977|     ssot = Path(args.ssot_inventory).resolve() if args.ssot_inventory else None
  978| 
  979|     rec = build_index(root, out_dir, ssot)
  980|     c = rec["counts"]
  981|     print("Research Navigator — Phase 1 reconciliation (read-only) -> %s" % out_dir)
  982|     print("  artifacts: %d (docs=%d scripts_intent=%d scripts_biz=%d subsystems=%d ssot=%d)"
  983|           % (c["artifacts_total"], c["documents"], c["scripts_intent"], c["scripts_business"],
  984|              c["subsystems"], c["ssot_artifacts"]))
  985|     print("  verified identity matches: %d | inferred candidates: %d | relationships: %d"
  986|           % (len(rec["verified_identity_matches"]), len(rec["inferred_identity_candidates"]),
  987|              c["relationships"]))
  988|     print("  conflicts: basename_only_business=%d ambiguity_flagged_docs=%d dup_group_gt1_docs=%d"
  989|           % (rec["conflicts"]["basename_only_business_rows"],
  990|              rec["conflicts"]["ambiguity_flagged_documents"],
  991|              rec["conflicts"]["dup_group_gt1_documents"]))
  992|     if rec["missing_sources"]:
  993|         print("  MISSING SOURCES: %s" % ", ".join(rec["missing_sources"]))
  994|     print("  wrote: %s" % (out_dir / "artifacts.jsonl"))
  995|     print("  wrote: %s" % (out_dir / "relationships.jsonl"))
  996|     print("  wrote: %s" % (out_dir / "reconciliation.json"))
  997|     print("  wrote: %s" % (out_dir / "index.html"))
  998|     return 0

### scripts.governance.nav_reconcile:build_index  (scripts/governance/nav_reconcile.py:663-960)
  663| def build_index(root: Path, out_dir: Path, ssot_inventory: Path | None) -> dict:
  664|     """Read all declared sources, reconcile identities, and write the derived index + report."""
  665|     ts = _utcnow()
  666|     doc_path = root / SRC_DOC_TRACKING
  667|     intent_path = root / SRC_INTENT_CSV
  668|     biz_path = root / SRC_BUSINESS
  669|     infra_path = root / SRC_INFRA
  670| 
  671|     missing_sources: list[str] = []
  672|     docs, doc_meta = ([], {"present": False})
  673|     if doc_path.exists():
  674|         docs, doc_meta = _read_doc_tracking(doc_path)
  675|     else:
  676|         missing_sources.append(SRC_DOC_TRACKING)
  677| 
  678|     intent, intent_meta = ([], {"present": False})
  679|     if intent_path.exists():
  680|         intent, intent_meta = _read_intent_tracker(intent_path)
  681|     else:
  682|         missing_sources.append(SRC_INTENT_CSV)
  683| 
  684|     biz, biz_meta, biz_by_path = ([], {"present": False}, {})
  685|     if biz_path.exists():
  686|         biz, biz_meta, biz_by_path = _read_business(biz_path)
  687|     else:
  688|         missing_sources.append(SRC_BUSINESS)
  689| 
  690|     infra_assets, infra_rels, infra_meta = ([], [], {"present": False})
  691|     if infra_path.exists():
  692|         infra_assets, infra_rels, infra_meta = _read_infrastructure(infra_path)
  693|     else:
  694|         missing_sources.append(SRC_INFRA)
  695| 
  696|     ssot_arts, ssot_meta = _read_ssot_inventory(ssot_inventory)
  697| 
  698|     preserved: list[dict] = []
  699|     sheet_census: list[dict] = []
  700|     exclusions: list[dict] = [{
  701|         "item": "researcharctitecuredocs/ (SSOT framework)",
  702|         "reason": "gitignored local prototype, not a tracked source; read only "
  703|                   "when --ssot-inventory is explicitly supplied",
  704|     }]
  705|     excluded_rows = 0
  706| 
  707|     def _note(workbook: str, sheet: str, rows: int, disposition: str, reason: str) -> None:
  708|         sheet_census.append({"workbook": workbook, "sheet": sheet, "rows": rows,
  709|                              "disposition": disposition, "reason": reason})
  710| 
  711|     def _walk(path: Path, source: str, id_prefix: str, already: dict[str, tuple[int, str]]) -> None:
  712|         nonlocal excluded_rows
  713|         if not path.exists():
  714|             return
  715|         version = _sha256_file(path) or "unknown"
  716|         for sheet in _workbook_sheetnames(path):
  717|             if sheet in already:
  718|                 rows, reason = already[sheet]
  719|                 _note(path.name, sheet, rows, "indexed", reason)
  720|                 continue
  721|             reason = _EXCLUDED_SHEETS.get((path.name, sheet))
  722|             if reason:
  723|                 n = sum(1 for _ in _iter_sheet(path, sheet))
  724|                 excluded_rows += n
  725|                 _note(path.name, sheet, n, "excluded", reason)
  726|                 exclusions.append({"item": "%s / %s" % (path.name, sheet), "reason": reason, "rows": n})
  727|                 continue
  728|             rows = _preserve_sheet(path, sheet, source, version, id_prefix)
  729|             preserved.extend(rows)
  730|             _note(path.name, sheet, len(rows), "row_preserved",
  731|                   "domain type not confirmed; each row kept as type unknown")
  732| 
  733|     if doc_path.exists():
  734|         _walk(doc_path, SRC_DOC_TRACKING, "NAV-ROW:DOC", {
  735|             doc_meta.get("sheet") or "Master_Index": (len(docs), "Master_Index document rows"),
  736|         })
  737|     if biz_path.exists():
  738|         _walk(biz_path, SRC_BUSINESS, "NAV-ROW:BIZ", {
  739|             biz_meta.get("sheet") or "Scripts Analysis": (len(biz), "Scripts Analysis rows"),
  740|         })
  741|     confidence_meta = {"rows": 0, "exact_matched": 0, "unmatched": 0}
  742|     crt_arts: list[dict] = []
  743|     crt_meta = {"rows": 0}
  744|     if infra_path.exists():
  745|         unmatched, confidence_meta = _attach_confidence(infra_path, infra_assets)
  746|         preserved.extend(unmatched)
  747|         crt_arts, crt_meta = _read_crt_constructors(infra_path)
  748|         _walk(infra_path, SRC_INFRA, "NAV-ROW:INFRA", {
  749|             "Assets": (infra_meta.get("assets", 0), "subsystem asset rows"),
  750|             "Relationships": (infra_meta.get("relationships", 0), "relationship rows, not artifacts"),
  751|             "Confidence": (confidence_meta.get("rows", 0),
  752|                            "annotation; exact id/name match only, unmatched rows preserved"),
  753|             "CRT Constructors": (crt_meta.get("rows", 0), "code-path rows"),
  754|         })
  755|     xlsx_extras, xlsx_meta = _compare_intent_xlsx(root, intent)
  756|     if xlsx_meta.get("present") and xlsx_meta.get("only_xlsx", 0) == 0 and xlsx_meta.get("only_csv", 0) == 0:
  757|         _note("RESEARCH_SCRIPTS_INTENT_TRACKER.xlsx", xlsx_meta.get("sheet") or "research_scripts",
  758|               xlsx_meta.get("rows", 0), "duplicate_snapshot",
  759|               "path set equals the csv; not indexed a second time")
  760|         exclusions.append({
  761|             "item": "docs/research/RESEARCH_SCRIPTS_INTENT_TRACKER.xlsx",
  762|             "reason": "duplicate snapshot of RESEARCH_SCRIPTS_INTENT_TRACKER.csv "
  763|                       "(path sets equal; intent-text disagreements stay on the csv record)",
  764|             "rows": xlsx_meta.get("rows", 0),
  765|             "intent_text_disagreements": xlsx_meta.get("intent_text_disagreements", 0),
  766|         })
  767|     elif xlsx_meta.get("present"):
  768|         _note("RESEARCH_SCRIPTS_INTENT_TRACKER.xlsx", xlsx_meta.get("sheet") or "research_scripts",
  769|               len(xlsx_extras), "indexed", "paths absent from the csv snapshot")
  770| 
  771|     # ---- Identity reconciliation: the ONLY verified join is equal normalized full path. ----
  772|     verified_matches: list[dict] = []
  773|     inferred_candidates: list[dict] = []
  774|     intent_by_path = {a["original_path"]: a for a in intent}
  775|     # Only business rows whose File Name carried a slash are path-verified. Basename-only
  776|     # rows have an INFERRED scripts/<name> path and must NEVER verified-join (spec §10).
  777|     biz_by_verified_path = {a["original_path"]: a for a in biz
  778|                             if not a["provenance"].get("basename_only")}
  779|     biz_basenames: dict[str, list[str]] = {}
  780|     for a in biz:
  781|         biz_basenames.setdefault(str(a["original_path"]).rsplit("/", 1)[-1], []).append(
  782|             a["original_path"])
  783|     # (a) Every basename-only business row is itself an unresolved identity candidate.
  784|     for a in biz:
  785|         if a["provenance"].get("basename_only"):
  786|             inferred_candidates.append({
  787|                 "kind": "script_identity", "confidence": "inferred_candidate",
  788|                 "business_path": a["original_path"],
  789|                 "raw_file_name": a["provenance"].get("raw_file_name"),
  790|                 "reason": "business File Name is a bare basename; the scripts/ prefix is "
  791|                           "INFERRED — path unverified, NOT joined"})
  792|     # (b) Join intent<->business ONLY on verified full paths.
  793|     for p, iart in intent_by_path.items():
  794|         bart = biz_by_verified_path.get(p)
  795|         if bart is not None:
  796|             verified_matches.append({"key": p, "kind": "script_identity",
  797|                                      "intent_id": iart["artifact_id"],
  798|                                      "business_id": bart["artifact_id"],
  799|                                      "rule": "full normalized POSIX path equality "
  800|                                              "(business File Name carried a slash)"})
  801|         else:
  802|             cands = biz_basenames.get(str(p).rsplit("/", 1)[-1], [])
  803|             if cands:
  804|                 inferred_candidates.append({
  805|                     "kind": "script_identity", "confidence": "inferred_candidate",
  806|                     "intent_path": p, "business_candidates": cands,
  807|                     "reason": "basename match only; verified full paths differ — NOT joined"})
  808| 
  809| 
  810| 
  811|     # ---- Relationships -------------------------------------------------------------
  812|     relationships: list[dict] = list(infra_rels)  # observed infra edges (mechanically observed)
  813|     # A script's related_id resolves to a document-family token -> inferred evidence link.
  814|     known_tokens: set[str] = set()
  815|     for a in docs:
  816|         for key in ("latest_in_family", "story_ids"):
  817|             v = a["provenance"].get(key)
  818|             if isinstance(v, str):
  819|                 for tok in v.replace(";", ",").split(","):
  820|                     tok = tok.strip()
  821|                     if tok:
  822|                         known_tokens.add(tok)
  823|     for a in intent:
  824|         rid = a["provenance"].get("related_id")
  825|         if isinstance(rid, str) and rid.strip():
  826|             token = rid.strip().split(",")[0].strip()
  827|             if token and token in known_tokens:
  828|                 relationships.append({"source": a["artifact_id"], "target": token,
  829|                                       "relationship_type": "provides_evidence_for",
  830|                                       "evidence": "related_id token matched a document-family token",
  831|                                       "confidence": "inferred_candidate",
  832|                                       "source_inventory": SRC_INTENT_CSV})
  833| 
  834|     all_arts = docs + intent + biz + infra_assets + crt_arts + preserved + xlsx_extras + ssot_arts
  835|     known_paths = {a["original_path"] for a in all_arts
  836|                    if a.get("original_path") and not (a.get("provenance") or {}).get("basename_only")}
  837|     for art in biz:
  838|         for tok in _referred_tokens((art.get("provenance") or {}).get("referred_files")):
  839|             norm = _norm_posix(tok)
  840|             path_shaped = bool(norm and ("/" in norm or norm.endswith(".py")))
  841|             resolved = bool(path_shaped and norm in known_paths)
  842|             relationships.append({
  843|                 "source": art["artifact_id"],
  844|                 "target": norm if resolved else None,
  845|                 "target_raw": tok,
  846|                 "relationship_type": "references",
  847|                 "evidence": "scripts_business_functionality.xlsx Referred files cell",
  848|                 "confidence": "mechanically_observed",
  849|                 "endpoint_resolution": "exact_path" if resolved else "unresolved",
  850|                 "path_shaped": path_shaped,
  851|                 "source_inventory": SRC_BUSINESS,
  852|             })
  853|     by_path: dict[str, list[dict]] = {}
  854|     for art in all_arts:
  855|         opath = art.get("original_path")
  856|         if not opath or (art.get("provenance") or {}).get("basename_only"):
  857|             continue
  858|         by_path.setdefault(opath, []).append(art)
  859|     for opath, group in by_path.items():
  860|         if len(group) < 2:
  861|             continue
  862|         anchor = min(group, key=lambda a: a["artifact_id"])
  863|         for other in group:
  864|             if other["artifact_id"] == anchor["artifact_id"]:
  865|                 continue
  866|             relationships.append({
  867|                 "source": other["artifact_id"], "target": anchor["artifact_id"],
  868|                 "target_raw": opath, "relationship_type": "references",
  869|                 "evidence": "equal normalized full POSIX path; records kept separate",
  870|                 "confidence": "mechanically_observed", "endpoint_resolution": "exact_path",
  871|                 "source_inventory": other.get("source_inventory"),
  872|             })
  873| 
  874|     total = len(all_arts)
  875|     classified_intent = sum(1 for a in all_arts if a["intent_confidence"] == "declared")
  876|     awaiting = sum(1 for a in all_arts if a["lifecycle_confirmed"] == "AWAITING_CONFIRMATION")
  877|     verified_rels = sum(1 for r in relationships if r.get("endpoint_resolution") in ("exact", "exact_path"))
  878|     unresolved_rels = sum(1 for r in relationships if r.get("endpoint_resolution") == "unresolved")
  879|     inferred_rels = sum(1 for r in relationships if r.get("confidence") == "inferred_candidate")
  880|     indexed_or_preserved = sum(c["rows"] for c in sheet_census if c["disposition"] != "excluded"
  881|                                and c["disposition"] != "duplicate_snapshot")
  882|     discovered_rows = indexed_or_preserved + excluded_rows
  883|     accounted_rows = indexed_or_preserved
  884|     if intent_meta.get("present"):
  885|         # The csv is not a workbook sheet. Count it once in both sides.
  886|         csv_rows = len(intent)
  887|         discovered_rows += csv_rows
  888|         accounted_rows += csv_rows
  889|         _note("RESEARCH_SCRIPTS_INTENT_TRACKER.csv", "csv", csv_rows, "indexed",
  890|               "script intent rows")
  891|     if ssot_meta.get("present"):
  892|         discovered_rows += len(ssot_arts)
  893|         accounted_rows += len(ssot_arts)
  894| 
  895|     coverage = {
  896|         "inventory": {
  897|             "accounted_for": accounted_rows,
  898|             "discovered_data_rows": discovered_rows,
  899|             "explicitly_excluded_rows": excluded_rows,
  900|             "artifact_rows_with_identity": total,
  901|             "ratio": round(accounted_rows / discovered_rows, 4) if discovered_rows else None,
  902|             "note": "Excluded legend/rollup rows stay in the denominator. "
  903|                     "Duplicate intent xlsx rows are census-only and are not counted twice.",
  904|         },
  905|         "intent": {"with_declared_or_confirmed": classified_intent, "requiring_intent": total,
  906|                    "ratio": round(classified_intent / total, 4) if total else None},
  907|         "lifecycle": {"with_explicit_disposition": 0, "in_scope": total,
  908|                       "awaiting_confirmation": awaiting, "ratio": 0.0},
  909|         "relationship": {"verified_endpoints": verified_rels, "inferred": inferred_rels,
  910|                          "unresolved_endpoints": unresolved_rels,
  911|                          "unresolved_identity_candidates": len(inferred_candidates)},
  912|     }
  913| 
  914|     reconciliation = {
  915|         "navigator": "Research Navigator", "spec_version": "v0.1", "generated_utc": ts,
  916|         "root": str(root), "authority": "derived_index_not_authority",
  917|         "identity_rule": ("join ONLY on equal normalized full POSIX path; basename/semantic "
  918|                           "similarity = inferred_candidate, never verified"),
  919|         "scope_note": ("Read-only derived index; not an authority registry. Conflicting "
  920|                        "identities are preserved, never merged."),
  921|         "sources": {"doc_tracking": doc_meta, "intent_tracker": intent_meta,
  922|                     "intent_tracker_xlsx": xlsx_meta,
  923|                     "business_functionality": biz_meta, "infrastructure": infra_meta,
  924|                     "confidence_sheet": confidence_meta, "crt_constructors": crt_meta,
  925|                     "ssot_inventory": ssot_meta},
  926|         "counts": {"artifacts_total": total, "documents": len(docs),
  927|                    "scripts_intent": len(intent), "scripts_business": len(biz),
  928|                    "subsystems": len(infra_assets), "crt_constructors": len(crt_arts),
  929|                    "preserved_rows": len(preserved), "ssot_artifacts": len(ssot_arts),
  930|                    "relationships": len(relationships)},
  931|         "verified_identity_matches": verified_matches,
  932|         "inferred_identity_candidates": inferred_candidates,
  933|         "conflicts": {"basename_only_business_rows": biz_meta.get("basename_only", 0),
  934|                       "ambiguity_flagged_documents": doc_meta.get("ambiguity_flagged", 0),
  935|                       "dup_group_gt1_documents": doc_meta.get("dup_group_gt1", 0),
  936|                       "intent_xlsx_text_disagreements": xlsx_meta.get("intent_text_disagreements", 0)},
  937|         "coverage": coverage,
  938|         "sheet_census": sheet_census,
  939|         "awaiting_confirmation": inferred_candidates,
  940|         "missing_sources": missing_sources,
  941|         "exclusions": exclusions,
  942|         "outputs": {
  943|             "artifacts": "artifacts.jsonl",
  944|             "relationships": "relationships.jsonl",
  945|             "reconciliation": "reconciliation.json",
  946|             "html": "index.html",
  947|             "html_note": (
  948|                 "Self-contained read-only page. The payload is embedded so the file "
  949|                 "opens from disk. The page does not record decisions."
  950|             ),
  951|         },
  952|     }
  953| 
  954|     out_dir.mkdir(parents=True, exist_ok=True)
  955|     _write_jsonl(out_dir / "artifacts.jsonl", all_arts)
  956|     _write_jsonl(out_dir / "relationships.jsonl", relationships)
  957|     (out_dir / "reconciliation.json").write_text(
  958|         json.dumps(reconciliation, ensure_ascii=False, indent=2), encoding="utf-8")
  959|     write_html(out_dir, all_arts, relationships, reconciliation)
  960|     return reconciliation

### scripts.governance.nav_reconcile:_read_doc_tracking  (scripts/governance/nav_reconcile.py:226-261)
  226| def _read_doc_tracking(path: Path) -> tuple[list[dict], dict]:
  227|     """Read DOC_TRACKING_INDEX.xlsx / Master_Index. Key = Rel_Path. Preserves authority/freshness."""
  228|     version = _sha256_file(path) or "unknown"
  229|     arts: list[dict] = []
  230|     meta = {"present": True, "file": path.name, "sha256": version, "rows": 0,
  231|             "ambiguity_flagged": 0, "dup_group_gt1": 0, "key": "Rel_Path"}
  232|     sheet = _first_present_sheet(path, ("Master_Index", "Documents", "Sheet1"))
  233|     if sheet is None:
  234|         meta["sheet_found"] = None
  235|         return arts, meta
  236|     meta["sheet"] = sheet
  237|     n = 0
  238|     for r in _iter_sheet(path, sheet):
  239|         n += 1
  240|         rel = _norm_posix(r.get("Rel_Path")) or f"doc_row_{n}"
  241|         if r.get("Ambiguity_Flag"):
  242|             meta["ambiguity_flagged"] += 1
  243|         dg = r.get("Dup_Group_Size")
  244|         if isinstance(dg, (int, float)) and dg > 1:
  245|             meta["dup_group_gt1"] += 1
  246|         declared = bool(r.get("Topic") or r.get("Doc_Type"))
  247|         arts.append(_artifact(
  248|             artifact_id="NAV-DOC:" + rel, artifact_type="document", original_path=rel,
  249|             source_inventory=SRC_DOC_TRACKING, source_version=version,
  250|             declared_intent=r.get("Topic"), authority_role=r.get("Authority_Tier"),
  251|             lifecycle_observed=_freshness_to_lifecycle(r.get("Freshness")),
  252|             content_hash=r.get("SHA256_Baseline"),
  253|             intent_confidence="declared" if declared else "intent_unstated",
  254|             classification_basis=("Master_Index Topic/Doc_Type" if declared else "no Topic/Doc_Type"),
  255|             provenance={"doc_type": r.get("Doc_Type"), "freshness": r.get("Freshness"),
  256|                         "latest_in_family": r.get("Latest_In_Family"),
  257|                         "conversion_status": r.get("Conversion_Status"),
  258|                         "story_ids": r.get("Story_IDs"), "ambiguity_flag": r.get("Ambiguity_Flag"),
  259|                         "dup_group_size": dg}))
  260|     meta["rows"] = n
  261|     return arts, meta

### scripts.governance.nav_reconcile:_sha256_file  (scripts/governance/nav_reconcile.py:59-67)
   59| def _sha256_file(path: Path) -> str | None:
   60|     try:
   61|         h = hashlib.sha256()
   62|         with path.open("rb") as f:
   63|             for chunk in iter(lambda: f.read(1 << 20), b""):
   64|                 h.update(chunk)
   65|         return h.hexdigest()
   66|     except Exception:
   67|         return None

### scripts.governance.nav_reconcile:_first_present_sheet  (scripts/governance/nav_reconcile.py:149-164)
  149| def _first_present_sheet(path: Path, candidates: tuple[str, ...]) -> str | None:
  150|     """Return the first sheet name among `candidates` present in the workbook."""
  151|     if openpyxl is None:
  152|         return None
  153|     try:
  154|         wb = openpyxl.load_workbook(path, read_only=True)
  155|     except Exception:
  156|         return None
  157|     try:
  158|         names = set(wb.sheetnames)
  159|         for c in candidates:
  160|             if c in names:
  161|                 return c
  162|     finally:
  163|         wb.close()
  164|     return None

### scripts.governance.nav_reconcile:_iter_sheet  (scripts/governance/nav_reconcile.py:121-138)
  121| def _iter_sheet(path: Path, sheet: str) -> Iterable[dict[str, Any]]:
  122|     """Yield each data row of `sheet` as a header-keyed dict (header normalized)."""
  123|     wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
  124|     try:
  125|         if sheet not in wb.sheetnames:
  126|             return
  127|         rows = wb[sheet].iter_rows(values_only=True)
  128|         header = next(rows, None)
  129|         if header is None:
  130|             return
  131|         keys = [(str(h).strip() if h is not None else "") for h in header]
  132|         for r in rows:
  133|             if r is None or all(c is None for c in r):
  134|                 continue
  135|             yield {keys[i] if i < len(keys) else "col%d" % i: _clean(r[i])
  136|                    for i in range(len(keys))}
  137|     finally:
  138|         wb.close()

### scripts.governance.nav_reconcile:_clean  (scripts/governance/nav_reconcile.py:82-89)
   82| def _clean(v: Any) -> Any:
   83|     """Trim strings; pass through None; stringify other scalars safely."""
   84|     if v is None:
   85|         return None
   86|     if isinstance(v, str):
   87|         v = v.strip()
   88|         return v if v else None
   89|     return v
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.nav_reconcile:_read_intent_tracker  scripts/governance/nav_reconcile.py:264  `def _read_intent_tracker(path: Path) -> tuple[list[dict], dict]:`  - Read RESEARCH_SCRIPTS_INTENT_TRACKER.csv. Key = script_path (POSIX). INTENT_UNSTATED honored.
- scripts.governance.nav_reconcile:_read_business  scripts/governance/nav_reconcile.py:286  `def _read_business(path: Path) -> tuple[list[dict], dict, dict]:`  - Read scripts_business_functionality.xlsx. File Name may be a bare basename -> flagged.
- scripts.governance.nav_reconcile:_read_infrastructure  scripts/governance/nav_reconcile.py:374  `def _read_infrastructure(path: Path) -> tuple[list[dict], list[dict], dict]:`  - Read Infrastructure Inventory.xlsx (Assets + Relationships). Subsystem-level scope.
- scripts.governance.nav_reconcile:_read_ssot_inventory  scripts/governance/nav_reconcile.py:434  `def _read_ssot_inventory(ssot: Path | None) -> tuple[list[dict], dict]:`  - Read an OPTIONAL Research SSOT framework inventory.jsonl (untracked prototype).
- scripts.governance.nav_reconcile:_workbook_sheetnames  scripts/governance/nav_reconcile.py:483  `def _workbook_sheetnames(path: Path) -> list[str]:`
- scripts.governance.nav_reconcile:_preserve_sheet  scripts/governance/nav_reconcile.py:493  `def _preserve_sheet(path: Path, sheet: str, source_inventory: str, version: str,`  - Keep every data row. Domain type stays unknown until a person confirms it.
- scripts.governance.nav_reconcile:_attach_confidence  scripts/governance/nav_reconcile.py:527  `def _attach_confidence(path: Path, assets: list[dict]) -> tuple[list[dict], dict]:`  - Join the Confidence sheet only on exact id, name, or '{id} {name}'.
- scripts.governance.nav_reconcile:_read_crt_constructors  scripts/governance/nav_reconcile.py:574  `def _read_crt_constructors(path: Path) -> tuple[list[dict], dict]:`  - CRT Constructors rows are path records. They are not joined to other artifacts here.
- scripts.governance.nav_reconcile:_compare_intent_xlsx  scripts/governance/nav_reconcile.py:616  `def _compare_intent_xlsx(root: Path, intent: list[dict]) -> tuple[list[dict], dict]:`  - The xlsx is a second snapshot. Equal path sets are not indexed twice.
- scripts.governance.nav_reconcile:_referred_tokens  scripts/governance/nav_reconcile.py:602  `def _referred_tokens(cell: Any) -> list[str]:`
- scripts.governance.nav_reconcile:_norm_posix  scripts/governance/nav_reconcile.py:70  `def _norm_posix(p: Any) -> str | None:`  - Normalize a path to POSIX form; return None for empty/non-path values.
- scripts.governance.nav_reconcile:_write_jsonl  scripts/governance/nav_reconcile.py:167  `def _write_jsonl(path: Path, rows: list[dict]) -> None:`
TRIVIAL (omitted, <= 4 lines): _utcnow

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], _walk

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0306#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0306#1/2 (tier D) - root scripts.governance.patch_msip_shadow_design_consistency_v1:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load -> save -> _review_md -> _write_implementation_plan -> _plan_md -> sha256_file -> _refresh_manifest
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.patch_msip_shadow_design_consistency_v1:main  (scripts/governance/patch_msip_shadow_design_consistency_v1.py:36-536)  [WINDOW 36-385 of a 501-line function: names defined above line 36 are out of view - list them under Need to see, do not guess]
   36| def main() -> int:
   37|     schema = load("MARKET_STATE_VECTOR_SCHEMA_V1.json")
   38| 
   39|     # Field-level authority classes
   40|     # GOVERNED_OBSERVABLE: raw or registry feature published as continuous/market fact
   41|     # DETERMINISTIC_DERIVED_WHAT: deterministic derived market quantity (FM)
   42|     # INTERPRETED_STATE_LABEL_HOW: categorical label requiring config/version provenance
   43|     # OBSERVATIONAL_JOIN_ONLY: not identity of market state; comparison only
   44| 
   45|     field_specs = {
   46|         "MSD-STRUCTURE": {
   47|             "dimension_authority_class": "MIXED_WHAT_FIELDS",
   48|             "fields": {
   49|                 "higher_high": {
   50|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
   51|                     "source_feature": "higher_high",
   52|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
   53|                     "how_provenance_required": False,
   54|                     "continuous_twin_required": False,
   55|                 },
   56|                 "lower_low": {
   57|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
   58|                     "source_feature": "lower_low",
   59|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
   60|                     "how_provenance_required": False,
   61|                 },
   62|                 "break_of_structure": {
   63|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
   64|                     "source_feature": "break_of_structure",
   65|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
   66|                     "how_provenance_required": False,
   67|                 },
   68|                 "liquidity_sweep": {
   69|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
   70|                     "source_feature": "liquidity_sweep",
   71|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
   72|                     "how_provenance_required": False,
   73|                     "note": "Pipeline geometry; NOT CRT detect_sweep identity",
   74|                 },
   75|                 "sweep_detected": {
   76|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
   77|                     "source_feature": "sweep_detected",
   78|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
   79|                     "how_provenance_required": False,
   80|                 },
   81|                 "structure_label": {
   82|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
   83|                     "source_feature": None,
   84|                     "value_kind": "CATEGORICAL_LABEL",
   85|                     "how_provenance_required": True,
   86|                     "continuous_twins_required": [
   87|                         "higher_high",
   88|                         "lower_low",
   89|                         "break_of_structure",
   90|                         "liquidity_sweep",
   91|                         "sweep_detected",
   92|                     ],
   93|                     "optional": True,
   94|                     "note": "Optional HOW label over structure facts; must not replace continuous/discrete facts",
   95|                 },
   96|             },
   97|         },
   98|         "MSD-LIQUIDITY": {
   99|             "dimension_authority_class": "DETERMINISTIC_DERIVED_WHAT",
  100|             "fields": {
  101|                 "liquidity_distance": {
  102|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  103|                     "source_feature": "liquidity_distance",
  104|                     "value_kind": "CONTINUOUS_VALUE",
  105|                     "how_provenance_required": False,
  106|                     "fm_id": "FM-025",
  107|                 },
  108|                 "liquidity_pressure_score": {
  109|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  110|                     "source_feature": "liquidity_pressure_score",
  111|                     "value_kind": "CONTINUOUS_VALUE",
  112|                     "how_provenance_required": False,
  113|                     "fm_id": "FM-026",
  114|                 },
  115|                 "liquidity_band_label": {
  116|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
  117|                     "optional": True,
  118|                     "value_kind": "CATEGORICAL_LABEL",
  119|                     "how_provenance_required": True,
  120|                     "continuous_twins_required": ["liquidity_distance", "liquidity_pressure_score"],
  121|                 },
  122|             },
  123|         },
  124|         "MSD-VOLATILITY": {
  125|             "dimension_authority_class": "MIXED_WHAT_FIELDS",
  126|             "fields": {
  127|                 "atr": {
  128|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  129|                     "source_feature": "atr",
  130|                     "value_kind": "CONTINUOUS_VALUE",
  131|                     "how_provenance_required": False,
  132|                     "fm_id": "FM-041",
  133|                     "crt_local_replacement": "FORBIDDEN_UNTIL_PARITY_AUDIT_PASS",
  134|                 },
  135|                 "volatility_ratio": {
  136|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  137|                     "source_feature": "volatility_ratio",
  138|                     "value_kind": "CONTINUOUS_VALUE",
  139|                     "how_provenance_required": False,
  140|                     "fm_id": "FM-024",
  141|                 },
  142|                 "volatility_regime": {
  143|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  144|                     "source_feature": "volatility_regime",
  145|                     "value_kind": "DISCRETE_MARKET_FACT",
  146|                     "how_provenance_required": False,
  147|                     "note": "Pipeline int8 tercile is governed executable identity (M14B), not free HOW label",
  148|                     "continuous_twins_required": ["atr", "volatility_ratio"],
  149|                 },
  150|                 "volatility_band_label": {
  151|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
  152|                     "optional": True,
  153|                     "value_kind": "CATEGORICAL_LABEL",
  154|                     "how_provenance_required": True,
  155|                     "continuous_twins_required": ["atr", "volatility_ratio", "volatility_regime"],
  156|                     "note": "Optional research label; must not redefine volatility_regime identity",
  157|                 },
  158|             },
  159|         },
  160|         "MSD-SESSION": {
  161|             "dimension_authority_class": "DETERMINISTIC_DERIVED_WHAT",
  162|             "fields": {
  163|                 "hour_of_day": {
  164|                     "authority_class": "GOVERNED_OBSERVABLE",
  165|                     "source_feature": "hour_of_day",
  166|                     "value_kind": "CONTINUOUS_OR_DISCRETE_MARKET_FACT",
  167|                     "how_provenance_required": False,
  168|                 },
  169|                 "session": {
  170|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  171|                     "source_feature": "session",
  172|                     "value_kind": "DISCRETE_MARKET_FACT",
  173|                     "how_provenance_required": False,
  174|                     "note": "Canonical pipeline 0/1/2 identity; instrument overrides must not redefine encoding",
  175|                     "continuous_twins_required": ["hour_of_day"],
  176|                 },
  177|                 "session_policy_label": {
  178|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
  179|                     "optional": True,
  180|                     "value_kind": "CATEGORICAL_LABEL",
  181|                     "how_provenance_required": True,
  182|                     "continuous_twins_required": ["session", "hour_of_day"],
  183|                     "note": "e.g. tradeable/non-tradeable under a policy — NOT session identity",
  184|                 },
  185|             },
  186|         },
  187|         "MSD-TREND": {
  188|             "dimension_authority_class": "MIXED_WHAT_FIELDS",
  189|             "fields": {
  190|                 "trend_strength_z": {
  191|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  192|                     "source_feature": "trend_strength_z",
  193|                     "value_kind": "CONTINUOUS_VALUE",
  194|                     "how_provenance_required": False,
  195|                 },
  196|                 "trend_bias": {
  197|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  198|                     "source_feature": "trend_bias",
  199|                     "value_kind": "DISCRETE_MARKET_FACT",
  200|                     "how_provenance_required": False,
  201|                 },
  202|                 "ema_fast": {
  203|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  204|                     "source_feature": "ema_fast",
  205|                     "value_kind": "CONTINUOUS_VALUE",
  206|                     "how_provenance_required": False,
  207|                     "fm_id": "FM-043",
  208|                     "crt_local_replacement": "FORBIDDEN_UNTIL_PARITY_AUDIT_PASS",
  209|                 },
  210|                 "ema_slow": {
  211|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  212|                     "source_feature": "ema_slow",
  213|                     "value_kind": "CONTINUOUS_VALUE",
  214|                     "how_provenance_required": False,
  215|                     "fm_id": "FM-044",
  216|                     "crt_local_replacement": "FORBIDDEN_UNTIL_PARITY_AUDIT_PASS",
  217|                 },
  218|                 "trend_band_label": {
  219|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
  220|                     "optional": True,
  221|                     "value_kind": "CATEGORICAL_LABEL",
  222|                     "how_provenance_required": True,
  223|                     "continuous_twins_required": ["trend_strength_z", "trend_bias"],
  224|                 },
  225|             },
  226|         },
  227|         "MSD-CANDLE_QUALITY": {
  228|             "dimension_authority_class": "DETERMINISTIC_DERIVED_WHAT",
  229|             "fields": {
  230|                 "body_ratio": {
  231|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  232|                     "source_feature": "body_ratio",
  233|                     "value_kind": "CONTINUOUS_VALUE",
  234|                     "how_provenance_required": False,
  235|                     "fm_id": "FM-010",
  236|                     "crt_local_replacement": "FORBIDDEN_UNTIL_PARITY_AUDIT_PASS",
  237|                 },
  238|                 "body_size": {
  239|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  240|                     "source_feature": "body_size",
  241|                     "value_kind": "CONTINUOUS_VALUE",
  242|                     "how_provenance_required": False,
  243|                     "fm_id": "FM-001",
  244|                 },
  245|                 "wick_size": {
  246|                     "authority_class": "DETERMINISTIC_DERIVED_WHAT",
  247|                     "source_feature": "wick_size",
  248|                     "value_kind": "CONTINUOUS_VALUE",
  249|                     "how_provenance_required": False,
  250|                     "fm_id": "FM-002",
  251|                     "crt_local_replacement": "FORBIDDEN_UNTIL_PARITY_AUDIT_PASS",
  252|                 },
  253|                 "candle_quality_label": {
  254|                     "authority_class": "INTERPRETED_STATE_LABEL_HOW",
  255|                     "optional": True,
  256|                     "value_kind": "CATEGORICAL_LABEL",
  257|                     "how_provenance_required": True,
  258|                     "continuous_twins_required": ["body_ratio", "wick_size"],
  259|                 },
  260|             },
  261|         },
  262|         "MSD-CRT_PHASE_OBS": {
  263|             "dimension_authority_class": "OBSERVATIONAL_JOIN_ONLY",
  264|             "identity_dependency_allowed": False,
  265|             "fields": {
  266|                 "crt_state": {
  267|                     "authority_class": "OBSERVATIONAL_JOIN_ONLY",
  268|                     "value_kind": "OBSERVATION",
  269|                     "how_provenance_required": False,
  270|                     "must_not_feed_other_dimensions": True,
  271|                     "must_not_define_market_state_identity": True,
  272|                 },
  273|                 "observed": {
  274|                     "authority_class": "OBSERVATIONAL_JOIN_ONLY",
  275|                     "value_kind": "OBSERVATION",
  276|                     "how_provenance_required": False,
  277|                     "must_not_define_market_state_identity": True,
  278|                 },
  279|             },
  280|         },
  281|     }
  282| 
  283|     # Patch dimensions
  284|     for dim in schema["dimensions"]:
  285|         did = dim["dimension_id"]
  286|         spec = field_specs.get(did, {})
  287|         dim["dimension_authority_class"] = spec.get("dimension_authority_class", "UNKNOWN")
  288|         dim["field_authority"] = spec.get("fields", {})
  289|         if did == "MSD-CRT_PHASE_OBS":
  290|             dim["identity_dependency_allowed"] = False
  291|             dim["observational_only"] = True
  292|             dim["must_not_become_market_state_identity"] = True
  293|         # Ensure encoding includes continuous twins for any HOW labels
  294|         enc = dim.setdefault("encoding", {})
  295|         for fname, fspec in (spec.get("fields") or {}).items():
  296|             if fspec.get("optional") and fname not in enc:
  297|                 enc[fname] = "optional_how_label"
  298|             if fspec.get("authority_class") == "INTERPRETED_STATE_LABEL_HOW":
  299|                 fspec["how_config_keys"] = [
  300|                     f"msip_shadow.dimensions.{dim['name']}.label_bands",
  301|                     "msip_shadow.config_id",
  302|                     "msip_shadow.schema_version_required",
  303|                 ]
  304| 
  305|     schema["what_how_separation_rules"] = {
  306|         "rule_1": "Every field must declare authority_class in {GOVERNED_OBSERVABLE, DETERMINISTIC_DERIVED_WHAT, INTERPRETED_STATE_LABEL_HOW, OBSERVATIONAL_JOIN_ONLY}",
  307|         "rule_2": "INTERPRETED_STATE_LABEL_HOW fields MUST retain how_config_id + config_version in provenance and MUST preserve continuous_twins_required values on the same bar",
  308|         "rule_3": "Instrument/timeframe overrides may change HOW bands only; they MUST NOT redefine canonical WHAT feature identities or encodings",
  309|         "rule_4": "crt_phase_observation is OBSERVATIONAL_JOIN_ONLY and MUST NOT be a dependency of any other dimension identity",
  310|         "rule_5": "CRT-local atr/ema/body/wick remain unresolved for replacement until CRT_LOCAL_MATH_PARITY_AUDIT_V1 PASS/TRANSFORM; silent replacement FORBIDDEN",
  311|         "rule_6": "Raw/continuous WHAT values remain authoritative even when optional HOW labels are present",
  312|     }
  313|     schema["consistency_review"] = {
  314|         "reviewed_at_utc": STAMP,
  315|         "status": "PASS",
  316|         "risk_addressed": "interpreted dimensions must not mix WHAT/HOW without provenance",
  317|     }
  318|     schema["generated_at_utc"] = STAMP
  319|     save("MARKET_STATE_VECTOR_SCHEMA_V1.json", schema)
  320| 
  321|     # Provenance: require HOW keys for labels
  322|     prov = load("SHADOW_PROVENANCE_CONTRACT_V1.json")
  323|     prov["required_fields_per_bar"]["how_label_provenance"] = {
  324|         "required_when": "any INTERPRETED_STATE_LABEL_HOW field present",
  325|         "fields": [
  326|             "msip_shadow_config_id",
  327|             "msip_shadow_config_sha256",
  328|             "interpretation_schema_version",
  329|             "per_label_band_source_path",
  330|         ],
  331|     }
  332|     prov["required_fields_per_bar"]["continuous_twins_present"] = {
  333|         "required_when": "any INTERPRETED_STATE_LABEL_HOW field present",
  334|         "rule": "all continuous_twins_required for that label must be present on the same bar payload",
  335|     }
  336|     prov["crt_phase_observation_rules"] = {
  337|         "may_be_null": True,
  338|         "must_not_feed_dimension_identity": True,
  339|         "must_not_block_vector_completeness": True,
  340|     }
  341|     prov["generated_at_utc"] = STAMP
  342|     save("SHADOW_PROVENANCE_CONTRACT_V1.json", prov)
  343| 
  344|     # Interpretation config: instrument overrides cannot redefine WHAT
  345|     interp = json.loads((PKG / "INTERPRETATION_CONFIG_SCHEMA_V1.json").read_text(encoding="utf-8"))
  346|     interp["validation_rules"].extend(
  347|         [
  348|             "instrument_overrides and timeframe_overrides may only modify label_bands / enables — never source feature identities or encodings",
  349|             "optional HOW labels require continuous twin values emitted alongside",
  350|             "crt_phase_observation_enabled cannot make crt_state a required identity field of other dimensions",
  351|             "CRT-local atr/ema/body/wick must not be listed as source_features until parity audit PASS/TRANSFORM registered",
  352|         ]
  353|     )
  354|     interp["what_how_boundary"] = {
  355|         "WHAT_owned_by": "ontology + feature_pipeline + formula_registry",
  356|         "HOW_owned_by": "msip_shadow config only",
  357|         "overrides_scope": "HOW_ONLY",
  358|     }
  359|     interp["generated_at_utc"] = STAMP
  360|     save("INTERPRETATION_CONFIG_SCHEMA_V1.json", interp)
  361| 
  362|     # Dimension authority matrix enrichment
  363|     dim_auth = json.loads((PKG / "MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json").read_text(encoding="utf-8"))
  364|     dim_auth["field_authority_index"] = field_specs
  365|     dim_auth["what_how_separation_rules"] = schema["what_how_separation_rules"]
  366|     dim_auth["generated_at_utc"] = STAMP
  367|     save("MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json", dim_auth)
  368| 
  369|     # Consistency review artifact
  370|     review = {
  371|         "schema_id": "DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1",
  372|         "generated_at_utc": STAMP,
  373|         "task_class": "OBSERVATION_ONLY",
  374|         "status": "PASS",
  375|         "risk": "MarketStateVector dimensions might recreate WHAT/HOW authority mixing",
  376|         "conditions_checked": [
  377|             {
  378|                 "id": "C-1",
  379|                 "condition": "every dimension/field has one authority_class and temporal semantics",
  380|                 "result": "PASS",
  381|                 "evidence": "MARKET_STATE_VECTOR_SCHEMA_V1.field_authority",
  382|             },
  383|             {
  384|                 "id": "C-2",
  385|                 "condition": "interpreted labels retain exact config/version provenance",
TRIVIAL (omitted, <= 4 lines): load, save

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0306#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0306#2/2 (tier D) - root scripts.governance.patch_msip_shadow_design_consistency_v1:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load -> save -> _review_md -> _write_implementation_plan -> _plan_md -> sha256_file -> _refresh_manifest
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.patch_msip_shadow_design_consistency_v1:main  (scripts/governance/patch_msip_shadow_design_consistency_v1.py:36-536)  [WINDOW 356-536 of a 501-line function: names defined above line 356 are out of view - list them under Need to see, do not guess]
   36| def main() -> int:
   37|     schema = load("MARKET_STATE_VECTOR_SCHEMA_V1.json")
   38| 
   39|     # Field-level authority classes
   40|     # GOVERNED_OBSERVABLE: raw or registry feature published as continuous/market fact
   41|     # DETERMINISTIC_DERIVED_WHAT: deterministic derived market quantity (FM)
   42|     # INTERPRETED_STATE_LABEL_HOW: categorical label requiring config/version provenance
  ...
  356|         "HOW_owned_by": "msip_shadow config only",
  357|         "overrides_scope": "HOW_ONLY",
  358|     }
  359|     interp["generated_at_utc"] = STAMP
  360|     save("INTERPRETATION_CONFIG_SCHEMA_V1.json", interp)
  361| 
  362|     # Dimension authority matrix enrichment
  363|     dim_auth = json.loads((PKG / "MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json").read_text(encoding="utf-8"))
  364|     dim_auth["field_authority_index"] = field_specs
  365|     dim_auth["what_how_separation_rules"] = schema["what_how_separation_rules"]
  366|     dim_auth["generated_at_utc"] = STAMP
  367|     save("MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json", dim_auth)
  368| 
  369|     # Consistency review artifact
  370|     review = {
  371|         "schema_id": "DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1",
  372|         "generated_at_utc": STAMP,
  373|         "task_class": "OBSERVATION_ONLY",
  374|         "status": "PASS",
  375|         "risk": "MarketStateVector dimensions might recreate WHAT/HOW authority mixing",
  376|         "conditions_checked": [
  377|             {
  378|                 "id": "C-1",
  379|                 "condition": "every dimension/field has one authority_class and temporal semantics",
  380|                 "result": "PASS",
  381|                 "evidence": "MARKET_STATE_VECTOR_SCHEMA_V1.field_authority",
  382|             },
  383|             {
  384|                 "id": "C-2",
  385|                 "condition": "interpreted labels retain exact config/version provenance",
  386|                 "result": "PASS",
  387|                 "evidence": "SHADOW_PROVENANCE_CONTRACT_V1.how_label_provenance",
  388|             },
  389|             {
  390|                 "id": "C-3",
  391|                 "condition": "raw/continuous values preserved where categorical labels emitted",
  392|                 "result": "PASS",
  393|                 "evidence": "continuous_twins_required + continuous_twins_present",
  394|             },
  395|             {
  396|                 "id": "C-4",
  397|                 "condition": "crt_phase_observation strictly observational; no identity dependency",
  398|                 "result": "PASS",
  399|                 "evidence": "MSD-CRT_PHASE_OBS observational_only + must_not_become_market_state_identity",
  400|             },
  401|             {
  402|                 "id": "C-5",
  403|                 "condition": "instrument/timeframe overrides are HOW-only",
  404|                 "result": "PASS",
  405|                 "evidence": "INTERPRETATION_CONFIG_SCHEMA_V1.what_how_boundary.overrides_scope=HOW_ONLY",
  406|             },
  407|             {
  408|                 "id": "C-6",
  409|                 "condition": "CRT-local atr/ema/body/wick unresolved until parity audit",
  410|                 "result": "PASS",
  411|                 "evidence": "crt_local_replacement=FORBIDDEN_UNTIL_PARITY_AUDIT_PASS; CRT_LOCAL_MATH_PARITY_AUDIT_V1",
  412|             },
  413|             {
  414|                 "id": "C-7",
  415|                 "condition": "acceptance authorizes only shadow implementation planning, not implementation/migration/thresholds/concurrent candidates",
  416|                 "result": "PASS",
  417|                 "evidence": "OWNER_ACCEPTANCE_STUB + PROMOTION_GATES G-IMPL-01 NOT_PASSED",
  418|             },
  419|         ],
  420|         "all_pass": True,
  421|         "recommended_owner_decision": {
  422|             "DECISION_C": "ACCEPTED",
  423|             "MSIP_SHADOW_DESIGN_CONTRACT_V1": "ACCEPTED",
  424|             "AUTHORIZED_NEXT_BOUNDARY": "MSIP_SHADOW_IMPLEMENTATION_PLAN_V1",
  425|             "NEXT_TASK_CLASS": "OBSERVATION_ONLY",
  426|             "IMPLEMENTATION_AUTHORIZED": "NO",
  427|         },
  428|         "note": "Recommended stamps apply only after explicit owner confirmation; this review does not self-authorize production coding",
  429|     }
  430|     save("DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1.json", review)
  431|     (PKG / "DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1.md").write_text(
  432|         _review_md(review), encoding="utf-8"
  433|     )
  434| 
  435|     # Owner acceptance stub — ready with recommended stamps
  436|     accept = {
  437|         "schema_id": "OWNER_ACCEPTANCE_DECISION_C_AND_SHADOW_DESIGN",
  438|         "generated_at_utc": STAMP,
  439|         "architecture_decision": "C",
  440|         "consistency_review_status": "PASS",
  441|         "consistency_review_ref": "DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1.json",
  442|         "acceptance_conditions": {
  443|             "C-1_through_C-7": "PASS",
  444|             "mechanical_representation": True,
  445|         },
  446|         "recommended_owner_stamp": {
  447|             "DECISION_C": "ACCEPTED",
  448|             "MSIP_SHADOW_DESIGN_CONTRACT_V1": "ACCEPTED",
  449|             "AUTHORIZED_NEXT_BOUNDARY": "MSIP_SHADOW_IMPLEMENTATION_PLAN_V1",
  450|             "NEXT_TASK_CLASS": "OBSERVATION_ONLY",
  451|             "IMPLEMENTATION_AUTHORIZED": "NO",
  452|         },
  453|         "owner_stamp_status": "AWAITING_EXPLICIT_OWNER_CONFIRM",
  454|         "if_owner_confirms": {
  455|             "DECISION_C": "ACCEPTED",
  456|             "MSIP_SHADOW_DESIGN_CONTRACT_V1": "ACCEPTED",
  457|             "AUTHORIZED_NEXT_BOUNDARY": "MSIP_SHADOW_IMPLEMENTATION_PLAN_V1",
  458|             "NEXT_TASK_CLASS": "OBSERVATION_ONLY",
  459|             "IMPLEMENTATION_AUTHORIZED": "NO",
  460|             "G-IMPL-01": "still NOT_PASSED until implementation plan reviewed",
  461|         },
  462|         "explicitly_not_authorized_by_acceptance": [
  463|             "production MarketStateVector coding until G-IMPL-01 opens",
  464|             "CRT migration",
  465|             "threshold selection for CRTConfig",
  466|             "concurrent candidates",
  467|             "dynamic loader coding beyond plan",
  468|         ],
  469|         "d_wording_correction": (
  470|             "D requires explicit CRT-boundary reopen authority and is unsupported by current evidence; "
  471|             "CLOSED does not make replacement permanently impossible"
  472|         ),
  473|         "implementation_authorized": False,
  474|         "threshold_selection_authorized": False,
  475|         "crt_migration_authorized": False,
  476|     }
  477|     save("OWNER_ACCEPTANCE_STUB_V1.json", accept)
  478| 
  479|     # Promotion gates: design ready for accept; plan boundary
  480|     gates = json.loads((PKG / "MSIP_SHADOW_PROMOTION_GATES_V1.json").read_text(encoding="utf-8"))
  481|     for g in gates["gates"]:
  482|         if g["id"] == "G-DESIGN-01":
  483|             g["status"] = "READY_FOR_OWNER_ACCEPTANCE"
  484|             g["criterion"] = (
  485|                 "Package complete + consistency review PASS; owner must stamp ACCEPTED"
  486|             )
  487|     gates["gates"].insert(
  488|         1,
  489|         {
  490|             "id": "G-PLAN-01",
  491|             "name": "implementation_plan_reviewed",
  492|             "criterion": "MSIP_SHADOW_IMPLEMENTATION_PLAN_V1 reviewed; still no production code",
  493|             "status": "PENDING_PLAN_REVIEW",
  494|             "blocks": "G-IMPL-01",
  495|         },
  496|     )
  497|     gates["generated_at_utc"] = STAMP
  498|     save("MSIP_SHADOW_PROMOTION_GATES_V1.json", gates)
  499| 
  500|     # Update design contract with consistency section
  501|     contract_path = PKG / "MSIP_SHADOW_DESIGN_CONTRACT_V1.md"
  502|     contract = contract_path.read_text(encoding="utf-8")
  503|     if "WHAT/HOW field authority classes" not in contract:
  504|         contract += f"""
  505| 
  506| ---
  507| 
  508| ## 12. WHAT/HOW consistency amendment ({STAMP[:10]})
  509| 
  510| Consistency review: **PASS** (`DESIGN_CONTRACT_CONSISTENCY_REVIEW_V1`).
  511| 
  512| Every MarketStateVector field declares one of:
  513| 
  514| - `GOVERNED_OBSERVABLE`
  515| - `DETERMINISTIC_DERIVED_WHAT`
  516| - `INTERPRETED_STATE_LABEL_HOW` (requires config/version provenance + continuous twins)
  517| - `OBSERVATIONAL_JOIN_ONLY` (`crt_phase_observation` only; no identity dependency)
  518| 
  519| Instrument/timeframe overrides are **HOW-only**.  
  520| CRT-local atr/ema/body/wick: **no silent replacement** until parity audit.  
  521| Owner acceptance authorizes **shadow implementation planning only**, not coding until G-IMPL-01.
  522| """
  523|         contract_path.write_text(contract, encoding="utf-8")
  524|         (ROOT / "docs/governance/MSIP_SHADOW_DESIGN_CONTRACT_V1.md").write_text(
  525|             contract, encoding="utf-8"
  526|         )
  527| 
  528|     # Implementation plan package (no production code)
  529|     _write_implementation_plan()
  530| 
  531|     # Refresh package manifest
  532|     _refresh_manifest(PKG)
  533|     print("CONSISTENCY_REVIEW = PASS")
  534|     print("OWNER_STAMP = AWAITING_EXPLICIT_OWNER_CONFIRM")
  535|     print("IMPLEMENTATION_PLAN written")
  536|     return 0
TRIVIAL (omitted, <= 4 lines): load, save

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0307 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0307 (tier D) - root scripts.governance.promote_v2:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.promote_v2:main  (scripts/governance/promote_v2.py:37-106)
   37| def main() -> None:
   38|     parser = argparse.ArgumentParser(description="Promote 10-strategy v2 config")
   39|     parser.add_argument("--version", default="v2_multi_2026_04",
   40|                         help="Production version label (default: v2_multi_2026_04)")
   41|     parser.add_argument("--dry-run", action="store_true",
   42|                         help="Validate only — do not write to production registry")
   43|     parser.add_argument("--config-id", default="multi_strategy_v2_2026_05",
   44|                         help="Config ID label for the validation report")
   45|     args = parser.parse_args()
   46| 
   47|     print(f"\n{'='*_W}")
   48|     print(f"  MULTI-STRATEGY GOVERNANCE PROMOTION")
   49|     print(f"  Version: {args.version}")
   50|     print(f"  Dry-run: {args.dry_run}")
   51|     print(f"{'='*_W}\n")
   52| 
   53|     # Step 1 — Validate
   54|     validator = MultiStrategyValidator.from_prod_config()
   55|     report = validator.validate(csv_paths=CSV_PATHS, config_id=args.config_id)
   56| 
   57|     decision     = report.get("decision", "REJECT")
   58|     hard_failures = report.get("hard_failures", [])
   59|     warnings     = report.get("warnings", [])
   60|     metrics      = report.get("metrics", {})
   61| 
   62|     print(f"\n  Decision:      {decision}")
   63|     print(f"  Mean score:    {metrics.get('mean_score', 0.0):.4f}")
   64|     print(f"  Total trades:  {metrics.get('total_trades', 0)}")
   65|     print(f"  Portfolio WR:  {metrics.get('portfolio_win_rate', 0.0):.1%}")
   66|     if hard_failures:
   67|         print(f"\n  Hard failures ({len(hard_failures)}):")
   68|         for f in hard_failures:
   69|             print(f"    - {f}")
   70|     if warnings:
   71|         print(f"\n  Warnings ({len(warnings)}):")
   72|         for w in warnings[:5]:
   73|             print(f"    - {w}")
   74| 
   75|     # Step 2 — Write report to disk
   76|     out_dir = _ROOT / "results" / "validation" / (
   77|         "approved" if decision == "APPROVE" else "rejected"
   78|     )
   79|     out_dir.mkdir(parents=True, exist_ok=True)
   80|     ts  = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
   81|     out = out_dir / f"{args.config_id}_{ts}.json"
   82|     out.write_text(json.dumps(report, indent=2), encoding="utf-8")
   83|     print(f"\n  Report written: {out}")
   84| 
   85|     if decision != "APPROVE":
   86|         print("\n  Promotion BLOCKED — validation did not APPROVE.")
   87|         sys.exit(1)
   88| 
   89|     if args.dry_run:
   90|         print("\n  DRY-RUN — skipping promotion registry write.")
   91|         sys.exit(0)
   92| 
   93|     # Step 3 — Promote
   94|     result = PromotionManager.promote_from_report(
   95|         report_path=str(out),
   96|         version=args.version,
   97|         notes=f"Automated 10-strategy promotion — {ts}",
   98|     )
   99|     status = result.get("status", "unknown")
  100|     print(f"\n  Promotion status: {status}")
  101|     if status == "promoted":
  102|         print(f"  Registry entry:   {result.get('registry_path')}")
  103|         print(f"  Config hash:      {result.get('config_hash', '')[:16]}...")
  104|     else:
  105|         print(f"  Reason: {result.get('reason', '')}")
  106|     print(f"\n{'='*_W}\n")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.promotion_manager:PromotionManager.promote_from_report  src/governance/promotion_manager.py:102  `def promote_from_report(`  - Promote an already-validated config to the production registry.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.validate[7]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0310 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0310 (tier D) - root scripts.governance.query_hypotheses:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_records
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.query_hypotheses:main  (scripts/governance/query_hypotheses.py:33-79)
   33| def main() -> int:
   34|     ap = argparse.ArgumentParser(description="Query the Hypothesis Registry")
   35|     ap.add_argument("--registry", default=str(REGISTRY))
   36|     ap.add_argument("--summary", action="store_true")
   37|     ap.add_argument("--status")
   38|     ap.add_argument("--model")
   39|     ap.add_argument("--finding", metavar="F-NNN")
   40|     ap.add_argument("--family")
   41|     ap.add_argument("--validate", action="store_true", help="full validation; exit 1 on any error")
   42|     args = ap.parse_args()
   43| 
   44|     reg = HypothesisRegistry()
   45|     n = reg.load(args.registry)
   46| 
   47|     if args.validate:
   48|         problems: list[str] = []
   49|         for rec in reg.records:  # schema re-check of what's on disk (dump/append could be bypassed)
   50|             try:
   51|                 HypothesisRegistry.validate_record(rec)
   52|             except ValueError as exc:
   53|                 problems.append(f"[schema] {exc}")
   54|         problems.extend(str(e) for e in reg.validate_all())
   55|         if problems:
   56|             print(f"VALIDATION FAILED ({len(problems)} error(s)):")
   57|             for p in problems:
   58|                 print(f"  {p}")
   59|             return 1
   60|         print(f"VALIDATION OK - {n} records, 0 errors")
   61|         return 0
   62| 
   63|     if args.summary:
   64|         print(json.dumps(reg.summary(), indent=2))
   65|     if args.status:
   66|         print(f"status={args.status}:")
   67|         _print_records(reg.filter(status=args.status))
   68|     if args.model:
   69|         print(f"model={args.model}:")
   70|         _print_records(reg.filter(model=args.model))
   71|     if args.finding:
   72|         print(f"hypotheses touching {args.finding}:")
   73|         _print_records(reg.filter(finding=args.finding))
   74|     if args.family:
   75|         print(f"family={args.family}:")
   76|         _print_records(reg.filter(family=args.family))
   77|     if not any([args.summary, args.status, args.model, args.finding, args.family]):
   78|         print(json.dumps(reg.summary(), indent=2))
   79|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- governance.hypothesis_registry:HypothesisRegistry.__init__  src/governance/hypothesis_registry.py:47  `def __init__(self, path: "Path | str | None" = None) -> None:`
TRIVIAL (omitted, <= 4 lines): _print_records

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.summary[12], ?.validate_all[5], ?.validate_record[3]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0311 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0311 (tier D) - root scripts.governance.query_registry:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_records -> _print_tree
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.query_registry:main  (scripts/governance/query_registry.py:48-102)
   48| def main() -> int:
   49|     ap = argparse.ArgumentParser(description="Query the Framework Registry")
   50|     ap.add_argument("--registry", default=str(REGISTRY))
   51|     ap.add_argument("--summary", action="store_true")
   52|     ap.add_argument("--type")
   53|     ap.add_argument("--level", type=int)
   54|     ap.add_argument("--status")
   55|     ap.add_argument("--tree", metavar="ROOT_ID")
   56|     ap.add_argument("--finding", metavar="F-NNN")
   57|     ap.add_argument("--orphaned", action="store_true", help="structural orphans (no parent and no children)")
   58|     ap.add_argument("--missing-evidence", action="store_true")
   59|     ap.add_argument("--validate", action="store_true", help="full validation; exit 1 on any error")
   60|     args = ap.parse_args()
   61| 
   62|     reg = FrameworkRegistry()
   63|     n = reg.load(args.registry)
   64| 
   65|     if args.validate:
   66|         errors = reg.validate_all()
   67|         if errors:
   68|             print(f"VALIDATION FAILED ({len(errors)} error(s)):")
   69|             for e in errors:
   70|                 print(f"  {e}")
   71|             return 1
   72|         print(f"VALIDATION OK - {n} records, 0 errors")
   73|         return 0
   74| 
   75|     if args.summary:
   76|         print(json.dumps(reg.summary(), indent=2))
   77|     if args.type:
   78|         print(f"type={args.type}:")
   79|         _print_records(reg.filter(type=args.type))
   80|     if args.level is not None:
   81|         print(f"level={args.level}:")
   82|         _print_records(reg.filter(level=args.level))
   83|     if args.status:
   84|         print(f"status={args.status}:")
   85|         _print_records(reg.filter(status=args.status))
   86|     if args.finding:
   87|         print(f"components touched by {args.finding}:")
   88|         _print_records(reg.find_by_finding(args.finding))
   89|     if args.orphaned:
   90|         print("structural orphans (no parent and no children):")
   91|         _print_records(reg.get_orphaned())
   92|     if args.missing_evidence:
   93|         errs = reg.validate_evidence()
   94|         print(f"evidence problems ({len(errs)}):")
   95|         for e in errs:
   96|             print(f"  {e}")
   97|     if not any([args.summary, args.type, args.level is not None, args.status,
   98|                 args.tree, args.finding, args.orphaned, args.missing_evidence]):
   99|         print(json.dumps(reg.summary(), indent=2))
  100|     if args.tree:
  101|         _print_tree(reg, args.tree)
  102|     return 0

### scripts.governance.query_registry:_print_tree  (scripts/governance/query_registry.py:36-45)
   36| def _print_tree(reg: FrameworkRegistry, root_id: str) -> None:
   37|     def walk(node: dict, prefix: str = "") -> None:
   38|         tag = node.get("status", "?")
   39|         missing = " [MISSING]" if node.get("missing") else (" [CYCLE]" if node.get("_cycle") else "")
   40|         print(f"{prefix}{node.get('id')} - {node.get('name', '?')} ({tag}){missing}")
   41|         kids = node.get("children", [])
   42|         for i, k in enumerate(kids):
   43|             walk(k, prefix + ("   " if i == len(kids) - 1 else "   "))
   44| 
   45|     walk(reg.get_tree(root_id))
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:FrameworkRegistry.__init__  src/governance/framework_registry.py:102  `def __init__(self, path: "Path | str | None" = None) -> None:`
- governance.framework_registry:FrameworkRegistry.find_by_finding  src/governance/framework_registry.py:163  `def find_by_finding(self, finding_id: str) -> list[dict]:`
- governance.framework_registry:FrameworkRegistry.get_orphaned  src/governance/framework_registry.py:169  `def get_orphaned(self) -> list[dict]:`  - STRUCTURAL orphans: no parent AND no children (disconnected from the tree).
- governance.framework_registry:FrameworkRegistry.get_tree  src/governance/framework_registry.py:148  `def get_tree(self, root_id: str) -> dict:`  - Recursively build a parent→children nested tree (cycle-safe).
TRIVIAL (omitted, <= 4 lines): _print_records

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.summary[12], ?.validate_all[5], ?.validate_evidence[2], walk

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0312 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0312 (tier D) - root scripts.governance.query_scripts:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_records
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.query_scripts:main  (scripts/governance/query_scripts.py:46-224)
   46| def main() -> int:
   47|     ap = argparse.ArgumentParser(description="Query the Script Registry (SITS)")
   48|     ap.add_argument("--registry", default=str(REGISTRY))
   49|     ap.add_argument("--summary", action="store_true")
   50|     ap.add_argument("--category")
   51|     ap.add_argument("--lifecycle")
   52|     ap.add_argument("--status", dest="implementation_status", help="implementation_status filter")
   53|     ap.add_argument("--task", metavar="REF")
   54|     ap.add_argument("--path", dest="path_substr", help="substring match on path")
   55|     ap.add_argument("--owner-kind")
   56|     ap.add_argument("--missing-impl", action="store_true")
   57|     ap.add_argument(
   58|         "--debt",
   59|         action="store_true",
   60|         help="promotion_debt (expired TTL without valid plan; calendar now by default)",
   61|     )
   62|     ap.add_argument(
   63|         "--debt-days",
   64|         type=int,
   65|         default=None,
   66|         help="test injection: treat every row as this many days old (overrides calendar)",
   67|     )
   68|     ap.add_argument(
   69|         "--jsonl",
   70|         action="store_true",
   71|         help="with --missing-impl / --debt: emit JSON lines (queue-shaped for missing-impl)",
   72|     )
   73|     ap.add_argument(
   74|         "--export-debt-report",
   75|         metavar="PATH",
   76|         nargs="?",
   77|         const=str(DEFAULT_DEBT_REPORT),
   78|         default=None,
   79|         help=f"write markdown debt report (default {DEFAULT_DEBT_REPORT})",
   80|     )
   81|     ap.add_argument("--validate", action="store_true", help="schema + optional path checks; exit 1 on error")
   82|     ap.add_argument(
   83|         "--canonical-gap",
   84|         action="store_true",
   85|         help="ACTIVE CANONICAL_CLI missing control_plane_id / allowlist (PR-4 parity)",
   86|     )
   87|     ap.add_argument(
   88|         "--repo-root",
   89|         default=None,
   90|         help="with --validate: check non-terminal paths exist under this root",
   91|     )
   92|     ap.add_argument(
   93|         "--canonical-allowlist",
   94|         default=str(_ROOT / "docs" / "governance" / "script_canonical_allowlist.json"),
   95|         help="path to script_canonical_allowlist.json",
   96|     )
   97|     args = ap.parse_args()
   98| 
   99|     reg = ScriptRegistry()
  100|     reg_path = Path(args.registry)
  101|     if not reg_path.exists():
  102|         n = 0
  103|         reg._records = {}
  104|     else:
  105|         n = reg.load(reg_path)
  106| 
  107|     if args.canonical_gap:
  108|         from governance.script_registry import (  # noqa: WPS433
  109|             _load_core_command_specs,
  110|             load_canonical_allowlist,
  111|         )
  112| 
  113|         try:
  114|             command_ids = {s.id for s in _load_core_command_specs()()}
  115|         except Exception as exc:  # noqa: BLE001
  116|             print(f"CANONICAL GAP ERROR: cannot load CommandSpecs: {exc}", file=sys.stderr)
  117|             return 2
  118|         allow = load_canonical_allowlist(args.canonical_allowlist)
  119|         errs = reg.validate_control_plane_parity(command_ids, allow)
  120|         if errs:
  121|             print(f"CANONICAL GAP ({len(errs)}):")
  122|             for e in errs:
  123|                 print(f"  {e}")
  124|             return 1
  125|         print(f"CANONICAL GAP OK - 0 gaps ({n} records)")
  126|         return 0
  127| 
  128|     if args.validate:
  129|         problems: list[str] = []
  130|         for rec in reg.records:
  131|             try:
  132|                 ScriptRegistry.validate_record(rec)
  133|             except ValueError as exc:
  134|                 problems.append(f"[schema] {exc}")
  135|         if args.repo_root:
  136|             problems.extend(
  137|                 str(e) for e in reg.validate_paths(Path(args.repo_root))
  138|             )
  139|         # Phase-4: expired TTL debt fails validate (same rule as CI floor)
  140|         debt = reg.promotion_debt()
  141|         for r in debt:
  142|             problems.append(
  143|                 f"[debt] {r.get('id')}: expired ttl_days={r.get('ttl_days')} "
  144|                 f"without valid promotion plan ({r.get('path')})"
  145|             )
  146|         if problems:
  147|             print(f"VALIDATION FAILED ({len(problems)} error(s)):")
  148|             for p in problems:
  149|                 print(f"  {p}")
  150|             return 1
  151|         print(f"VALIDATION OK - {n} records, 0 errors (debt=0)")
  152|         return 0
  153| 
  154|     if args.export_debt_report is not None:
  155|         out = Path(args.export_debt_report)
  156|         out.parent.mkdir(parents=True, exist_ok=True)
  157|         text = reg.debt_report_markdown()
  158|         out.write_text(text, encoding="utf-8")
  159|         print(f"Wrote debt report → {out}", file=sys.stderr)
  160|         # also print path for agents
  161|         print(str(out))
  162|         return 0
  163| 
  164|     if args.missing_impl:
  165|         if args.jsonl:
  166|             for line in reg.missing_impl_queue_lines():
  167|                 print(json.dumps(line, ensure_ascii=False, sort_keys=True))
  168|         else:
  169|             rows = reg.missing_impl()
  170|             print("missing-impl (logic_in_script, no valid promotion plan; visibility only):")
  171|             _print_records(rows)
  172|         return 0
  173| 
  174|     if args.debt:
  175|         if args.debt_days is not None:
  176|             rows = reg.promotion_debt(now_days=args.debt_days)
  177|         else:
  178|             rows = reg.promotion_debt(now=datetime.now(timezone.utc))
  179|         if args.jsonl:
  180|             for r in rows:
  181|                 print(json.dumps({
  182|                     "kind": "SITS_TTL_DEBT",
  183|                     "script_id": r.get("id"),
  184|                     "path": r.get("path"),
  185|                     "ttl_days": r.get("ttl_days"),
  186|                     "purpose": r.get("purpose"),
  187|                     "authority": "inventory",
  188|                 }, ensure_ascii=False, sort_keys=True))
  189|         else:
  190|             print(f"promotion_debt (now_days={args.debt_days!r}):")
  191|             _print_records(rows)
  192|             if rows:
  193|                 return 1  # non-zero so CI wrappers can treat debt as failure
  194|         return 0
  195| 
  196|     filtered = False
  197|     if any([
  198|         args.category,
  199|         args.lifecycle,
  200|         args.implementation_status,
  201|         args.task,
  202|         args.path_substr,
  203|         args.owner_kind,
  204|     ]):
  205|         filtered = True
  206|         rows = reg.filter(
  207|             category=args.category,
  208|             lifecycle=args.lifecycle,
  209|             implementation_status=args.implementation_status,
  210|             task=args.task,
  211|             path_substr=args.path_substr,
  212|             owner_kind=args.owner_kind,
  213|         )
  214|         _print_records(rows)
  215| 
  216|     if args.summary or not filtered:
  217|         summary = reg.summary()
  218|         summary["ttl_tracked"] = sum(
  219|             1 for r in reg.records if r.get("ttl_days") is not None
  220|         )
  221|         summary["ttl_debt"] = len(reg.promotion_debt())
  222|         summary["missing_impl"] = len(reg.missing_impl())
  223|         print(json.dumps(summary, indent=2))
  224|     return 0

### scripts.governance.query_scripts:_print_records  (scripts/governance/query_scripts.py:36-43)
   36| def _print_records(records: list[dict]) -> None:
   37|     for r in sorted(records, key=lambda x: x["id"]):
   38|         print(
   39|             f"  {r['id']:<10} {r.get('category', '?'):<16} "
   40|             f"{r.get('lifecycle', '?'):<10} {r.get('implementation_status', '?'):<20} "
   41|             f"{r.get('path', '')}"
   42|         )
   43|     print(f"  ({len(records)} records)")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:ScriptRegistry.__init__  src/governance/script_registry.py:157  `def __init__(self, path: "Path | str | None" = None) -> None:`
- governance.script_registry:_load_core_command_specs  src/governance/script_registry.py:115  `def _load_core_command_specs():`  - Import core_command_specs under either PYTHONPATH=repo or PYTHONPATH=src.
- governance.script_registry:load_canonical_allowlist  src/governance/script_registry.py:104  `def load_canonical_allowlist(path: "Path | str") -> set[str]:`  - Load script_canonical_allowlist.json → set of POSIX paths.
- governance.script_registry:ScriptRegistry.validate_control_plane_parity  src/governance/script_registry.py:457  `def validate_control_plane_parity(`  - ACTIVE CANONICAL_CLI ⇒ control_plane_id in command_ids or path in allowlist.
- governance.script_registry:ScriptRegistry.promotion_debt  src/governance/script_registry.py:266  `def promotion_debt(`  - LOGIC_IN_SCRIPT with ttl expired and invalid plan (Phase-4 debt gate).
- governance.script_registry:ScriptRegistry.debt_report_markdown  src/governance/script_registry.py:348  `def debt_report_markdown(`  - Human report: TTL debt (CI-binding) + missing-impl counts (visibility).
- governance.script_registry:ScriptRegistry.missing_impl_queue_lines  src/governance/script_registry.py:327  `def missing_impl_queue_lines(self) -> list[dict]:`  - Machine lines for Orient / optional multi_llm build_queue helpers (no auto-mutate).
- governance.script_registry:ScriptRegistry.missing_impl  src/governance/script_registry.py:314  `def missing_impl(self) -> list[dict]:`  - logic_in_script with no valid promotion plan (visibility backlog; not a CI fail).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.summary[12], ?.validate_paths[2], ?.validate_record[3]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

