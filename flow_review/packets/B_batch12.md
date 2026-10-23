
============================== PACKET B-0192 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0192 (tier B) - root research.episodes.store:corpus_dir
- Intended behaviour (spec):
  [research.episodes.store] (authority: src/research/episodes/store.py module docstring)
  - Canonical serialization + I/O, format-agnostic (v1 = gzipped JSONL). Round-trip contract: from_dict(to_dict(ep)) preserves content_hash() exactly.
  - The derived layer is a regenerable cache: write_episodes(cache_derived=False) drops it, read_episodes(rebuild_derived=True) reconstructs it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): corpus_dir -> default_root [i] -> write_episodes [i] -> read_episodes [i] -> from_dict -> verify_corpus [i] -> sizing_probe [i] -> to_dict
- Called from: scripts.research.build_episodes:main

CODE (only these functions are under review; STUBS are context only)
### research.episodes.store:write_episodes  (src/research/episodes/store.py:105-143)
  105| def write_episodes(
  106|     episodes: Iterable[OpportunityEpisode],
  107|     out_dir: Path | str,
  108|     *,
  109|     filename: str = "episodes.jsonl.gz",
  110|     cache_derived: bool = True,
  111| ) -> dict[str, Any]:
  112|     """Write a corpus shard. Returns a manifest (counts, bytes, hashes).
  113| 
  114|     `bytes_on_disk` is what the P5 sizing gate consumes: the DETECTION_STREAM
  115|     population is ~140k detections × T=40, so the corpus must be measured on one
  116|     instrument before a full build is attempted (substrate §7).
  117|     """
  118|     out_dir = Path(out_dir)
  119|     out_dir.mkdir(parents=True, exist_ok=True)
  120|     path = out_dir / filename
  121| 
  122|     n = 0
  123|     hashes: list[str] = []
  124|     with gzip.open(path, "wt", encoding="utf-8", newline="\n") as fh:
  125|         for ep in episodes:
  126|             d = to_dict(ep, cache_derived=cache_derived)
  127|             hashes.append(d["content_hash"])
  128|             fh.write(json.dumps(d, sort_keys=True, separators=(",", ":"), default=str) + "\n")
  129|             n += 1
  130| 
  131|     manifest = {
  132|         "path": str(path),
  133|         "n_episodes": n,
  134|         "cache_derived": cache_derived,
  135|         "bytes_on_disk": path.stat().st_size,
  136|         "bytes_per_episode": round(path.stat().st_size / n, 2) if n else 0,
  137|         "content_hashes_sample": hashes[:5],
  138|         "backend": "gzip_jsonl_v1",
  139|     }
  140|     (out_dir / "manifest.json").write_text(
  141|         json.dumps(manifest, indent=2), encoding="utf-8"
  142|     )
  143|     return manifest

### research.episodes.store:read_episodes  (src/research/episodes/store.py:146-162)
  146| def read_episodes(
  147|     path: Path | str,
  148|     *,
  149|     rebuild_derived: bool = False,
  150|     limit: int | None = None,
  151| ) -> Iterator[OpportunityEpisode]:
  152|     """Stream episodes back. Lazy — never loads a whole corpus into memory."""
  153|     path = Path(path)
  154|     opener = gzip.open if path.suffix == ".gz" else open
  155|     with opener(path, "rt", encoding="utf-8") as fh:
  156|         for i, line in enumerate(fh):
  157|             if limit is not None and i >= limit:
  158|                 return
  159|             line = line.strip()
  160|             if not line:
  161|                 continue
  162|             yield from_dict(json.loads(line), rebuild_derived=rebuild_derived)

### research.episodes.store:from_dict  (src/research/episodes/store.py:59-88)
   59| def from_dict(d: dict[str, Any], *, rebuild_derived: bool = False) -> OpportunityEpisode:
   60|     entry = EntrySnapshot(**d["entry"])
   61|     observations = [Observation(**s["obs"]) for s in d["steps"]]
   62| 
   63|     if rebuild_derived:
   64|         derived: list[Derived | None] = recompute_derived(entry, observations)
   65|     else:
   66|         derived = [
   67|             Derived(**s["derived"]) if s.get("derived") is not None else None
   68|             for s in d["steps"]
   69|         ]
   70| 
   71|     steps = [
   72|         EpisodeStep(
   73|             obs=o,
   74|             derived=dv,
   75|             annotations=Annotations(**s["annotations"]) if s.get("annotations") else None,
   76|         )
   77|         for o, dv, s in zip(observations, derived, d["steps"])
   78|     ]
   79|     return OpportunityEpisode(
   80|         episode_id=d["episode_id"],
   81|         population=d["population"],
   82|         instrument=d["instrument"],
   83|         timeframe=d["timeframe"],
   84|         entry=entry,
   85|         steps=steps,
   86|         provenance=EpisodeProvenance(**d["provenance"]),
   87|         metadata=dict(d.get("metadata") or {}),
   88|     )

