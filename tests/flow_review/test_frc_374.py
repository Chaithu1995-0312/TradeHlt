"""FRC-374: RetrievalConfig.symbol_boost explicitly specifies exact Python symbol match."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-374", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.lexical import LexicalIndex
    cfg = retrieval_config(sandbox)
    index = LexicalIndex(cfg)
    row = {"text": "risk gate", "symbols": "UltronRiskGate", "truth_class": "CURRENT",
           "authority_rank": 0, "token_count": 100, "filepath": "src/probe.py"}
    with_symbol = index._finish_hit("probe", row, 1., set(), "gate")
    without = index._finish_hit("probe", dict(row, symbols=""), 1., set(), "gate")
    assert with_symbol.score == without.score, (with_symbol.score, without.score)

