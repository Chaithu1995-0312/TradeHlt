# STORY-85.2 / L-B — decision-chain registration audit

Status: AUDITED; awaiting L-A registration/integration. Source snapshot: BASE
`75ef95eddc62a0a2af9770d4e15b9c57789d4535`, L-B checkout. No production authority.
Registration, vector membership, executable predicate definitions and accepted
trading meaning are separate questions. A shared label is not an equality proof.

## BUILD_IMPACT_MANIFEST

The scoped audit embeds its manifest here rather than editing outside the two
owned files. It is extracted to a temporary JSON for the canonical validator.

```json impact
{
  "change_id": "EPIC-85-L-B",
  "objective": "Audit all fifteen decision-chain rows against source and registration, with bounded synthetic/real equality or counterexample evidence; no runtime change.",
  "change_classes": ["DOCUMENTATION_ONLY"],
  "affected_files": ["docs/research/decision_chain_registration_audit.md", "tests/test_decision_chain_registration_audit.py"],
  "required_checks_ack": ["tests/test_current_findings.py", "tests/test_doc_citations.py", "tests/test_topic_docs.py"],
  "unknowns": [{"blocking": false, "reason": "Unproven identities are audit results UNVERIFIED/NEEDS_ID, never speculative bindings."}],
  "rollback_boundary": "Revert only the audit document and its audit/parity test."
}
```

## Results

The audit covers all fifteen design rows at the pinned BASE: **4 scoped EQUAL,
6 NEEDS_ID, 4 DISTINCT, 1 UNVERIFIED**. EQUAL means only the explicitly bounded
primitive or kernel. It does not certify the complete state, its caller-selected
founding, economic value, production admission, or market interpretation.