### research.episodes.store:verify_corpus  (src/research/episodes/store.py:165-181)
  165| def verify_corpus(path: Path | str) -> dict[str, Any]:
  166|     """Re-derive every stored content_hash and report mismatches."""
  167|     path = Path(path)
  168|     opener = gzip.open if path.suffix == ".gz" else open
  169|     n = 0
  170|     mismatches: list[str] = []
  171|     with opener(path, "rt", encoding="utf-8") as fh:
  172|         for line in fh:
  173|             line = line.strip()
  174|             if not line:
  175|                 continue
  176|             d = json.loads(line)
  177|             n += 1
  178|             if from_dict(d).content_hash() != d.get("content_hash"):
  179|                 mismatches.append(d.get("episode_id", "?"))
  180|     return {"n": n, "n_mismatch": len(mismatches), "mismatched_ids": mismatches[:20],
  181|             "ok": not mismatches}

### research.episodes.store:sizing_probe  (src/research/episodes/store.py:184-208)
  184| def sizing_probe(episodes: Sequence[OpportunityEpisode]) -> dict[str, Any]:
  185|     """Measured bytes/episode for both storage modes — the P5 gate's instrument."""
  186|     def _bytes(cache: bool) -> int:
  187|         blob = "\n".join(
  188|             json.dumps(to_dict(e, cache_derived=cache), sort_keys=True,
  189|                        separators=(",", ":"), default=str)
  190|             for e in episodes
  191|         )
  192|         return len(gzip.compress(blob.encode("utf-8")))
  193| 
  194|     n = len(episodes)
  195|     if not n:
  196|         return {"n": 0}
  197|     full, lean = _bytes(True), _bytes(False)
  198|     steps = sum(len(e.steps) for e in episodes)
  199|     return {
  200|         "n_episodes": n,
  201|         "total_steps": steps,
  202|         "mean_steps": round(steps / n, 2),
  203|         "gz_bytes_with_derived": full,
  204|         "gz_bytes_observation_only": lean,
  205|         "gz_bytes_per_episode_with_derived": round(full / n, 2),
  206|         "gz_bytes_per_episode_observation_only": round(lean / n, 2),
  207|         "derived_cache_overhead_pct": round(100 * (full - lean) / lean, 1) if lean else 0,
  208|     }

