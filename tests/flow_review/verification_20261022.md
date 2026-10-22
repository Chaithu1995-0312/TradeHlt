# EPIC-86 verification — 2026-10-22

CURRENT_TASK: FR-009 fallback, FR-006 strict spread contract, and review-suite verification.

## Commits

- Step A: a06254cc — `FR-009: mark contract-only`.
- Step B: 846cc7d7 — `EPIC-86 FR-006: strict spread_pct + caller test`.
- Step C: this verification record; no production source or config changes.

## Step A — BLOCKED

Exact preflight (PowerShell, from C:\Tradelatest-wt-fr86-codex):

```powershell
$env:PYTHONPATH='C:\Tradelatest-wt-fr86-codex\src'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -c "from pathlib import Path; p=Path('D:/Tradelatest/data/mt5/XAUUSD_M15.csv'); print('CORPUS',p,'ROWS',sum(1 for _ in p.open(encoding='utf-8-sig'))-1,flush=True); from data_ingestion.corpus_store import load; c=load(str(p),'XAUUSD',sequence_check=False); print('ADMITTED',c.path,c.n_rows)"
```

Output, exit 1:

```text
CORPUS D:\Tradelatest\data\mt5\XAUUSD_M15.csv ROWS 47275
data_ingestion.dataset_registry.DatasetAdmissionError: XAUUSD_MT5_TVWINDOW_20260706_20260807: canonical_artifact.path missing on disk: data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv
```

The refusal occurs at dataset_registry.py:138, reached from corpus_store.py:730.
No admission bypass, data copy, registry edit, or replay is claimed. The old FR-009
test is retained with its first docstring line changed to `CONTRACT-ONLY, NOT FLIPPABLE`.

## Commands and results

All pytest commands below use the two environment assignments above and the exact
interpreter `D:\Tradelatest\venv\Scripts\python.exe`. They ran with access to pytest
temporary directories after the read-only sandbox refused temporary-directory setup.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006.py -q --runxfail
```

Output: `Failed: DID NOT RAISE KeyError`; `1 failed in 1.78s`; exit 1.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006.py tests/flow_review/test_fr_006b.py -q --runxfail --fr006-temp-patch -rs
```

Output: `1 passed, 1 skipped in 2.10s`; exit 0. The skip contains the exact admission
error above. The fixture copies only S6 and backtest_v2 into pytest tmp_path, runs
`git apply` there, and imports the copied S6. Production files are never patched.
An initial temporary-module import cycle was corrected before this successful run.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx
```

Output: `1 skipped, 5 xfailed in 4.44s`; exit 0. Xfail reasons: FR-001, FR-002,
FR-005, FR-006, FR-009. FR-006b is BLOCKED/skipped, not an xfail defect reproduction.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx --runxfail
```

Output: `5 failed, 1 skipped in 3.66s`; exit 1. Failures: FR-001 BUY vs NO_TRADE;
FR-002 NO_TRADE vs BUY; FR-005 score 1.0; FR-006 missing KeyError;
FR-009 20816.0 vs 8.0 (contract-only).

```powershell
git diff --exit-code 75ef95ed HEAD -- src configs
Get-ChildItem -LiteralPath flow_review/patches -Filter '*.diff' | ForEach-Object { git apply --check -- $_.FullName; Write-Output "$($_.Name) EXIT=$LASTEXITCODE" }
```

Output: source/config diff exit 0; FR-001.diff, FR-002.diff, FR-005.diff,
FR-006.diff, FR-009.diff each exit 0. These are individual applicability checks,
not evidence of combined patch execution.

`Get-FileHash -LiteralPath tests/flow_review/fr009.audit.jsonl -Algorithm SHA256`
before and after the full suite returned the same hash:
`5F9CC64FB440CA6D8F4A761AFBA94123BA33C64ACEF959F92098744100E4F7C0`.
`git status --porcelain` after verification showed only that pre-existing untracked
audit file. A fixture redirects its legacy write destination into pytest tmp_path.

## Per-row results

Nodeids below are prefixed with `tests/flow_review/`.