| # | Quantity | Verdict / existing candidate | Scope and finding | Source |
|---|---|---|---|---|
| 1 | Range | **EQUAL** SEM-011 | Supplied child-window envelope only; caller chooses children and clock. Max high, min low and midpoint match SEM-011. This proves envelope arithmetic, not domain certification or equivalence to a calendar parent candle. | `src/config_layer/crt_engine_v2.py:935`; `src/config_layer/m15_structural_range.py:70`; `configs/formulas/market_ontology.yaml:4806` |
| 2 | Sweep | **EQUAL** SP-001 | Strict high/low sweep primitive against the same supplied reference. Both pierce and reclaim comparisons are strict. FM-090 is also strict, but has swing references, activation and consumption; the full features are DISTINCT. | `src/structure/predicates.py:71`; `src/config_layer/crt_engine_v2.py:972`; `configs/formulas/market_ontology.yaml:6929` |
| 3 | Displacement | **EQUAL** FM-001, FM-002, FM-010, FM-028, SP-002 | Body, full candle range, body/range, range/ATR and directional-impulse primitives only. Registered primitives match. Candle.wick_size means full high-low range. No equality claim for the complete displacement state, magnitude thresholds, sweep age or engine ATR series. | `src/config_layer/crt_engine_v2.py:127`; `src/features/candle_math.py:25`; `src/config_layer/crt_transition_ops.py:55`; `configs/formulas/market_ontology.yaml:6993` |
| 4 | Expansion | **NEEDS_ID**  | Absolute distance and complete expansion predicate. op.expansion.from_displacement registers a shared operation, not a formula identity for each output. distance is absolute price distance, not ATR-normalized. Direction NONE skips direction checks; nonpositive ATR skips the distance check. | `src/config_layer/expansion_geometry.py:43`; `src/config_layer/crt_transition_ops.py:1` |
| 5 | Retest | **EQUAL** SP-003 | Supplied engine retest geometry with an EXPANSION caller precondition. SP-003 already declares signed depth, inclusive floor, max(static, ATR) ceiling and optional FM-028 strength. It lacks an executable definition block at BASE; that does not make its formula unregistered. No FM-021 or visual-pool founding equality is asserted. | `src/config_layer/retest_geometry.py:49`; `configs/formulas/market_ontology.yaml:7052` |
| 6 | Reset | **DISTINCT** FM-096 | Every-bar reset policy versus raw signed displacement retrace. FM-096 is signed, including negative extension values. Reset initializes retrace to zero, direction-gates adverse moves, and resets at >= threshold; NONE and favorable movement differ. Extension uses a sweep-to-displacement anchor and still NEEDS_ID for its arithmetic. | `src/config_layer/reset_geometry.py:25`; `src/features/derived_math.py:179`; `configs/formulas/market_ontology.yaml:1227` |
| 7 | Confirmation | **NEEDS_ID** SEM-006 | Complete soft-confirmation score and score blend. SEM-006 registers the double-EMA mechanism, not the full body/EMA/Gaussian/displacement blend, weak-link policy, floor and approval threshold. | `src/config_layer/crt_engine_v2.py:2204`; `src/config_layer/crt_engine_v2.py:2240`; `src/config_layer/crt_engine_v2.py:2295`; `configs/formulas/market_ontology.yaml:5297` |
| 8 | Intent | **NEEDS_ID**  | Ordered trade-intent classifier. Sweep-first precedence, pullback band 0.3..0.7 and age <=5, then breakout body >0.6 plus displacement threshold are policy, not a registered scalar feature. | `src/config_layer/crt_engine_v2.py:2588` |
| 9 | Stop | **NEEDS_ID**  | Computed engine stop price and anchor selection. A semantic stop role does not register the executable price formula. Displacement/sweep extremes plus ATR buffer and missing-anchor rejection require explicit identity; a live current-bar construction cannot be substituted silently. | `src/config_layer/crt_engine_v2.py:2533`; `src/core/gate_intelligence.py:24` |
| 10 | Targets | **NEEDS_ID**  | Intent-dependent R targets and structural TP2 override. The tp*_atr_multiplier names multiply entry-stop risk distance, not ATR. Fixed-R and opposite frozen-range targets are different constructions with guarded fallback. | `src/config_layer/crt_engine_v2.py:2621` |
| 11 | Trail | **DISTINCT** SEM-017 | Full partial-TP and runner-stop accounting, not trail level alone. Half-TP1 realization and halfway stop match the level policy, but engine runner-stop pnl omits the remaining runner gain. A 100/98/102 trade stopped at 101 yields 0.5R engine versus 0.75R ledger. SEM-017 text/formula need basis-specific reconciliation. | `src/config_layer/crt_engine_v2.py:2772`; `src/research/oracle/multi_tp_walk.py:143`; `configs/formulas/market_ontology.yaml:5574` |
| 12 | RR | **DISTINCT**  | Economic target/risk geometry versus candle polarity, model score and approval threshold. Trade.risk_reward_tp1 is absolute target distance / stop distance; a directional score or risk-gate threshold is not this quantity. Economic RR formula identity remains NEEDS_ID at BASE. | `src/config_layer/crt_engine_v2.py:255`; `src/core/ultron_risk_gate.py:217` |
| 13 | Size | **NEEDS_ID**  | Broker lots with INR budget, FX bridge, contract units and lot constraints. size_trade_lots is an existing function authority. Abstract risk/price quantity does not register its complete monetary and broker-lot conversion, rounding and rejection behavior. | `src/core/position_sizing.py:91`; `src/core/position_sizing.py:203`; `src/runtime/backtest_v2.py:708` |
| 14 | Cost | **UNVERIFIED** SEM-015 | Round-trip component cost and carry basis. Already registered. Contract unit annotation says per side while cost_price combines entry and exit legs plus debit carry. Full leg/status/carry and unit parity has not been measured here; do not claim EQUAL or mint another ID. | `src/research/costs.py:106`; `src/research/costs.py:227`; `configs/formulas/market_ontology.yaml:5444` |
| 15 | P&L | **DISTINCT**  | Price-unit Trade.pnl, R-normalized journal values and capital-currency cash ledger. These differ in units, denominator, partial-runner accounting and cost application. NetTargetPolicy is absent in this BASE snapshot; an after-tax producer is UNVERIFIED here. Do not label a price-unit or historical net-R field as after-tax cash. | `src/config_layer/crt_engine_v2.py:2772`; `src/runtime/backtest_v2.py:728`; `src/runtime/backtest_v2.py:1314`; `src/core/position_sizing.py:203` |

## Measurement and proof boundary

Tolerance was fixed before measurement at **1e-12**, with zero allowed boolean
disagreements. Six synthetic candles include bullish/bearish bodies, a doji,
zero range, exact reference touches and fractional prices. The authorized real
input is XAUUSD M15, rows starting at 8624 and timestamps before 2024-12-01:
**4,013 candles**, corpus SHA-256
`4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56`.
The corpus loader resolves the junction to D:/Tradelatest/data/mt5/XAUUSD_M15.csv.

Measured comparison counts: range 18 synthetic / 12,039 real; sweep 12 / 8,026;
displacement primitives 36 / 24,078; retest geometry 84 / 56,182.
All measured maximum absolute differences were **0.0**, with **0 boolean
disagreements**. These are controlled geometry checks on real OHLC, not a count
of valid CRT episodes, trades, wins or profitable strategies. ATR is deliberately
supplied as 2 price units to isolate scalar contracts; ATR-series construction
and warmup are not equated. Retest uses both directions and explicit thresholds.

