# Registered HTF quote-phase fixed-RR adapter

The reviewed research adapter is implemented in src/research/oracle/htf_fixed_rr.py. Opening quotes settle before later candle extremes. ReviewedExecution owns entry-bar execution; true-index later bars are checked by both multi_tp_walk and reference_walk. One-step timeouts continue, and file-end positions remain unresolved.

TRS-08 version2 registers the composed walk and explicit raw/ordinary risk normalization. Legacy walks and records retain their recorded raw risk basis. Fill/cost reuse the existing next_open_bidask_proxy and reviewed_component_proxy_v1 identities. Native gross R is absent when the native oracle did not own an entry/open event.

This is an additive research path. Source/input v1 and the RR-grid v1 remain immutable. The separately committed source-binding v2 preserves the original numerical inputs, prior producer pins, candidate fingerprint, account/cost settings and admission gates. Its five additional governance dependencies are explicitly enumerated; all five match their original source-input parent revision. Loaded modules must match both pinned paths and post-import hashes. Unlisted sources, altered producer pins and changed input contracts still reject.

## Current checkpoint

Adapter implementation and committed-source admission passed on October14,2026. Source revision: ca1aeec9215ae51254f60dfee036916439c3757d. Attestation commit: 9aae6ad. The v2 attestation has160source/configuration/provenance pins. Fresh-process admission reconstructed all666candidate inputs and3330admission decisions with the unchanged fingerprint823607a26823e1f665b3ec124ddbe89da81baaabf0c38dfa085b6fff4c30781a.

The original rejected admission attempt remains in docs/analysis/evidence/htf-rr-grid-2026-10-14/validation.json, followed by the passing attempt. Focused adapter/oracle/execution checks:151passed, including56adapter tests (46before this source-guard fix). Construction completion for the bounded source-binding change is recorded separately in docs/governance/build_manifests/CH-htf-adapter-source-binding-2026-10-14.completion.json.

Historical comparison completed on October14,2026: all666original labels and90original1.5Rbooks passed parity; the frozen1.5/3/5grid produced1,998paired records and270books. All1,905settled candidate ledgers and2,080settled portfolio-trade instances passed the trace/metrics audit. There are93unresolved candidate outcomes and99books with open positions; full-population RR ranking remains prohibited. See docs/analysis/htf-rr-grid-2026-10-14.md and its evidence. Forward validation and economic/production claims remain out of scope. Construction completion for the broader adapter/grid change is recorded in its separate completion manifest.