| FR-id | Nodeid | BASE / --runxfail | Temporary patch | Verdict |
|---|---|---|---|---|
| FR-001 | test_fr_001.py::test_producer_upper_tercile_matches_legacy_trend_veto | XFAIL / FAIL | UNVERIFIED | Retained accepted contract |
| FR-002 | test_fr_002.py::test_grid_uses_swing_prices_with_canonical_flags | XFAIL / FAIL | UNVERIFIED | BASE reproduces |
| FR-005 | test_fr_005.py::test_tiny_macd_z_does_not_saturate_raw_floor | XFAIL / FAIL | UNVERIFIED | BASE reproduces |
| FR-006 | test_fr_006.py::test_missing_spread_refuses_bar | XFAIL / FAIL | PASS with --runxfail | Strict KeyError test flips |
| FR-006b | test_fr_006b.py::test_backtest_caller_supplies_spread_pct | SKIP / SKIP | SKIP | BLOCKED: corpus admission |
| FR-009 | test_fr_009.py::test_backtest_atr_dict_preserves_price_atr | XFAIL / FAIL | UNVERIFIED | CONTRACT-ONLY, NOT FLIPPABLE |

## Patch and unit check

FR-006.diff now proposes `float(features["spread_pct"])` in S6 and
`_feat_dict["spread_pct"] = self.cfg.simulated_spread_pct` next to `close` in the caller.
The chosen missing-input exception is KeyError. strict_config.py:38 declares
ConfigKeyMissingError as a KeyError subclass; this feature input uses a direct strict read.
Other proposed patches remain unchanged.

The BacktestConfig declaration (backtest_v2.py:231) is a float; :452 loads the
configuration value directly. At :3458 the runner computes
`spread_half = candle.close * self.cfg.simulated_spread_pct / 2`, so the knob is a
FRACTION of price, not percentage points. Active config :600 sets 0.0002 (0.02%).
S6 reads max_spread_pct at s06_scalping.py:110 and compares directly at :119;
active config :899 sets 0.0003 (0.03% when interpreted as a fraction).
The proposed caller supplies the fraction unchanged, with no factor-of-100 mismatch
in that wiring. S6 does not independently declare its threshold unit in code; its
intended fractional interpretation is inferred from the contract and active value.

## UNVERIFIED / BLOCKED

- FR-009 real replay and patch flippability: BLOCKED by the exact registry error above.
- FR-006b caller behavior, before and after patch: BLOCKED by the same error.
- Shared bounded runner code after admission: UNVERIFIED. It requests rows
  [8624:10624], wraps original compute, and refuses runtime writes outside tmp_path.
- Temporary patch results for FR-001/002/005/009: UNVERIFIED in this session.
- No BUILD_IMPACT_MANIFEST / validate-completion result is claimed.
- `D:\Tradelatest\venv\Scripts\python.exe -B scripts/governance/construction_protocol.py check`
  returned exit 1, `CONSTRUCTION FLOOR: RED`. A diagnostic rerun of its child command
  captured `FileNotFoundError: [Errno 2] No usable temporary directory found` from
  pytest FD capture in the read-only sandbox; this is not a completed governance floor.

## 2026-10-22 continuation — corpus admitted; required model missing

This section appends new evidence; the preceding record is preserved.
Starting checkout: `lane/fr86-codex`, `b3b30117d3cb866945b3311345aae63e421f8196`.
Preflight `git status --porcelain` showed only the pre-existing untracked
`tests/flow_review/fr009.audit.jsonl`.

### CURRENT_TASK / implementation

- Step A retry committed as `7aef0b7e`: real replay worker and shared fixture;
  the original FR-009 file and `CONTRACT-ONLY, NOT FLIPPABLE` label remain unchanged.
- Step B retry committed as `687f050b`: FR-006b consumes the shared worker's captured
  payload and distinguishes blocked dependencies from defect evidence.
- Step C includes this appended record and makes empty/malformed captures raise
  RuntimeError at setup, so they cannot be mistaken for expected assertion failures.
- Changed files in this continuation: conftest.py, replay_probe.py,
  test_fr_006b.py, and this verification record, all under tests/flow_review/.
  No proposed patch was changed in this continuation.

### Bounded real-run attempt and exact blocker

The worker requests `data/mt5/XAUUSD_M15.csv` relative to this worktree. Actual output:

```text
CORPUS requested=data/mt5/XAUUSD_M15.csv admitted=C:\Tradelatest-wt-fr86-codex\data\mt5\XAUUSD_M15.csv rows=47275
SLICE start=8624 limit=4000; real loader iterator; full admitted feature frame
```

The old corpus-admission blocker is resolved. No separate gap-check result is
claimed in this continuation; the worker uses the same identity-only admission
level as BacktestRunner/CandleLoader (`sequence_check=False`).

