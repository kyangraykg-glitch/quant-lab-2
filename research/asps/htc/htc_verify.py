"""Outcome-blind real-data verification of HTC v1 recognition and entry mechanics (no exits, no P&L).
1. independent re-derivation of every signal's conditions (separate code path);
2. first-trigger check: no earlier trigger-timeframe bar of the same correction satisfied all conditions (sampled);
3. prefix invariance at random cuts; 4. future perturbation invariance;
5. entry mechanics: entry at the first 30m bar starting at/after the trigger end, fill = open + 0.02.
Writes evidence/verify/verification.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import htc

EV = Path(__file__).resolve().parent / "evidence/verify"


def swings(v, kind):
    s = pd.Series(v)
    if kind == "high":
        left = (s > s.shift(1)) & (s > s.shift(2))
        right = (s >= s.shift(-1)) & (s >= s.shift(-2))
    else:
        left = (s < s.shift(1)) & (s < s.shift(2))
        right = (s <= s.shift(-1)) & (s <= s.shift(-2))
    return np.flatnonzero((left & right).fillna(False).to_numpy())


def independent(I, tfname, j, H_expected=None):
    """Return the conditions of trigger bar j recomputed from scratch, or None if any fails."""
    tb = I.tf[tfname]
    b = I.b30
    s = int(tb["s"].iloc[j])
    d = s - 1
    daily = b.groupby("s").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"))
    dh, dl, dc = daily["high"].to_numpy(), daily["low"].to_numpy(), daily["close"].to_numpy()
    SH = [i for i in swings(dh, "high") if i + 2 <= d]
    SL = [i for i in swings(dl, "low") if i + 2 <= d]
    if len(SH) < 2 or len(SL) < 2:
        return None
    sh1 = SH[-1]
    tend = int(tb["t1"].iloc[j])
    seg = b[(b["s"] >= sh1) & (b["t1"] <= tend)]
    H = seg["high"].max()
    hbar = seg.index[seg["high"].to_numpy().argmax()]
    Hs = int(b.loc[hbar, "s"])
    if Hs >= s or not (1 <= s - Hs <= 20):
        return None
    pls = [i for i in SL if i < Hs]
    if len(pls) < 2:
        return None
    PL, PL0 = pls[-1], pls[-2]
    shp = [i for i in SH if i < PL]
    if not shp or not (dl[PL] > dl[PL0] and H > dh[shp[-1]]):
        return None
    after = b[(b.index > hbar) & (b["t1"] <= tend)]
    if after.empty:
        return None
    L = after["low"].min()
    A = I.atr[d]
    if H - L < A:
        return None
    if (dc[Hs:d + 1] < dl[PL]).any():
        return None
    last_of_s = (j + 1 >= len(tb)) or int(tb["s"].iloc[j + 1]) != s
    if last_of_s and tb["close"].iloc[j] < dl[PL]:
        return None
    th = tb["high"].to_numpy()
    cands = [i for i in swings(th, "high") if i + 2 <= j - 1 and tb["t0"].iloc[i] > b.loc[hbar, "t0"]]
    if not cands:
        return None
    K = th[cands[-1]]
    if K >= H or tb["close"].iloc[j] <= K:
        return None
    return dict(H=float(H), Hs=Hs, PL=float(dl[PL]), L=float(L), K=float(K), atr=float(A), hbar=int(hbar))


def main():
    rng = np.random.default_rng(7)
    res = {"instruments": {}, "checks": {}}
    fails = {"independent": 0, "first_trigger": 0, "prefix": 0, "perturb": 0, "entry": 0}
    n_ind = n_first = n_prefix = n_pert = n_entry = 0
    for sym in htc.SYMS:
        I = htc.load(sym)
        info = {}
        for tf in ("1h", "30m"):
            sig = htc.scan(I, tf)
            info[tf] = {"recognised": int(len(sig))}
            # 1. independent re-derivation of every recognised signal
            for _, r in sig.iterrows():
                n_ind += 1
                ind = independent(I, tf, int(r["trig_j"]))
                ok = ind is not None and abs(ind["H"] - r["H"]) < 1e-9 and ind["Hs"] == r["H_session"] and \
                    abs(ind["PL"] - r["PL"]) < 1e-9 and abs(ind["L"] - r["L"]) < 1e-9 and abs(ind["K"] - r["K"]) < 1e-9 \
                    and ind["hbar"] == r["key_h30"]
                fails["independent"] += int(not ok)
            # 2. first trigger (sample of 8 per instrument and timeframe)
            for _, r in sig.sample(min(8, len(sig)), random_state=1).iterrows() if len(sig) else []:
                n_first += 1
                tb = I.tf[tf]
                hbar_t0 = I.b30.loc[int(r["key_h30"]), "t0"]
                js = np.flatnonzero((tb["t0"].to_numpy() > hbar_t0) & (np.arange(len(tb)) < r["trig_j"]) & tb["complete"].to_numpy())
                for jj in js:
                    ind = independent(I, tf, int(jj))
                    if ind is not None and ind["hbar"] == r["key_h30"]:
                        fails["first_trigger"] += 1
                        break
            # 3. prefix invariance and 4. future perturbation at 3 random cuts
            ends = I.b30["t1"].to_numpy()
            for cut in rng.choice(ends[len(ends) // 5:], 3, replace=False):
                cutts = pd.Timestamp(int(cut), tz="UTC")
                full = sig[sig["trig_end"] <= cut] if len(sig) else sig
                pre = htc.scan(I, tf, cut=cutts)
                n_prefix += 1
                cols = ["trig_j", "H", "L", "K", "stop", "status"]
                same = (len(pre) == len(full)) and (len(pre) == 0 or np.array_equal(pre[cols].to_numpy(), full[cols].to_numpy()))
                fails["prefix"] += int(not same)
                b2 = I.b30.copy()
                m = b2["t1"] > cut
                for c in ("open", "high", "low", "close"):
                    b2.loc[m, c] = b2.loc[m, c] * 1.07 + 3
                I2 = htc.make_inst(sym, I.sess, b2[["start", "end", "open", "high", "low", "close", "s"]],
                                   reserved_dates=I.sess.index[I.reserved], divs=I.divs, disc=I.disc)
                s2 = htc.scan(I2, tf)
                s2 = s2[s2["trig_end"] <= cut] if len(s2) else s2
                n_pert += 1
                same = (len(s2) == len(full)) and (len(s2) == 0 or np.array_equal(s2[cols].to_numpy(), full[cols].to_numpy()))
                fails["perturb"] += int(not same)
            # 5. entry mechanics (entry only; no exits computed)
            st = I.b30["t0"].to_numpy()
            for _, r in sig[sig["status"] == "signal"].iterrows():
                n_entry += 1
                e = htc.simulate(I, r.to_dict(), entry_only=True)
                if e["status"] == "entry_ok":
                    k = int(np.searchsorted(st, r["trig_end"]))
                    ok = e["entry_time"] == st[k] and st[k] >= r["trig_end"] and abs(e["fill"] - (I.b30["open"].iloc[k] + 0.02)) < 1e-9
                    fails["entry"] += int(not ok)
        res["instruments"][sym] = info
    res["checks"] = {"independent_rederivation": [n_ind, fails["independent"]], "first_trigger_sampled": [n_first, fails["first_trigger"]],
                     "prefix_invariance": [n_prefix, fails["prefix"]], "future_perturbation": [n_pert, fails["perturb"]],
                     "entry_mechanics": [n_entry, fails["entry"]]}
    res["all_pass"] = all(v == 0 for v in fails.values())
    EV.mkdir(parents=True, exist_ok=True)
    (EV / "verification.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["checks"]), "ALL PASS" if res["all_pass"] else "FAILURES")


if __name__ == "__main__":
    main()
