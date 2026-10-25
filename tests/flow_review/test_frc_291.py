"""FRC-291: contract_c_trainer _backward_net documents gradient of forward-pass MSE; finite difference oracle."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-291", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import copy
    import numpy as np
    from bitnet import contract_c_trainer as c
    cfg = c.running_trainer_config()
    cfg.input_dim = cfg.hidden_dim = cfg.latent_dim = 2
    cfg.n_residual_blocks = 1
    net = c._init_net(cfg, np.random.RandomState(7))
    for w in net.layers_W:
        w[:] = .2
    net.head_W[:] = .3
    x = np.array([.2, .4])
    y = .9
    eps = 1e-6
    probe = copy.deepcopy(net)
    probe.layers_W[1][0, 0] += eps
    plus = (c._forward_net(probe, x)[0] - y) ** 2
    probe.layers_W[1][0, 0] -= 2 * eps
    minus = (c._forward_net(probe, x)[0] - y) ** 2
    gradient = (plus - minus) / (2 * eps)
    old = net.layers_W[1][0, 0]
    pred, cache = c._forward_net(net, x)
    lr = .5
    c._backward_net(net, cache, y, lr, 0.)
    observed = (old - net.layers_W[1][0, 0]) / lr
    assert observed == pytest.approx(gradient, rel=1e-5, abs=1e-9), (observed, gradient)

