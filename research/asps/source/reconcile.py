"""Reproduce frozen development configurations from the supplied CSV data."""
import json
import sys
from pathlib import Path

import pandas as pd

from lab5 import config, data
from scripts import strategy_v2 as S, strategy_v3 as S3, strategy_v4 as F
from strategy import engine as G, engine_v2 as V, engine_v3 as E3, master_engine as M

CHANGES = ["displacement", "structural_stop", "exit_opposing_only"]
FLAGS = {"A1": ["A1"], "A2": ["A1", "A2"], "B1": ["A1", "A2", "B1"], "B2": ["A1", "A2", "B2"]}

def prepare(root):
    R, R3, c = S.rules(), S3.rules3(), config.load()
    c._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c)
    reserved = pd.DatetimeIndex(pd.read_csv(root / "replay_reserved_sessions_2016_2021.csv").session)
    P = {}
    for sym in R["instruments"]:
        paths = sorted((root / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
        if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(2016, 2022)]:
            raise ValueError("Development minute files must cover exactly 2016–2021")
        parts = [pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths]
        x = pd.concat(parts)
        x.index = pd.to_datetime(x.index, utc=True)
        x = x.sort_index()
        x = x[~x.index.duplicated()]
        x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
        bars = data.build_bars(c, x, sess)
        X = V.context(R, c, bars, sess)
        mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
        mask &= ~pd.DatetimeIndex(X["cx"]["session"]).isin(sess.index[-R["session"]["swing_sessions"]:])
        P[sym] = (X, G.minute_arrays(bars, sess, R), V.opportunities(R, X), mask)
        print(sym, len(x), len(P[sym][2]), flush=True)
    return R, R3, P, reserved

def run(R, R3, P, name):
    trades, states = [], []
    cfg = R["configurations"]["V2_6"]
    with E3.applied(R3, CHANGES):
        for sym, (X, minutes, opportunities, mask) in P.items():
            args = R, X, minutes, opportunities, cfg, mask
            tr, st = V.run(*args) if name == "V3_D" else M.run(*args, FLAGS[name])
            trades.append(tr.assign(instrument=sym))
            states.append(st.assign(instrument=sym))
    tr = S.distinct(pd.concat(trades, ignore_index=True))
    tr = tr[(tr.d > 0) & tr.fam.isin(["A", "B"])].copy()
    return tr.assign(cell=tr.fam + "_long", grade=tr.gradeA.map({True: "A", False: "acceptable"})), pd.concat(states, ignore_index=True)

def main(root, prior, out):
    out.mkdir(exist_ok=True)
    F.check_frozen()
    ledger = json.loads((prior / "ledger.json").read_text())
    R, R3, P, reserved = prepare(root)
    metrics, report = {}, {}
    for name in ["V3_D", *FLAGS]:
        tr, st = run(R, R3, P, name)
        assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
        tr.to_csv(out / f"{name}_trades.csv.gz", index=False)
        st.to_csv(out / f"{name}_states.csv.gz", index=False)
        m = metrics[name] = F.exact(R, tr)
        old = ledger["benchmark"] if name == "V3_D" else ledger["candidates"][name]["metrics"]
        delta = {k: m[k] - v for k, v in old.items() if isinstance(v, (int, float))}
        previously_recorded = None
        if name in FLAGS:
            expected = pd.read_csv(prior / f"{name}_trades.csv.gz", float_precision="round_trip")
            actual = tr.reset_index(drop=True)
            columns = ["instrument", "opp", "setup_note", "t", "exit_t", "fill", "stop", "target", "risk", "R", "why"]
            pd.testing.assert_frame_equal(actual[columns], expected[columns], check_exact=False, atol=1e-12, rtol=1e-12)
            previously_recorded = True
        report[name] = {"metrics": m, "stored_metric_delta": delta, "trade_rows_reconciled": previously_recorded}
        if name in FLAGS:
            p = F.promotion(m, metrics["A2" if name.startswith("B") else "V3_D"])
            report[name]["promotion"] = p
        (out / "reconciliation.json").write_text(json.dumps(report, indent=2))
        print(name, m["n"], m["x2"], delta, flush=True)
        assert all(abs(v) <= 1e-9 for v in delta.values()), "Stored metric mismatch"

if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