Source check: `BacktestRunner.run` accepts a candle iterator at backtest_v2.py:3023
and iterates it at :3375; there is no dedicated start/limit argument in this
checkout. The harness therefore supplies
`islice(CandleLoader(...).stream(), 8624, 12624)` to the real runner, with
`total_candles=4000`, and a parent-enforced 300-second subprocess timeout.
It does not create a CSV or alter/slice the feature frame. BASE also executes a
byte-for-byte temporary copy of backtest_v2.py with no patch applied.
Copied runtime source is first on sys.path and the runtime package search path;
real dependency modules are loaded from the original src tree.

Exact diagnostic command (the temporary diagnostic node was removed after the
attempt, retaining the original contract-only test as instructed):

```powershell
$env:PYTHONPATH='C:\Tradelatest-wt-fr86-codex\src'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_009.py::test_real_backtest_atr_preserves_price_atr -q --runxfail -rA
```

Result: `1 error in 195.31s (0:03:15)`, exit 1, within the hard cap.
BacktestRunner construction, including its normal feature pipeline, completed;
`runner.run` failed at backtest_v2.py:3352 while constructing EngineRunner,
before entering the candle loop or calling the orchestrator spy:

```text
config_layer.model_resolver.ModelResolveError: artifact required but missing for feature_cluster_similarity version='v4_gaussian_runtime_2026_07' path=C:\Tradelatest-wt-fr86-codex\models\zone_registry_v4_2026_07.json
```

Call chain: backtest_v2.py:3352 -> engine_runner.py:472 ->
model_resolver.py:384 -> model_resolver.py:347. Active configuration names the
same file at configs/production/v2_htfcrt_2026_08.json:24.
`Test-Path -LiteralPath models/zone_registry_v4_2026_07.json` returned `False`.
There were no captured replay calls; no replay ATR comparison is claimed.

Subsequent attempts call the identical governed model resolver with the same
active engine_runner path before repeating the expensive feature construction.
That exact missing-artifact error is reported as BLOCKED/skipped. Other worker
errors and timeout failures remain setup errors, not xfails. The worker retains
the real compute wrapper, calls original compute, redirects runtime file writes
into pytest tmp_path, and refuses data writes, .env reads, deletion and links.
The post-model-resolution replay path remains UNVERIFIED.

### COMMANDS_RUN+OUTPUT

The two environment assignments and interpreter above apply to these commands.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006b.py -q --runxfail -rs
```

`1 skipped in 5.16s`, exit 0. Skip reason: the exact ModelResolveError above.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006.py tests/flow_review/test_fr_006b.py -q --runxfail --review-patch FR-006 -rs
```

`1 passed, 1 skipped in 3.83s`, exit 0. The two-part FR-006.diff is applied to
temporary S6/backtest source copies using git apply; the strict-read unit test
passes. FR-006b skips on the same real resolver error before capturing any calls.

