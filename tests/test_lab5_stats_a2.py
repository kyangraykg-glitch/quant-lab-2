"""A2 inference functions on small synthetic inputs."""
import numpy as np

from lab5 import stats_a2 as sa


def test_block_bootstrap_detects_shift_and_not_null():
    rng = np.random.default_rng(1)
    wk = np.repeat(np.arange(200), 10)
    assert sa.block_bootstrap_t(rng.normal(0.3, 1, 2000), wk, 499, 2)["p"] < 0.01
    r = sa.block_bootstrap_t(rng.normal(0, 1, 2000), wk, 499, 3)
    assert r["ci"][0] < 0 < r["ci"][1]


def test_permutation_stays_within_blocks():
    rng = np.random.default_rng(4)
    blocks = rng.integers(0, 30, 300)
    lab = np.arange(300)
    seen = []
    sa.permutation_p(lambda L: seen.append(L.copy()) or 0.0, lab, blocks, 3, 5)
    for L in seen[1:]:
        assert (blocks[L] == blocks).all() and sorted(L) == list(range(300))


def test_walk_forward_uses_only_earlier_years():
    n = 600
    year = np.repeat(np.arange(2016, 2022), 100)
    rank = np.arange(n)
    X = np.random.default_rng(6).normal(size=(n, 2))
    y = X[:, 0].copy()
    y[year == 2021] = 1e6                                  # a poisoned test year must not leak into training
    p = sa.walk_forward(X, y, year, rank, [2019, 2020, 2021], 5, [1.0], 2)
    assert np.isnan(p[year < 2019]).all() and np.all(np.abs(p[(year == 2020)]) < 100)


def test_policy_costs_once_and_auc():
    net = sa.policy_net(np.array([0.2, 0.01]), np.array([0.5, 0.5]), np.array([0.05, 0.05]))
    assert list(net) == [0.45, 0.0]
    assert sa.auc([1, 1, 0, 0], [0.9, 0.8, 0.2, 0.1]) == 1.0
