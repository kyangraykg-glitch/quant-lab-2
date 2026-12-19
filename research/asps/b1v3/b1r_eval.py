"""Protocol R: one-time recent-period evaluation of unchanged B1 V3 (A0 x R3) (REMAINING_DIRECTIONS_PROTOCOLS.md R;
contract b1r_contract.json). No strategy logic: b1v2.intents_a (unfiltered) -> b1v2.replay under rev.managed('R3').

  python ../b1v3/b1r_eval.py verify ../b1v3/evidence/r_verify   development re-run == committed A0 ledgers (pre-check)
  python ../b1v3/b1r_eval.py run    ../b1v3/evidence/r_run      the one authorized run (development + 2022-2024)
Run from research/asps/source."""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1t as T  # noqa: E402
import b1t_eval as TE  # noqa: E402  (frozen B1 T reporting: book_summary, drift, market_context)
import b1d5_eval as E5  # noqa: E402
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
from rev_run import attach  # noqa: E402

CON = json.loads((HERE / "b1r_contract.json").read_text())
CR = CON["criteria"]
AUTH = HERE / "b1r_authorization.json"
KEY = ["instrument", "opp"]


def integrity(mode):
    chk = {}
    for line in (HERE / "b1r_freeze.sha256").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, p = line.split()
        chk[f"frozen:{p}"] = E5.sha(ASPS / p) == h
    if mode == "run":
        chk["eval_script_matches_committed_checksum"] = E5.sha(Path(__file__)) == (HERE / "b1r_eval.sha256").read_text().split()[0]
        chk["eval_script_committed_unmodified"] = E5.git("status", "--porcelain", "--", "b1r_eval.py", "b1r_eval.sha256").stdout.strip() == ""
        chk["owner_authorization_present"] = AUTH.exists()
    return chk


def run_period(period):
    import b1v2 as B
    import model as F
    from cont import lows5
    R, R3, P, FIVE, reserved, sess = T.prepare_period(period)
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    LV = E5.levels(P)
    ia, pre = B.intents_a(R, R3, P)
    years = T.PERIODS[period]
    books, chk = {}, {}
    for bk in ("setup", "portfolio"):
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, led = B.replay(R, P, C, ia, pre, bk == "portfolio")
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        assert not pd.DatetimeIndex(x.session).isin(reserved).any(), "reserved-session entry"
        assert not x.duplicated(KEY).any() and ((x.fill_ns - x.t) == rev.MIN).all() and (x.fill <= x.limit + 1e-10).all()
        assert ((x.year >= years[0]) & (x.year <= years[1])).all(), "entry outside the period"
        chk.update({f"{period}_{bk}_{k}": v for k, v in E5.runner_integrity(x, legs, P).items()})
        x = E5.enrich(x, P, R, C, LV, "A0")
        x = TE.drift(x, legs, P, sess, years)
        books[bk] = (x, led)
    return books, chk, TE.market_context(P, sess, years), int(((reserved.year >= years[0]) & (reserved.year <= years[1])).sum())


def identity(books):
    out = {}
    for bk, (x, _) in books.items():
        ref = pd.read_csv(HERE / f"evidence/d5_eval/A0_{bk}_trades.csv.gz", float_precision="round_trip")
        a = x.sort_values(KEY).reset_index(drop=True)
        b = ref.sort_values(KEY).reset_index(drop=True)
        out[f"dev_{bk}_same_trades"] = bool(len(a) == len(b) and (a[KEY].values == b[KEY].values).all())
        out[f"dev_{bk}_same_net_R"] = bool(out[f"dev_{bk}_same_trades"] and np.allclose(a.net_R, b.net_R, atol=1e-9, rtol=0))
    return out


def seg(x):
    """Attribution measures for one segment (spec R5)."""
    if not len(x):
        return {"n": 0}
    s = E5.summ(x)
    on = x[x.overnight.astype(bool)]
    idn = x[~x.overnight.astype(bool)]
    return {**{k: s.get(k) for k in ("n", "net_R", "exp_R", "PF", "win")},
            "gross_exp_R": round(float(x.gross_R.mean()), 4), "cost_R_per_trade": round(float((x.gross_R - x.net_R).mean()), 4),
            "cost_share_median": round(float(x.cost_share.median()), 4), "risk_atr_median": round(float(x.risk_atr.median()), 3),
            "atr_pct_of_price_median": round(float((x.atr / x.fill).median() * 100), 3),
            "xs60_atr_mean": round(float(x.xs60_atr.mean()), 4), "xs_sess_atr_mean": round(float(x.xs_sess_atr.mean()), 4),
            "xs_next_open_atr_mean": round(float(x.xs_next_open_atr.mean()), 4), "fwd60_atr_mean": round(float(x.fwd60_atr.mean()), 4),
            "overnight_n": int(len(on)), "overnight_net_R": round(float(on.net_R.sum()), 3), "intraday_net_R": round(float(idn.net_R.sum()), 3),
            "gap_R_w": round(float(x.gap_R_w.sum()), 3), "gap_R_drift": round(float(x.gap_R_drift.sum()), 3),
            "drift_adj_net_R": round(float(x.net_R_drift_adj.sum()), 3), "net_R_ex_excess_gap": round(float(x.net_R_ex_excess_gap.sum()), 3),
            "tp1_rate": round(float(x.tp1_hit.astype(bool).mean()), 3),
            "tp2_rate": round(float(x.tp2_hit.astype(bool).mean()), 3), "tp3_rate": round(float(x.tp3_hit.astype(bool).mean()), 3),
            "tp1_then_loss": int(x.tp1_then_loss.astype(bool).sum()), "mfe_R_med": round(float(x.mfe_R.median()), 3),
            "mae_R_med": round(float(x.mae_R.median()), 3),
            "follow_through_share": round(float((x.validity == "follow-through").mean()), 3)}


