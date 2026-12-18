# Local TradeHlt research loop

This is an additive Python 3.10+ extension for TradeHlt, checked against selected
files from semanticos_impl at 9b297c32bfc5b740a9e79cc77afee64c5db6c9f9.
It has no third-party dependencies. Extract the archive into your TradeHlt
checkout so the tradehlt_research directory sits next to src and configs.
The included impact manifest records the intended scope. It does not certify
full repository integration. No earlier assistant patch is required.

## Try it

Run these from the checkout root. The demo uses invented trades and a scripted
proposal in a temporary directory. It neither needs a running model nor saves
anything to your research history.

    python -m tradehlt_research demo
    python -m unittest tradehlt_research.test_loop -v

## Use your model

Start the existing local BitNet inference service. Use an already-explored
backtest trade file, or a completed account_backtest discovery report. Replace
the example paths with your files. Relative arguments use the current directory.

    python -m tradehlt_research inspect --source "results/run_example/XAUUSD_trades.csv"
    python -m tradehlt_research run --source "results/run_example/XAUUSD_trades.csv" --context "my-context.md" --focus "Which differences might be explained by session composition?" --cycles 2

With exactly one results/research_execution/*/report.json present, --source is
optional. With multiple reports, specify the file explicitly. Inspect reads
the sample and reproduces earlier measurements without making a model call or
writing records. Use --repo PATH when running from a separate unpacked copy.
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

## What it investigates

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

    results/local_research/<source SHA-256>/000001.plan.json
    results/local_research/<source SHA-256>/000001.result.json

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

The offline tests exercise synthetic CSV and JSON, local HTTP protocol via a
temporary test server, invalid input, output rejection, resumption and replay.
The active config was read successfully from a selected-file checkout.
1,000 synthetic group comparisons agreed with the extracted TradeHlt
backtest_lab_api._group_stats to its four-decimal reporting precision.
The existing GitHub branch, scheduler and production settings were left
unchanged. Full checkout validation, the live model and user datasets remain
unverified. The construction impact check passed. The completion check is
blocked in the partial checkout, which lacks the repository test suite and
pytest. Treat this as a local extension pending integration checks.
