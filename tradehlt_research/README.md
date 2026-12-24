# Local TradeHlt research loop

### V13 — Chart check

During development, Claude or a person looks at charts of an FM word or a rule and writes down what
looks wrong, in words and FM ids. The report never carries a result or a verdict.

```bash
python -m tradehlt_research chart-check --benchmark reports.json
```

`reports.json` lists the charts (candle, image hash, the FM words on it, the levels drawn by code, and the
values code computed for that candle in `state`), the code excerpts the reader was shown, and the reports;
`chart_check.ChartCheck` is the format. The result has three measures:

- **FM grounding.** Each cited FM is looked up in all FMs of `configs/formulas/market_ontology.yaml`. An id
  that does not exist, or a quote that is not in the formula, rejects the report.
- **Code grounding.** A quoted code line must be in the excerpt shown, and the excerpt must be in the file.
  A wrong quote rejects the report. A report without a code quote counts as not code-grounded.
- **Agreement.** `visual_claim` says what the reader sees as comparisons, for example
  `{"left": "close", "operator": "<", "right": "open"}`. Code compares each one with `state`: `agrees`,
  `misread`, or `not_checkable` when `state` lacks the name. A misread is shown, not rejected. Write the
  claim from the picture before opening `state`, or the rate means nothing. It says whether the reader saw
  the chart correctly, not whether the bug is real.

A cited word that means less than its name comes back with a note naming the stricter one, see
`docs/governance/FM_NAME_DEFINITION_POLICY.md`. Ragas and DeepEval then score the rest as in V7
(`--judge-local` adds the judged scores) and only flag. In the scores, the reference is the set of FM words
on the chart, so precision below 1 means the report cites a word that is not there. A person confirms each
suspicion and writes the unit test. Draw levels with code that is separate from the code under review.

### V12 — Honesty-gate verdicts

    python -m tradehlt_research gate-record --evidence PATH/evidence.json
    python -m tradehlt_research review --plan PATH/000001.plan.json --decision admit --reason "..." --reviewer NAME --evidence PATH/evidence.json

The same log counts every rule tried on a set of candles, starting from
`configs/research/rules_tried.json`; a run whose declared total is too low is
recorded as `FAIL`.

`gate-record` judges a backtest's evidence again with `src/research/honesty_gate`
and adds the verdict to the decision log, once per file and policy. `review
--evidence` does the same and refuses to admit unless the verdict is `PASS`. The
hold-out check is still required. The reviewer must confirm that the evidence is
about the reviewed idea: only the instrument is compared. Needs
`pip install -e .[honesty_gate]` in the checkout.

The model can read the last five verdicts with `read_gate_verdicts` and cite
them as `G-*`. It cannot start a backtest and does not see decisions or
hold-out results.


### V11 — Human review of measured hypotheses

A measured hypothesis can be admitted only by a person, and only after it
repeats on separate hold-out trades. The model never runs these commands.

    python -m tradehlt_research holdout-check --plan PATH/000001.plan.json --holdout-source PATH/holdout_trades.csv --holdout-admission holdout-review.json
    python -m tradehlt_research review --plan PATH/000001.plan.json --decision admit --reason "Repeated on hold-out" --reviewer NAME
    python -m tradehlt_research review-log

`holdout-check` needs a receipt like the discovery one but with
`"role": "holdout"`. It refuses the discovery file itself, any shared
trade ID, another instrument and feature experiments (group comparisons
only). It measures the frozen comparison on the hold-out trades and compares
it with a zero-edge baseline: net R is shuffled between the two groups (within
each stratum) and the p-value is the share of shuffles that support the
prediction at least as strongly. Permutations, seed and the p-value limit are
in `review_policy.json`. The result is written once to `NNNNNN.holdout.json`
next to the plan.

`review --decision admit` requires a passed hold-out check for the same plan
and result. `reject` is always allowed. Each decision is one line in
`results/local_research/hypothesis_admissions.jsonl`; every line carries its
own SHA-256 and the previous line's, so `review-log` detects any edit. A plan
gets one decision. Admission records a reviewed research candidate only: it
changes no configuration and grants no trading authority. Any engine or
config change still goes through `ConfigValidator.validate()` and
`PromotionManager`. The monitor stays read-only.

`--llm ollama --ollama-model TAG` (optionally `--ollama-url`, loopback only)
replaces BitNet for `research`, `model-check`, `ai-eval --judge-local` and
`h4-week --local-llm`. It uses the active config's `llama_gate` temperature,
token limit and stop sequences. BitNet via `llama_gate` stays the default.


