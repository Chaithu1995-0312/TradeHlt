
============================== PACKET B-0001 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0001 (tier B) - root data_ingestion.clock_contract:ClockDef.zone
- Intended behaviour (spec):
  [data_ingestion.clock_contract] (authority: src/data_ingestion/clock_contract.py module docstring; F-066, F-120)
  - A clock is IANA `timezone` + `server_midnight_local`; one uniform rule local = server_wall - ((24h - server_midnight_local) mod 24h); utc = zoneinfo(timezone).localize(local). DST comes only from IANA rules.
  - No seasonal fixed offsets anywhere; the registry schema REJECTS offset-valued fields; observed_utc_offsets is evidence only and never read by the converter.
  - normalize_view() is the only entry that converts source-clock timestamps to canonical UTC and refuses an already-canonical view (DoubleNormalizationError).
  - Nothing is inferred; a dataset with no configured clock identity does not enter the research system.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ClockDef.zone -> ClockDef.shift [i] -> _parse_hhmm -> ClockDef.is_identity [i] -> ClockDef.describe [i] -> from_utc_scalar [i] -> from_utc_series [i]
- Called from: data_ingestion.clock_contract:parse_clock_defs, features.market_calendar:CalendarSpec.wall, features.market_calendar:CalendarSpec.wall_series
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_contract:_parse_hhmm  (src/data_ingestion/clock_contract.py:71-77)
   71| def _parse_hhmm(clock_id: str, raw: Any) -> dtime:
   72|     try:
   73|         h, m = str(raw).split(":")
   74|         t = dtime(int(h), int(m))
   75|     except (ValueError, TypeError) as exc:
   76|         raise ValueError(f"clock {clock_id!r}: server_midnight_local={raw!r} must be 'HH:MM'") from exc
   77|     return t

### data_ingestion.clock_contract:ClockDef.describe  (src/data_ingestion/clock_contract.py:111-117)
  111|     def describe(self) -> dict:
  112|         return {
  113|             "clock_id": self.clock_id, "provider": self.provider, "broker": self.broker,
  114|             "server": self.server, "timezone": self.timezone,
  115|             "server_midnight_local": self.server_midnight_local,
  116|             "canonical_timezone": CANONICAL_TIMEZONE, "contract_version": CONTRACT_VERSION,
  117|         }

### data_ingestion.clock_contract:from_utc_scalar  (src/data_ingestion/clock_contract.py:192-202)
  192| def from_utc_scalar(utc: datetime, clock: ClockDef) -> datetime:
  193|     """Inverse of `to_utc_scalar` (audit / source-clock comparison, and the calendar wall mapping).
  194|     An AWARE timestamp (live bars carry tz-aware UTC) is first reduced to naive UTC."""
  195|     if utc.tzinfo is not None:
  196|         from datetime import timezone as _tz0
  197|         utc = utc.astimezone(_tz0.utc).replace(tzinfo=None)
  198|     if clock.is_identity:
  199|         return utc
  200|     from datetime import timezone as _tz
  201|     local = utc.replace(tzinfo=_tz.utc).astimezone(clock.zone).replace(tzinfo=None)
  202|     return local + clock.shift

### data_ingestion.clock_contract:from_utc_series  (src/data_ingestion/clock_contract.py:223-228)
  223| def from_utc_series(utc, clock: ClockDef):
  224|     """Vectorized inverse (naive UTC Series -> source-clock wall Series)."""
  225|     if clock.is_identity:
  226|         return utc
  227|     aware = utc.dt.tz_localize("UTC").dt.tz_convert(clock.timezone).dt.tz_localize(None)
  228|     return aware + clock.shift
TRIVIAL (omitted, <= 4 lines): ClockDef.zone, ClockDef.shift, ClockDef.is_identity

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


============================== PACKET B-0004 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0004 (tier B) - root data_ingestion.clock_detector:suggested_timezone
- Intended behaviour (spec):
  [data_ingestion.clock_detector] (authority: src/data_ingestion/clock_detector.py module docstring; F-066)
  - ADVISORY evidence for a human clock review only; zero admission authority, never a verdict of record.
  - Tests: T2 reference cross-correlation vs a corpus declared UTC; T1 seasonal DST step over NY DST on/off dates (needs a reference); T4 NY-vs-EU DST disagreement windows; T3 daily boundary.
  - A zero within-file step is NOT proof of a fixed offset (the broker day boundary is defined in the broker clock, so the shift is absorbed).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): suggested_timezone
