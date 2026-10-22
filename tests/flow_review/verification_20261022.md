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
