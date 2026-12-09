"""The A2 runner's analysis path end to end on random synthetic outcomes (event metadata from the
outcome-blind cache; no market outcome is computed). Skipped without the cache."""
import numpy as np
import pandas as pd
import pytest

from lab5 import config as c5
from scripts import lab5_a2_run as run
from scripts.lab5_a2_build import CACHE

CFG = c5.load()


def fake(seed=0):
    rng = np.random.default_rng(seed)
    evs = []
    for sym in CFG["instruments.primary"]:
        for sid in ("S2", "S0", "S1"):
            f = CACHE / f"events_{sym}_{sid}.parquet"
            if not f.exists():
                pytest.skip("event cache missing")
            e = pd.read_parquet(f).reset_index(drop=True)
            e.index = [f"{sym}:{sid}:{i}" for i in range(len(e))]
            e = e[~e["gap_through"]]
            n = len(e)
            e["o60"] = rng.normal(0, 1.5, n); e["o60_t1"] = rng.normal(0, 1.5, n)
            for suf in ("", "_t1"):
                e["status" + suf] = rng.choice(["stop", "target", "unresolved", "entry_beyond"], n, p=[.5, .35, .1, .05])
                e["R" + suf] = np.where(e["status" + suf] == "target", 1.5, -1.0)
                e["ambiguous" + suf] = rng.random(n) < 0.01
                e["risk" + suf] = e["atr15"] * 0.6
            e["mfe_R"], e["mae_R"] = rng.random(n), rng.random(n)
            for c in ("base", "stress"):
                e[f"cost_{c}_atr"] = 0.01 * (2 if c == "stress" else 1) * 2 / e["atr15"]
                e[f"cost_{c}_R"] = e[f"cost_{c}_atr"] / 0.6
            e["cost_stress_R_t1"] = e["cost_stress_R"]
            for c in ["ema_15m_na", "ema_1h_na", "ema_opposing", "ema_15m_aligned_with", "ema_1h_aligned_with"]:
                e[c] = (rng.random(n) < 0.3).astype(float)
            evs.append(e)
    ev = pd.concat(evs)
    q4, majors = [], {}
    for sym in CFG["instruments.primary"]:
        n = 3000
        q = pd.DataFrame({"j": np.arange(n), "d": rng.choice([1, -1], n), "event": (rng.random(n) < 0.2).astype(float),
                          "instrument": sym, "tod_bucket": rng.integers(0, 3, n), "year": rng.integers(2016, 2025, n),
                          "atr_bin": rng.integers(0, 2, n)})
        q["year_band"] = (q["year"] - 2016) // 2
        q["session"] = pd.Timestamp("2016-01-04") + pd.to_timedelta(rng.integers(0, 3000, n), "D")
        q["t"] = np.arange(n) * 10**12
        q["w_end"] = q["t"] + 4 * 10**12
        q.loc[q["event"] == 0, "d"] = 0
        q.index = [f"{sym}:q4:{i}" for i in range(n)]
        q4.append(q)
        c = np.sort(rng.integers(0, n * 10**12, 400))
        majors[sym] = (c, rng.choice([1, -1], 400), c - 10**11)
    return ev, pd.concat(q4), majors


def test_analysis_path_on_synthetic_outcomes(monkeypatch):
    monkeypatch.setattr(run.an, "guard", lambda cfg, kind: None)          # synthetic outcomes only
    cfg = dict(CFG._d) if hasattr(CFG, "_d") else CFG
    ev, q4, majors = fake()
    res = run.analyse(CFG, ev, q4, majors)
    conf = res["confirmatory"]
    assert set(conf) == set(sum(run.CONF.values(), []))
    for t, o in conf.items():
        assert o["verdict"] and 0 <= o["p_raw"] <= 1 and o["p_holm"] >= o["p_raw"]
        assert o["ci"][0] <= o["ci"][1]
    # random outcomes: no confirmatory test should be supported
    assert not any(o["verdict"] == "supported" for o in conf.values())
    assert "models_A_60min" in res["estimates"] and "B07-EMA-Q5" in res["estimates"]