- Called from: scripts.governance.review_ohlcv_clocks:cmd_review

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_detector:suggested_timezone  (src/data_ingestion/clock_detector.py:432-438)
  432| def suggested_timezone(detection: dict[str, Any]) -> Optional[str]:
  433|     """Map an advisory verdict to the registry `timezone` a reviewer would most likely pick.
  434| 
  435|     Returns None when the evidence does not point at one of the two named kinds — the reviewer then
  436|     supplies an explicit IANA zone rather than accepting a guess.
  437|     """
  438|     return {VERDICT_UTC: "UTC", VERDICT_MT5_NY: "MT5_SERVER_NY_DST"}.get(detection.get("verdict"))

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


============================== PACKET B-0005 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0005 (tier B) - root data_ingestion.clock_registry:repo_root
- Intended behaviour (spec):
  [data_ingestion.clock_registry] (authority: src/data_ingestion/clock_registry.py module docstring; F-066)
  - Records, per corpus, WHICH CLOCK the timestamps are on and whether a human REVIEWED the declaration; a provenance gate, not a converter (never relabels timestamps).
  - require_reviewed_clock() raises unless a record exists, its SHA-256 matches the file on disk, and user_reviewed is true. No TTY branch and no environment escape hatch (fail-closed; a re-fetched corpus changes SHA and needs re-review).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): repo_root -> ClockRecord.__post_init__ [i] -> validate_timezone_value -> ClockRecord.to_json [i] -> save_registry [i] -> declare_in_process [i] -> normalize_key -> declare_tree_in_process [i]
- Called from: data_ingestion.clock_registry:_inherit_from_parent, data_ingestion.clock_registry:load_registry, data_ingestion.clock_registry:lookup, data_ingestion.clock_registry:resolve_clock, scripts.data.fetch_and_verify_binance:_declare_clock
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_registry:ClockRecord.__post_init__  (src/data_ingestion/clock_registry.py:139-149)
  139|     def __post_init__(self) -> None:
  140|         if self.user_reviewed:
  141|             # A reviewed record must carry an attributable reviewer and either a configured clock
  142|             # identity (2.0) or a legal legacy label (1.0 history).
  143|             if not self.clock_id:
  144|                 validate_timezone_value(self.timezone)
  145|             if not self.reviewed_by:
  146|                 raise ValueError(
  147|                     f"{self.path}: user_reviewed=true requires a non-empty 'reviewed_by'. "
  148|                     "An unattributable review is not a review."
  149|                 )

### data_ingestion.clock_registry:validate_timezone_value  (src/data_ingestion/clock_registry.py:109-119)
  109| def validate_timezone_value(tz: str) -> None:
  110|     """Raise ValueError unless `tz` is a named kind or a resolvable IANA zone."""
  111|     if tz in _NAMED_TIMEZONE_KINDS:
  112|         return
  113|     try:
  114|         ZoneInfo(tz)
  115|     except (ZoneInfoNotFoundError, ValueError, KeyError) as exc:
  116|         raise ValueError(
  117|             f"timezone={tz!r} is not legal. Use one of {_NAMED_TIMEZONE_KINDS} "
  118|             f"or a valid IANA zone name (e.g. 'Europe/Athens')."
  119|         ) from exc

### data_ingestion.clock_registry:ClockRecord.to_json  (src/data_ingestion/clock_registry.py:151-156)
  151|     def to_json(self) -> dict:
  152|         d = asdict(self)
  153|         for k in ("provider", "broker", "clock_id"):
  154|             if d.get(k) is None:
  155|                 d.pop(k)
  156|         return d

### data_ingestion.clock_registry:save_registry  (src/data_ingestion/clock_registry.py:231-245)
  231| def save_registry(records: dict[str, ClockRecord], registry: Optional[Path] = None) -> Path:
  232|     """Atomic write, records sorted by path so diffs stay reviewable. The `clocks` table is
  233|     preserved verbatim (this function never edits clock definitions)."""
  234|     reg_path = registry or registry_path()
  235|     reg_path.parent.mkdir(parents=True, exist_ok=True)
  236|     clocks = _read_raw(reg_path).get("clocks", {}) if reg_path.exists() else {}
  237|     payload = {
  238|         "schema_version": REGISTRY_SCHEMA_VERSION,
  239|         "clocks": clocks,
  240|         "records": [records[k].to_json() for k in sorted(records)],
  241|     }
  242|     tmp = reg_path.with_suffix(reg_path.suffix + ".tmp")
  243|     tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
  244|     os.replace(tmp, reg_path)
  245|     return reg_path