### research.episodes.store:to_dict  (src/research/episodes/store.py:37-56)
   37| def to_dict(ep: OpportunityEpisode, *, cache_derived: bool = True) -> dict[str, Any]:
   38|     steps: list[dict[str, Any]] = []
   39|     for s in ep.steps:
   40|         row: dict[str, Any] = {"obs": asdict(s.obs)}
   41|         if cache_derived and s.derived is not None:
   42|             row["derived"] = asdict(s.derived)
   43|         if s.annotations is not None:
   44|             row["annotations"] = asdict(s.annotations)
   45|         steps.append(row)
   46|     return {
   47|         "episode_id": ep.episode_id,
   48|         "population": ep.population,
   49|         "instrument": ep.instrument,
   50|         "timeframe": ep.timeframe,
   51|         "entry": asdict(ep.entry),
   52|         "steps": steps,
   53|         "provenance": asdict(ep.provenance),
   54|         "metadata": ep.metadata,
   55|         "content_hash": ep.content_hash(),
   56|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.schema:recompute_derived  src/research/episodes/schema.py:261  `def recompute_derived(entry: EntrySnapshot,`  - Rebuild the `Derived` cache for a full observation timeline.
TRIVIAL (omitted, <= 4 lines): corpus_dir, default_root

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.content_hash[2], research.episodes.schema.Annotations, research.episodes.schema.Derived, research.episodes.schema.EntrySnapshot, research.episodes.schema.EpisodeProvenance, research.episodes.schema.EpisodeStep, research.episodes.schema.Observation, research.episodes.schema.OpportunityEpisode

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


============================== PACKET B-0193 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0193 (tier B) - root research.episodes.tensors:_price_r
- Intended behaviour (spec):
  [research.episodes.tensors] (authority: src/research/episodes/tensors.py module docstring)
  - [N,T,D] views are never canonical (regenerable cache). Channels are R-NORMALIZED by default (divide by risk_distance); price channels are direction-signed so a long and a short with identical geometry produce identical rows.
  - Variable-length episodes are padded to T with an explicit mask (mask[n,t]==1 marks a real observation).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _price_r -> _sign -> TensorSpec.__post_init__ [i] -> TensorSpec.D [i] -> TensorBatch.shape [i] -> TensorBatch.channel [i] -> TensorBatch.summary [i] -> TensorSpec.spec_hash [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.tensors:TensorSpec.__post_init__  (src/research/episodes/tensors.py:84-92)
   84|     def __post_init__(self) -> None:
   85|         unknown = [c for c in self.channels if c not in CHANNELS]
   86|         if unknown:
   87|             raise ValueError(f"TensorSpec: unknown channels {unknown} "
   88|                              f"(available: {sorted(CHANNELS)})")
   89|         if not self.channels:
   90|             raise ValueError("TensorSpec: at least one channel is required")
   91|         if self.max_steps < 1:
   92|             raise ValueError(f"TensorSpec: max_steps must be >= 1 (got {self.max_steps})")

### research.episodes.tensors:TensorBatch.summary  (src/research/episodes/tensors.py:126-136)
  126|     def summary(self) -> dict[str, Any]:
  127|         return {
  128|             "n_episodes": int(self.X.shape[0]),
  129|             "max_steps": int(self.X.shape[1]),
  130|             "n_channels": int(self.X.shape[2]),
  131|             "channels": list(self.spec.channels),
  132|             "spec_hash": self.spec.spec_hash(),
  133|             "real_steps": int(self.mask.sum()),
  134|             "pad_fraction": round(1.0 - float(self.mask.mean()), 6) if self.mask.size else 0.0,
  135|             "mean_length": round(float(np.mean(self.lengths)), 3) if self.lengths else 0.0,
  136|         }

### research.episodes.tensors:TensorSpec.spec_hash  (src/research/episodes/tensors.py:98-104)
   98|     def spec_hash(self) -> str:
   99|         import hashlib
  100| 
  101|         blob = json.dumps({"channels": list(self.channels), "max_steps": self.max_steps,
  102|                            "pad_value": self.pad_value, "dtype": self.dtype},
  103|                           sort_keys=True, separators=(",", ":"))
  104|         return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]
TRIVIAL (omitted, <= 4 lines): _price_r, _sign, TensorSpec.D, TensorBatch.shape, TensorBatch.channel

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


============================== PACKET B-0194 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0194 (tier B) - root research.episodes.tensors:build_tensor
- Intended behaviour (spec):
  [research.episodes.tensors] (authority: src/research/episodes/tensors.py module docstring)
  - [N,T,D] views are never canonical (regenerable cache). Channels are R-NORMALIZED by default (divide by risk_distance); price channels are direction-signed so a long and a short with identical geometry produce identical rows.
  - Variable-length episodes are padded to T with an explicit mask (mask[n,t]==1 marks a real observation).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_tensor -> path_relative [i] -> save_tensor [i] -> load_tensor [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.tensors:build_tensor  (src/research/episodes/tensors.py:139-171)
  139| def build_tensor(episodes: Sequence[OpportunityEpisode],
  140|                  spec: TensorSpec | None = None) -> TensorBatch:
  141|     """Materialize [N, T, D] from episodes. Deterministic and order-preserving.
  142| 
  143|     Only forward steps (t >= 1) are emitted: t=0 is the entry bar, which carries no
  144|     path state and which no policy may act on.
  145|     """
  146|     spec = spec or TensorSpec()
  147|     n, T, D = len(episodes), spec.max_steps, spec.D
  148| 
  149|     X = np.full((n, T, D), spec.pad_value, dtype=spec.dtype)
  150|     mask = np.zeros((n, T), dtype=np.uint8)
  151|     ids, instruments, lengths = [], [], []
  152|     fns = [CHANNELS[c] for c in spec.channels]
  153| 
  154|     for i, ep in enumerate(episodes):
  155|         derived = resolved_derived(ep)
  156|         entry = ep.entry
  157|         k = 0
  158|         for step, d in zip(ep.steps, derived):
  159|             if step.obs.t < 1 or d is None:
  160|                 continue
  161|             if k >= T:
  162|                 break
  163|             X[i, k, :] = [fn(entry, step.obs, d) for fn in fns]
  164|             mask[i, k] = 1
  165|             k += 1
  166|         ids.append(ep.episode_id)
  167|         instruments.append(ep.instrument)
  168|         lengths.append(k)
  169| 
  170|     return TensorBatch(X=X, mask=mask, episode_ids=ids, instruments=instruments,
  171|                        spec=spec, lengths=lengths)

### research.episodes.tensors:path_relative  (src/research/episodes/tensors.py:174-183)
  174| def path_relative(batch: TensorBatch, eps: float = 1e-9) -> np.ndarray:
  175|     """IC-002's path-relative transform: z_t = (x_t - x_0) / max(|x_0|, eps).
  176| 
  177|     Same identity as `ic002_entry_evolution.schema.path_relative_row`, vectorized over
  178|     the batch. Padded steps stay at 0 so the mask still selects real observations.
  179|     """
  180|     x0 = batch.X[:, :1, :]
  181|     scale = np.maximum(np.abs(x0), eps)
  182|     z = (batch.X - x0) / scale
  183|     return z * batch.mask[:, :, None]

### research.episodes.tensors:save_tensor  (src/research/episodes/tensors.py:189-215)
  189| def save_tensor(batch: TensorBatch, out_dir: Path | str,
  190|                 *, name: str = "episode_tensor") -> dict[str, Any]:
  191|     out_dir = Path(out_dir)
  192|     out_dir.mkdir(parents=True, exist_ok=True)
  193|     npz_path = out_dir / f"{name}.npz"
  194|     meta_path = out_dir / f"{name}_meta.json"
  195| 
  196|     np.savez_compressed(
  197|         npz_path,
  198|         X=batch.X,
  199|         mask=batch.mask,
  200|         lengths=np.asarray(batch.lengths, dtype=np.int64),
  201|         channels=np.array(list(batch.spec.channels)),
  202|         episode_ids=np.array(batch.episode_ids),
  203|         instruments=np.array(batch.instruments),
  204|     )
  205|     meta = {
  206|         **batch.summary(),
  207|         "spec": {"channels": list(batch.spec.channels), "max_steps": batch.spec.max_steps,
  208|                  "pad_value": batch.spec.pad_value, "dtype": batch.spec.dtype},
  209|         "tier": 3,
  210|         "derived_from": "tier1_episodes",
  211|         "authority": "none — regenerable training view",
  212|         "bytes_on_disk": npz_path.stat().st_size,
  213|     }
  214|     meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
  215|     return {"npz": str(npz_path), "meta": str(meta_path), **meta}

### research.episodes.tensors:load_tensor  (src/research/episodes/tensors.py:218-230)
  218| def load_tensor(out_dir: Path | str, *, name: str = "episode_tensor") -> TensorBatch:
  219|     out_dir = Path(out_dir)
  220|     data = np.load(out_dir / f"{name}.npz", allow_pickle=False)
  221|     meta = json.loads((out_dir / f"{name}_meta.json").read_text(encoding="utf-8"))
  222|     s = meta["spec"]
  223|     spec = TensorSpec(channels=tuple(s["channels"]), max_steps=int(s["max_steps"]),
  224|                       pad_value=float(s["pad_value"]), dtype=str(s["dtype"]))
  225|     return TensorBatch(
  226|         X=data["X"], mask=data["mask"],
  227|         episode_ids=[str(x) for x in data["episode_ids"].tolist()],
  228|         instruments=[str(x) for x in data["instruments"].tolist()],
  229|         spec=spec, lengths=[int(x) for x in data["lengths"].tolist()],
  230|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.schema:resolved_derived  src/research/episodes/schema.py:249  `def resolved_derived(episode: "OpportunityEpisode") -> list[Derived | None]:`  - The episode's Derived layer, rebuilt if the corpus was stored observation-only.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.summary[12]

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


============================== PACKET B-0181 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0181 (tier B) - root research.episodes.flat:write_flat
- Intended behaviour (spec):
  [research.episodes.flat] (authority: src/research/episodes/flat.py module docstring)
  - Tier-2 projection: one row per (episode, timestep), derived idempotently from Tier 1 (same episodes -> byte-identical rows); never a source of truth; stable ordered columns. Label and event columns are OPT-IN.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_flat -> columns -> flat_table -> flat_rows -> read_flat [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.flat:write_flat  (src/research/episodes/flat.py:111-144)
  111| def write_flat(
  112|     episodes: Sequence[OpportunityEpisode],
  113|     out_dir: Path | str,
  114|     *,
  115|     filename: str = "episodes_flat.csv.gz",
  116|     labels: dict[str, LabelSet] | None = None,
  117|     events: dict[str, EventSet] | None = None,
  118|     include_entry_bar: bool = True,
  119| ) -> dict[str, Any]:
  120|     """Write the Tier-2 table. Returns a manifest."""
  121|     out_dir = Path(out_dir)
  122|     out_dir.mkdir(parents=True, exist_ok=True)
  123|     path = out_dir / filename
  124|     cols = columns(with_labels=labels is not None, with_events=events is not None)
  125| 
  126|     n_rows = 0
  127|     with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
  128|         writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
  129|         writer.writeheader()
  130|         for row in flat_table(episodes, labels=labels, events=events,
  131|                               include_entry_bar=include_entry_bar):
  132|             writer.writerow(row)
  133|             n_rows += 1
  134| 
  135|     return {
  136|         "path": str(path),
  137|         "n_episodes": len(episodes),
  138|         "n_rows": n_rows,
  139|         "columns": cols,
  140|         "bytes_on_disk": path.stat().st_size,
  141|         "tier": 2,
  142|         "derived_from": "tier1_episodes",
  143|         "backend": "gzip_csv_v1",
  144|     }

### research.episodes.flat:columns  (src/research/episodes/flat.py:39-45)
   39| def columns(*, with_labels: bool = False, with_events: bool = False) -> list[str]:
   40|     cols = [*IDENTITY_COLUMNS, *OBS_COLUMNS, *DERIVED_COLUMNS]
   41|     if with_labels:
   42|         cols += [f"label_{c}" for c in LABEL_COLUMNS]
   43|     if with_events:
   44|         cols += ["event_kinds"]
   45|     return cols

### research.episodes.flat:flat_table  (src/research/episodes/flat.py:94-108)
   94| def flat_table(
   95|     episodes: Iterable[OpportunityEpisode],
   96|     *,
   97|     labels: dict[str, LabelSet] | None = None,
   98|     events: dict[str, EventSet] | None = None,
   99|     include_entry_bar: bool = True,
  100| ) -> Iterator[dict[str, Any]]:
  101|     """Stream rows for many episodes. Lazy — never materializes the whole corpus."""
  102|     for ep in episodes:
  103|         yield from flat_rows(
  104|             ep,
  105|             labels=(labels or {}).get(ep.episode_id),
  106|             events=(events or {}).get(ep.episode_id),
  107|             include_entry_bar=include_entry_bar,
  108|         )

### research.episodes.flat:flat_rows  (src/research/episodes/flat.py:48-91)
   48| def flat_rows(
   49|     episode: OpportunityEpisode,
   50|     *,
   51|     labels: LabelSet | None = None,
   52|     events: EventSet | None = None,
   53|     include_entry_bar: bool = True,
   54| ) -> list[dict[str, Any]]:
   55|     """Rows for one episode. Pure — same episode in, same rows out."""
   56|     entry = episode.entry
   57|     derived = resolved_derived(episode)
   58|     base = {
   59|         "episode_id": episode.episode_id,
   60|         "population": episode.population,
   61|         "instrument": episode.instrument,
   62|         "timeframe": episode.timeframe,
   63|         "direction": entry.direction,
   64|         "entry_bar_index": entry.bar_index,
   65|         "entry_timestamp": entry.timestamp,
   66|         "entry_price": entry.entry_price,
   67|         "sl_price": entry.sl_price,
   68|         "tp_price": entry.tp_price,
   69|         "risk_distance": entry.risk_distance,
   70|     }
   71|     if labels is not None:
   72|         base.update({f"label_{c}": getattr(labels, c) for c in LABEL_COLUMNS})
   73| 
   74|     by_step: dict[int, list[str]] = {}
   75|     if events is not None:
   76|         for e in events.events:
   77|             by_step.setdefault(e.t, []).append(e.kind)
   78| 
   79|     rows: list[dict[str, Any]] = []
   80|     for step, d in zip(episode.steps, derived):
   81|         if not include_entry_bar and step.obs.t < 1:
   82|             continue
   83|         row = dict(base)
   84|         row.update({k: getattr(step.obs, k) for k in OBS_COLUMNS})
   85|         # t=0 has no derived state by contract — emit blanks, never zeros, so a
   86|         # reader cannot mistake "not applicable" for "flat path".
   87|         row.update(asdict(d) if d is not None else {c: None for c in DERIVED_COLUMNS})
   88|         if events is not None:
   89|             row["event_kinds"] = "|".join(sorted(by_step.get(step.obs.t, [])))
   90|         rows.append(row)
   91|     return rows

### research.episodes.flat:read_flat  (src/research/episodes/flat.py:147-153)
  147| def read_flat(path: Path | str) -> Iterator[dict[str, str]]:
  148|     """Stream the flat table back. Values are strings — this tier is for analytics
  149|     tools that do their own typing (pandas/DuckDB), not for round-tripping episodes."""
  150|     path = Path(path)
  151|     opener = gzip.open if path.suffix == ".gz" else open
  152|     with opener(path, "rt", encoding="utf-8", newline="") as fh:
  153|         yield from csv.DictReader(fh)
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.schema:resolved_derived  src/research/episodes/schema.py:249  `def resolved_derived(episode: "OpportunityEpisode") -> list[Derived | None]:`  - The episode's Derived layer, rebuilt if the corpus was stored observation-only.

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


============================== PACKET B-0174 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0174 (tier B) - root research.episode_agreement:Agreement.__post_init__
- Intended behaviour (spec):
  [research.episode_agreement] (authority: src/research/episode_agreement.py module docstring (Phase 2C, AGR-v0))
  - Agreement only FOLDS propositions (it discovers no new relationship). Prime law: it must preserve conflict and never turn conflict into false agreement.
  - Verdict AGR-v0: BREAK = any unresolved exit-claim CONFLICT or missing O11/O12 propositions; PARTIAL = no CONFLICT but exit INSUFFICIENT/SILENT or zero SAME_EVENT on exit claims; COHERENT = O11 SAME_EVENT, O12 ORTHOGONAL|SAME_EVENT, zero CONFLICT, exit claims present.
  - Authority research_shadow; PRODUCTION_BEHAVIOR_CHANGED=NO.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Agreement.__post_init__ -> Agreement.to_dict [i] -> _bucket_by_relation [i] -> _verdict_agr_v0 [i] -> _prop_note [i] -> _surfaces_participating [i] -> verdict_to_layer_status [i]
- Called from: research.episode_agreement:build_agreement, scripts.research.xauusd_episode_coverage_census:_phase2_chain_coherence

CODE (only these functions are under review; STUBS are context only)
### research.episode_agreement:_bucket_by_relation  (src/research/episode_agreement.py:114-123)
  114| def _bucket_by_relation(props: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
  115|     buckets = {r: [] for r in sorted(RELATION_VOCAB)}
  116|     for p in props:
  117|         rel = str(p.get("relation") or "")
  118|         if rel not in buckets:
  119|             # unknown relation — park under INSUFFICIENT for visibility, do not drop
  120|             buckets["INSUFFICIENT"].append(dict(p))
  121|             continue
  122|         buckets[rel].append(dict(p))
  123|     return buckets

### research.episode_agreement:_verdict_agr_v0  (src/research/episode_agreement.py:137-184)
  137| def _verdict_agr_v0(
  138|     props: Sequence[Mapping[str, Any]],
  139| ) -> tuple[str, list[dict[str, Any]], bool, tuple[str, ...]]:
  140|     """Return (verdict, unresolved_conflicts, exit_claims_present, notes)."""
  141|     notes: list[str] = []
  142|     by_kind = {p.get("claim_kind"): p for p in props if p.get("claim_kind")}
  143|     exit_present = all(k in by_kind for k in _EXIT_KINDS)
  144|     if not exit_present:
  145|         missing = [k for k in _EXIT_KINDS if k not in by_kind]
  146|         notes.append(f"missing exit claims: {missing}")
  147|         # missing exit props ⇒ BREAK
  148|         conflicts = [dict(p) for p in props if p.get("relation") == "CONFLICT"]
  149|         return "BREAK", conflicts, False, tuple(notes)
  150| 
  151|     unresolved = [
  152|         dict(p)
  153|         for p in props
  154|         if p.get("relation") == "CONFLICT" and p.get("claim_kind") in _EXIT_KINDS
  155|     ]
  156|     # All CONFLICT on exit claims are unresolved under AGR-v0 (no auto-resolve).
  157|     # Also surface diagnostic CONFLICT if any (should be rare).
  158|     unresolved_all = [
  159|         dict(p) for p in props if p.get("relation") == "CONFLICT"
  160|     ]
  161|     if unresolved:
  162|         notes.append(
  163|             f"unresolved exit CONFLICT count={len(unresolved)} — preserve, do not false-agree"
  164|         )
  165|         return "BREAK", unresolved_all, True, tuple(notes)
  166| 
  167|     o11 = by_kind.get("DIRECTION_ALIGNMENT") or {}
  168|     o12 = by_kind.get("CHAPTER_VS_STRUCTURE_SCORE") or {}
  169|     o11_rel = o11.get("relation")
  170|     o12_rel = o12.get("relation")
  171| 
  172|     # COHERENT: O11 SAME_EVENT, O12 ORTHOGONAL|SAME_EVENT, no CONFLICT anywhere on exit
  173|     if o11_rel == "SAME_EVENT" and o12_rel in ("ORTHOGONAL", "SAME_EVENT"):
  174|         notes.append("O11 SAME_EVENT + O12 non-conflict join → COHERENT under AGR-v0")
  175|         return "COHERENT", [], True, tuple(notes)
  176| 
  177|     # No CONFLICT but not COHERENT → PARTIAL
  178|     if o11_rel in ("INSUFFICIENT", "SILENT") or o12_rel in ("INSUFFICIENT", "SILENT"):
  179|         notes.append("exit claim INSUFFICIENT/SILENT → PARTIAL")
  180|     elif o11_rel == "ORTHOGONAL" or (o11_rel != "SAME_EVENT"):
  181|         notes.append("no exit CONFLICT but O11 not SAME_EVENT → PARTIAL")
  182|     else:
  183|         notes.append("no exit CONFLICT; COHERENT criteria not met → PARTIAL")
  184|     return "PARTIAL", [], True, tuple(notes)

### research.episode_agreement:_prop_note  (src/research/episode_agreement.py:126-134)
  126| def _prop_note(p: Mapping[str, Any]) -> str:
  127|     note = (p.get("surfaces") or {}).get("adjudication_note")
  128|     pol = (p.get("resolution") or {}).get("policy_id")
  129|     base = f"{p.get('proposition_id')} {p.get('claim_kind')}→{p.get('relation')}"
  130|     if note:
  131|         base = f"{base}: {note}"
  132|     if pol:
  133|         base = f"{base} [{pol}]"
  134|     return base

### research.episode_agreement:_surfaces_participating  (src/research/episode_agreement.py:86-111)
   86| def _surfaces_participating(ep: Mapping[str, Any]) -> dict[str, Any]:
   87|     me = ep.get("model_evidence") or {}
   88|     vals = me.get("values") or {}
   89|     return {
   90|         "magnitude_states": ep.get("magnitude_states"),
   91|         "feature_states": ep.get("feature_states"),
   92|         "context_signature": (ep.get("market_context") or {}).get("signature"),
   93|         "shape": {
   94|             "name": (ep.get("market_shape") or {}).get("name"),
   95|             "family": (ep.get("market_shape") or {}).get("family"),
   96|             "matched": (ep.get("market_shape") or {}).get("matched"),
   97|         },
   98|         "crt": {
   99|             "state": (ep.get("crt") or {}).get("state"),
  100|             "direction": ((ep.get("crt") or {}).get("event") or {}).get("direction"),
  101|         },
  102|         "testimony": {
  103|             mid: {
  104|                 "value": (v or {}).get("value"),
  105|                 "semantic": (v or {}).get("semantic"),
  106|             }
  107|             for mid, v in vals.items()
  108|             if isinstance(v, dict)
  109|         },
  110|         "testimony_absent": list(me.get("absent") or []),
  111|     }

### research.episode_agreement:verdict_to_layer_status  (src/research/episode_agreement.py:303-311)
  303| def verdict_to_layer_status(verdict: str) -> str:
  304|     """Map Agreement verdict → phase2_chain_coherence AGREEMENT layer token."""
  305|     if verdict == "COHERENT":
  306|         return "OK"
  307|     if verdict == "PARTIAL":
  308|         return "PARTIAL"
  309|     if verdict == "BREAK":
  310|         return "BREAK"
  311|     return "BREAK"
TRIVIAL (omitted, <= 4 lines): Agreement.__post_init__, Agreement.to_dict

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


============================== PACKET B-0175 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0175 (tier B) - root research.episode_agreement:attach_agreement
- Intended behaviour (spec):
  [research.episode_agreement] (authority: src/research/episode_agreement.py module docstring (Phase 2C, AGR-v0))
  - Agreement only FOLDS propositions (it discovers no new relationship). Prime law: it must preserve conflict and never turn conflict into false agreement.
  - Verdict AGR-v0: BREAK = any unresolved exit-claim CONFLICT or missing O11/O12 propositions; PARTIAL = no CONFLICT but exit INSUFFICIENT/SILENT or zero SAME_EVENT on exit claims; COHERENT = O11 SAME_EVENT, O12 ORTHOGONAL|SAME_EVENT, zero CONFLICT, exit claims present.
  - Authority research_shadow; PRODUCTION_BEHAVIOR_CHANGED=NO.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): attach_agreement -> attach_propositions -> propositions_to_jsonable -> build_propositions -> build_direction_alignment -> _crt_direction -> dir_sign_crt -> dir_sign_trend
- Called from: research.episode_agreement:build_agreement, research.episode_propositions:build_chapter_vs_structure_score, research.episode_propositions:build_quality_vs_direction, scripts.research.xauusd_episode_coverage_census:main, scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one

CODE (only these functions are under review; STUBS are context only)
### research.episode_agreement:attach_agreement  (src/research/episode_agreement.py:278-300)
  278| def attach_agreement(ep: dict[str, Any], *, ensure_propositions: bool = True) -> dict[str, Any]:
  279|     """Shallow-copy episode with propositions (optional) and agreement_object attached.
  280| 
  281|     Also writes a compact ``agreement`` view for legacy readers:
  282|       aligned/tension/silent from the fold + verdict/policy_version.
  283|     Does **not** remove CONFLICT from tension.
  284|     """
  285|     out = dict(ep)
  286|     if ensure_propositions and not out.get("propositions"):
  287|         out = attach_propositions(out)
  288|     agr = build_agreement(out)
  289|     out["agreement_object"] = agr.to_dict()
  290|     # Legacy-compatible surface (heuristic replaced by fold views)
  291|     out["agreement"] = {
  292|         "aligned": list(agr.aligned),
  293|         "tension": list(agr.tension),
  294|         "silent": list(agr.silent),
  295|         "insufficient": list(agr.insufficient),
  296|         "verdict": agr.verdict,
  297|         "policy_version": agr.policy_version,
  298|         "note": "AGR-v0_fold_over_propositions_not_heuristic",
  299|     }
  300|     return out

### research.episode_propositions:build_propositions  (src/research/episode_propositions.py:433-447)
  433| def build_propositions(ep: Mapping[str, Any]) -> list[Proposition]:
  434|     """Build the full Phase-2B proposition set for one episode reconstruction dict."""
  435|     if not ep.get("episode_id"):
  436|         raise ValueError("episode requires episode_id")
  437|     props = [
  438|         build_direction_alignment(ep),
  439|         build_chapter_vs_structure_score(ep),
  440|         build_quality_vs_direction(ep),
  441|         build_magnitude_substrate(ep),
  442|     ]
  443|     kinds = {p.claim_kind for p in props}
  444|     missing = [k for k in EXIT_CLAIM_KINDS if k not in kinds]
  445|     if missing:
  446|         raise RuntimeError(f"exit claim kinds missing: {missing}")
  447|     return props

### research.episode_propositions:build_direction_alignment  (src/research/episode_propositions.py:187-248)
  187| def build_direction_alignment(ep: Mapping[str, Any]) -> Proposition:
  188|     eid = str(ep.get("episode_id") or "")
  189|     cdir_raw = _crt_direction(ep)
  190|     cdir = dir_sign_crt(cdir_raw)
  191|     fs = ep.get("feature_states") or {}
  192|     trend = fs.get("trend_bias")
  193|     tdir = dir_sign_trend(trend)
  194|     shape = ep.get("market_shape") or {}
  195|     shape_name = shape.get("name") or shape.get("label")
  196|     sdir = dir_sign_shape(shape_name)
  197| 
  198|     surfaces = {
  199|         "crt": {
  200|             "state": _crt_state(ep),
  201|             "direction": cdir_raw,
  202|             "dir_sign": cdir,
  203|         },
  204|         "context": {"trend_bias": trend, "dir_sign": tdir},
  205|         "shape": {
  206|             "name": shape_name,
  207|             "family": shape.get("family"),
  208|             "dir_sign": sdir,
  209|             "matched": shape.get("matched"),
  210|         },
  211|         "state": ep.get("magnitude_states") or {},
  212|     }
  213|     refs = [
  214|         "crt.event.direction",
  215|         "feature_states.trend_bias",
  216|         "market_shape.name",
  217|     ]
  218| 
  219|     if cdir == 0:
  220|         rel = "INSUFFICIENT"
  221|         note = "no CRT direction on anchor"
  222|     elif tdir == 0 and sdir == 0:
  223|         rel = "INSUFFICIENT"
  224|         note = "trend and shape direction neutral/absent"
  225|     else:
  226|         conflicts: list[str] = []
  227|         if tdir != 0 and cdir != tdir:
  228|             conflicts.append(f"CRT_dir={cdir_raw} vs trend_bias={trend}")
  229|         if sdir != 0 and cdir != sdir:
  230|             conflicts.append(f"CRT_dir={cdir_raw} vs shape={shape_name}")
  231|         if conflicts:
  232|             rel = "CONFLICT"
  233|             note = "; ".join(conflicts)
  234|         else:
  235|             rel = "SAME_EVENT"
  236|             note = f"CRT_dir={cdir_raw} aligns with trend/shape"
  237| 
  238|     surfaces["adjudication_note"] = note
  239|     return Proposition(
  240|         proposition_id="P-O11-dir",
  241|         episode_id=eid,
  242|         claim_kind="DIRECTION_ALIGNMENT",
  243|         relation=rel,
  244|         surfaces=surfaces,
  245|         evidence_refs=tuple(refs),
  246|         resolution=None,
  247|         observation_id="O11",
  248|     )

### research.episode_propositions:dir_sign_crt  (src/research/episode_propositions.py:112-122)
  112| def dir_sign_crt(direction: Any) -> int:
  113|     if direction is None:
  114|         return 0
  115|     s = str(direction).upper()
  116|     if s in ("LONG", "BUY", "BULL", "1"):
  117|         return 1
  118|     if s in ("SHORT", "SELL", "BEAR", "-1"):
  119|         return -1
  120|     if s in ("NONE", "0", "FLAT", "NEUTRAL", ""):
  121|         return 0
  122|     return 0

### research.episode_propositions:dir_sign_trend  (src/research/episode_propositions.py:125-133)
  125| def dir_sign_trend(trend_bias: Any) -> int:
  126|     if trend_bias is None:
  127|         return 0
  128|     s = str(trend_bias)
  129|     if "Bull" in s:
  130|         return 1
  131|     if "Bear" in s:
  132|         return -1
  133|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.episode_agreement:build_agreement  src/research/episode_agreement.py:187  `def build_agreement(`  - Fold episode propositions into an Agreement object (AGR-v0).
- research.episode_propositions:build_chapter_vs_structure_score  src/research/episode_propositions.py:251  `def build_chapter_vs_structure_score(ep: Mapping[str, Any]) -> Proposition:`  - O12 under POL-O12-SCORE-NOT-CHAPTER (pinned semantic: structure_rule_score).
- research.episode_propositions:build_quality_vs_direction  src/research/episode_propositions.py:355  `def build_quality_vs_direction(ep: Mapping[str, Any]) -> Proposition:`
- research.episode_propositions:build_magnitude_substrate  src/research/episode_propositions.py:403  `def build_magnitude_substrate(ep: Mapping[str, Any]) -> Proposition:`
- research.episode_propositions:dir_sign_shape  src/research/episode_propositions.py:136  `def dir_sign_shape(name: Any) -> int:`
- research.episode_propositions:_crt_state  src/research/episode_propositions.py:175  `def _crt_state(ep: Mapping[str, Any]) -> str | None:`
TRIVIAL (omitted, <= 4 lines): attach_propositions, propositions_to_jsonable, _crt_direction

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