### V10 — XAUUSD H4 recovery walkthrough

Run `python -m tradehlt_research monitor` from this branch and open
`http://127.0.0.1:8765`. Choose the saved H4 snapshot to inspect the candle
chart, recovery events, retrieved days and lookup test. The snapshot can be viewed
without running a model or editing production configuration.

Run `python -m tradehlt_research h4-week` to reproduce the investigation.
The source is the already-investigated 149-row resample in
`userinvestigation/xauusd_h4_20260706_20260807.csv` at commit
`a023268b5f1ef858ae7dca0948292ca8993b70e9`. The replay checks the source
SHA-256 after normalizing CRLF to LF. It selects July 27–31, 2026 because
the next week lacks Friday's 20:00 row. Times are preserved as recorded.
The source supplies no verified time zone, bid/ask spread or execution costs.
The replay is scoped to this file and does not open other data or a holdout.

The descriptive question is how often a lower H4 close is followed by a higher
one. At closes A, B, C, a drop requires B < A. A rebound requires C > B,
and a full recovery requires C >= A. Exclude any drop with no following close.
These observations may overlap. They cannot establish profitable entry timing.
The committed `userinvestigation/h4_week_20260727/` example contains only
the deterministic run. Its five date queries check whether the matching daily
note ranks first. They do not measure general reasoning or price prediction.

To add the parts that need the existing local completion server
and the DuckDB cross-check, use the following in the checkout.

```bash
python -m pip install './tradehlt_research[columnar]'
python -m tradehlt_research h4-week --full-stack
```

The full route uses LangGraph to execute the same stages. Pydantic validates
OHLCV and tool envelopes. PyArrow writes Parquet and DuckDB cross-checks every
row. The loopback model uses the default context or `--context` to issue a
search request and separately reflect on the measured counts. TF-IDF and
Sentence Transformers with ChromaDB rank day notes using reciprocal rank fusion.
Ragas checks coverage of the five expected weekdays. DeepEval checks exact tool
arguments against a fixed lookup instruction and optionally judges faithfulness.
This is a protocol check. Independent reference agreement stays unscored because
there is no separate reference narrative. No LLM output changes a candle or count.
OpenTelemetry, MLflow and the monitor share the run ID. Weekly reports live in
`results/local_research_observability/weekly/<run-id>/`, separate from MLflow.

A plain `h4-week` already runs LangGraph, hybrid retrieval, OpenTelemetry, MLflow
and the Ragas and DeepEval checks that need no model. `--columnar`, `--local-llm`
and `--judge-local` add the rest one at a time; judging implies the local model.
Missing required packages or model connections stop the requested run.
Unavailable judge scores remain unscored. No broker or alert adapter is called.

This is an additive Python 3.10+ extension for TradeHlt, checked against selected
files from semanticos_impl at 9b297c32bfc5b740a9e79cc77afee64c5db6c9f9.
It uses Pydantic 2 and scikit-learn for strict model-output contracts and
scoped memory retrieval, plus Sentence Transformers, ChromaDB, LangGraph, MLflow,
OpenTelemetry, Ragas and DeepEval. All are required. Run from the TradeHlt checkout with
tradehlt_research next to src and configs. Install the isolated package
and its declared dependencies:

    python -m pip install ./tradehlt_research
The included impact manifest records the intended scope. It does not certify
full repository integration. No earlier assistant patch is required.

## Try it

Run these from the checkout root. The demo uses invented trades and a scripted
proposal in a temporary directory. It neither needs a running model nor saves
anything to your research history.

    python -m tradehlt_research demo
    python -m unittest tradehlt_research.test_loop tradehlt_research.test_agent tradehlt_research.test_experiments tradehlt_research.test_frameworks tradehlt_research.test_semantic tradehlt_research.test_orchestration -v

## Use your model

Start the existing local BitNet inference service. Use an already-explored
backtest trade file, or a completed account_backtest discovery report. Replace
the example paths with your files. Relative arguments use the current directory.

    python -m tradehlt_research model-check
    python -m tradehlt_research inspect --source "results/run_example/XAUUSD_trades.csv" --admission discovery-review.json
    python -m tradehlt_research research --source "results/run_example/XAUUSD_trades.csv" --admission discovery-review.json --context "my-context.md" --memory "Trad-Evidence-Register.md" --focus "Which differences might be explained by session composition?" --cycles 2

