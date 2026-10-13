# Registered HTF quote-phase fixed-RR adapter

The reviewed research adapter is implemented in src/research/oracle/htf_fixed_rr.py. Opening quotes settle before later candle extremes. ReviewedExecution owns entry-bar execution; true-index later bars are checked by both multi_tp_walk and reference_walk. One-step timeouts continue, and file-end positions remain unresolved.

TRS-08 version2 registers the composed walk and explicit raw/ordinary risk normalization. Legacy walks and records retain their recorded raw risk basis. Fill/cost reuse the existing next_open_bidask_proxy and reviewed_component_proxy_v1 identities. Native gross R is absent when the native oracle did not own an entry/open event.

This is an additive research path. Source/input v1 and the RR-grid v1 remain immutable. A separately committed source-binding v2 may extend only the reviewed identity declarations and adapter sources; every numerical input, prior producer, candidate fingerprint, account/cost setting and admission gate stays fixed.

Status before historical execution: lifecycle fixtures passed; required source/construction checks in progress. Source attestation,666-label/90-book1.5R parity and the full predeclared1.5/3/5 comparison must complete before any outcome claim. No production wiring or forward validation.