def verdict(p):
    t = {"exp": p["exp_R"] >= CR["min_exp_R"], "PF": (p["PF"] or 0) >= CR["min_PF"], "DD": p["max_dd_R"] <= CR["max_dd_R"],
         "ex_top5": p["ex_top5"] > 0, "years": p["years_nonneg"] >= CR["min_years_nonneg"], "instruments": p["instruments_nonneg"],
         "drift_adj": p["drift_adj_net_R"] > 0, "ex_excess_gap": p["net_R_ex_excess_gap"] > 0}
    t = {k: bool(v) for k, v in t.items()}
    if p["n"] and (p["exp_R"] <= 0 or (p["PF"] or 0) <= 1.0):
        v = "FAILS"
    elif all(t.values()):
        v = "RECENT STRENGTH"
    else:
        v = "NOT MATERIALLY DIFFERENT"
    return {"tests": t, "verdict": v}


def diff_ci(a, b, n=10000, seed=20261219):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return {"diff": round(float(a.mean() - b.mean()), 4), "ci95": [round(float(np.quantile(d, .025)), 4), round(float(np.quantile(d, .975)), 4)]}


def main(mode, out):
    out = Path(out)
    if mode not in ("verify", "run"):
        raise SystemExit("mode must be verify or run")
    log = out / "execution_record.jsonl"
    if log.exists():
        raise SystemExit("an attempt already exists in this directory: no repeated run")
    out.mkdir(parents=True, exist_ok=True)
    rec = {"mode": mode, "start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": E5.git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity(mode)
    if not all(chk.values()):
        log.open("a").write(json.dumps({**rec, "integrity": chk, "result": "refused: integrity"}) + "\n")
        raise SystemExit("integrity check failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({**rec, "result": "started"}) + "\n")
    dev, c1, mc_dev, rs_dev = run_period("development")
    chk.update(c1)
    chk.update(identity(dev))
    if mode == "verify" or not all(v for v in chk.values() if isinstance(v, bool)):
        (out / "verify.json").write_text(json.dumps(chk, indent=1, default=str))
        log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                        "result": "verify completed" if mode == "verify" else "stopped before reference: development identity failed",
                                        "checks_ok": all(v for v in chk.values() if isinstance(v, bool))}) + "\n")
        print(json.dumps(chk, indent=1, default=str))
        return
    ref, c2, mc_ref, rs_ref = run_period("reference")
    chk.update(c2)
    chk["reserved_sessions_reference"] = rs_ref
    res = {"mode": mode, "head": rec["head"], "checks": chk, "classification": "2020-2021 development (in-sample); 2022-2024 reference (previously examined)",
           "market_context": {**mc_dev, **mc_ref}, "books": {}}
    for bk in ("setup", "portfolio"):
        xd, xr = dev[bk][0], ref[bk][0]
        x20 = pd.concat([xd[xd.year >= 2020], xr], ignore_index=True)
        b = {"reference_2022_2024": TE.book_summary(xr), "recent_2020_2024": TE.book_summary(x20),
             "development_2016_2021": TE.book_summary(xd),
             "segments": {"2016-2019": seg(xd[xd.year <= 2019]), "2020-2021": seg(xd[xd.year >= 2020]), "2022-2024": seg(xr)},
             "annual": {int(y): seg(g) for y, g in pd.concat([xd, xr]).groupby("year")},
             "context_types": {k: seg(g) for k, g in xr.groupby("type")},
             "change_vs_dev_2016_2021": diff_ci(xr.net_R, xd.net_R), "change_vs_2019_2021": diff_ci(xr.net_R, xd[xd.year >= 2019].net_R)}
        res["books"][bk] = b
        xr.to_csv(out / f"R_ref_{bk}_trades.csv.gz", index=False)
        ref[bk][1].to_csv(out / f"R_ref_{bk}_orders.csv.gz", index=False)
        xd.to_csv(out / f"R_dev_{bk}_trades_enriched.csv.gz", index=False)
    p = res["books"]["portfolio"]["reference_2022_2024"]
    res["decision"] = {**verdict(p), "values": {k: p.get(k) for k in ("n", "exp_R", "PF", "max_dd_R", "ex_top5", "years_nonneg",
                                                                        "instruments_nonneg", "drift_adj_net_R", "net_R_ex_excess_gap")}}
    res["objectives_portfolio_reference"] = {k: (p.get(m), op, th) for k, m, op, th in
                                             (("win", "win", ">=", .65), ("exp", "exp_R", ">=", .30), ("PF", "PF", ">=", 1.75), ("DD", "max_dd_R", "<=", 15))}
    ok = all(v for v in chk.values() if isinstance(v, bool))
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "result": "completed",
                                    "checks_ok": ok, "verdict": res["decision"]["verdict"]}) + "\n")
    print(json.dumps({"checks_ok": ok, "decision": res["decision"]}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