Final suite after the setup-error safeguard:

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx --runxfail
```

Normal: `1 skipped, 5 xfailed in 3.74s`, exit 0.
With --runxfail: `5 failed, 1 skipped in 3.62s`, exit 1.
The five failures have the same contract assertions documented earlier;
FR-009's 20816-vs-8 output is still exclusively the old contract-only test.

```powershell
git diff --exit-code 75ef95ed HEAD -- src configs
Get-ChildItem -LiteralPath flow_review/patches -Filter '*.diff' | ForEach-Object { git apply --check -- $_.FullName; Write-Output "$($_.Name) EXIT=$LASTEXITCODE" }
```

Source/config diff: exit 0. Individual patch applicability: FR-001.diff,
FR-002.diff, FR-005.diff, FR-006.diff, FR-009.diff each exit 0.

`Get-FileHash -LiteralPath tests/flow_review/fr009.audit.jsonl -Algorithm SHA256`
again returned `5F9CC64FB440CA6D8F4A761AFBA94123BA33C64ACEF959F92098744100E4F7C0`.
The stray audit file remains untracked and unstaged.

### Per-row results

Nodeids below have prefix `tests/flow_review/`.

| FR-id | Nodeid | BASE | BASE --runxfail | Patched temp copy | Verdict |
|---|---|---|---|---|---|
| FR-001 | test_fr_001.py::test_producer_upper_tercile_matches_legacy_trend_veto | XFAIL | FAIL | UNVERIFIED | Accepted contract retained |
| FR-002 | test_fr_002.py::test_grid_uses_swing_prices_with_canonical_flags | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-005 | test_fr_005.py::test_tiny_macd_z_does_not_saturate_raw_floor | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-006 | test_fr_006.py::test_missing_spread_refuses_bar | XFAIL | FAIL | PASS with --runxfail | Strict-read unit test flips |
| FR-006b | test_fr_006b.py::test_backtest_caller_supplies_spread_pct | SKIP | SKIP | SKIP | BLOCKED: required model missing |
| FR-009 | test_fr_009.py::test_backtest_atr_dict_preserves_price_atr | XFAIL | FAIL | Not run: replay blocked | CONTRACT-ONLY, NOT FLIPPABLE |

### UNVERIFIED / BLOCKED

- FR-009 real assembly assertion and patched-copy flippability: BLOCKED by the
  missing governed model; no fabricated spy input or replacement engine gate used.
- FR-006b real caller assertion on BASE and with FR-006: BLOCKED by the same model.
- Complete bounded replay duration, number of orchestrator calls, first real-bar
  ATR values, and patched ATR tolerance: UNVERIFIED; execution stopped before replay.
- Temporary execution results for FR-001/002/005 remain UNVERIFIED this session.
- No BUILD_IMPACT_MANIFEST, validate-completion result, or governance-floor success
  is claimed in this continuation.

## 2026-10-22 continuation 3 — three empty captures; pre-call signature blocker

CURRENT_TASK: retry FR-006b first, then FR-009, then verify the review suite.
Starting HEAD: `4176a98101e13555a238aaf87146e3936d5875db`, branch lane/fr86-codex.
Initial status showed only the existing untracked tests/flow_review/fr009.audit.jsonl.

### Inputs and UNVERIFIED-PROVENANCE

The user reports that Claude copied 27 additional gitignored model artifacts from
the D: working tree without replacing tracked files. This session did not perform
that copy. These model inputs are **UNVERIFIED-PROVENANCE** relative to commit
75ef95ed: availability and content fingerprints do not establish BASE provenance.

Observed inventory: 33 tracked model paths, 60 files on disk, 27 untracked files.
The SHA-256 of the sorted `path + space + file-SHA256 + newline` manifest of those
27 files is `7ca5dd7ac32cad5f5e2d510644df2bc092b0af78e10cba34dbe283f145d298d1`.
`git diff --exit-code 75ef95ed HEAD -- src configs models` and
`git diff --exit-code HEAD -- models` both returned exit 0 before the attempts.
The previous missing-model error did not occur in the three real runs.

Attempting to read the two requested reference CSVs with:

```powershell
rg -n '2024-12-31.*16:00|14533' results/combined_route_validation_20261020/final_evidence/XAUUSD_trades.csv results/client_trade_evidence_20261020/fresh_source/XAUUSD_trades.csv
```

returned `The system cannot find the path specified. (os error 3)` for each path.
Those two reference files remain UNVERIFIED here. The independently generated
temporary replay reports below DO contain the 2024-12-31 16:00 trade.

### Real attempts, in order

```powershell
$env:PYTHONPATH='C:\Tradelatest-wt-fr86-codex\src'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006b.py -q --runxfail -rA
```

This command performed exactly the three permitted real BASE replays. Each had
a 300-second parent timeout; none timed out. The command finished with
`1 error in 641.19s (0:10:41)`, exit 1, because all captures were empty.
The corpus request was data/mt5/XAUUSD_M15.csv, admitted in this worktree,
47,275 rows. The runner used real loader iterators and its normal full feature
frame. All runtime artifacts stayed under the test's pytest tmp_path.

| Attempt | Start | Limit | End (exclusive) | Captured calls | Walked start | Walked end |
|---|---:|---:|---:|---:|---|---|
| 1 | 13400 | 1400 | 14800 | 0 | 2024-12-12 05:45:00 | 2025-01-06 13:45:00 |
| 2 | 12400 | 2400 | 14800 | 0 | 2024-11-27 04:00:00 | 2025-01-06 13:45:00 |
| 3 | 11400 | 3400 | 14800 | 0 | 2024-11-12 07:00:00 | 2025-01-06 13:45:00 |

Worker output for each attempt: `CAPTURED 0; FIRST=None`.
The final fixture error included the exact list:

```text
BLOCKED: zero real compute calls after three attempts: [{'start': 13400, 'limit': 1400, 'captured': 0}, {'start': 12400, 'limit': 2400, 'captured': 0}, {'start': 11400, 'limit': 3400, 'captured': 0}]
```

Evidence was read from each captured.json and XAUUSD_summary.json under
`C:\Users\Hi\AppData\Local\Temp\pytest-of-Hi\pytest-1954\test_backtest_caller_supplies_0\replay_<start>\`.
For all three generated reports, `distribution.best_trade.opened_at` was
2024-12-31T16:00:00. Therefore an omitted trade/date is not sufficient to explain
the empty captures in these windows. The runner did reach the dated trade.

### Exact pre-compute blocker

Source inspection found a call-contract mismatch before the compute call:

- backtest_v2.py:3851 calls `_recent_path(engine.state)` with one argument.
- crt_engine_v2.py:4211-4214 defines `recent_transition_path(state, n)` with
  mandatory n and no default.
- The orchestrator call is later at backtest_v2.py:3853. The encompassing
  `except Exception: pass` at :3857-3858 silently catches the earlier failure.
- Phase-D imports are present and succeeded in the subsequent preflight.

Exact binding check:

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -c "import inspect,logging; logging.disable(logging.CRITICAL); from config_layer.crt_engine_v2 import recent_transition_path; signature=inspect.signature(recent_transition_path); print('SIGNATURE',signature,flush=True); signature.bind(None)"
```

