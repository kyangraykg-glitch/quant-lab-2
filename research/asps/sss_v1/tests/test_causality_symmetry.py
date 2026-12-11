"""Prefix causality (no decision changes when later data is removed) and long/short mirror symmetry."""
import numpy as np
import pandas as pd
import pytest

from sss import book as B, perception as P, synthetic as SY
from helpers import BASE, BO, HOLD, VAR, cfg, build

KEYS = ("d", "j", "t", "action", "branch", "reason", "event", "pathway")


def _px(x, k, sh=0.0):
    v = x.get(k)
    return None if v is None or not np.isfinite(v) else round(v - sh, 6)


def _rand_world(seed=3):
    bg = SY.background(26 * 10, seed=seed, step=0.18)
    m, s, _ = SY.world(bg, warm_sessions=4)
    return m, s


def _decisions(m, s, variant):
    M = P.build("SYN", m, s, cfg)
    r = B.run({"SYN": M}, cfg, variant, "setup")
    return M, r


def _key(r, cut=None):
    out = []
    for x in r["decisions"]:
        if cut is None or x["t"] <= cut:
            out.append(tuple(x.get(k) for k in KEYS) + (_px(x, "plan_stop"), _px(x, "plan_target"),
                                                         _px(x, "plan_cap")))
    return out


@pytest.mark.parametrize("variant", [VAR, BASE], ids=["contextual", "baseline"])
@pytest.mark.parametrize("frac", [0.45, 0.62, 0.81])
def test_prefix_causality(variant, frac):
    m, s = _rand_world()
    M, full = _decisions(m, s, variant)
    ends = M.tf["15m"].end
    cut = int(ends[int(len(ends) * frac)])
    mm = m[m.index.asi8 < cut]
    last_sess = int(M.tf["15m"].session[int(len(ends) * frac)])
    ss = s.iloc[:last_sess + 1]
    _, pre = _decisions(mm, ss, variant)
    # decisions at closes <= cut, and the order book for orders due strictly before the cut
    a, b = _key(full, cut), _key(pre, cut)
    assert a == b
    due = lambda r: [(o["t"], o["d"], o["lineage"], o["state"]) for o in r["orders"]
                     if o["t"] + 60 * 10**9 < cut]
    assert due(full) == due(pre)


def _norm(r, K, mirrored):
    out = []
    for x in r["decisions"]:
        d = -x["d"] if mirrored else x["d"]
        sh = K * x["d"] if mirrored else 0.0      # mirrored normalized price = original normalized + K*d_m
        out.append((d, x["j"], x["action"], x["branch"], x["reason"], x.get("event"), x["pathway"],
                    _px(x, "plan_stop", sh), _px(x, "plan_target", sh), _px(x, "plan_cap", sh)))
    return sorted(out, key=lambda z: tuple(str(v) for v in z))


@pytest.mark.parametrize("variant", [VAR, BASE], ids=["contextual", "baseline"])
def test_mirror_symmetry_random_world(variant):
    K = 200.0
    m, s = _rand_world(seed=9)
    _, r0 = _decisions(m, s, variant)
    _, r1 = _decisions(SY.mirror_minutes(m, K), s, variant)
    assert _norm(r0, K, False) == _norm(r1, K, True)
    t0 = sorted((x["management"], x["d"], x["exit_reason"], round(x.get("R_alloc_stress", 0), 9))
                for x in r0["trades"])
    t1 = sorted((x["management"], -x["d"], x["exit_reason"], round(x.get("R_alloc_stress", 0), 9))
                for x in r1["trades"])
    assert t0 == t1


def test_mirror_symmetry_breakout_scenario():
    K = 200.0
    M0, m, s, k0 = build(BO + HOLD)
    r0 = B.run({"SYN": M0}, cfg, VAR, "setup")
    M1 = P.build("SYN", SY.mirror_minutes(m, K), s, cfg)
    r1 = B.run({"SYN": M1}, cfg, VAR, "setup")
    assert _norm(r0, K, False) == _norm(r1, K, True)
    # the long breakout at k0+6 appears as a short breakout in the mirror
    e1 = [x for x in r1["decisions"] if x["j"] == k0 + 6 and x["action"] == "enter"]
    assert e1 and all(x["d"] == -1 and x["event"] == "initial_crossing" for x in e1)