The source proof below lists all eleven behavior fields per EQUAL group. A
caller obligation is explicitly a precondition, not a claim that a stateless
kernel enforces it. The SP-003 numerical reference is a test-only transcription
of its pinned mathematical declaration, not an executable ontology definition.
FM-028 comparisons confirm the existing binding, not an independent implementation.

Focused counterexamples also verify:
- Reset is not unrestricted FM-096: favorable extension yields signed -0.2
  while reset retrace remains zero; direction NONE is not inferred from body.
  Exact 50% touch triggers the engine's inclusive threshold.
- FM-090 and range-edge sweep share strict comparisons but differ in reference
  and one-shot level lifecycle. FM-058's inclusive legacy branch is a separate
  identity; do not attribute that rule to FM-090.
- A halfway runner stop can have the same price and different P&L: 0.5R in
  engine-compatible accounting versus 0.75R in the ledger blend.

BTCUSD measurement is **DEFERRED**: its clock registration is absent at BASE.
No clock gate is bypassed. This lane changes no engine, resolver, registry,
configuration, feature vector, model, execution semantics or monetary producer.

## Declarations and integration follow-up

Claude/L-A owns registration and final ID assignment. No aliases or IDs are
minted here. NEEDS_ID means the complete audited formula/classifier needs an
identity; existing concept roles and shared operations are retained as separate
evidence. Required registrations: expansion distance/predicate; reset extension
arithmetic and reset-policy identity distinct from raw FM-096; full confirmation;
ordered intent; stop construction variants; target variants; economic RR;
complete broker-lot sizing; basis-specific P&L/cash/tax formulas where absent.

Before integration: reconcile SEM-015 per-side annotation with round-trip output;
split or qualify SEM-017 engine-compatible versus ledger accounting; preserve
SP-003's already-registered signed/max formula; re-audit after L-A's new IDs
and source edits. Do not refresh source hashes without reviewing each change.
Wave-2 census closure (85.5) stays held until wave 1 merges.

## Machine-readable audit and eleven-field proofs