Output, exit 1:

```text
SIGNATURE (state: 'EngineState', n: 'int') -> 'List[CRTTransitionEvent]'
TypeError: missing a required argument: 'n'
```

This is a verified source/signature mismatch; no trace of the swallowed exception
from the three earlier runs is claimed. The harness now parses the actual copied
backtest transition-path assignment and checks its argument shape against the
real function signature when the same optional imports succeed. It changes no
arguments or producer behavior. This permits a fast, explicit BLOCKED/skip for
subsequent checks without a fourth real replay. Other setup/timeout errors remain
errors, never expected assertion failures.

The production call was not repaired, no transition-window n was invented, and
no engine/feature dictionary was fabricated to force the orchestrator spy.
FR-009 and its contract-only label remain byte-unchanged from the starting HEAD.
Its real ATR assertion and patch flippability were not established.

### Patched-copy and final suite checks

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006.py tests/flow_review/test_fr_006b.py -q --runxfail --review-patch FR-006 -rs
```

`1 passed, 1 skipped in 5.15s`, exit 0. FR-006's strict-read unit test passes;
the caller test skips before additional replay with:

```text
RuntimeError: REPLAY_PREFLIGHT_BLOCKED: backtest_v2.py:3852: recent_transition_path: missing a required argument: 'n'
```

The line is shifted by the FR-006 caller insertion in the temporary copy. No
patched-caller PASS is claimed. No FR-009 patched replay was attempted after the
three-attempt ceiling and verified pre-call blocker.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx --runxfail
```

Normal: `1 skipped, 5 xfailed in 5.94s`, exit 0.
With --runxfail: `5 failed, 1 skipped in 5.38s`, exit 1.
The skipped caller is explicitly BLOCKED at the pre-call signature check. The
FR-009 failure (20816 vs 8) remains exclusively the retained contract-only test.

`git diff --exit-code 75ef95ed HEAD -- src configs`: exit 0.
`git diff --exit-code HEAD -- src configs models`: exit 0.
`git diff --exit-code 4176a981 HEAD -- tests/flow_review/test_fr_009.py`: exit 0.
Individual `git apply --check` commands on FR-001.diff, FR-002.diff, FR-005.diff,
FR-006.diff, and FR-009.diff each returned exit 0. Proposed patches are unchanged.
The stray audit file remains untracked, with unchanged SHA-256
`5F9CC64FB440CA6D8F4A761AFBA94123BA33C64ACEF959F92098744100E4F7C0`.

### Per-row results

Nodeids have prefix `tests/flow_review/`. BASE columns are final-suite results;
the initial FR-006b three-attempt command instead ended in the setup error above.

| FR-id | Nodeid | BASE | BASE --runxfail | Patched temp copy | Verdict |
|---|---|---|---|---|---|
| FR-001 | test_fr_001.py::test_producer_upper_tercile_matches_legacy_trend_veto | XFAIL | FAIL | UNVERIFIED | Accepted contract retained |
| FR-002 | test_fr_002.py::test_grid_uses_swing_prices_with_canonical_flags | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-005 | test_fr_005.py::test_tiny_macd_z_does_not_saturate_raw_floor | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-006 | test_fr_006.py::test_missing_spread_refuses_bar | XFAIL | FAIL | PASS with --runxfail | Strict-read unit test flips |
| FR-006b | test_fr_006b.py::test_backtest_caller_supplies_spread_pct | SKIP | SKIP | SKIP | BLOCKED before compute |
| FR-009 | test_fr_009.py::test_backtest_atr_dict_preserves_price_atr | XFAIL | FAIL | Not run: BLOCKED | CONTRACT-ONLY, NOT FLIPPABLE |

