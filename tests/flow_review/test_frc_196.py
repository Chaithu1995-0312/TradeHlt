"""FRC-196: mismatched validation labels must not silently drop pairs."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-196", raises=AssertionError)
def test_evaluator_rejects_label_length_mismatch(sandbox):
    import torch
    from src.training.evaluator import evaluate

    class Model:
        def eval(self):
            pass

        def __call__(self, tensor):
            return torch.tensor([.8, .2])

    # evaluate doc: X and y are the feature vectors and ground-truth labels
    # for the same held-out validation set. One label is missing.
    try:
        result = evaluate(Model(), [[1.], [2.]], [1])
    except (ValueError, AssertionError):
        return
    raise AssertionError(f"Mismatched labels silently accepted: n={result.n_samples}, accuracy={result.accuracy}")