```json audit
{
  "base_commit": "75ef95eddc62a0a2af9770d4e15b9c57789d4535",
  "rows": [
    {
      "row": 1,
      "name": "Range",
      "verdict": "EQUAL",
      "candidate_ids": [
        "SEM-011"
      ],
      "scope": "Supplied child-window envelope only; caller chooses children and clock.",
      "reason": "Max high, min low and midpoint match SEM-011. This proves envelope arithmetic, not domain certification or equivalence to a calendar parent candle.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:935",
        "src/config_layer/m15_structural_range.py:70",
        "configs/formulas/market_ontology.yaml:4806"
      ],
      "source_proof": "range",
      "tolerance": 1e-12,
      "max_abs_difference": 0,
      "boolean_disagreements": 0,
      "synthetic_cases": 18,
      "real_cases": 12039
    },
    {
      "row": 2,
      "name": "Sweep",
      "verdict": "EQUAL",
      "candidate_ids": [
        "SP-001"
      ],
      "scope": "Strict high/low sweep primitive against the same supplied reference.",
      "reason": "Both pierce and reclaim comparisons are strict. FM-090 is also strict, but has swing references, activation and consumption; the full features are DISTINCT.",
      "sources": [
        "src/structure/predicates.py:71",
        "src/config_layer/crt_engine_v2.py:972",
        "configs/formulas/market_ontology.yaml:6929"
      ],
      "source_proof": "sweep",
      "tolerance": 1e-12,
      "max_abs_difference": 0,
      "boolean_disagreements": 0,
      "synthetic_cases": 12,
      "real_cases": 8026
    },
    {
      "row": 3,
      "name": "Displacement",
      "verdict": "EQUAL",
      "candidate_ids": [
        "FM-001",
        "FM-002",
        "FM-010",
        "FM-028",
        "SP-002"
      ],
      "scope": "Body, full candle range, body/range, range/ATR and directional-impulse primitives only.",
      "reason": "Registered primitives match. Candle.wick_size means full high-low range. No equality claim for the complete displacement state, magnitude thresholds, sweep age or engine ATR series.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:127",
        "src/features/candle_math.py:25",
        "src/config_layer/crt_transition_ops.py:55",
        "configs/formulas/market_ontology.yaml:6993"
      ],
      "source_proof": "displacement_primitives",
      "tolerance": 1e-12,
      "max_abs_difference": 0,
      "boolean_disagreements": 0,
      "synthetic_cases": 36,
      "real_cases": 24078
    },
    {
      "row": 4,
      "name": "Expansion",
      "verdict": "NEEDS_ID",
      "candidate_ids": [],
      "scope": "Absolute distance and complete expansion predicate.",
      "reason": "op.expansion.from_displacement registers a shared operation, not a formula identity for each output. distance is absolute price distance, not ATR-normalized. Direction NONE skips direction checks; nonpositive ATR skips the distance check.",
      "sources": [
        "src/config_layer/expansion_geometry.py:43",
        "src/config_layer/crt_transition_ops.py:1"
      ]
    },
    {
      "row": 5,
      "name": "Retest",
      "verdict": "EQUAL",
      "candidate_ids": [
        "SP-003"
      ],
      "scope": "Supplied engine retest geometry with an EXPANSION caller precondition.",
      "reason": "SP-003 already declares signed depth, inclusive floor, max(static, ATR) ceiling and optional FM-028 strength. It lacks an executable definition block at BASE; that does not make its formula unregistered. No FM-021 or visual-pool founding equality is asserted.",
      "sources": [
        "src/config_layer/retest_geometry.py:49",
        "configs/formulas/market_ontology.yaml:7052"
      ],
      "source_proof": "retest_geometry",
      "tolerance": 1e-12,
      "max_abs_difference": 0,
      "boolean_disagreements": 0,
      "synthetic_cases": 84,
      "real_cases": 56182
    },
    {
      "row": 6,
      "name": "Reset",
      "verdict": "DISTINCT",
      "candidate_ids": [
        "FM-096"
      ],
      "scope": "Every-bar reset policy versus raw signed displacement retrace.",
      "reason": "FM-096 is signed, including negative extension values. Reset initializes retrace to zero, direction-gates adverse moves, and resets at >= threshold; NONE and favorable movement differ. Extension uses a sweep-to-displacement anchor and still NEEDS_ID for its arithmetic.",
      "sources": [
        "src/config_layer/reset_geometry.py:25",
        "src/features/derived_math.py:179",
        "configs/formulas/market_ontology.yaml:1227"
      ]
    },
    {
      "row": 7,
      "name": "Confirmation",
      "verdict": "NEEDS_ID",
      "candidate_ids": [
        "SEM-006"
      ],
      "scope": "Complete soft-confirmation score and score blend.",
      "reason": "SEM-006 registers the double-EMA mechanism, not the full body/EMA/Gaussian/displacement blend, weak-link policy, floor and approval threshold.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2204",
        "src/config_layer/crt_engine_v2.py:2240",
        "src/config_layer/crt_engine_v2.py:2295",
        "configs/formulas/market_ontology.yaml:5297"
      ]
    },
    {
      "row": 8,
      "name": "Intent",
      "verdict": "NEEDS_ID",
      "candidate_ids": [],
      "scope": "Ordered trade-intent classifier.",
      "reason": "Sweep-first precedence, pullback band 0.3..0.7 and age <=5, then breakout body >0.6 plus displacement threshold are policy, not a registered scalar feature.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2588"
      ]
    },
    {
      "row": 9,
      "name": "Stop",
      "verdict": "NEEDS_ID",
      "candidate_ids": [],
      "scope": "Computed engine stop price and anchor selection.",
      "reason": "A semantic stop role does not register the executable price formula. Displacement/sweep extremes plus ATR buffer and missing-anchor rejection require explicit identity; a live current-bar construction cannot be substituted silently.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2533",
        "src/core/gate_intelligence.py:24"
      ]
    },
    {
      "row": 10,
      "name": "Targets",
      "verdict": "NEEDS_ID",
      "candidate_ids": [],
      "scope": "Intent-dependent R targets and structural TP2 override.",
      "reason": "The tp*_atr_multiplier names multiply entry-stop risk distance, not ATR. Fixed-R and opposite frozen-range targets are different constructions with guarded fallback.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2621"
      ]
    },
    {
      "row": 11,
      "name": "Trail",
      "verdict": "DISTINCT",
      "candidate_ids": [
        "SEM-017"
      ],
      "scope": "Full partial-TP and runner-stop accounting, not trail level alone.",
      "reason": "Half-TP1 realization and halfway stop match the level policy, but engine runner-stop pnl omits the remaining runner gain. A 100/98/102 trade stopped at 101 yields 0.5R engine versus 0.75R ledger. SEM-017 text/formula need basis-specific reconciliation.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2772",
        "src/research/oracle/multi_tp_walk.py:143",
        "configs/formulas/market_ontology.yaml:5574"
      ]
    },
    {
      "row": 12,
      "name": "RR",
      "verdict": "DISTINCT",
      "candidate_ids": [],
      "scope": "Economic target/risk geometry versus candle polarity, model score and approval threshold.",
      "reason": "Trade.risk_reward_tp1 is absolute target distance / stop distance; a directional score or risk-gate threshold is not this quantity. Economic RR formula identity remains NEEDS_ID at BASE.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:255",
        "src/core/ultron_risk_gate.py:217"
      ]
    },
    {
      "row": 13,
      "name": "Size",
      "verdict": "NEEDS_ID",
      "candidate_ids": [],
      "scope": "Broker lots with INR budget, FX bridge, contract units and lot constraints.",
      "reason": "size_trade_lots is an existing function authority. Abstract risk/price quantity does not register its complete monetary and broker-lot conversion, rounding and rejection behavior.",
      "sources": [
        "src/core/position_sizing.py:91",
        "src/core/position_sizing.py:203",
        "src/runtime/backtest_v2.py:708"
      ]
    },
    {
      "row": 14,
      "name": "Cost",
      "verdict": "UNVERIFIED",
      "candidate_ids": [
        "SEM-015"
      ],
      "scope": "Round-trip component cost and carry basis.",
      "reason": "Already registered. Contract unit annotation says per side while cost_price combines entry and exit legs plus debit carry. Full leg/status/carry and unit parity has not been measured here; do not claim EQUAL or mint another ID.",
      "sources": [
        "src/research/costs.py:106",
        "src/research/costs.py:227",
        "configs/formulas/market_ontology.yaml:5444"
      ]
    },
    {
      "row": 15,
      "name": "P&L",
      "verdict": "DISTINCT",
      "candidate_ids": [],
      "scope": "Price-unit Trade.pnl, R-normalized journal values and capital-currency cash ledger.",
      "reason": "These differ in units, denominator, partial-runner accounting and cost application. NetTargetPolicy is absent in this BASE snapshot; an after-tax producer is UNVERIFIED here. Do not label a price-unit or historical net-R field as after-tax cash.",
      "sources": [
        "src/config_layer/crt_engine_v2.py:2772",
        "src/runtime/backtest_v2.py:728",
        "src/runtime/backtest_v2.py:1314",
        "src/core/position_sizing.py:203"
      ]
    }
  ],
  "source_proofs": {
    "range": {
      "formula": {
        "contract": "max highs; min lows; midpoint",
        "implementation": "from_child_window computes extrema and (h+l)/2",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "source_inputs": {
        "contract": "caller-selected child OHLC window",
        "implementation": "same nonempty window passed by RangeDetector",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "lookback": {
        "contract": "window selection belongs to caller",
        "implementation": "pure kernel has no hidden lookback; test uses up to 14 supplied bars",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "warmup": {
        "contract": "at least one child",
        "implementation": "empty list raises ValueError; one child is sufficient",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "timing": {
        "contract": "envelope of supplied children",
        "implementation": "no resampling; timestamp supplied or last child",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "units": {
        "contract": "price",
        "implementation": "h_ref/l_ref/equilibrium are price values",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "normalization": {
        "contract": "none",
        "implementation": "no ATR or close division",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "encoding": {
        "contract": "three floating point prices",
        "implementation": "fields h_ref, l_ref, equilibrium",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "missing_value_policy": {
        "contract": "nonempty valid OHLC precondition; no imputation declared",
        "implementation": "empty raises; invalid/NaN data is outside this proof",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "edge_cases": {
        "contract": "single-child and zero-range envelope defined",
        "implementation": "max/min and midpoint still defined",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      },
      "causal_availability": {
        "contract": "only already available caller-selected children",
        "implementation": "caller owns availability; kernel cannot certify correct child selection",
        "evidence": "src/config_layer/m15_structural_range.py:70"
      }
    },
    "sweep": {
      "formula": {
        "contract": "high>ref and close<ref; low<ref and close>ref",
        "implementation": "strict swept_high/swept_low comparisons",
        "evidence": "src/structure/predicates.py:71"
      },
      "source_inputs": {
        "contract": "current high, low, close and founding refs",
        "implementation": "same supplied refs in kernel and definition evaluator",
        "evidence": "src/structure/predicates.py:71"
      },
      "lookback": {
        "contract": "one current bar and supplied prior reference",
        "implementation": "no internal rolling window",
        "evidence": "src/structure/predicates.py:71"
      },
      "warmup": {
        "contract": "reference must already exist",
        "implementation": "no data-dependent warmup in primitive",
        "evidence": "src/structure/predicates.py:71"
      },
      "timing": {
        "contract": "bar-close reclaim",
        "implementation": "OHLC is supplied as a completed observation in this test",
        "evidence": "src/structure/predicates.py:71"
      },
      "units": {
        "contract": "boolean; references in price",
        "implementation": "same strict scalar comparisons",
        "evidence": "src/structure/predicates.py:71"
      },
      "normalization": {
        "contract": "none",
        "implementation": "no scaling",
        "evidence": "src/structure/predicates.py:71"
      },
      "encoding": {
        "contract": "two boolean clauses",
        "implementation": "compared clauses; emit precedence/direction objects excluded",
        "evidence": "src/structure/predicates.py:71"
      },
      "missing_value_policy": {
        "contract": "valid scalar values and present founding refs required",
        "implementation": "missing refs are not synthesized",
        "evidence": "src/structure/predicates.py:71"
      },
      "edge_cases": {
        "contract": "touch is not reclaim or pierce",
        "implementation": "strict gt/lt in registered definition and kernel",
        "evidence": "src/structure/predicates.py:71"
      },
      "causal_availability": {
        "contract": "reference must be formed before use",
        "implementation": "same prior-bar refs in measurement; generic kernel does not enforce caller chronology",
        "evidence": "src/structure/predicates.py:71"
      }
    },
    "displacement_primitives": {
      "formula": {
        "contract": "abs(c-o), h-l, body/range, range/ATR, direction gate",
        "implementation": "Candle properties, FM-028 binding and directional_impulse",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "source_inputs": {
        "contract": "same bar OHLC, supplied positive absolute ATR, sweep extreme and direction",
        "implementation": "same arguments; fixed ATR=2 in measurement",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "lookback": {
        "contract": "scalar primitives; ATR series built externally",
        "implementation": "no rolling history inside primitives",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "warmup": {
        "contract": "valid supplied scalars; ratio zero-range guard",
        "implementation": "Candle and candle_math share guard; no ATR-series parity implied",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "timing": {
        "contract": "current closed bar, caller-supplied sweep",
        "implementation": "no execution/fill or displacement-state timing implied",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "units": {
        "contract": "body/range in price; ratios dimensionless; predicate boolean",
        "implementation": "wick_size is full candle range, not wick-only size",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "normalization": {
        "contract": "body divided by full range; full range divided by absolute ATR",
        "implementation": "FM-010 / FM-028; not close-relative FM-041 ATR",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "encoding": {
        "contract": "four numeric values and two direction predicates",
        "implementation": "no complete displacement state emitted by measured group",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "missing_value_policy": {
        "contract": "valid finite OHLC and positive ATR required for this proof",
        "implementation": "missing sweep/ATR handling of complete state is outside scope",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "edge_cases": {
        "contract": "doji, zero candle range and strict directional comparisons",
        "implementation": "synthetic series includes zero range and both directions",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      },
      "causal_availability": {
        "contract": "bar and sweep must already be available",
        "implementation": "caller owns sweep age/activation; not certified by primitive parity",
        "evidence": "src/config_layer/crt_engine_v2.py:127"
      }
    },
    "retest_geometry": {
      "formula": {
        "contract": "signed swept-edge depth; inclusive floor/ceiling; optional strength cap",
        "implementation": "evaluate_retest_geometry uses max(static, ATR) and FM-028",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "source_inputs": {
        "contract": "close, frozen refs, absolute ATR, displacement range/ATR, explicit thresholds",
        "implementation": "caller supplies every policy argument; no hidden tuning",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "lookback": {
        "contract": "scalar geometry under caller EXPANSION stage",
        "implementation": "no rolling lookback in kernel",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "warmup": {
        "contract": "active frozen range required; nonpositive ATR has declared fallback",
        "implementation": "static-only ceiling, zero floor; strength skipped if displacement unavailable",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "timing": {
        "contract": "EXPANSION to RETEST after displacement",
        "implementation": "caller owns stage and no-same-displacement-bar condition; kernel alone is insufficient",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "units": {
        "contract": "depths in price; displacement strength dimensionless; pass boolean",
        "implementation": "matching output fields and failure reason",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "normalization": {
        "contract": "range-scaled static ceiling and ATR-scaled floor/ceiling",
        "implementation": "optional range/ATR strength via FM-028",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "encoding": {
        "contract": "RetestGeometry fields and first-failure reason",
        "implementation": "below floor, above ceiling, then overextended; None means passed",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "missing_value_policy": {
        "contract": "unknown displacement range or nonpositive displacement ATR skips strength",
        "implementation": "ratio None; nonpositive depth ATR selects static fallback",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "edge_cases": {
        "contract": "exact floor/ceiling inclusive; negative depth fails positive floor",
        "implementation": "ordered strict rejection comparisons; tests include fallback and exact edges",
        "evidence": "src/config_layer/retest_geometry.py:49"
      },
      "causal_availability": {
        "contract": "all inputs must be available; no founding built by primitive",
        "implementation": "frozen founding and sequence are caller preconditions; no future-bar inspection",
        "evidence": "src/config_layer/retest_geometry.py:49"
      }
    }
  },
  "measurements": {
    "synthetic": {
      "displacement_primitives": {
        "boolean_disagreements": 0,
        "cases": 36,
        "max_abs_difference": 0
      },
      "range": {
        "boolean_disagreements": 0,
        "cases": 18,
        "max_abs_difference": 0
      },
      "retest_geometry": {
        "boolean_disagreements": 0,
        "cases": 84,
        "max_abs_difference": 0
      },
      "sweep": {
        "boolean_disagreements": 0,
        "cases": 12,
        "max_abs_difference": 0
      }
    },
    "real": {
      "displacement_primitives": {
        "boolean_disagreements": 0,
        "cases": 24078,
        "max_abs_difference": 0
      },
      "range": {
        "boolean_disagreements": 0,
        "cases": 12039,
        "max_abs_difference": 0
      },
      "retest_geometry": {
        "boolean_disagreements": 0,
        "cases": 56182,
        "max_abs_difference": 0
      },
      "sweep": {
        "boolean_disagreements": 0,
        "cases": 8026,
        "max_abs_difference": 0
      }
    }
  },
  "source_sha256": {
    "src/core/position_sizing.py": "e9c228ca7b723c0cab0227956e75baa5cc6d3ffb10dfdbb7baf3eee891c26064",
    "src/config_layer/reset_geometry.py": "03ba8577a8a7432bfae0a5cf64095b6313824aaf2b72a8c1cfac5f6563aa6a57",
    "configs/formulas/concept_contracts.yaml": "44aa0ea9750d371943be205548b9b505c1a87bbcc55d313f89b37055e4f9387a",
    "configs/formulas/market_ontology.yaml": "02b726a862a6c7c13470de34e64025fbd0c31a15496d64845a70cf64b2c9695b",
    "src/structure/predicates.py": "7f19b535b78324a31e7b85d3394cb716138413f34e69194422f23002c4bbc604",
    "src/research/costs.py": "aa5398a0c46fd1f63350126be45bbf5da17069c9989374da03e8806a23301bcd",
    "src/features/registry/predicate_registry.py": "9f4742979d8bd8595067688a1ce73e75ec865e72bb38042ae201998eec563560",
    "src/config_layer/crt_engine_v2.py": "04aa241ef37a7ed1dc0d472faf1c88f1caf3ca4634de237b79ab7e482ee645b2",
    "src/features/fm_resolve.py": "ce71625fe469f1c4ad7440daa1d35541feaf08c4bea7327c08d228a7aa63d51e",
    "src/config_layer/expansion_geometry.py": "bc4973f69a596ad2d02e679f6030640c808dc93bd159f26072355d6cec9cc9c0",
    "src/runtime/backtest_v2.py": "55a9b17e9c1dbfd1e00648bf968564d2496dc20b04afe8cc53052a548c33d46c",
    "src/config_layer/crt_transition_ops.py": "9a7dda49ee6620ea62230e8aeb680979f6dce10c9598dc3fb020d630d31f2d67",
    "src/features/derived_math.py": "e02801cfa34f9c6da78c2128379609f0e0fc5968ca5367979029fed566b33d9c",
    "src/core/gate_intelligence.py": "3e79bf400ad46d38a1800a5a13736f0c892fed8ded6d4b9a93397b561778785d",
    "src/core/ultron_risk_gate.py": "7f862b65ee65e8e3dac73db1fc36fbeb854c894938f3f8d3d1b2d625b03e5ede",
    "src/features/level_lifecycle.py": "acef268869c50d21f6ca8f4ee13a3d6be9ecd828e74e875646a8a6f6ba552870",
    "src/config_layer/m15_structural_range.py": "6b033800d4a112c3c4c83b8ddf2c4c8c22ad4efc06eb16e354f940ec105aa8d4",
    "src/research/oracle/multi_tp_walk.py": "ed3acc0d5cc46ce533d91d9caee50d8cbbc4003a8f1c27cd49ac053cb53a4fac",
    "configs/production/v2_htfcrt_2026_08.json": "d238659f890c09bbecbe080f2c61b1506af8379349293e64c410483cf0b00bc8",
    "src/features/candle_math.py": "5f577d1b7b571c9923d1fa36978b6bbe42cb05ed78cb085745f06f269d262de1",
    "src/config_layer/retest_geometry.py": "8b7ec1e88c838bb09aa00376dc4de1d611e6ae6a160da813270b90fdd8504c3a"
  }
}
```