### FILES_CHANGED / commits / UNVERIFIED / BLOCKED

- Fixture/worker changes: conftest.py and replay_probe.py; commit `fcf7b194`.
  Start/limit are explicit, retries are capped at three, and Windows timeout
  handling terminates only the owned process tree. Data/model writes are refused.
- This dated verification section is appended; earlier text is preserved.
- BLOCKED: real FR-006b caller assertion and real FR-009 ATR/flippability proof,
  due to the pre-compute transition-path call-contract mismatch.
- UNVERIFIED: intended transition-window n; real first-call ATR values; patched
  replay outcomes; supplied reference CSV contents; model BASE provenance.
- No BUILD_IMPACT_MANIFEST, validate-completion result, or governance-floor success
  is claimed in this continuation. No production or data/model remediation made.

## 2026-10-22 continuation 4 — FR-014 reproduced; isolated replay proofs flip

CURRENT_TASK: FR-014 unit/proposals, then reachable FR-006b/FR-009 proofs using
the explicitly authorized probe-only FR-014 isolation, then final verification.
Starting HEAD: `56fe3e81454901632c21c5fcd5dcf50140e3f0bb`, lane/fr86-codex.
The FR-014 row in D:\Tradelatest\flow_review\bugs.jsonl was read. No changes were
made to that external file, src/, configs/, data/, or models/.

### Step 1 — FR-014 unit test and two proposals

Commit: `f544e5c6` (`EPIC-86 FR-014: expose missing window and propose caller variants`).
The test uses the real EngineState() constructor, as in
tests/test_crt_adversarial_closure.py:131. It first calls the real producer with
explicit n=16 as a control, then calls recent_transition_path(state) exactly as
the current caller does, and asserts the result is a list.

Commands use PYTHONPATH=C:\Tradelatest-wt-fr86-codex\src and
PYTHONDONTWRITEBYTECODE=1 throughout this section:

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_014.py -q -rx
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_014.py -q --runxfail
```

Outputs: `1 xfailed in 3.32s`, exit 0; then `1 failed in 3.35s`, exit 1:
`TypeError: recent_transition_path() missing 1 required positional argument: 'n'`.

Two mutually exclusive proposed patches, neither applied (including to a temp copy):

- **FR-014.diff, variant (a):** explicitly passes n=16 at all four backtest call
  sites (3470, 3851, 4133, 4198). The real function's example at
  crt_engine_v2.py:4222 uses 16; the function signature remains mandatory.
- **FR-014-config.diff, variant (b), RECOMMENDED:** reads
  `backtest.transition_path_window` strictly once per run using _require_bt_cfg,
  rejects booleans/non-integers/non-positive integers, and passes the result at
  all four sites. The declaration would go in the `backtest` section of the
  active configs/production/v2_htfcrt_2026_08.json and each other supported
  production/research/replay config that drives this runner. No config was edited.
  Its explicit production value requires a decision; 16 is the documented example,
  not a restored API default. This variant keeps the behavioral window under the
  strict config authority required by CLAUDE.md section 6.5.

The literal one-argument unit test documents the legacy caller mismatch; neither
caller-only patch changes the producer API, so neither would make that literal
call valid. No FR-014 patched-test PASS is claimed. A four-site behavioral
consistency assertion was not added: the distinct lifecycle branches were not all
executed. The replay observations below cover entry and closed-trade path calls,
not all four branches.

### Step 2 — EXPLICIT TEST-ONLY FR-014 ISOLATION STUB

Commit: `a1f05a9a` (`EPIC-86: prove caller spread and ATR with explicit FR-014 isolation`).

**These replay results are conditional on a TEST-ONLY FR-014 isolation stub.**
Only replay_probe.py wraps crt_engine_v2.recent_transition_path: when n is omitted,
the wrapper supplies 16 and calls the ORIGINAL producer. This is deliberately a
test stub, not a production fix. It is present identically in BASE, FR-006-only,
and FR-009-only replay variants. The unstubbed FR-014 unit still fails on BASE.
The worker prints a warning banner and records every use of the stub and its n.
The strategy spy wraps and calls the ORIGINAL StrategyOrchestrator.compute.
No feature dictionary is hand-built, and no strategy result is substituted.

The probe logs/re-raises transition-producer and orchestrator exceptions. It also
observes exception events in the real BacktestRunner.run frame so swallowed
exceptions can be printed without changing the runtime's exception handling.

The user clarified the budget: at most two attempts per source variant, six real
replay runs total; retries only for infrastructure/setup errors or empty captures,
never to re-roll a valid assertion result. Actual use: **three physical replays,
one per source variant; zero physical retries**. Each fixed slice used start=13400,
limit=1400, the real corpus at data/mt5/XAUUSD_M15.csv, and a 300-second child-process
cap. Each captured exactly one call at 2024-12-31 16:00:00. Original compute was
called and returned in every capture. No additional empty-capture search occurred.

| Variant / attempt | Captured | spread_pct in first features | ATR price returned by helper | Same-bar engine ATR | Physical-command result |
|---|---:|---|---:|---:|---|
| BASE / 1 | 1 | absent | 11633.60785714268 | 4.431428571428504 | Infrastructure error after complete JSON, 257.85s |
| FR-006-only / 1 | 1 | 0.0002 | 11633.60785714268 | 4.431428571428504 | Caller assertion PASS, 242.50s |
| FR-009-only / 1 | 1 | absent | 4.431428542913636 | 4.431428571428504 | ATR assertion PASS, 232.82s |

All three used the same close, 2625.25, and cfg.simulated_spread_pct=0.0002
(a price fraction, as charged at backtest_v2.py:3458). The FR-009 tolerance is
rel=1e-6, abs=1e-8, allowing canonical float32 vector rounding. These are real-bar
values; the earlier contract-only 20816-vs-8 fixture is no longer the FR-009 test.
Its contract-only docstring label was removed only after both the real BASE
failure and the FR-009-only temporary-copy PASS were established.

#### Physical replay commands

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006b.py -q --runxfail -rA
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006b.py -q --runxfail --review-patch FR-006 -rA
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_009.py -q --runxfail --review-patch FR-009 -rA
```

