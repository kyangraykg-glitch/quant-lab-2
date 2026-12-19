"""Instrument correlation and market diversity (descriptive; no setups, no strategy outcomes).
Daily regular-session close-to-close total returns (analytical basis: split-adjusted + cash dividends
+ recorded distributions). Reserved replay sessions and the session after each are excluded from the
return sample. Writes evidence/diversity.json and evidence/correlation_matrix.csv."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import bars as B
import gate

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
RESERVED = HERE.parent / "dev/replay_reserved_sessions_2016_2021.csv"


def daily_returns(distributions=None):
    sess = B.sessions()
    out = {}
    for sym in gate.allocation()["enabled_downloads"]["symbols"]:
        d = B.aggregate(B.rth30(B.load30(sym, "split"), sess), sess, None).set_index("session")
        extra = (distributions or {}).get(sym)
        tr = B.total_return_daily(d, B.dividends(sym), extra)
        tr[tr.index.isin(B.discontinuities().get(sym, []))] = np.nan     # spans a recorded discontinuity
        out[sym] = tr
    r = pd.DataFrame(out)
    res = pd.DatetimeIndex(pd.read_csv(RESERVED).session)
    pos = r.index.get_indexer(res)
    drop = set(r.index[pos[pos >= 0]]) | set(r.index[np.clip(pos[pos >= 0] + 1, 0, len(r) - 1)])
    return r.drop(index=sorted(drop)).dropna(), len(drop)


def n_eff(c: pd.DataFrame):
    n = len(c)
    rho = (c.values.sum() - n) / (n * (n - 1))
    lam = np.linalg.eigvalsh(c.values)
    return {"n": n, "mean_rho": round(float(rho), 3), "n_eff_mean_rho": round(float(n / (1 + (n - 1) * rho)), 2),
            "n_eff_participation": round(float(lam.sum() ** 2 / (lam ** 2).sum()), 2),
            "first_pc_share": round(float(lam.max() / lam.sum()), 3)}


def main(distributions=None):
    r, dropped = daily_returns(distributions)
    c = r.corr()
    EV.mkdir(exist_ok=True)
    c.round(3).to_csv(EV / "correlation_matrix.csv")
    groups = {"current (SPY, QQQ, IWM)": ["SPY", "QQQ", "IWM"],
              "sector ETFs only": ["XLF", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"],
              "expanded ETF universe (10)": list(r.columns)}
    out = {"sessions_used": int(len(r)), "sessions_excluded_reserved_and_next": dropped,
           "groups": {g: n_eff(c.loc[s, s]) for g, s in groups.items()},
           "by_year": {}, "stress_days": {}, "per_instrument": {}}
    for y, ry in r.groupby(r.index.year):
        out["by_year"][int(y)] = {g: n_eff(ry[s].corr())["mean_rho"] for g, s in groups.items()}
    down = r["SPY"] < -0.01
    out["stress_days"] = {"spy_down_1pct_days": int(down.sum()),
                          "mean_rho_expanded": n_eff(r[down].corr())["mean_rho"],
                          "mean_rho_all_days": n_eff(c)["mean_rho"]}
    for s in r.columns:
        beta = float(np.cov(r[s], r["SPY"])[0, 1] / r["SPY"].var())
        out["per_instrument"][s] = {"ann_vol": round(float(r[s].std() * np.sqrt(252)), 3), "beta_spy": round(beta, 2),
                                    "rho_spy": round(float(c.loc[s, "SPY"]), 3),
                                    "rho_qqq": round(float(c.loc[s, "QQQ"]), 3)}
    (EV / "diversity.json").write_text(json.dumps(out, indent=1))
    print(c.round(2).to_string())
    print(json.dumps(out, indent=1)[:3000])


if __name__ == "__main__":
    main()


def episodes(depth_atr=1.5, lookback=20, atr_n=14, window=5):
    """Outcome-free market-state description: per instrument, sessions whose close is at least depth_atr x
    ATR(14, Wilder) below the highest high of the last `lookback` sessions. An episode is a contiguous run.
    Reports episodes per instrument-year and how many distinct date clusters they form across instruments
    (episode starts within `window` sessions of each other join one cluster). No forward returns, no setups."""
    sess = B.sessions()
    res = pd.DatetimeIndex(pd.read_csv(RESERVED).session)
    starts = {}
    out = {"definition": {"depth_atr": depth_atr, "lookback": lookback, "atr": atr_n, "cluster_window": window}}
    per = {}
    for sym in gate.allocation()["enabled_downloads"]["symbols"]:
        d = B.aggregate(B.rth30(B.load30(sym, "split"), sess), sess, None).set_index("session")
        disc = B.discontinuities().get(sym, [])
        tr = pd.concat([d["high"] - d["low"], (d["high"] - d["close"].shift()).abs(),
                        (d["low"] - d["close"].shift()).abs()], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1 / atr_n, adjust=False).mean()
        hh = d["high"].rolling(lookback).max()
        state = (hh - d["close"]) >= depth_atr * atr
        if disc:   # restart after a recorded discontinuity
            cut = d.index.get_indexer(disc)
            for c in cut:
                state.iloc[c:c + lookback + atr_n] = False
        st = state & ~state.shift(fill_value=False)
        st = st[st & ~st.index.isin(res)]
        starts[sym] = st.index
        per[sym] = {int(y): int(n) for y, n in st.groupby(st.index.year).size().items()}
    pos = {t: i for i, t in enumerate(sess.index)}
    def blocks(syms):
        return {pos[t] // window for s in syms for t in starts[s]}
    def concurrency(syms):
        # mean share of the OTHER instruments in `syms` starting an episode within +-window sessions
        sh = []
        for s in syms:
            for t in starts[s]:
                p = pos[t]
                k = sum(any(abs(pos[u] - p) <= window for u in starts[o]) for o in syms if o != s)
                sh.append(k / (len(syms) - 1))
        return round(float(np.mean(sh)), 3)
    allsyms, cur = list(starts), ["SPY", "QQQ", "IWM"]
    n_ep = sum(len(v) for v in starts.values())
    nblk = len(sess) // window
    out.update({"episodes_per_instrument": per, "episodes_total": n_ep,
                "instrument_years": 6 * len(starts), "episodes_per_instrument_year": round(n_ep / (6 * len(starts)), 2),
                "five_session_blocks_total": nblk,
                "blocks_with_an_episode_start": {"current_3": len(blocks(cur)), "expanded_10": len(blocks(allsyms))},
                "episodes": {"current_3": sum(len(starts[s]) for s in cur), "expanded_10": n_ep},
                "concurrency_within_5_sessions": {"current_3": concurrency(cur), "expanded_10": concurrency(allsyms)}})
    return out


if __name__ == "__main__" and True:
    ep = episodes()
    d = json.loads((EV / "diversity.json").read_text())
    d["drawdown_episodes"] = ep
    (EV / "diversity.json").write_text(json.dumps(d, indent=1))
    print(json.dumps(ep, indent=1))
