"""FRC-398: persist is explicitly the keyword-index rebuild lifecycle operation."""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: VectorStore.persist explicitly rebuilds keyword postings; existing pipeline tests call persist after adding batches. No contract establishes visibility before the next persist.")
def test_contract():
    pass