### data_ingestion.clock_registry:normalize_key  (src/data_ingestion/clock_registry.py:83-97)
   83| def normalize_key(path: str | os.PathLike) -> str:
   84|     """Registry key: repo-relative POSIX path, case-preserved.
   85| 
   86|     Absolute paths inside the repo are relativized so a record written on one machine resolves on
   87|     another. A path outside the repo keeps its absolute POSIX form (still keyed, still gated).
   88|     """
   89|     p = Path(path)
   90|     try:
   91|         resolved = p.resolve()
   92|     except OSError:                                   # broken symlink / missing parent
   93|         resolved = p.absolute()
   94|     try:
   95|         return resolved.relative_to(_REPO_ROOT).as_posix()
   96|     except ValueError:
   97|         return resolved.as_posix()
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_registry:registry_path  src/data_ingestion/clock_registry.py:79  `def registry_path() -> Path:`
- data_ingestion.clock_registry:_read_raw  src/data_ingestion/clock_registry.py:186  `def _read_raw(reg_path: Path) -> dict:`
TRIVIAL (omitted, <= 4 lines): repo_root, declare_in_process, declare_tree_in_process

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


============================== PACKET B-0006 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0006 (tier B) - root data_ingestion.clock_registry:lookup
- Intended behaviour (spec):
  [data_ingestion.clock_registry] (authority: src/data_ingestion/clock_registry.py module docstring; F-066)
  - Records, per corpus, WHICH CLOCK the timestamps are on and whether a human REVIEWED the declaration; a provenance gate, not a converter (never relabels timestamps).
  - require_reviewed_clock() raises unless a record exists, its SHA-256 matches the file on disk, and user_reviewed is true. No TTY branch and no environment escape hatch (fail-closed; a re-fetched corpus changes SHA and needs re-review).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): lookup -> load_registry -> registry_path -> _read_raw -> ClockRecord.from_json
- Called from: data_ingestion.clock_registry:load_clocks, data_ingestion.clock_registry:resolve_clock, data_ingestion.clock_registry:save_registry, scripts.data.fetch_and_verify_binance:_declare_clock, scripts.data.fetch_and_verify_binance:_undeclare_clock
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_registry:load_registry  (src/data_ingestion/clock_registry.py:199-219)
  199| def load_registry(registry: Optional[Path] = None) -> dict[str, ClockRecord]:
  200|     """Load the registry into {normalized_key: ClockRecord}.
  201| 
  202|     A MISSING registry file is not an error here — it yields an empty mapping, and the gate then
  203|     reports "no record" for every corpus (still fail-closed). A registry that EXISTS but is corrupt
  204|     IS an error: silently treating malformed governance state as absent is how a gate stops gating.
  205|     """
  206|     reg_path = registry or registry_path()
  207|     if not reg_path.exists():
  208|         return {}
  209|     raw = _read_raw(reg_path)
  210|     out: dict[str, ClockRecord] = {}
  211|     for obj in raw["records"]:
  212|         rec = ClockRecord.from_json(obj)
  213|         key = normalize_key(rec.path)
  214|         if key in out:
  215|             raise ClockProvenanceError(
  216|                 f"{reg_path}: duplicate record for {key!r}. One corpus, one record."
  217|             )
  218|         out[key] = rec
  219|     return out

### data_ingestion.clock_registry:_read_raw  (src/data_ingestion/clock_registry.py:186-196)
  186| def _read_raw(reg_path: Path) -> dict:
  187|     try:
  188|         raw = json.loads(reg_path.read_text(encoding="utf-8"))
  189|     except json.JSONDecodeError as exc:
  190|         raise ClockProvenanceError(f"{reg_path} is not valid JSON: {exc}") from exc
  191|     if not isinstance(raw, dict) or "records" not in raw:
  192|         raise ClockProvenanceError(
  193|             f"{reg_path} must be an object with a 'records' array (schema_version "
  194|             f"{REGISTRY_SCHEMA_VERSION})."
  195|         )
  196|     return raw

