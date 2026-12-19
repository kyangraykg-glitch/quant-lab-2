"""Amendment 1 dividend cross-check. Compares Alpaca's cash-dividend records with the persistent steps of the
factor f = (dividend-adjusted daily close) / (raw regular-session close). A step on ex-date t implies a
dividend of about raw_close[t-1] * step. Both sources are Alpaca's, so agreement is a consistency check,
not independent verification. Executable prices are never replaced. Writes evidence/dividend_crosscheck.csv,
the reconciled record (gitignored cache) and its checksum."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

import bars as B
import gate

HERE = B.HERE
EV = HERE / "evidence"
W = 5
THRESH = 0.0008


def steps(sym, sess):
    """Persistent steps of f: centred rolling median (9 sessions) removes one-day close mismatches; positive
    jumps within 3 sessions of each other are merged into one step dated at the largest jump."""
    raw = B.aggregate(B.rth30(B.load30(sym, "raw"), sess), sess, None).set_index("session")
    dv = pd.read_parquet(B.CACHE / f"{sym}_sip_dividend_1d_2016_2021.parquet")
    dv.index = dv.index.tz_localize(None).normalize()
    f = (dv["close"] / raw["close"]).dropna()
    g = f.rolling(9, center=True, min_periods=5).median()
    d = (g / g.shift() - 1).fillna(0.0)
    idx = np.flatnonzero(d.to_numpy() > 0.0002)
    clusters, cur = [], []
    for i in idx:
        if cur and i - cur[-1] > 3:
            clusters.append(cur); cur = []
        cur.append(i)
    if cur:
        clusters.append(cur)
    out = []
    prev = raw["close"].shift(1)
    for c in clusters:
        step = float(np.prod(1 + d.to_numpy()[c]) - 1)
        if step > THRESH:
            i = c[int(np.argmax(d.to_numpy()[c]))]
            t = d.index[i]
            out.append({"date": t, "step": step, "implied_rate": float(prev.loc[t] * step / (1 + step))})
    return pd.DataFrame(out).set_index("date") if out else pd.DataFrame(columns=["step", "implied_rate"]), raw


def match(rec_dates, step_dates, sess_index, tol=5):
    pos = {t: i for i, t in enumerate(sess_index)}
    pairs, used = {}, set()
    for d in rec_dates:
        best = None
        for s in step_dates:
            if s in used:
                continue
            k = abs(pos.get(s, 10**9) - pos.get(d, -10**9))
            if k <= tol and (best is None or k < best[0]):
                best = (k, s)
        if best:
            pairs[d] = best[1]
            used.add(best[1])
    return pairs


def main():
    sess = B.sessions()
    recs = pd.DataFrame(B.corporate_actions()["cash_dividends"])
    recs["ex_date"] = pd.to_datetime(recs["ex_date"])
    rows, recon = [], []
    for sym in gate.allocation()["enabled_downloads"]["symbols"]:
        st, raw = steps(sym, sess)
        r = recs[recs.symbol == sym]
        g = r.groupby("ex_date").agg(n_records=("rate", "size"), rate_sum=("rate", "sum"), rate_unique=("rate", lambda x: float(x.drop_duplicates().sum())))
        pairs = match(list(g.index), list(st.index), sess.index)
        unmatched_steps = [t for t in st.index if t not in pairs.values()]
        for d in list(g.index) + unmatched_steps:
            rec = g.loc[d] if d in g.index else None
            sd = pairs.get(d) if rec is not None else d
            stp = st.loc[sd] if sd is not None else None
            implied = float(stp["implied_rate"]) if stp is not None else np.nan
            ru = float(rec["rate_unique"]) if rec is not None else np.nan
            rs = float(rec["rate_sum"]) if rec is not None else np.nan
            if rec is not None and stp is not None:
                if abs(implied - ru) <= 0.2 * ru:
                    status = "consistent" if rec["n_records"] == 1 else "duplicates_removed"
                elif abs(implied - rs) <= 0.2 * rs:
                    status = "adjustment_counts_duplicates"
                else:
                    status = "inconsistent_record_kept"
                rate = ru
            elif rec is not None:
                status, rate = "record_only (no adjustment step)", ru
            else:
                status, rate = "adjustment_only (recovered, unverified)", round(implied, 4)
            rows.append({"symbol": sym, "ex_date": d.date(), "records": int(rec["n_records"]) if rec is not None else 0,
                         "record_rate": ru, "record_rate_sum": rs, "step_date": sd.date() if sd is not None else None,
                         "adj_step": float(stp["step"]) if stp is not None else np.nan,
                         "implied_rate": implied, "status": status, "reconciled_rate": rate})
            recon.append({"symbol": sym, "ex_date": d.date(), "rate": rate, "source": status})
        dates = list(g.index) + unmatched_steps
        # acceptance of adjustment-only steps: quarterly schedule window and plausible size, else noise
        med = float(r.drop_duplicates(["ex_date", "rate"])["rate"].median())
        for row, rc in zip(rows[::-1], recon[::-1]):
            if row["symbol"] != sym:
                break
            if row["status"].startswith("adjustment_only"):
                d = pd.Timestamp(row["ex_date"])
                qyear = r["ex_date"].dt.to_period("Q") == d.to_period("Q")
                ok = d.month in (3, 6, 7, 9, 12) and not qyear.any() and 0.5 * med <= row["implied_rate"] <= 2 * med
                if not ok:
                    row["status"] = rc["source"] = "adjustment_step_rejected (noise)"
                    rc["rate"] = np.nan
        acc = [rc for rc in recon if rc["symbol"] == sym and pd.notna(rc["rate"])]
        per_year = pd.Series([pd.Timestamp(x["ex_date"]).year for x in acc]).value_counts()
        for y in range(2016, 2022):
            if per_year.get(y, 0) < 4:
                rows.append({"symbol": sym, "ex_date": str(y), "records": int(per_year.get(y, 0)),
                             "status": f"missing_in_both_sources ({4 - per_year.get(y, 0)} of 4 in {y})"})
    out = pd.DataFrame(rows)
    EV.mkdir(exist_ok=True)
    out.to_csv(EV / "dividend_crosscheck.csv", index=False)
    rc = pd.DataFrame(recon).dropna(subset=["rate"])
    both_ok = ("consistent", "duplicates_removed", "adjustment_counts_duplicates", "inconsistent_record_kept")
    rc["usage"] = np.where(rc["source"].isin(both_ok), "both_directions",
                           "unverified: debit shorts, no credit to longs")
    p = B.CACHE / "dividends_reconciled_2016_2021.csv"
    rc.to_csv(p, index=False)
    (HERE / "manifest_dividends.sha256").write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n")
    print(out["status"].value_counts().to_string())
    print(out[~out["status"].isin(["consistent"])].to_string())


if __name__ == "__main__":
    main()
