"""Diagnostic only (not a configuration, frozen rules untouched): random long entries matched to the
frozen strategy's trades. Each trade's entry moves to a random eligible 15m close of the same
instrument and month, keeping its risk (in ATR15) and target (in R) and the same swing exits with
the EMA exit. 200 resamples per period; costs at 2x. Writes results/strategy_v1_random.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from scripts import strategy_v1 as S  # noqa: E402
from strategy import engine as G  # noqa: E402


def main() -> int:
    R, c = S.rules(), c5.load()
    fz = S.ledger()["frozen"]
    P, reserved, sess = S.prepare(R, c)
    kc = dict(R["configurations"][fz["config"]], setups=fz["setups"])
    rt2 = 4 * R["costs"]["per_share_side"]
    rng = np.random.default_rng(20261211)
    out = {}
    se = R["session"]
    h0, m0 = map(int, se["first_entry_bar_end"].split(":"))
    h1, m1 = map(int, se["last_entry_bar_end"].split(":"))
    for tag, years in (("design_2016_2021", R["selection"]["design_years"]), ("evaluation_2022_2024", R["selection"]["evaluation_years"])):
        tr, _ = S.run_config(R, P, reserved, sess, kc, years, tuple(fz["grades"]))
        strat = float((tr["R"] - rt2 / tr["risk"]).mean())
        sims = []
        pools = {}
        for sym, d in P.items():
            cx, m = d["cx"], d["m"]
            mon = pd.DatetimeIndex(cx["session"]).to_period("M")
            ok = (cx["tod"] >= h0 * 60 + m0) & (cx["tod"] <= h1 * 60 + m1) & ~cx["last"] & ~cx["session"].isin(reserved) & cx["A"].notna()
            for mo in np.unique(mon[ok]):
                pools[(sym, mo)] = np.flatnonzero(ok.to_numpy() & (mon == mo))
        for _ in range(200):
            vals = []
            for r in tr.itertuples():
                d = P[r.instrument]
                cx, m = d["cx"], d["m"]
                mo = pd.Timestamp(r.session).to_period("M")
                j = int(rng.choice(pools[(r.instrument, mo)]))
                A = cx["A"].iat[j]
                e = int(np.searchsorted(m["t"], cx["t"].iat[j], "left"))
                fill = m["open"][e]
                risk = r.risk / cx["A"].iat[r.j] * A
                stop, tgt = fill - risk, fill + r.target_R * risk
                last_s = m["sid"][e] + R["session"]["swing_sessions"] - 1
                if last_s >= len(m["flat"]):
                    continue
                end = int(m["flat"][last_s])
                t15, al = cx["t"].to_numpy(), cx["al15"].to_numpy()
                k = np.flatnonzero((t15 > m["t"][e]) & (t15 <= m["t"][end]) & (al == -1))
                if len(k):
                    end = min(end, int(np.searchsorted(m["t"], t15[k[0]], "left")))
                px, _, _ = G._scan(m, e, end, 1, stop, tgt)
                vals.append((px - fill) / risk - rt2 / risk)
            sims.append(float(np.mean(vals)))
        sims = np.array(sims)
        out[tag] = {"strategy_expectancy_2x": strat, "random_mean_2x": float(sims.mean()),
                    "random_p95_2x": float(np.percentile(sims, 95)), "strategy_percentile": float((sims < strat).mean() * 100),
                    "n_trades": int(len(tr))}
    (c5.ROOT / "results" / "strategy_v1_random.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