The first command finished the real replay and wrote its complete captured.json,
then failed while printing the transition arrow on a CP1252 console:
`UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`.
Result: `1 error in 257.85s (0:04:17)`, exit 1. This did NOT mean zero captures.
Reading the already-written JSON confirmed one original call/return, missing
spread_pct, and the same-bar ATR values above. No valid result was re-rolled.
Console output was then made UTF-8-safe and reduced to numeric summaries.

The second command returned `1 passed in 242.50s (0:04:02)`, exit 0.
The third returned `1 passed in 232.82s (0:03:52)`, exit 0.
Each copied only the required runtime/strategy source files into pytest tmp_path,
applied the indicated existing patch there, and loaded those real copied modules.
The FR-006 and FR-009 proposals were tested separately, never combined.

#### Actual capture preservation and reuse (no extra physical replay)

The three actual worker payloads are preserved under
tests/flow_review/replay_records_20261022/{base,fr006,fr009}.json. Numeric feature
values come from the real captures; typed transition objects are serialized as
strings by the worker. Input fingerprints cover tracked source/config files,
all model files (including the 27 copied artifacts), corpus bytes, and the exact
temporary runtime and S6 source variant. The two successful workers verified
unchanged fingerprints before and after replay. BASE's fingerprint was attached
after recovering its completed JSON; that timing limitation is explicit in the
record, and protected-source/model checks matched the observed inputs.

All three share source/config/model fingerprint
`9ebc4abe60d02cd8bd5c11872fe1846545d1ba0e509d7ead6b97aa84202fde52`
and corpus SHA-256
`4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56`.
Runtime/S6 override hashes differ exactly by the source variant and are retained
in each record. The fingerprint does not establish BASE origin of copied models:
the 27 D: working-tree model artifacts remain **UNVERIFIED-PROVENANCE** relative
to commit 75ef95ed.

Default test execution still runs a live bounded replay. The explicit
--review-replay-record option instead reuses one of these real captures only
after validating the current source/config/model/corpus and variant hashes.
A mismatch is a setup error. This option respects the replay budget and avoids
re-running BASE merely to obtain another copy of the same asserted result.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006b.py -q --runxfail --review-replay-record tests/flow_review/replay_records_20261022/base.json -rA
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_009.py -q --runxfail --review-replay-record tests/flow_review/replay_records_20261022/base.json -rA
```

Results: `1 failed in 4.23s` (missing spread_pct), exit 1; then
`1 failed in 5.70s` (11633.60785714268 vs 4.431428571428504), exit 1.
These execute the actual test assertions on the validated real BASE capture,
not a manually constructed feature fixture or another physical replay.

### Step 3 — final verification

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx --review-replay-record tests/flow_review/replay_records_20261022/base.json
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review -q -rx --runxfail --review-replay-record tests/flow_review/replay_records_20261022/base.json
```