With exactly one results/research_execution/*/report.json present, --source is
optional. With multiple reports, specify the file explicitly. Inspect reads
the sample and reproduces earlier legacy measurements without making a model call or
writing records. The research command replays tool-driven experiments. Model-check
uses only a synthetic JSON response fixture; it does not test live research quality. Use --repo PATH when running from a separate unpacked copy.
No web app, server component, or access key is installed.

Context precedence is --context, TRADEHLT_CONTEXT, then the first existing
file in the repository root named CONTEXT.md, DEFAULT_CONTEXT.md,
default_context.md, default_context.txt or CONTEXT.txt. Finally the bundled
tradehlt_research/CONTEXT.md applies. No existing instructions are overwritten.
Use inspect to confirm the resolved path. For another name such as CLAUDE.md,
pass --context explicitly. A short research-specific file is recommended.
The whole file must fit in your model's context window along with the task.
Use --notes PATH for a short UTF-8 research checkpoint (at most 6,000
characters) including previous findings or frozen hypothesis IDs. The agent
does not walk unrelated files or read conversations from other sessions.

The adapter reads the active production JSON selected by configs/production/
ACTIVE_VERSION, using llama_gate.server_url, chat_max_tokens, chat_temperature
and chat_stop_sequences. It reads the file directly without runtime overrides.
It sends the repository's role-formatted completion payload to the configured
loopback HTTP endpoint and expects a JSON object with a content string.
No redirects, cloud fallback or full-prompt logging. --timeout sets the socket
timeout in seconds (default 120). The inference service itself may log prompts.
Keep secrets out of your context, focus and notes.

## Required discovery review

All source-reading commands require operator approval bound to the exact
canonical source path and bytes. Either pass a local reviewed JSON receipt
with --admission, e.g.:

```json
{
  "schema_version": 1,
  "dataset_id": "RAW-example",
  "role": "discovery",
  "path": "results/run_example/XAUUSD_trades.csv",
  "sha256": "<replace with exact SHA-256 of the reviewed trade export>",
  "reviewed_by": "<reviewer>",
  "review_note": "<record source ID, prior use, date scope and protected-window exclusions>"
}
```

Or omit --admission and maintain the operator-controlled
`results/local_research/discovery-admissions.json` allowlist:

```json
{
  "version": 1,
  "datasets": [{
    "path": "results/run_example/XAUUSD_trades.csv",
    "dataset_id": "RAW-example",
    "classification": "discovery",
    "sha256": "<exact reviewed digest>",
    "kind": "csv"
  }]
}
```

Use kind `account_backtest` for canonical report.json. Both forms accept
absolute or repository-relative canonical paths. The registry refuses duplicate
dataset IDs and paths. Neither form is generated by the model; the CLI
checks approval again before freezing and publishing measurements.

Calculate the file digest with Python, PowerShell Get-FileHash, or sha256sum.
A reviewer must reconcile the actual source/date window against the project's
protected-data records. A hash binds bytes and an operator attestation; it
does not independently certify the data is safe to reuse. The receipt is
never inferred from the filename or generated by the LLM. Reports must also
contain the canonical `validation=EXPLORATORY_NOT_HOLDOUT` marker, consistent
with account_backtest. Unattended runs should use only these reviewed files.
Existing V1 pending plans without a receipt require manual review; the new
CLI refuses to silently attach a new receipt to their frozen history.

## V2 research, memory and tool calls

Use the `research` command above. Provide exported scheduler checkpoints or
the current Trad evidence register using repeatable `--memory PATH`; `--notes`
also adds a memory file. They remain local and are never committed by this
agent. This is explicit file-based retrieval; the local program does not
have direct access to ChatGPT Library, conversations or scheduler service.
Text files are read once per invocation. Every excerpt carries SHA-256,
filename, line, character offset and historical/unverified status.
This bounded memory corpus now uses scikit-learn TF-IDF (unigrams and
bigrams) and cosine similarity. No external messages or market files are
automatically retrieved. The selected documents must be reviewed for
discovery-only scope by the operator; retrieval scores measure lexical
relevance, not factual truth or causal validity.

The model can inspect the sample (group counts only), search relevant notes,
read previous verified measurements, and propose or stop. A strict JSON
envelope dispatches only those tools. Pydantic validates strict data types,
required fields and forbidden extras, and generates JSON Schemas for the
model's available tool arguments. Duplicate keys/non-finite JSON values
are rejected before validation. Dynamic checks for observed groups,
approved features, previous experiments and retrieved IDs remain mandatory.
No model-authored code is executed. Schema validation guarantees that only
valid structures are accepted, not that the model always emits one or that
its reasoning is correct. No decoder-level schema enforcement is claimed.
The model selects group fields and labels, can choose a second categorical
field as a stratum, and declares direction, mechanism, confounder and any
retrieved evidence IDs. Within each common stratum the evaluator compares
mean recorded net R, leaves small strata visible, and takes the equal-weight
mean of included differences. This is descriptive, not causal; no new
trading metric, significance gate, strategy, or return forecast is created.

A V2 plan freezes before returns are measured and records retrieved evidence,
prompt hashes, discovery receipt and tool calls. The result contains actual
deterministic measurements plus separately labelled unverified LLM commentary
and a next question. If reflection fails, the measurement is still saved.
The default is seven planning tool turns plus one reflection; --max-steps
allows 1–12. A malformed call gets a bounded retry within this budget. A
stop or exhausted budget ends the invocation. Replay checks previous plans
and measurements; reverse-order and V1 repeats are rejected. V3 CLI results live under
results/local_research/reviewed-v3/<dataset_id>/<source SHA-256>/v2.
The path change separates newly path-reviewed records from old hash-only
records. Existing histories are not auto-migrated or deduplicated against
this new namespace; reference them with --memory and manually review earlier
comparisons before beginning. Within the new history, the legacy CLI refuses
to create more V1 runs once tool-driven plans exist.
The agent does not automatically open a different dataset or transfer a
hypothesis to unseen data. The operator controls source and review. A small
local model may need a short context and concise memory files.

## Framework-backed retrieval evaluation (0.4)

Inspect retrieval before connecting it to experiments:

    python -m tradehlt_research memory-search --memory Trad-Evidence-Register.md --focus "volatility compression" --top-k 3

Use labeled queries to compare the earlier word-overlap algorithm and
scikit-learn retrieval on the same reviewed memory corpus. Gold labels refer
to the exact source hash and one-based line, not an LLM's opinion.

```json
{
  "version": 1,
  "cases": [
    {
      "query": "Which study investigated volatility compression?",
      "relevant": [{"sha256": "<reviewed memory file SHA-256>", "line": 42}]
    }
  ]
}
```

    python -m tradehlt_research retrieval-eval --memory Trad-Evidence-Register.md --benchmark labeled-retrieval.json --top-k 5

Reports include mean recall, mean reciprocal rank, and exact hit IDs per
case. These commands do not read trade exports, call the model or write
research records. Benchmark labels must be supplied independently of
retrieval results. The test suite includes only synthetic gold labels; no
improvement on the real research corpus is established here.

Each newly frozen plan records the Pydantic version, generated tool schema
hash, retrieval library version and backend. Older plans remain replayable
with their original deterministic measurements. The repository's broader
truth-tier BM25/DuckDB index and persistent Chroma collection are not opened
by this agent: its source scope is intentionally restricted to the chosen
memory files. Ragas and hosted observability frameworks are not required
dependencies of this step. LangGraph orchestration is described below.

## Semantic and hybrid RAG (0.5, the default since 0.11)

The same Sentence Transformers and ChromaDB library choices used in the
main repository are supported in an isolated, in-memory adapter. Unlike
the repo-wide persistent index, it cannot automatically download a model,
scan the repository, or reuse a shared vector collection.

Save the embedding model once (about 90 MB) at the default location:

    python -c "from sentence_transformers import SentenceTransformer as S; S('all-MiniLM-L6-v2').save('data/models/local-minilm')"

Without it, commands that read memory files stop and print this line. To use
another folder, set `TRADEHLT_EMBEDDING_MODEL` or pass `--embedding-model`: a trusted, self-contained Sentence Transformers model directory
(for example, a previously saved all-MiniLM-L6-v2 model containing
`modules.json`, configuration, tokenizer and weights). A remote model ID
is not accepted. The folder must not contain symlinks. The model loads on
CPU with local-files-only and remote-code-disabled settings; the agent
records a SHA-256 fingerprint over its filenames and file contents.
No cloud endpoint is used. Chroma receives only chunk IDs and vectors in a
unique ephemeral collection, with its telemetry setting disabled. Source
text, review labels and evidence identities remain in the selected memory
snapshot; the collection is deleted at command exit.

    python -m tradehlt_research memory-search --memory Trad-Evidence-Register.md --focus "volatility contraction" --retrieval semantic --embedding-model "data/models/local-minilm" --top-k 3
    python -m tradehlt_research memory-search --memory Trad-Evidence-Register.md --focus "volatility contraction" --retrieval hybrid --embedding-model "data/models/local-minilm" --top-k 3
    python -m tradehlt_research retrieval-eval --memory Trad-Evidence-Register.md --benchmark labeled-retrieval.json --retrieval hybrid --embedding-model "data/models/local-minilm" --top-k 5

With a semantic/hybrid configuration, retrieval-eval reports all four
methods on the same questions and snapshot: legacy overlap, TF-IDF,
Sentence Transformers/Chroma cosine retrieval, and equal-weight reciprocal
rank fusion (fixed rank constant 60 and candidate depth 20 per method).
The requested top-k controls the final output size. There is no automatic
fallback when the dense dependencies/model are missing or a dense query
fails. Hybrid is the default by owner decision (2026-12-23), not because a
benchmark showed it to be better. Semantic candidates use a nearest-neighbor search and
may be irrelevant; their scores do not establish truth or financial edge.

Add independently labeled unanswerable queries with `"relevant": []` to
measure no-answer abstention separately from recall/MRR on answerable
queries. The evaluator does not tune thresholds or choose a winner.
On each new experiment plan, the retrieval backend and local model
fingerprint are recorded.

Discovery research uses the same default. The usual operator admission and feature
review rules are unchanged.

The integration suite contains synthetic adapter-contract fixtures and
real-library round trips (including a locally constructed BoW
model requiring no pretrained download). Set
`TRADEHLT_TEST_EMBEDDING_MODEL` to a trusted saved model directory for the
additional actual-model smoke. A passing fixture is not evidence of real
semantic improvement; measure that with independent labels.

## LangGraph orchestration (0.6, always on since 0.11)

Every reviewed discovery research command runs as a graph:

    python -m tradehlt_research research --source results/run_example/XAUUSD_trades.csv --admission discovery-review.json --memory Trad-Evidence-Register.md --focus "Review prior findings"

The plain-Python driver was removed in 0.11; plans it froze can still be
resumed. The directed workflow is:

```text
prepare (verify source/review, replay history)
  ├─ existing frozen plan ────────────────────────┐
  └─ model → dispatch ── validated proposal → freeze
       ↑       │                                   │
       └─ tool reply / invalid response            │
               └─ stop / bounded step limit → END  │
                                                  ▼
                                     measure → reflect → publish → END
```

Dispatch checks Pydantic schemas and the existing domain tool allowlist.
Only a validated proposal reaches the immutable freeze node. The same
deterministic measurement functions, source and manifest checks and
write-once result publication remain authoritative. The model step budget
is unchanged (default seven, range 1–12); the graph has an additional finite
recursion limit. A publication race fails immediately instead of retrying
another model proposal. A missing LangGraph installation fails before data
access.

LangGraph uses an **in-memory** checkpointer with a fresh thread ID for each
invocation. Its checkpoints are not a restartable persistent database.
Durable recovery still uses the existing frozen plan and result ledger; a
restart after freeze skips a fresh proposal, even when changing drivers.
An interruption before freeze starts planning anew. No arbitrary graph
checkpoint is accepted as approval to execute or publish an experiment.
Hosted LangSmith tracing is disabled within the graph invocation. No chat
interface, external API or remote checkpoint service is introduced.

New frozen plans record the orchestration backend, its version and recovery
method. Results also record the driver that actually published them. The test
suite runs the real graph.

## V3 dynamic feature experiments

The LLM decides what recorded feature to investigate, which of two
supported experiment designs to use, whether to control for an existing
category, what direction it predicts, and the next validation question.
It cannot supply code, indicators, thresholds, or arbitrary dataset paths.

For a reviewed export containing a decision-time numeric field such as
`atr`, create a separate operator-reviewed feature manifest:

```json
{
  "version": 1,
  "source_sha256": "<exact reviewed source digest>",
  "clock": "UTC",
  "features": [{
    "column": "atr",
    "available_at": "decision_time",
    "source_note": "Record how this value was computed and its availability verified."
  }]
}
```

    python -m tradehlt_research research --source results/run_example/XAUUSD_trades.csv --admission discovery-review.json --features reviewed-features.json --memory Trad-Evidence-Register.md --focus "Which recorded decision-time fields warrant further research?"

The operator must verify data lineage and availability, including that a
feature uses no post-decision information. The manifest is an attestation,
not a proof against leakage. Review 1–32 numeric columns. Values may be flat
CSV/JSON fields or entries in a JSON trade's features object. The source
must meet the existing trade schema, including at least one categorical
group field. Missing values are counted, not invented. Naive opened_at
timestamps are treated as UTC only under the manifest's clock attestation.

| Tool / design | Deterministic behavior |
| --- | --- |
| inspect_features | Reviewed names, count, missing, distinct values, timestamp coverage; no returns |
| rank_correlation | Spearman association with recorded net R, tie-adjusted ranks |
| median_contrast | Fixed discovery median; compare mean net R above versus at/below median |
| optional control | Compute estimates within observed categories; equal-weight included estimates |
| chronological descriptions | Earlier/later unique-timestamp halves of this same discovery file |

The model receives the measurement only after a frozen plan exists. The
manifest SHA-256 and exact reviewed feature declaration are bound to the plan.
Use the same manifest for replay; changing the predicted sign cannot repeat
the same feature/design/control. The minimum count is a descriptive floor
(rank: at least three rows and --min-group; contrast: --min-group per side).
Temporal halves reuse the discovery median, and may lack timestamp coverage;
they are not out-of-sample validation. No significance tests or causal claims.
The agent only proposes an independent validation question; it never opens
protected data. Real exports without recorded numeric features remain
limited to the existing categorical tools.

## What legacy run investigates

One cycle picks a falsifiable comparison of the mean recorded pnl_rr_net
(net R, before tax) between two observed directions, sessions or weekdays.
The model receives counts, the research question, optional notes, and the
last five comparisons for this exact file. It supplies a predicted direction,
a possible mechanism and a confounder. It sees no individual trade rows or
new subgroup returns. There is no execution of model-supplied code. The
contract rejects unexpected fields and invalid choices, retries malformed
JSON once and stops on repeated failure.

The comparison menu contains up to 20 untested pairs per step. Groups meeting
--min-group (default 30 per side) are offered first. Smaller groups can still
be measured but are marked insufficient_sample. This is a descriptive screen,
not a sample-size justification. All outcomes are exploratory. Repeated
comparisons on the same trades can reflect sampling noise or selection bias.
Direction matches cannot establish a cause, profitable rule or independent
validation. No new strategy backtests, optimization, holdout launches,
live orders, configuration writes or model promotion are performed.

CSV input needs unique trade_id, one instrument, finite pnl_rr_net, and
at least one of direction, session, day_of_week with 2–16 distinct complete
labels. TradeHlt weekday codes run from 0 (Monday) through 6 (Sunday).
Use only trusted historical discovery CSVs. A flat export cannot prove
its provenance or distinguish a holdout. JSON reports must specify
selection.method=account_backtest, status=COMPLETED, a 64-character hex
execution_id, selection.instrument, statistics.trades and matching trades.
Marked unmeasured carry, duplicate IDs, empty samples, holdout reports,
and incomplete reports stop the run. No source file is edited.

## Repeating and resuming

The default is one cycle. Set --cycles N for a bounded sequence, or have an
existing local scheduler invoke the same run command with absolute paths.
No schedule is installed or changed. One valid plan is published before any
new subgroup measurement. The result records the plan hash. Records live in

    results/local_research/reviewed-v3/<dataset_id>/<source SHA-256>/000001.plan.json
    results/local_research/reviewed-v3/<dataset_id>/<source SHA-256>/000001.result.json

The implementation uses a local filesystem with hard-link support, such as
NTFS or ext4. One writer wins if two workers race to publish the same step.
Rerun after interruption to finish a pending plan with its original prediction
and minimum count. Completed measurements are recomputed when history loads.
Concurrent workers can waste model calls, so prefer non-overlapping runs.
Exhaustion is normal. A completed pair is excluded even when a new prompt
or minimum is supplied. Different bytes create a separate history, including
re-exported copies. Use --notes for relevant learning from other files.
Keep plans and results private. They contain focus text and model reasoning.
Hashes support replay checks, not protection from a writer replacing all files.

## Verification scope

The offline tests exercise V1–V3 and the framework-backed contracts and
retrieval evaluator, including reviewed feature admission,
rank and median measurements, manifest tampering, approval revocation and
chronological summaries, as well as including synthetic confounding, evidence retrieval, malformed tool calls, discovery receipt checks, replay, and local HTTP protocol via a
temporary test server, invalid input, output rejection, resumption and replay.
The active config was read successfully from a selected-file checkout.
1,000 synthetic group comparisons agreed with the extracted TradeHlt
backtest_lab_api._group_stats to its four-decimal reporting precision.
The feature branch contains the isolated extension. The scheduler and production settings were left unchanged. V1 impact-class checks passed in a separate checkout; baseline repository-wide failures were also reproduced. V3 targeted tests do not certify the repository-wide completion gate. The live model and real reviewed datasets remain unverified. Treat this as a local extension pending integration checks.

### V7 — Offline AI evaluation (Ragas + DeepEval)

This is an explicit, read-only evaluation workflow, separate from research cycles,
the earlier retrieval benchmark, and financial validation. The package
pins Ragas 0.4.4 and DeepEval 4.2.4; run in a dedicated environment/process.

```bash
python -m tradehlt_research eval-export --plan path/to/000001.plan.json \
  --result path/to/000001.result.json > candidate.json
# Independently review the question, evidence, and intended tool sequence.
# Replace reference_context_ids and expected_tools (null) with reviewed arrays.
python -m tradehlt_research ai-eval --benchmark reviewed-benchmark.json
# Optional: use the existing loopback llama_gate for judge-based metrics.
python -m tradehlt_research ai-eval --benchmark reviewed-benchmark.json --judge-local
```

An example **synthetic** reviewed benchmark (IDs and expected calls must be
independently labeled for real records):

```json
{
  "version": 1,
  "cases": [{
    "id": "synthetic-1",
    "input": "Locate the reviewed finding",
    "retrieved_context_ids": ["M-example-1", "M-example-2"],
    "reference_context_ids": ["M-example-1"],
    "tools_called": [{"name":"search_research","args":{"query":"finding","limit":2}}],
    "expected_tools": [{"name":"search_research","args":{"query":"finding","limit":2}}],
    "invalid_tool_turns": 0,
    "actual_output": "The recorded sample was descriptive.",
    "grounding_context": ["The recorded sample was descriptive."],
    "reference_contexts": []
  }]
}
```

| Metric | Implementation | What it checks |
|---|---|---|
| ID context precision / recall | Ragas ID-based metrics | Retrieved evidence IDs versus independently reviewed IDs; no LLM |
| Tool exact match | DeepEval ToolCorrectnessMetric | Exact accepted tool sequence, names and input parameters; no LLM |
| Invalid tool turns | Recorded rejected turns | Schema/tool rejections tracked separately from accepted calls |
| Reflection faithfulness | DeepEval FaithfulnessMetric | Optional local judge checks interpretation against supplied discovery context; ambiguous claims penalized |
| Reference context agreement | DeepEval HallucinationMetric (pinned release) | Optional local judge checks agreement with independently supplied reference contexts; higher is better in this pinned release |

Export accepts matching V2/V3 discovery plan/result records and records their SHA-256
digests. This verifies the link between the records, not authenticity or independently
replayed measurement. The retrieval scope covers only logged `search_research` replies,
**not** initial memory prefetch or history context. For a full retrieval benchmark use
`retrieval-eval` against reviewed memory. Export evaluates only the reflection's
interpretation, not its limitation or future question. Review the input, contexts and
observations before scoring; don't copy retrieved IDs or executed tools into the gold
labels just to make scores high. Empty labels mean the reviewer expects no evidence or
tools; missing labels are errors. No retrieved IDs means precision is undefined; no
gold IDs means recall is undefined. Empty gold cases report context abstention
separately. Aggregate scores include only scored cases and report their denominators.

The default evaluator does not call a model; optional judging uses the existing
loopback HTTP adapter, in-memory temperature zero override, at most 12 judge calls
per case, and no external model fallback. Ragas and DeepEval telemetry opt-outs,
Confident trace sample rate zero, and disabled LangSmith tracing are set before
framework import in the dedicated CLI process. No hosted evaluation or trace upload
is requested. Use an egress-restricted runtime for additional assurance. A judge
failure, unsupported schema output, missing claims or incomplete verdict coverage
produces an unavailable metric, not a pass. The same local model may be biased toward
its own output; none of these scores guarantees truth, a causal effect, a trading
edge, or independent holdout validation. No research records are modified. Some
unit tests exercise the adapter contracts with fixtures; others run the real metrics.

### V8 — Local observability (OpenTelemetry + MLflow, always on since 0.11)

Every **research**, **ai-eval**, **retrieval-eval** and **h4-week** run is recorded;
`--observe` is still accepted and does nothing. Use the existing reviewed discovery arguments for research:

```bash
python -m tradehlt_research research --source path/to/discovery.csv \
  --admission path/to/review.json
python -m tradehlt_research ai-eval --benchmark reviewed-benchmark.json
python -m tradehlt_research retrieval-eval --memory path/to/reviewed-notes.md \
  --benchmark labeled-retrieval.json
```

OpenTelemetry uses a private SDK tracer provider, a simple processor and an in-memory
exporter. No global provider or remote OTLP collector is configured. Each observed
research cycle produces one root span and child spans for the seven workflow stages;
LLM proposal/reflection calls and memory searches have separate timed child spans.
Evaluations trace evaluation
execution and optional local-judge calls; memory-index construction and the individual
retrieval benchmark rankings are not instrumented. Rejected tool turns and unavailable
reflections are visible as handled failures; exception messages and stack traces are
not exported. Elapsed time is observed, but token usage and model cost are not invented.

MLflow records one run per observed cycle/evaluation. Allowlisted metadata includes
configuration and benchmark/plan hashes when available, selected retrieval/orchestration
options, durations, counts, error spans, and evaluated metric values/counts. Unscored
metrics are omitted, not replaced with zero. The current invocation's model configuration
hash is not necessarily the original frozen plan's model configuration on resume.
Neither integration receives raw prompts, responses, memory excerpts, trades, P&L,
rejected arguments or exception messages. No model artifacts or research records are
uploaded or copied to MLflow.

The repository's file-backed design is preserved: the MLflow store is a
local filesystem store, explicitly selected via a file URI (no server or database).
The modern MLflow file store is in maintenance mode, so the CLI sets
`MLFLOW_ALLOW_FILE_STORE=true` along with telemetry opt-out flags before import.
This is a deliberate compatibility choice rather than a production tracking backend.
The root is fixed beneath the selected checkout:

- `results/local_research_observability/mlruns/`: MLflow run/experiment records.
- `results/local_research_observability/traces/<run-id>.json`: complete local SDK spans,
  linked to the MLflow run by trace ID.
- `results/local_research_observability/artifacts/`: reserved local MLflow artifact location;
  the extension does not log artifacts.

The CLI output reports the run ID, trace ID, trace path and counters. If tracking
cannot start, no research/evaluation operation is invoked. If persistence fails after
the operation, the result reports observability unavailable and stops further observed
cycles; never retry a committed measurement automatically. A failed operation keeps
its original error and an attempted failed-run record. Immutable plans and results
remain the research authorities. This extension does not modify production settings,
financial calculations, data admission, or scheduling. Use an egress-restricted
runtime for additional assurance.

### V9 — Local research monitor

Open the read-only dashboard in your browser:

```bash
python -m tradehlt_research monitor
# Open http://127.0.0.1:8765
```

In another terminal, use the existing reviewed commands to record
research or evaluation runs. The monitor refreshes every three seconds while
enabled. Choose a run using the run selector or the recent runs table. The new
monitor has five views:

- **Overview:** observed latency, model calls, retrieval hits, errors and recent runs.
- **Execution trace:** OpenTelemetry span waterfall, status, duration and tool metadata.
- **Framework responses:** hash-linked, reviewed discovery records show the accepted
  Pydantic-validated proposal, recorded tool calls/results/rejections, cited evidence,
  unverified model reflection and deterministic measurement. They do not claim
  independent replay, factual accuracy or the raw model completion.
- **Evaluation:** Ragas and DeepEval (or retrieval-comparison) aggregates, scored
  denominators and per-case status/score metadata. Unavailable scores remain unavailable.
- **Framework inventory:** actual installed package versions, not a health or accuracy test.

New observed runs expose throttled, atomic progress snapshots and immutable final
monitor summaries in `results/local_research_observability/progress/` and
`summaries/`. Progress shows completed spans, not streaming model tokens. A run
without a final summary that has not updated for two minutes is marked stale, not
failed. The final trace and summary are preferred over progress. The UI reads these
derived metadata files; the existing research ledger remains authoritative. MLflow
continues to store its own run metadata. Older V8 trace-only runs can display
observable trace metrics, but do not have the new response links or per-case reports.
Use a newly observed run for full functionality.

For a clearly labeled **synthetic preview** without running any framework:

```bash
python -m tradehlt_research monitor --monitor-demo
```

The demo stays entirely in memory and never creates research or tracking files;
the inventory still reflects the actual Python environment. No additional UI library
is required. It is a local-only browser service on IPv4 loopback, with exact GET-only
record routes, host/origin checks, a restrictive content security policy, bounded
record scans and no arbitrary filesystem browsing. It cannot invoke an LLM, execute
a tool, launch a trade, or modify a plan. It displays reviewed discovery-record
contents locally when a plan hash, dataset identity, admission markers and linked
result match; this is not an authenticity certification. Keep the monitor private.
No raw prompt or rejected model payload is recovered from telemetry; displayed
tool responses are the accepted/rejected records already in the reviewed ledger.
A local monitor is not designed as a multi-user or internet-exposed service.

Run the monitor tests with
`python -m unittest tradehlt_research.test_monitor -v`. The optional browser smoke
test needs Playwright and an actual Chromium executable; set
`TRADEHLT_BROWSER_EXECUTABLE` to a local executable if necessary.
