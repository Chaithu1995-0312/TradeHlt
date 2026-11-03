"""FRC-371: no executable behavioral authority established.

lexical module and test_retrieval_lexical_parquet explicitly require the Parquet query backend, with tiny JSONL fixture fallback only; no fallback-on-corruption or freshness admission contract established.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: lexical module and test_retrieval_lexical_parquet explicitly require the Parquet query backend, with tiny JSONL fixture fallback only; no fallback-on-corruption or freshness admission contract established.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""