### data_ingestion.clock_registry:ClockRecord.from_json  (src/data_ingestion/clock_registry.py:159-183)
  159|     def from_json(obj: dict) -> "ClockRecord":
  160|         missing = {"path", "sha256", "timezone", "user_reviewed"} - set(obj)
  161|         if missing:
  162|             raise ValueError(
  163|                 f"{REGISTRY_RELPATH}: record missing required field(s): "
  164|                 + ", ".join(sorted(missing))
  165|             )
  166|         if not isinstance(obj["user_reviewed"], bool):
  167|             raise ValueError(
  168|                 f"{REGISTRY_RELPATH}: record {obj.get('path')!r} has non-boolean "
  169|                 f"user_reviewed={obj['user_reviewed']!r}. Use true/false, never a truthy string."
  170|             )
  171|         return ClockRecord(
  172|             path=str(obj["path"]),
  173|             sha256=str(obj["sha256"]),
  174|             timezone=str(obj["timezone"]),
  175|             user_reviewed=obj["user_reviewed"],
  176|             reviewed_by=obj.get("reviewed_by"),
  177|             reviewed_at=obj.get("reviewed_at"),
  178|             detector=obj.get("detector"),
  179|             notes=str(obj.get("notes", "")),
  180|             provider=obj.get("provider"),
  181|             broker=obj.get("broker"),
  182|             clock_id=obj.get("clock_id"),
  183|         )
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_registry:normalize_key  src/data_ingestion/clock_registry.py:83  `def normalize_key(path: str | os.PathLike) -> str:`  - Registry key: repo-relative POSIX path, case-preserved.
TRIVIAL (omitted, <= 4 lines): lookup, registry_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.ohlcv_schema.ClockProvenanceError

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


============================== PACKET B-0010 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0010 (tier B) - root data_ingestion.corpus_store:parquet_available
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): parquet_available -> AdmittedCorpus.identity [i] -> AdmittedCorpus.text [i] -> AdmittedCorpus.source_text [i] -> AdmittedCorpus._records [i] -> AdmittedCorpus.records [i] -> AdmittedCorpus.frame [i] -> AdmittedCorpus.to_source_rows [i]
- Called from: runtime.unified_replay_harness:_materialize_month_window_csv, scripts.research.smc_visual_verification:render, tools.tv_forensic.annotate:annotate, tools.tv_forensic.annotate:draw_events, tools.tv_forensic.annotate_engine_events:main
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.corpus_store:AdmittedCorpus.frame  (src/data_ingestion/corpus_store.py:616-626)
  616|     def frame(self, **read_csv_kwargs):
  617|         """A fresh pandas DataFrame parsed from the canonical bytes (kwargs -> pd.read_csv).
  618|         Carries `attrs`: timestamp_clock='UTC', clock_id, corpus identity."""
  619|         import pandas as pd
  620| 
  621|         df = pd.read_csv(_io.BytesIO(self.canonical_data), **read_csv_kwargs)
  622|         df.attrs["timestamp_clock"] = CANONICAL_TIMEZONE
  623|         df.attrs["clock_id"] = self.clock.clock_id if self.clock else None
  624|         df.attrs["corpus_identity"] = self.identity
  625|         df.attrs["instrument"] = self.instrument
  626|         return df

### data_ingestion.corpus_store:AdmittedCorpus.to_source_rows  (src/data_ingestion/corpus_store.py:628-639)
  628|     def to_source_rows(self, df):
  629|         """Re-express a (possibly filtered) canonical frame in SOURCE representation: the
  630|         `timestamp` column becomes the original cells and `source_timestamp` is dropped. This is
  631|         how a derived window is written so its bytes stay a true sub-range of the parent
  632|         (lineage, contract §13). Refuses frames that are not this corpus's canonical frame."""
  633|         if df.attrs.get("timestamp_clock") != CANONICAL_TIMEZONE or "source_timestamp" not in df.columns:
  634|             raise DoubleNormalizationError(
  635|                 "to_source_rows expects a canonical frame produced by AdmittedCorpus.frame()")
  636|         tcol = _timestamp_column([c for c in df.columns if c != "source_timestamp"])
  637|         out = df.drop(columns=[tcol]).rename(columns={"source_timestamp": tcol})
  638|         cols = [tcol] + [c for c in out.columns if c != tcol]
  639|         return out[cols]
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:_timestamp_column  src/data_ingestion/corpus_store.py:495  `def _timestamp_column(columns: list) -> str:`  - The single timestamp column of a corpus header (fail-closed on split date/time files).
TRIVIAL (omitted, <= 4 lines): parquet_available, AdmittedCorpus.identity, AdmittedCorpus.text, AdmittedCorpus.source_text, AdmittedCorpus._records, AdmittedCorpus.records

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.clock_contract.DoubleNormalizationError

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