## SESSION LOG ENTRY / lane-local handoff

Task: STORY-85.2, formerly L-B/DeepSeek, implemented by Codex at user request.
Only this document and its audit test are owned. An embedded impact manifest
avoids writing outside the lane. Production behavior is unchanged by construction.
Validation executed with D:/Tradelatest/venv/Scripts/python.exe -B -X utf8 and
PYTHONPATH=C:/Tradelatest-wt-wp85-lb/src, PYTHONDONTWRITEBYTECODE=1,
PYTHONIOENCODING=utf-8, from the L-B worktree:

1. `-m pytest tests/test_decision_chain_registration_audit.py --run-measurement -q -p no:cacheprovider`
   -> **11 passed in 56.24s**; final corpus-fingerprint-bound run: **11 passed in 52.29s**.
   No production module changed before/during either run.
2. `-m pytest tests/test_current_findings.py tests/test_doc_citations.py tests/test_topic_docs.py -q -p no:cacheprovider`
   -> **17 passed, 1 warning in 3.56s**. Warning: 27 existing stale findings.

The design input is D:/Tradelatest/docs/research/semantic_decision_chain_design.md
section 4 (not present in the BASE checkout). Its inventory is an input, not
proof: source corrects its no-ID sweep claim (SP-001 exists), expansion ATR-unit
description (output is absolute distance), and deferred retest-math description
(SP-003 already declares signed depth and max ceiling). Its NetTargetPolicy
reference cannot be verified in this BASE. Main-checkout changes are not imported.