Normal: `7 xfailed in 3.71s`, exit 0. With --runxfail:
`7 failed in 3.76s`, exit 1. No skips. The full-suite replay rows reuse the same
validated real BASE evidence; the other unit tests, including FR-014, run normally
and do not inherit the child process's isolation stub.

```powershell
& 'D:\Tradelatest\venv\Scripts\python.exe' -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --capture=sys tests/flow_review/test_fr_006.py tests/flow_review/test_fr_006b.py -q --runxfail --review-patch FR-006 --review-replay-record tests/flow_review/replay_records_20261022/fr006.json
```

`2 passed in 3.56s`, exit 0: current S6 unit and caller tests on the independently
validated FR-006 source variant/real capture, without another physical replay.

`git diff --exit-code 75ef95ed HEAD -- src configs`: exit 0.
`git diff --exit-code HEAD -- src configs models`: exit 0.
Individual `git apply --check` on FR-001.diff, FR-002.diff, FR-005.diff,
FR-006.diff, FR-009.diff, FR-014.diff, FR-014-config.diff: all seven exit 0.
These are independent applicability checks, not combined-patch or FR-014
production-behavior verification.

The stray tests/flow_review/fr009.audit.jsonl remains untracked and unstaged,
with unchanged SHA-256
`5F9CC64FB440CA6D8F4A761AFBA94123BA33C64ACEF959F92098744100E4F7C0`.

### Per-row results

Nodeids below have prefix `tests/flow_review/`. Replay rows FR-006b/FR-009 are
explicitly conditional on the authorized FR-014 stub and use preserved real BASE
evidence for the final suite. The FR-014 unit is NOT stubbed.

| FR-id | Nodeid | BASE | BASE --runxfail | Patched temp copy | Verdict |
|---|---|---|---|---|---|
| FR-001 | test_fr_001.py::test_producer_upper_tercile_matches_legacy_trend_veto | XFAIL | FAIL | UNVERIFIED | Accepted contract retained |
| FR-002 | test_fr_002.py::test_grid_uses_swing_prices_with_canonical_flags | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-005 | test_fr_005.py::test_tiny_macd_z_does_not_saturate_raw_floor | XFAIL | FAIL | UNVERIFIED | BASE reproduces |
| FR-006 | test_fr_006.py::test_missing_spread_refuses_bar | XFAIL | FAIL | PASS | Strict-read unit flips |
| FR-006b | test_fr_006b.py::test_backtest_caller_supplies_spread_pct | XFAIL | FAIL | PASS, FR-006 only | Real caller proof flips, FR-014 isolated |
| FR-009 | test_fr_009.py::test_backtest_atr_dict_preserves_price_atr | XFAIL | FAIL | PASS, FR-009 only | Real ATR proof flips, FR-014 isolated |
| FR-014 | test_fr_014.py::test_backtest_one_argument_transition_path_returns_list | XFAIL | FAIL (TypeError) | Not applied: proposals only | Legacy call mismatch reproduced; caller variants do not alter API |

### FILES_CHANGED / UNVERIFIED / BLOCKED

- Step 1: test_fr_014.py and the two FR-014 proposal files, commit f544e5c6.
- Step 2: conftest.py, replay_probe.py, test_fr_006b.py, test_fr_009.py, and three
  actual capture records, commit a1f05a9a. The FR-009 contract-only label is removed
  because both real conditional results are established.
- Step 3: this dated append; no earlier verification text is rewritten.
- UNVERIFIED: production choice/value for transition_path_window; all-four-branch
  behavioral coverage; applied FR-014 behavior (neither proposal was applied);
  FR-001/002/005 patched execution; BASE provenance of the 27 copied model artifacts.
- BLOCKED: none for the requested isolated FR-006b/FR-009 proofs. Unmodified
  production FR-014 remains unresolved; its probe-only stub does not fix it.
- No BUILD_IMPACT_MANIFEST / validate-completion result or governance-floor success
  is claimed. Production configuration/source and data/model artifacts were not edited.
