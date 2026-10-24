
============================== PACKET B-0030 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0030 (tier B) - root governance.archive_manifest:Report.ok
- Intended behaviour (spec):
  [governance.archive_manifest] (authority: src/governance/archive_manifest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Archive manifest ledger — every file under ``archive/`` is accounted for, nothing is deleted.
  - WHY THIS EXISTS --------------- The research-framework consolidation (plan: shim-in-place, 2026-09-14) shrinks ``scripts/analysis`` + ``scripts/research`` by extracting duplicated helpers into ``src/research``. Its one hard promise is **zero loss**: before a live file is edited or reduced to a shim, a byte-exact copy goes to ``archive/<batch>/<original path>`` and a manifest row records its SHA-256. Before this module, that promise was prose — 26 archived files already had no manifest row, two manifest schemas coexisted, and nothing checked either. A skipped copy was indistinguishable from a r
  - WHAT IT CHECKS (``verify``) --------------------------- Violations (fail the floor): * a manifest header that is neither the canonical nor the legacy-B schema; * an unknown ``action``; * a row's archive copy is missing, or its bytes do not hash to the recorded SHA; * a live ``original_path`` is missing for any action other than ``moved_to_archive`` / ``backfill_archive_copy`` / ``inventory`` (i.e. a delete); * a file under ``archive/`` that no archive-copy row (``copied_before_edit`` / ``shimmed`` / ``moved_to_archive`` / ``backfill_archive_copy`` / ``inventory``) names — a post-edit row that 
  - Warnings (reported, never fail): the LATEST post-edit hash recorded for a live path no longer matches the live file. A later edit by another session does not falsify "this was the hash at time T", but it is an edit the ledger did not see, so it is surfaced.
  - SCHEMAS ------- Canonical (new rows)::
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Report.ok -> Report.as_dict [i] -> verify [i] -> ManifestRow.post_edit_sha [i] -> append_rows [i] -> _header_kind -> snapshot [i]
- Called from: governance.archive_manifest:read_manifest, scripts.maintenance.verify_archive_manifests:_backfill, scripts.maintenance.verify_archive_manifests:_verify

CODE (only these functions are under review; STUBS are context only)
### governance.archive_manifest:Report.as_dict  (src/governance/archive_manifest.py:141-146)
  141|     def as_dict(self) -> dict:
  142|         return {
  143|             "ok": self.ok, "rows": self.rows, "manifests": self.manifests,
  144|             "archive_files": self.archive_files,
  145|             "violations": list(self.violations), "warnings": list(self.warnings),
  146|         }

### governance.archive_manifest:verify  (src/governance/archive_manifest.py:225-292)
  225| def verify(root: Path = _ROOT) -> Report:
  226|     rep = Report()
  227|     archive = root / ARCHIVE_DIRNAME
  228|     all_rows: list[ManifestRow] = []
  229| 
  230|     for m in manifest_paths(root):
  231|         rep.manifests += 1
  232|         kind, rows = read_manifest(m, root)
  233|         if kind == "unknown":
  234|             rep.violations.append(f"{_rel(m, root)}: unrecognised manifest header")
  235|             continue
  236|         all_rows.extend(rows)
  237|     rep.rows = len(all_rows)
  238| 
  239|     covered: set[str] = set()
  240|     latest_post_edit: dict[str, ManifestRow] = {}
  241|     # A legacy copy row that recorded no hash is satisfied by any later row (e.g. a backfill)
  242|     # that hashes the same archive path — history is annotated, never rewritten.
  243|     hashed = {r.archive_path for r in all_rows
  244|               if r.archive_path and r.sha256_before and r.action in ARCHIVE_COPY_ACTIONS}
  245|     for r in all_rows:
  246|         where = f"{r.manifest}:{r.line}"
  247|         if r.action not in ACTIONS:
  248|             rep.violations.append(f"{where}: unknown action {r.action!r}")
  249|             continue
  250|         if r.archive_path and r.action in ARCHIVE_COPY_ACTIONS:
  251|             covered.add(r.archive_path)
  252|         if r.action == CORRECTION:
  253|             continue
  254|         if r.action in ARCHIVE_COPY_ACTIONS:
  255|             a = root / r.archive_path if r.archive_path else None
  256|             got = sha256_file(a) if a else None
  257|             if got is None:
  258|                 rep.violations.append(f"{where}: archive copy missing: {r.archive_path or '<empty>'}")
  259|             elif r.sha256_before and got != r.sha256_before:
  260|                 rep.violations.append(
  261|                     f"{where}: archive bytes {got[:12]} != recorded sha256_before "
  262|                     f"{r.sha256_before[:12]} ({r.archive_path})")
  263|             elif not r.sha256_before and r.archive_path not in hashed:
  264|                 rep.violations.append(f"{where}: {r.action} row carries no sha256_before")
  265|         if r.original_path and r.action not in LIVE_OPTIONAL_ACTIONS:
  266|             if not (root / r.original_path).is_file():
  267|                 rep.violations.append(f"{where}: live original missing (delete?): {r.original_path}")
  268|         if r.post_edit_sha() and r.original_path:
  269|             prev = latest_post_edit.get(r.original_path)
  270|             if prev is None or (r.timestamp_utc, r.manifest, r.line) >= (
  271|                     prev.timestamp_utc, prev.manifest, prev.line):
  272|                 latest_post_edit[r.original_path] = r
  273| 
  274|     for path, r in sorted(latest_post_edit.items()):
  275|         live = sha256_file(root / path)
  276|         if live is not None and live != r.post_edit_sha():
  277|             rep.warnings.append(
  278|                 f"{r.manifest}:{r.line}: {path} edited after its last recorded post-edit hash "
  279|                 f"({r.post_edit_sha()[:12]} -> live {live[:12]})")
  280| 
  281|     for f in iter_archive_files(root):
  282|         rep.archive_files += 1
  283|         rel = _rel(f, root)
  284|         if rel not in covered:
  285|             rep.violations.append(f"untracked archive file (no manifest row): {rel}")
  286| 
  287|     index = archive / INDEX_NAME
  288|     index_text = index.read_text(encoding="utf-8") if index.is_file() else ""
  289|     for m in sorted(archive.glob(f"*/{MANIFEST_NAME}")):
  290|         if m.parent.name not in index_text:
  291|             rep.violations.append(f"batch {m.parent.name} not named in {ARCHIVE_DIRNAME}/{INDEX_NAME}")
  292|     return rep

### governance.archive_manifest:ManifestRow.post_edit_sha  (src/governance/archive_manifest.py:120-126)
  120|     def post_edit_sha(self) -> str:
  121|         """Post-edit live hash, hiding the legacy single-column semantics."""
  122|         if self.action not in POST_EDIT_ACTIONS:
  123|             return ""
  124|         if self.sha256_after:
  125|             return self.sha256_after
  126|         return self.sha256_before if (self.legacy_schema and self.action == EDITED_IN_PLACE) else ""

### governance.archive_manifest:append_rows  (src/governance/archive_manifest.py:296-323)
  296| def append_rows(manifest: Path, rows: Iterable[dict]) -> int:
  297|     """Append rows (canonical keys) to ``manifest``, keeping that file's own header schema.
  298| 
  299|     A new file is created with the canonical header. Existing rows are never rewritten.
  300|     """
  301|     rows = list(rows)
  302|     for r in rows:
  303|         if r.get("action") not in ACTIONS:
  304|             raise ValueError(f"unknown action {r.get('action')!r}")
  305|     if manifest.is_file():
  306|         with manifest.open(encoding="utf-8-sig", newline="") as fh:
  307|             header = [h.strip() for h in next(csv.reader(fh), [])]
  308|         kind = _header_kind(header)
  309|         if kind == "unknown":
  310|             raise ValueError(f"{manifest}: unrecognised header, refusing to append")
  311|     else:
  312|         manifest.parent.mkdir(parents=True, exist_ok=True)
  313|         header, kind = list(CANONICAL_COLUMNS), "canonical"
  314|         with manifest.open("w", encoding="utf-8", newline="") as fh:
  315|             csv.writer(fh).writerow(header)
  316|     keys = [LEGACY_B_COLUMNS[name] for name in header] if kind == "legacy_b" else header
  317|     with manifest.open("a", encoding="utf-8", newline="") as fh:
  318|         w = csv.writer(fh)
  319|         for r in rows:
  320|             if kind != "canonical" and r.get("sha256_after"):
  321|                 raise ValueError(f"{manifest}: legacy header cannot carry sha256_after")
  322|             w.writerow([r.get(k, "") for k in keys])
  323|     return len(rows)

### governance.archive_manifest:_header_kind  (src/governance/archive_manifest.py:161-169)
  161| def _header_kind(header: list[str]) -> str:
  162|     cols = tuple(h.strip() for h in header)
  163|     if cols == CANONICAL_COLUMNS:
  164|         return "canonical"
  165|     if cols == LEGACY_A_COLUMNS:
  166|         return "legacy_a"
  167|     if set(cols) == set(LEGACY_B_COLUMNS) and len(cols) == len(LEGACY_B_COLUMNS):
  168|         return "legacy_b"
  169|     return "unknown"

### governance.archive_manifest:snapshot  (src/governance/archive_manifest.py:326-348)
  326| def snapshot(original: Path, batch_dir: Path, reason: str, root: Path = _ROOT) -> dict:
  327|     """Copy ``original`` byte-exact into ``batch_dir`` (mirroring its repo path); return the row.
  328| 
  329|     Refuses to overwrite a different existing copy — a batch holds one pre-edit copy per path.
  330|     """
  331|     rel = _rel(original, root)
  332|     dest = batch_dir / rel
  333|     before = sha256_file(original)
  334|     if before is None:
  335|         raise FileNotFoundError(original)
  336|     existing = sha256_file(dest)
  337|     if existing is not None and existing != before:
  338|         raise FileExistsError(f"{dest} already holds different bytes ({existing[:12]})")
  339|     dest.parent.mkdir(parents=True, exist_ok=True)
  340|     if existing is None:
  341|         shutil.copy2(original, dest)
  342|     if sha256_file(dest) != before:
  343|         raise OSError(f"copy of {rel} does not hash-match its source")
  344|     return {
  345|         "timestamp_utc": utc_now(), "action": COPIED_BEFORE_EDIT, "original_path": rel,
  346|         "archive_path": _rel(dest, root), "sha256_before": before, "reason": reason,
  347|         "sha256_after": "",
  348|     }
STUBS (callees outside this flow - signature + first docstring line only)
- governance.archive_manifest:manifest_paths  src/governance/archive_manifest.py:198  `def manifest_paths(root: Path = _ROOT) -> list[Path]:`
- governance.archive_manifest:read_manifest  src/governance/archive_manifest.py:172  `def read_manifest(path: Path, root: Path = _ROOT) -> tuple[str, list[ManifestRow]]:`  - Return ``(header_kind, rows)``. BOM-tolerant. ``header_kind == 'unknown'`` yields no rows.
- governance.archive_manifest:_rel  src/governance/archive_manifest.py:157  `def _rel(path: Path, root: Path) -> str:`
- governance.archive_manifest:sha256_file  src/governance/archive_manifest.py:149  `def sha256_file(path: Path) -> Optional[str]:`
- governance.archive_manifest:iter_archive_files  src/governance/archive_manifest.py:207  `def iter_archive_files(root: Path = _ROOT) -> Iterator[Path]:`  - Every file under archive/ that the ledger must account for.
- governance.archive_manifest:utc_now  src/governance/archive_manifest.py:153  `def utc_now() -> str:`
TRIVIAL (omitted, <= 4 lines): Report.ok

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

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


============================== PACKET B-0031 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0031 (tier B) - root governance.archive_manifest:backfill_rows
- Intended behaviour (spec):
  [governance.archive_manifest] (authority: src/governance/archive_manifest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Archive manifest ledger — every file under ``archive/`` is accounted for, nothing is deleted.
  - WHY THIS EXISTS --------------- The research-framework consolidation (plan: shim-in-place, 2026-09-14) shrinks ``scripts/analysis`` + ``scripts/research`` by extracting duplicated helpers into ``src/research``. Its one hard promise is **zero loss**: before a live file is edited or reduced to a shim, a byte-exact copy goes to ``archive/<batch>/<original path>`` and a manifest row records its SHA-256. Before this module, that promise was prose — 26 archived files already had no manifest row, two manifest schemas coexisted, and nothing checked either. A skipped copy was indistinguishable from a r
  - WHAT IT CHECKS (``verify``) --------------------------- Violations (fail the floor): * a manifest header that is neither the canonical nor the legacy-B schema; * an unknown ``action``; * a row's archive copy is missing, or its bytes do not hash to the recorded SHA; * a live ``original_path`` is missing for any action other than ``moved_to_archive`` / ``backfill_archive_copy`` / ``inventory`` (i.e. a delete); * a file under ``archive/`` that no archive-copy row (``copied_before_edit`` / ``shimmed`` / ``moved_to_archive`` / ``backfill_archive_copy`` / ``inventory``) names — a post-edit row that 
  - Warnings (reported, never fail): the LATEST post-edit hash recorded for a live path no longer matches the live file. A later edit by another session does not falsify "this was the hash at time T", but it is an edit the ledger did not see, so it is surfaced.
  - SCHEMAS ------- Canonical (new rows)::
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): backfill_rows -> manifest_paths -> read_manifest -> _rel -> utc_now -> iter_archive_files -> sha256_file
- Called from: governance.archive_manifest:snapshot, governance.archive_manifest:verify, scripts.maintenance.verify_archive_manifests:_backfill

CODE (only these functions are under review; STUBS are context only)
### governance.archive_manifest:backfill_rows  (src/governance/archive_manifest.py:351-385)
  351| def backfill_rows(root: Path = _ROOT) -> dict[Path, list[dict]]:
  352|     """Rows that would account for every untracked archive file (dry computation, no writes).
  353| 
  354|     Files inside a batch dir go to that batch's MANIFEST.csv as ``backfill_archive_copy``; files in
  355|     pre-convention dirs go to ``archive/LEGACY_INVENTORY.csv`` as ``inventory``. The original path
  356|     is inferred only when the file mirrors a repo path that still exists; otherwise left blank.
  357|     """
  358|     archive = root / ARCHIVE_DIRNAME
  359|     covered: set[str] = set()
  360|     for m in manifest_paths(root):
  361|         _, rows = read_manifest(m, root)
  362|         covered.update(r.archive_path for r in rows
  363|                        if r.archive_path and r.sha256_before and r.action in ARCHIVE_COPY_ACTIONS)
  364|     now = utc_now()
  365|     out: dict[Path, list[dict]] = {}
  366|     for f in iter_archive_files(root):
  367|         rel = _rel(f, root)
  368|         if rel in covered:
  369|             continue
  370|         top = f.relative_to(archive).parts[0]
  371|         batch_manifest = archive / top / MANIFEST_NAME
  372|         inside_batch = batch_manifest.is_file()
  373|         mirrored = Path(*f.relative_to(archive / top).parts)
  374|         original = mirrored.as_posix() if (inside_batch and (root / mirrored).is_file()) else ""
  375|         target = batch_manifest if inside_batch else archive / LEGACY_INVENTORY_NAME
  376|         out.setdefault(target, []).append({
  377|             "timestamp_utc": now,
  378|             "action": BACKFILL_ARCHIVE_COPY if inside_batch else INVENTORY,
  379|             "original_path": original, "archive_path": rel, "sha256_before": sha256_file(f),
  380|             "reason": ("backfill: archived without a manifest row; hash taken at backfill time, "
  381|                        "pre-archive provenance unknown") if inside_batch
  382|                       else "inventory: pre-convention archive content; original path unknown",
  383|             "sha256_after": "",
  384|         })
  385|     return out

### governance.archive_manifest:manifest_paths  (src/governance/archive_manifest.py:198-204)
  198| def manifest_paths(root: Path = _ROOT) -> list[Path]:
  199|     archive = root / ARCHIVE_DIRNAME
  200|     found = sorted(archive.glob(f"*/{MANIFEST_NAME}"))
  201|     legacy = archive / LEGACY_INVENTORY_NAME
  202|     if legacy.is_file():
  203|         found.append(legacy)
  204|     return found

### governance.archive_manifest:read_manifest  (src/governance/archive_manifest.py:172-195)
  172| def read_manifest(path: Path, root: Path = _ROOT) -> tuple[str, list[ManifestRow]]:
  173|     """Return ``(header_kind, rows)``. BOM-tolerant. ``header_kind == 'unknown'`` yields no rows."""
  174|     with path.open(encoding="utf-8-sig", newline="") as fh:
  175|         reader = csv.reader(fh)
  176|         header = next(reader, [])
  177|         kind = _header_kind(header)
  178|         if kind == "unknown":
  179|             return kind, []
  180|         names = [h.strip() for h in header]
  181|         if kind == "legacy_b":
  182|             names = [LEGACY_B_COLUMNS[n] for n in names]
  183|         rows = []
  184|         for i, values in enumerate(reader, start=1):
  185|             if not any(v.strip() for v in values):
  186|                 continue
  187|             rec = dict(zip(names, (v.strip() for v in values)))
  188|             rows.append(ManifestRow(
  189|                 manifest=_rel(path, root), line=i,
  190|                 timestamp_utc=rec.get("timestamp_utc", ""), action=rec.get("action", ""),
  191|                 original_path=rec.get("original_path", ""), archive_path=rec.get("archive_path", ""),
  192|                 sha256_before=rec.get("sha256_before", ""), reason=rec.get("reason", ""),
  193|                 sha256_after=rec.get("sha256_after", ""), legacy_schema=(kind != "canonical"),
  194|             ))
  195|         return kind, rows

### governance.archive_manifest:iter_archive_files  (src/governance/archive_manifest.py:207-221)
  207| def iter_archive_files(root: Path = _ROOT) -> Iterator[Path]:
  208|     """Every file under archive/ that the ledger must account for."""
  209|     archive = root / ARCHIVE_DIRNAME
  210|     top_level_meta = {INDEX_NAME, LEGACY_INVENTORY_NAME}
  211|     for p in sorted(archive.rglob("*")):
  212|         if not p.is_file():
  213|             continue
  214|         rel_parts = p.relative_to(archive).parts
  215|         if len(rel_parts) == 1 and p.name in top_level_meta:
  216|             continue
  217|         if len(rel_parts) == 2 and p.name in (MANIFEST_NAME, MANIFEST_MD_NAME):
  218|             continue
  219|         if _IGNORED_PARTS.intersection(rel_parts) or p.suffix in _IGNORED_SUFFIXES:
  220|             continue
  221|         yield p
STUBS (callees outside this flow - signature + first docstring line only)
- governance.archive_manifest:_header_kind  src/governance/archive_manifest.py:161  `def _header_kind(header: list[str]) -> str:`
TRIVIAL (omitted, <= 4 lines): _rel, utc_now, sha256_file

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


============================== PACKET B-0034 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0034 (tier B) - root governance.concept_grounding:MeaningPlane.consumers
- Intended behaviour (spec):
  [governance.concept_grounding] (authority: src/governance/concept_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Grounding for the Semantic OS v2 meaning plane (SEMANTIC_OS_V2_MEANING_PLANE.md §15).
  - Two claim kinds and two relations, reached through SemanticGrounder.ground:
  - CONCEPT concept id (incl. stage ids), canonical_name or alias -> the concept contract REPRESENTATION `producer:key` or a bare key unique across shards -> the representation represents representation --represents--> concept input_of concept --input_of--> concept
  - The registries are read through `semantics.registry` loaders (one parser, I-8). G-1: a PROPOSED concept grounds with a caveat. G-2: unmapped -> UNKNOWN, deprecated -> REFUSED. G-3: NOUN never falls through to here. G-4: consumers are HEURISTIC. Advisory only; grants no runtime authority (CLAUDE.md §6.5).
  [semantics.consumers] (authority: src/semantics/consumers.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Derived consumers of v2 concepts (I-14, spec §15 G-4). Evidence class HEURISTIC, never PROVEN.
  - A module under src/ (outside src/semantics/) consumes a concept when its AST reads one of the concept's representations:
  - feature slot (producer feature_pipeline) a string constant equal to the slot name `Owner.MEMBER` with an upper-case member the attribute access Owner.MEMBER `Owner.attr` with a capitalised owner an access .attr in a module that also names Owner `lower.KIND` (e.g. events.RESET) a string constant equal to KIND bare `Owner` the name Owner
  - A homonym (another class's .status, a string "atr" meaning something else) can produce a false consumer. That is why the result is HEURISTIC: it lists where to look, not what is proven.
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MeaningPlane.consumers -> consumers_by_concept -> load_representation_shards -> _load -> parse_registry -> representation_consumers -> _scan -> _facts
- Called from: governance.concept_grounding:MeaningPlane.load, governance.concept_grounding:ground_representation, scripts.governance.semantic_os_integration:main, semantics.registry:load_concept_contracts, semantics.registry:load_terminal_reason_map

CODE (only these functions are under review; STUBS are context only)
### governance.concept_grounding:MeaningPlane.consumers  (src/governance/concept_grounding.py:50-55)
   50|     def consumers(self) -> dict:
   51|         if self._consumers is None:
   52|             from semantics.consumers import consumers_by_concept
   53| 
   54|             self._consumers = consumers_by_concept(self.shards)
   55|         return self._consumers

### semantics.consumers:consumers_by_concept  (src/semantics/consumers.py:91-103)
   91| def consumers_by_concept(shards: Optional[Mapping[str, dict]] = None) -> dict[str, list[str]]:
   92|     """concept_id -> sorted modules reading any of its representations (HEURISTIC)."""
   93|     if shards is None:
   94|         from semantics.registry import load_representation_shards
   95|         shards = load_representation_shards()
   96|     found: dict[str, set[str]] = {}
   97|     for shard in shards.values():
   98|         producer = str(shard.get("producer_id"))
   99|         for key, rep in (shard.get("representations") or {}).items():
  100|             if not isinstance(rep, dict) or not rep.get("concept_id"):
  101|                 continue
  102|             found.setdefault(rep["concept_id"], set()).update(representation_consumers(producer, key))
  103|     return {cid: sorted(mods) for cid, mods in found.items()}

### semantics.consumers:_scan  (src/semantics/consumers.py:56-66)
   56| def _scan() -> tuple:
   57|     rows = []
   58|     for path in sorted(_SRC.rglob("*.py")):
   59|         if _EXCLUDED in path.parents or "__pycache__" in path.parts:
   60|             continue
   61|         try:
   62|             tree = ast.parse(path.read_text(encoding="utf-8"))
   63|         except (SyntaxError, UnicodeDecodeError):
   64|             continue
   65|         rows.append((path.relative_to(ROOT).as_posix(), _facts(tree)))
   66|     return tuple(rows)

### semantics.consumers:_facts  (src/semantics/consumers.py:38-52)
   38| def _facts(tree: ast.AST) -> _ModuleFacts:
   39|     facts = _ModuleFacts()
   40|     for node in ast.walk(tree):
   41|         if isinstance(node, ast.Name):
   42|             facts.names.add(node.id)
   43|         elif isinstance(node, ast.Attribute):
   44|             facts.attrs.add(node.attr)
   45|             if isinstance(node.value, ast.Name):
   46|                 facts.pairs.add((node.value.id, node.attr))
   47|         elif isinstance(node, ast.alias):
   48|             facts.names.add((node.asname or node.name).split(".")[-1])
   49|             facts.names.add(node.name.split(".")[-1])
   50|         elif isinstance(node, ast.Constant) and isinstance(node.value, str):
   51|             facts.strings.add(node.value)
   52|     return facts
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.consumers:_matches  src/semantics/consumers.py:69  `def _matches(producer: str, key: str, facts: _ModuleFacts) -> bool:`
- semantics.consumers:_ModuleFacts.__init__  src/semantics/consumers.py:31  `def __init__(self) -> None:`
TRIVIAL (omitted, <= 4 lines): load_representation_shards, _load, parse_registry, representation_consumers

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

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


============================== PACKET B-0035 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0035 (tier B) - root governance.semantic_grounding:SemanticGrounder.ground
- Intended behaviour (spec):
  [governance.concept_grounding] (authority: src/governance/concept_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Grounding for the Semantic OS v2 meaning plane (SEMANTIC_OS_V2_MEANING_PLANE.md §15).
  - Two claim kinds and two relations, reached through SemanticGrounder.ground:
  - CONCEPT concept id (incl. stage ids), canonical_name or alias -> the concept contract REPRESENTATION `producer:key` or a bare key unique across shards -> the representation represents representation --represents--> concept input_of concept --input_of--> concept
  - The registries are read through `semantics.registry` loaders (one parser, I-8). G-1: a PROPOSED concept grounds with a caveat. G-2: unmapped -> UNKNOWN, deprecated -> REFUSED. G-3: NOUN never falls through to here. G-4: consumers are HEURISTIC. Advisory only; grants no runtime authority (CLAUDE.md §6.5).
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
  [governance.semantic_query] (authority: src/governance/semantic_query.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_query — L5, the Semantic Query Engine.
  - Generalizes ``scripts/governance/feature_surface_query.py`` beyond the feature surface. Where that tool answers questions about a FEATURE, this answers questions about a CONCEPT, a BOUNDARY, a JOURNEY, or an OBJECT, by joining the hand-authored semantic layer to every registry that already exists.
  - Three properties carried over deliberately from the feature-surface prototype:
  - 1. **Every row carries an evidence class.** ``PROVEN`` / ``HEURISTIC`` / ``TEXT_REFERENCE``. An ``Answer`` also reports ``weakest_evidence_class`` so nobody over-trusts the aggregate. 2. **Ambiguity fails closed.** A name that resolves to more than one record raises ``AmbiguousAliasError`` rather than silently picking the first. 3. **A question that cannot be answered honestly returns PARTIAL or UNANSWERABLE**, with the reason attached. Verdicts are never inflated to look complete.
  - ``QUESTION_REGISTRY`` is a CLOSED slug vocabulary — there is no natural-language parsing here, for the same reason CLAUDE.md §3.3 keeps agent planning deterministic.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ground_concept -> MeaningPlane.resolve_concept [i] -> MeaningPlane.representations_of [i] -> SemanticGrounder._relation_holds [i] -> SemanticGrounder._record_for -> SemanticGrounder._object_path -> SemanticIndex.boundary_members [i] -> resolve_members
- Called from: governance.concept_grounding:ground_meaning_relation, governance.semantic_grounding:SemanticGrounder.ground, governance.semantic_grounding:SemanticGrounder.ground_relationship, governance.semantic_objects:build_objects, governance.semantic_os:SemanticOSRegistry.boundary_for_object
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.concept_grounding:ground_concept  (src/governance/concept_grounding.py:103-138)
  103| def ground_concept(plane: MeaningPlane, token: str) -> Grounding:
  104|     cid, candidates = plane.resolve_concept(token)
  105|     if cid is None:
  106|         if len(candidates) > 1:
  107|             return _ambiguous("CONCEPT", token, candidates)
  108|         return _unknown("CONCEPT", token, f"no v2 concept, canonical_name or alias matches {token!r}")
  109|     rec = plane.concepts[cid]
  110|     authority = rec.get("authority") if isinstance(rec.get("authority"), dict) else {}
  111|     consumers = plane.consumers.get(cid, [])
  112|     payload = {
  113|         "concept_id": cid,
  114|         "canonical_name": rec.get("canonical_name"),
  115|         "aliases": list(rec.get("aliases") or []),
  116|         "layer": rec.get("layer"),
  117|         "kind": rec.get("kind"),
  118|         "status": rec.get("status"),
  119|         "definition": rec.get("definition"),
  120|         "rule": rec.get("rule"),
  121|         "parameters": sorted((rec.get("parameterization") or {}).keys()),
  122|         "inputs": list(rec.get("inputs") or []),
  123|         "divergences": [
  124|             {k: d.get(k) for k in ("surface", "disposition", "decide_in", "decided_in") if k in d}
  125|             for d in (rec.get("divergences") or []) if isinstance(d, dict)
  126|         ],
  127|         "representations": plane.representations_of(cid),
  128|         "consumers": consumers,
  129|         "consumers_evidence_class": HEURISTIC,
  130|     }
  131|     caveats = [_CONSUMER_CAVEAT]
  132|     if rec.get("status") == "PROPOSED":
  133|         caveats.insert(0, _PROPOSED_CAVEAT)
  134|     return _hit(
  135|         "CONCEPT", token, authority="concept_contracts", record_id=cid, record_kind="concept",
  136|         evidence_class=PROVEN, artifacts=[_CONCEPTS_FILE] + list(authority.get("sources") or []),
  137|         payload=payload, caveats=caveats,
  138|     )

### governance.concept_grounding:MeaningPlane.resolve_concept  (src/governance/concept_grounding.py:59-74)
   59|     def resolve_concept(self, token: str) -> tuple[Optional[str], list[str]]:
   60|         """(concept_id, candidates). Ids match exactly; names and aliases case-insensitively."""
   61|         raw = str(token or "").strip()
   62|         if raw in self.concepts:
   63|             return raw, [raw]
   64|         low = raw.lower()
   65|         hits = []
   66|         for cid, rec in self.concepts.items():
   67|             if not isinstance(rec, dict):
   68|                 continue
   69|             names = [rec.get("canonical_name")] + list(rec.get("aliases") or [])
   70|             if any(isinstance(n, str) and n.lower() == low for n in names):
   71|                 hits.append(cid)
   72|         if len(hits) == 1:
   73|             return hits[0], hits
   74|         return None, hits

### governance.concept_grounding:MeaningPlane.representations_of  (src/governance/concept_grounding.py:76-83)
   76|     def representations_of(self, concept_id: str) -> list[str]:
   77|         found = []
   78|         for shard in self.shards.values():
   79|             producer = shard.get("producer_id")
   80|             for key, rep in (shard.get("representations") or {}).items():
   81|                 if isinstance(rep, dict) and rep.get("concept_id") == concept_id:
   82|                     found.append(f"{producer}:{key}")
   83|         return sorted(found)

### governance.semantic_grounding:SemanticGrounder._relation_holds  (src/governance/semantic_grounding.py:683-787)
  683|     def _relation_holds(
  684|         self, rel: str, src: Grounding, dst: Grounding
  685|     ) -> tuple[Optional[bool], Optional[str], list[str], str]:
  686|         src_rec = self._record_for(src)
  687|         dst_rec = self._record_for(dst)
  688| 
  689|         if rel in {"owns", "owned_by"}:
  690|             owner, owned = (src, dst) if rel == "owns" else (dst, src)
  691|             owned_rec = self._record_for(owned)
  692|             owner_id = owner.record_id
  693|             if owned_rec and owned_rec.get("owner_boundary") == owner_id:
  694|                 return True, PROVEN, ["docs/governance/semantic_os/concepts.yaml"], "owner_boundary"
  695|             return False, None, [], "owner_boundary does not match"
  696| 
  697|         if rel == "member_of":
  698|             path = src.payload.get("path") or src.payload.get("physical_path") or src.record_id
  699|             bid = dst.record_id if dst.record_kind == "boundary" else None
  700|             if not bid or not path:
  701|                 return False, None, [], "member_of requires a path noun and a boundary"
  702|             members = self.index.boundary_members(bid)
  703|             key = _norm_path(str(path).replace("OBJ:", ""))
  704|             if key in members:
  705|                 return True, PROVEN, ["docs/governance/semantic_os/boundaries.yaml"], "boundary member"
  706|             return False, None, [], f"{key} is not a member of {bid}"
  707| 
  708|         if rel in {"imports", "imported_by"}:
  709|             importer, imported = (src, dst) if rel == "imports" else (dst, src)
  710|             a = self._object_path(importer)
  711|             b = self._object_path(imported)
  712|             if not a or not b:
  713|                 return None, None, [], "imports join needs two implementation/object paths"
  714|             obj = self.index.objects.get(a) or {}
  715|             edges = obj.get("imports") or []
  716|             if b in edges:
  717|                 return True, PROVEN, [a], "AST import edge"
  718|             if not self.index.objects:
  719|                 return None, None, [], "object projection unavailable; import join unanswerable"
  720|             return False, None, [], f"{a} does not import {b}"
  721| 
  722|         if rel == "cites_ontology":
  723|             concept = src_rec if src.record_kind == "concept" else dst_rec
  724|             oid = dst.record_id if dst.record_kind == "ontology_id" else src.record_id
  725|             if not concept or dst.record_kind != "ontology_id" and src.record_kind != "ontology_id":
  726|                 return False, None, [], "cites_ontology requires a concept and an ontology id"
  727|             ids = concept.get("ontology_ids") or []
  728|             if oid in ids:
  729|                 return True, PROVEN, ["docs/governance/semantic_os/concepts.yaml"], "ontology_ids"
  730|             return False, None, [], f"{concept.get('id')} does not cite {oid}"
  731| 
  732|         if rel == "cites_finding":
  733|             concept = src_rec if src.record_kind == "concept" else dst_rec
  734|             fid = dst.record_id if dst.record_kind == "finding" else src.record_id
  735|             if not concept or not fid:
  736|                 return False, None, [], "cites_finding requires a concept and a finding"
  737|             cited = set(concept.get("research_findings") or [])
  738|             for assumption in concept.get("assumptions") or []:
  739|                 if assumption.get("falsified_by"):
  740|                     cited.add(assumption["falsified_by"])
  741|             for mode in concept.get("failure_modes") or []:
  742|                 if mode.get("finding"):
  743|                     cited.add(mode["finding"])
  744|             if fid in cited:
  745|                 return True, PROVEN, ["docs/governance/semantic_os/concepts.yaml"], "declared finding FK"
  746|             return False, None, [], f"{concept.get('id')} does not declare {fid}"
  747| 
  748|         if rel in {"governs", "governed_by"}:
  749|             gov, governed = (src, dst) if rel == "governs" else (dst, src)
  750|             crec = self._record_for(gov)
  751|             if not crec or gov.record_kind != "contract":
  752|                 return False, None, [], "governs requires a CT-* source"
  753|             bucket = (
  754|                 crec.get("governs_concepts") or []
  755|                 if governed.record_kind == "concept"
  756|                 else crec.get("governs_boundaries") or []
  757|             )
  758|             if governed.record_id in bucket:
  759|                 return True, PROVEN, ["docs/governance/semantic_os/contracts.yaml"], "CT governs"
  760|             return False, None, [], f"{gov.record_id} does not govern {governed.record_id}"
  761| 
  762|         if rel == "journey_step":
  763|             journey = src_rec if src.record_kind == "journey" else dst_rec
  764|             other = dst if src.record_kind == "journey" else src
  765|             if not journey:
  766|                 return False, None, [], "journey_step requires a JN-* endpoint"
  767|             steps = journey.get("steps") or []
  768|             oid = other.record_id
  769|             for step in steps:
  770|                 if oid in {step.get("concept"), step.get("boundary"), step.get("step_id")}:
  771|                     return True, PROVEN, ["docs/governance/semantic_os/journeys.yaml"], step.get("step_id")
  772|             return False, None, [], f"{oid} is not a step of {journey.get('id')}"
  773| 
  774|         if rel == "identity_of":
  775|             ident = src if src.record_kind == "file_identity" else dst
  776|             path_g = dst if ident is src else src
  777|             ident_rec = self._record_for(ident)
  778|             path = path_g.payload.get("path") or path_g.payload.get("physical_path") or path_g.record_id
  779|             if not ident_rec or not path:
  780|                 return False, None, [], "identity_of requires a FileIdentity and a path"
  781|             physical = _norm_path(str(ident_rec.get("physical_path") or ""))
  782|             key = _norm_path(str(path).replace("OBJ:", ""))
  783|             if physical == key:
  784|                 return True, PROVEN, ["docs/governance/semantic_os/file_identities.yaml"], "physical_path"
  785|             return False, None, [], "FileIdentity path does not match"
  786| 
  787|         return None, None, [], f"no join evaluator for {rel}"

### governance.semantic_grounding:SemanticGrounder._record_for  (src/governance/semantic_grounding.py:789-795)
  789|     def _record_for(self, g: Grounding) -> Optional[dict]:
  790|         if not g.record_id:
  791|             return None
  792|         try:
  793|             return self.registry.get(g.record_id)
  794|         except KeyError:
  795|             return None

### governance.semantic_grounding:SemanticGrounder._object_path  (src/governance/semantic_grounding.py:797-808)
  797|     def _object_path(self, g: Grounding) -> Optional[str]:
  798|         if g.record_kind in {"object", "implementation"}:
  799|             return _norm_path(str(g.payload.get("path") or g.record_id or "").replace("OBJ:", ""))
  800|         if g.record_kind == "file_identity":
  801|             rec = self._record_for(g)
  802|             if rec and rec.get("physical_path"):
  803|                 return _norm_path(str(rec["physical_path"]))
  804|         if g.payload.get("path"):
  805|             return _norm_path(str(g.payload["path"]))
  806|         if g.payload.get("physical_path"):
  807|             return _norm_path(str(g.payload["physical_path"]))
  808|         return None

### governance.semantic_query:SemanticIndex.boundary_members  (src/governance/semantic_query.py:233-239)
  233|     def boundary_members(self, boundary_id: str) -> list[str]:
  234|         from governance.semantic_os import resolve_members
  235| 
  236|         boundary = self.registry.boundaries.get(boundary_id) or {}
  237|         return resolve_members(
  238|             boundary.get("members") or [], boundary.get("members_exclude") or [], _ROOT
  239|         )

### governance.semantic_os:resolve_members  (src/governance/semantic_os.py:465-490)
  465| def resolve_members(
  466|     members: Iterable[str],
  467|     members_exclude: Iterable[str] = (),
  468|     root: Path = _ROOT,
  469| ) -> list[str]:
  470|     """Resolve member globs/paths to sorted repo-relative POSIX paths (deterministic)."""
  471|     hits: set[str] = set()
  472|     for pattern in members:
  473|         pattern = str(pattern).replace("\\", "/")
  474|         if any(ch in pattern for ch in "*?["):
  475|             for match in root.glob(pattern):
  476|                 if match.is_file():
  477|                     hits.add(match.relative_to(root).as_posix())
  478|         else:
  479|             candidate = root / pattern
  480|             if candidate.is_file():
  481|                 hits.add(pattern)
  482|     excluded: set[str] = set()
  483|     for pattern in members_exclude:
  484|         pattern = str(pattern).replace("\\", "/")
  485|         if any(ch in pattern for ch in "*?["):
  486|             for match in root.glob(pattern):
  487|                 excluded.add(match.relative_to(root).as_posix())
  488|         else:
  489|             excluded.add(pattern)
  490|     return sorted(hits - excluded)
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_grounding:_ambiguous  src/governance/semantic_grounding.py:264  `def _ambiguous(kind: str, token: str, candidates: list[str]) -> Grounding:`
- governance.semantic_grounding:_unknown  src/governance/semantic_grounding.py:254  `def _unknown(kind: str, token: str, reason: str, caveats: Optional[list[str]] = None) -> Grounding:`
- governance.semantic_grounding:_hit  src/governance/semantic_grounding.py:228  `def _hit(`
- governance.semantic_grounding:_norm_path  src/governance/semantic_grounding.py:154  `def _norm_path(raw: str) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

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


============================== PACKET B-0036 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0036 (tier B) - root governance.config_integrity:audit
- Intended behaviour (spec):
  [governance.config_integrity] (authority: src/governance/config_integrity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - config_integrity.py — governance guards for production-config lineage.
  - Catches the two failure classes the `v2_multi_2026_04 - deepdeektry` incident exposed (see docs/analysis intelligence-artifact / lineage notes):
  - 1. **Stale validation evidence** — a config's `validation_summary` describes *different* params than the config currently carries. The existing `config_hash` check does NOT catch this (it only hashes params↔themselves), so a hand-edited config keeps a self-consistent hash while its validation record silently describes the old params. 2. **Ungoverned active config** — `ACTIVE_VERSION` points at a version with no `PROMOTED` entry in `promotion_log.jsonl` (it bypassed the governance gate), and/or a non-clean version key (spaces / ad-hoc suffixes).
  - Pure functions + a CLI audit. No side effects. Designed so the freshness anchor (`validation_summary.params_fingerprint`) is written at validation time by the promotion path and re-checked on every load/audit.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): audit -> active_version_is_governed -> validation_summary_is_fresh -> params_fingerprint
- Called from: scripts.maintenance._promote_v4_bnb_cutover:main
KNOWN (already recorded - do NOT re-report these):
- F-006: config_integrity is a REAL check but ORPHANED (not enforced at runtime)

CODE (only these functions are under review; STUBS are context only)
### governance.config_integrity:audit  (src/governance/config_integrity.py:79-95)
   79| def audit(registry_dir: "str | Path") -> dict:
   80|     """Run both guards against a registry dir; returns a structured report."""
   81|     registry_dir = Path(registry_dir)
   82|     gov_ok, gov_reason = active_version_is_governed(registry_dir)
   83|     out: dict = {"active_governed": {"ok": gov_ok, "reason": gov_reason}, "validation_freshness": {}}
   84|     active_file = registry_dir / "ACTIVE_VERSION"
   85|     if active_file.exists():
   86|         active = active_file.read_text(encoding="utf-8").strip()
   87|         apath = registry_dir / f"{active}.json"
   88|         if apath.exists():
   89|             try:
   90|                 cfg = json.load(open(apath, encoding="utf-8"))
   91|                 fresh = validation_summary_is_fresh(cfg)
   92|                 out["validation_freshness"] = {"version": active, "fresh": fresh}
   93|             except Exception as e:
   94|                 out["validation_freshness"] = {"version": active, "error": str(e)}
   95|     return out

### governance.config_integrity:active_version_is_governed  (src/governance/config_integrity.py:48-76)
   48| def active_version_is_governed(
   49|     registry_dir: "str | Path",
   50|     log_path: "str | Path | None" = None,
   51| ) -> tuple[bool, str]:
   52|     """True iff ACTIVE_VERSION names a clean version key that has a PROMOTED
   53|     entry in the promotion log. Returns (ok, human_reason)."""
   54|     registry_dir = Path(registry_dir)
   55|     active_file = registry_dir / "ACTIVE_VERSION"
   56|     if not active_file.exists():
   57|         return False, "no ACTIVE_VERSION pointer"
   58|     active = active_file.read_text(encoding="utf-8").strip()
   59|     if not active:
   60|         return False, "empty ACTIVE_VERSION"
   61|     if " " in active:
   62|         return False, f"ACTIVE_VERSION '{active}' is not a clean key (contains spaces)"
   63|     log_path = Path(log_path) if log_path else registry_dir / "promotion_log.jsonl"
   64|     if not log_path.exists():
   65|         return False, "no promotion_log.jsonl"
   66|     for line in log_path.read_text(encoding="utf-8").splitlines():
   67|         line = line.strip()
   68|         if not line:
   69|             continue
   70|         try:
   71|             rec = json.loads(line)
   72|         except json.JSONDecodeError:
   73|             continue
   74|         if rec.get("event") == "PROMOTED" and rec.get("version") == active:
   75|             return True, f"governed: PROMOTED entry found for '{active}'"
   76|     return False, f"ungoverned: no PROMOTED entry for ACTIVE version '{active}'"

### governance.config_integrity:validation_summary_is_fresh  (src/governance/config_integrity.py:33-45)
   33| def validation_summary_is_fresh(config: dict) -> bool:
   34|     """True iff `config.validation_summary` corresponds to `config.params`.
   35| 
   36|     Anchored on `validation_summary.params_fingerprint == sha256(params)`. A
   37|     config whose params were edited after validation (stale summary, or no
   38|     fingerprint at all) returns False.
   39|     """
   40|     vs = config.get("validation_summary")
   41|     params = config.get("params")
   42|     if not isinstance(vs, dict) or not isinstance(params, dict):
   43|         return False
   44|     fp = vs.get("params_fingerprint")
   45|     return bool(fp) and fp == params_fingerprint(params)
TRIVIAL (omitted, <= 4 lines): params_fingerprint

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


============================== PACKET B-0037 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0037 (tier B) - root governance.expansion_integration:ExpansionGovernanceBridge.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExpansionGovernanceBridge.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.expansion_integration:ExpansionGovernanceBridge.__init__  (src/governance/expansion_integration.py:90-96)
   90|     def __init__(
   91|         self,
   92|         history_log: Optional[str] = None,
   93|         shadow_gate=None,  # injected in tests; lazy-loads ShadowPromotionGate if None
   94|     ):
   95|         self._history_log = Path(history_log) if history_log else _HISTORY_LOG
   96|         self._shadow_gate = shadow_gate

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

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