Completion manifest, extracted temporarily for the canonical validator:

```json completion
{
  "change_id": "EPIC-85-L-B",
  "change_classes": ["DOCUMENTATION_ONLY"],
  "declared_files": ["docs/research/decision_chain_registration_audit.md", "tests/test_decision_chain_registration_audit.py"],
  "checks_executed": ["tests/test_current_findings.py", "tests/test_doc_citations.py", "tests/test_topic_docs.py", "tests/test_decision_chain_registration_audit.py --run-measurement"],
  "repo_state_hash": "PENDING",
  "completion_status": "COMPLETE"
}
```

Canonical validator execution: impact APPROVED (exit 0); completion COMPLETE
(exit 0). Required documentation checks were re-executed by the validator.
The first checked staged snapshot was `75ef95eddc62+ea567f121ed3`; final
validation after recording this result and binding the corpus hash is run before
commit. PENDING in repo_state_hash is the validator's supported request to bind
the current snapshot, not a substitute for source SHA-256 checks above.

### §3 handoff

- CURRENT_TASK: STORY-85.2 / L-B registration audit, ready for L-A review.
- FILES_CHANGED: this audit; tests/test_decision_chain_registration_audit.py.
- COMMANDS_RUN+OUTPUT / TESTS+OUTPUT: the test and validator executions above.
- DECLARATIONS / NEEDS_ID: integration follow-up above; no IDs or aliases created.
- PARITY: scoped geometry matches only; all measured differences zero.
- UNVERIFIED: complete state sequences, ATR-series identity, complete cost/tax
  accounting and economic usefulness. These are not established by this audit.
- BLOCKED: BTCUSD deferred; 85.5 census closure held until wave-1 integration.
- NEXT: Claude/L-A assigns identities and reconciles basis distinctions; then
  refresh this snapshot through review and release the census-closure lane.

### L-A registration integration review (2026-10-18)

Source pin reviewed after additive EPIC-85 registration. All 178 existing identity records and all frozen runtime sections are unchanged (tests/test_decision_chain_registry.py). The four scoped proofs, fifteen original verdicts and measured values above are retained; assigning new ids to the follow-up list does not upgrade its old verdicts. New identities and current bindings are in decision_chain_registry.md. The ontology file fingerprint is refreshed only for the reviewed additive declaration.