============================== PACKET B-0021 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0021 (tier B) - root data_ingestion.dataset_registry:projection_spec
- Intended behaviour (spec):
  [data_ingestion.dataset_registry] (authority: src/data_ingestion/dataset_registry.py module docstring)
  - Dataset Identity is the authority: one canonical admitted artifact per bound dataset; coarser frames are direct ParentCandleBuilder projections.
  - Bound XAUUSD M15 loads reuse xauusd_phase1_candidate for hash/range; unbound instruments are path-passthrough (R3 v1 scope).
  - Native HTF CSVs listed as FORENSIC on a bound dataset cannot enter CandleLoader as a corpus.
  - Grants no APPROVED / AUTHORITATIVE / ECONOMICALLY_ADMISSIBLE status and does not close OHLCV.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): projection_spec -> resolve_canonical [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_registry:projection_spec  (src/data_ingestion/dataset_registry.py:262-281)
  262| def projection_spec(dataset_id: str, rule: str, *, repo_root: Optional[Path] = None) -> ProjectionSpec:
  263|     datasets = load_bound_datasets(repo_root=repo_root)
  264|     rec = datasets.get(dataset_id)
  265|     if rec is None:
  266|         raise DatasetAdmissionError(f"unbound dataset_id: {dataset_id}")
  267|     if rule not in PROJECTION_RULES:
  268|         raise DatasetAdmissionError(
  269|             f"{rule} is not a projection of {dataset_id} "
  270|             f"(canonical is {rec['canonical_artifact']['timeframe']}; "
  271|             f"projections={list(PROJECTION_RULES)})"
  272|         )
  273|     slot = rec["timeframes"][rule]
  274|     return ProjectionSpec(
  275|         dataset_id=dataset_id,
  276|         rule=rule,
  277|         producer=str(slot["producer"]),
  278|         parent=str(slot["parent"]),
  279|         parent_sha256=str(slot["parent_sha256"]),
  280|         derivation=str(slot["derivation"]),
  281|     )

### data_ingestion.dataset_registry:resolve_canonical  (src/data_ingestion/dataset_registry.py:284-303)
  284| def resolve_canonical(dataset_id: str, *, repo_root: Optional[Path] = None) -> Path:
  285|     """Return the admitted canonical CSV after fail-closed hash/range verify.
  286| 
  287|     XAUUSD_MT5_PHASE1_20260521 keeps its dedicated enforcer (guard_xauusd_csv_path,
  288|     which also checks row count and start/end range, not just the hash). Any other
  289|     bound record is verified generically: recomputed sha256 must match the declared
  290|     one (the same check load_bound_datasets already ran at load time, re-run here so
  291|     a caller resolving long after load still gets a fresh guarantee).
  292|     """
  293|     root = repo_root or _REPO_ROOT
  294|     datasets = load_bound_datasets(repo_root=root)
  295|     rec = datasets.get(dataset_id)
  296|     if rec is None:
  297|         raise DatasetAdmissionError(f"unbound dataset_id: {dataset_id}")
  298|     art = rec["canonical_artifact"]
  299|     if dataset_id == "XAUUSD_MT5_PHASE1_20260521":
  300|         guarded = guard_xauusd_csv_path(art["path"], rec["symbol"], repo_root=root)
  301|         return Path(guarded)
  302|     _verify_artifact_hash(art, root=root, context=dataset_id)
  303|     return root / art["path"]
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_registry:load_bound_datasets  src/data_ingestion/dataset_registry.py:238  `def load_bound_datasets(*, repo_root: Optional[Path] = None) -> dict[str, dict]:`
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.dataset_registry:_verify_artifact_hash  src/data_ingestion/dataset_registry.py:128  `def _verify_artifact_hash(art: dict, *, root: Path, context: str) -> str:`  - Recompute sha256 of a declared canonical_artifact path and compare -- fail-closed.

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

