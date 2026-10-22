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
