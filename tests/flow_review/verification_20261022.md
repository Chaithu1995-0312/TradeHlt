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
