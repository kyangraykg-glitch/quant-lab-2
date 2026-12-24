"""ERC runner (ERC_SPEC.md with amendment 1).
  python erc_eval.py quality    acquisition, coverage and volume-only timing report (no return; works on partial data)
  python erc_eval.py count      S0 matched-event counts (no return)
  python erc_eval.py evaluate   single development run (all 40 stocks queried, freeze intact, committed)"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
for d in ("stocks", "htc", "data_expansion", "earnings"):
    sys.path.insert(0, str(ASPS / d))
import bars as B  # noqa: E402
import erc  # noqa: E402
import htcx  # noqa: E402

OUT = HERE / "evidence"
SYMS = [x["symbol"] for x in json.loads((ASPS / "stocks/universe.json").read_text())["universe"]]
FROZEN = ["earnings/ERC_SPEC.md", "earnings/erc.py", "earnings/erc_eval.py", "earnings/test_erc.py", "stocks/universe.json", "stocks/htcx.py",
          "htc/htc.py", "data_expansion/bars.py", "dev/replay_reserved_sessions_2016_2021.csv", "earnings/evidence/data_manifest.sha256"]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731


def extended_volume(x, sess):
    """Volume 16:30-20:00 on session s-1 plus 04:00-09:30 on session s."""
    m = x.index.hour * 60 + x.index.minute
    day = pd.DatetimeIndex(x.index.tz_localize(None).normalize())
    g = lambda k: x["volume"][k].groupby(day[k]).sum().reindex(sess.index).fillna(0).to_numpy()  # noqa: E731
    return np.r_[0.0, g((m >= 990) & (m < 1200))[:-1]] + g((m >= 240) & (m < 570))


def load(syms):
    CA, R = htcx.corp_actions("dev"), htcx.daily_ratio("dev")
    panels = {}
    for s in syms:
        I, _ = htcx.make(s, 2016, 2021, "dev", CA, R)
        x, _ = htcx.sane(htcx.load30(s, 2016, 2021))
        r = B.rth30(x, I.sess)
        if not r["aligned"].all():
            raise AssertionError(f"misaligned bars: {s}")
        b = pd.DataFrame({"s": I.sess.index.get_indexer(r["session"]), "slot": r["slot"].to_numpy(), "t0": B._ns(r.index), "t1": B._ns(r["end"]),
                          "open": r["open"].to_numpy(), "close": r["close"].to_numpy(), "volume": r["volume"].to_numpy()})
        panels[s] = erc.panel(I.sess, b, extended_volume(x, I.sess), I.atr, I.reserved, I.divs, I.disc)
    return panels


def queried():
    return [s for s in SYMS if (erc.AV / f"AV_{s}.json").exists()]


def prepare(full):
    have = queried()
    if full and len(have) < len(SYMS):
        sys.exit(f"refused: {len(have)}/{len(SYMS)} stocks queried; no partial-universe counts or outcomes")
    meta = {s: erc.load_events(s) for s in have}
    panels = load(have)
    E, bad = erc.events(panels, meta)
    return panels, meta, E, bad


def quality():
    panels, meta, E, bad = prepare(False)
    gap = [s for s, q in meta.items() if q is None]
    T = E[~E["timing"].isin(["", "not_checkable"])]
    share = lambda t: round(float((t["timing"] == "consistent").mean()), 4)  # noqa: E731
    U = E[E["use"]]
    wk = E.dropna(subset=["S"])["S"].dt.to_period("W-SUN")
    allwk = pd.period_range("2016-01-04", "2021-12-31", freq="W-SUN")
    n = wk.value_counts().reindex(allwk, fill_value=0)
    top4 = [float(v.nlargest(4).sum() / v.sum()) for _, v in n.groupby(n.index.end_time.to_period("Q")) if v.sum()]
    out = {"stocks_queried": len(meta), "stocks_missing": [s for s in SYMS if s not in meta], "coverage_gaps": gap,
           "reports_in_window": len(E), "reports_per_stock": {s: int((E["sym"] == s).sum()) for s in meta},
           "report_time": E["time"].replace("", "missing").value_counts().to_dict(), "status": E["status"].value_counts().to_dict(),
           "timing": E["timing"].replace("", "ambiguous").value_counts().to_dict(),
           "highest_volume_share": share(T), "highest_volume_share_by_stock": {s: share(t) for s, t in T.groupby("sym")},
           "timing_conflict_share": round(float((T["timing"] == "timing_conflict").mean()), 4), "unreliable_stocks": bad,
           "dataset_unreliable": bool((T["timing"] == "timing_conflict").mean() > erc.P["conflict_share"]),
           "usable_events": len(U), "usable_by_year": U["year"].value_counts().sort_index().to_dict(),
           "by_month": E.dropna(subset=["S"])["S"].dt.month.value_counts().sort_index().to_dict(),
           "by_quarter": E.dropna(subset=["S"])["S"].dt.quarter.value_counts().sort_index().to_dict(),
           "share_in_busiest_4_weeks_of_quarter": round(float(np.mean(top4)), 3), "weeks_without_event": int((n == 0).sum()), "weeks": len(allwk)}
    (OUT / "quality.json").write_text(json.dumps(out, indent=1, default=str))
    D = T[T["timing"] != "consistent"][["sym", "report", "time", "timing", "shift", "xr"]]
    D.to_csv(OUT / "timing_discrepancies.csv", index=False)
    print(json.dumps(out, default=str))
    print(D.to_string(index=False))


def size_bins(E):
    return pd.cut(E["r0"].abs(), [0, .01, .02, .04, np.inf], labels=["<1%", "1-2%", "2-4%", ">4%"])


def counts():
    panels, meta, E, bad = prepare(True)
    U, k = E[E["use"]].copy(), erc.P["primary"]
    U["n_ctrl"] = [0] * len(U)
    keep = []
    for s, g in U.groupby("sym"):
        ok = erc.eligible(panels[s])[0] & erc.window_ok(panels[s], k)
        pool = erc.control_pool(panels[s], meta[s]) & ok
        for i, r in g.iterrows():
            U.loc[i, "n_ctrl"] = len(erc.match(panels[s], pool, r["s"]))
            if ok[r["s"]]:
                keep.append(i)
    U = U.loc[sorted(keep)]
    M = U[U["n_ctrl"] > 0]
    out = {"events_k3": len(U), "matched": len(M), "S0_pass": bool(len(M) >= erc.P["min_events"]),
           "matched_by_year": M["year"].value_counts().sort_index().to_dict(),
           "bullish": int((M["r0"] > 0).sum()), "bearish": int((M["r0"] < 0).sum()), "median_controls": float(M["n_ctrl"].median()),
           "matched_share_by_reaction_size": M.groupby(size_bins(M), observed=False).size().div(
               U.groupby(size_bins(U), observed=False).size()).round(3).to_dict(),
           "events_by_reaction_size": U.groupby(size_bins(U), observed=False).size().to_dict()}
    (OUT / "counts.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


def book(r):
    r = np.asarray(r, float)
    eq = np.cumsum(r)
    loss = -r[r < 0].sum()
    return dict(n=len(r), exp=float(r.mean()), median=float(np.median(r)), win=float((r > 0).mean()), pf=float(r[r > 0].sum() / loss) if loss else None,
                max_dd=float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()), net=float(r.sum()))


def horizon(E, panels, meta, k):
    z = erc.with_excess(E, panels, meta, k)
    z["gross"] = erc.with_excess(E, panels, meta, k, 0, 0)["R"]
    z["R_2c"] = erc.with_excess(E, panels, meta, k, None, 0)["R"]
    m = z["R"].notna()
    x = z["excess"].dropna()
    d = np.sign(E["r0"])
    mon = E["S"].dt.to_period("M")
    side = {}
    for nme, v in (("bullish", 1), ("bearish", -1)):
        q = m & (d == v)
        side[nme] = {**book(z["R"][q]), "excess": float(z["excess"][q].mean()), "n_excess": int(z["excess"][q].notna().sum())}
    out = dict(net=book(z.loc[E[m].sort_values(["s", "sym"]).index, "R"]), gross_exp=float(z["gross"].mean()), exp_2c_only=float(z["R_2c"].mean()),
               net_ci90=erc.boot(z["R"][m], mon[m]), n_excess=len(x), excess=float(x.mean()), excess_ci90=erc.boot(x, mon[x.index]), sides=side,
               net_by_year=z["R"][m].groupby(E["year"][m]).mean().to_dict(), excess_by_year=x.groupby(E["year"][x.index]).mean().to_dict(),
               net_unmatched=float(z["R"][m & z["excess"].isna()].mean()))
    return out, z


def path(E, panels, k):
    """Gross R split into intraday (after entry) and overnight parts, and the largest adverse overnight gap in R."""
    rows = []
    for r in E.itertuples():
        p, s, d = panels[r.sym], r.s, np.sign(r.r0)
        o, c, v, a = p["dopen"], p["dclose"], p["div"], p["atr1"][s]
        j = np.arange(s + 1, s + k + 1)
        gap = d * (o[j] - c[j - 1] + v[j]) / a
        rows.append((d * (c[s] - p["o"][s, 1]) / a + (d * (c[j] - o[j]) / a).sum(), gap.sum(), max(0.0, -gap.min()) if k else 0.0))
    return pd.DataFrame(rows, columns=["intraday", "overnight", "worst_gap"], index=E.index)


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True).stdout.strip()


def data_files():
    return sorted([*(htcx.CACHE).glob("bars30*/*.parquet"), *(htcx.CACHE).glob("daily_*.parquet"), *(htcx.CACHE).glob("*dev*.json"), *erc.AV.glob("*.json")])


def freeze():
    if len(queried()) < len(SYMS):
        sys.exit("refused: acquisition incomplete")
    OUT.joinpath("data_manifest.sha256").write_text("".join(f"{sha(p)} {p.relative_to(htcx.CACHE)}\n" for p in data_files()))
    (HERE / "erc_freeze.sha256").write_text("".join(f"{sha(ASPS / p)} {p}\n" for p in FROZEN))


def integrity():
    chk = {}
    for f, root in ((HERE / "erc_freeze.sha256", ASPS), (OUT / "data_manifest.sha256", htcx.CACHE)):
        L = [x.split(None, 1) for x in f.read_text().splitlines()]
        chk[f.name] = bool(L) and all((root / p).exists() and sha(root / p) == h for h, p in L)
        if root is htcx.CACHE:
            chk["no_extra_data"] = {p for _, p in L} == {str(p.relative_to(root)) for p in data_files()}
    chk["committed"] = git("status", "--porcelain", "--", str(ASPS)) == ""
    chk["quality_ok"] = not json.loads((OUT / "quality.json").read_text())["dataset_unreliable"]
    chk["s0"] = json.loads((OUT / "counts.json").read_text())["S0_pass"]
    return chk


def evaluate():
    rec, head = OUT / "execution_record.jsonl", git("rev-parse", "HEAD")
    if rec.exists():
        sys.exit("refused: already started once")
    chk = integrity()
    if not all(chk.values()):
        sys.exit("integrity failed: " + json.dumps(chk))
    panels, meta, A, bad = prepare(True)
    if bool((A["timing"] == "timing_conflict").sum() / A["timing"].isin(["consistent", "volume_variation", "timing_conflict", "unresolved"]).sum()
            > erc.P["conflict_share"]):
        sys.exit("refused: dataset timing unreliable")
    now = lambda: dt.datetime.now(dt.timezone.utc).isoformat()  # noqa: E731
    with rec.open("a") as f:
        f.write(json.dumps({"event": "started", "utc": now(), "head": head}) + "\n")
    E, K = A[A["use"]].copy(), erc.P["primary"]
    E["s"], E["year"] = E["s"].astype(int), E["year"].astype(int)
    H, Z = {}, {}
    for k in erc.P["horizons"]:
        H[k], Z[k] = horizon(E, panels, meta, k)
    z = Z[K]
    g, detail = erc.gates(E, z)
    ok = E[z["R"].notna()]
    W = path(ok, panels, K)
    keep = erc.overlay(ok, K)
    sens = {}
    for nme, q in (("conflicts_restored", A["status"] == "eligible"), ("without_unresolved", A["use"] & (A["timing"] != "unresolved"))):
        e = A[q].copy()
        y = erc.with_excess(e, panels, meta, K)
        sens[nme] = dict(n=int(y["R"].notna().sum()), net=float(y["R"].mean()), excess=float(y["excess"].mean()))
    weeks = pd.period_range("2016-02-01", "2021-12-31", freq="W-SUN")
    out = dict(head=head, integrity=chk, primary=K, verdict="PASS" if all(g.values()) else "NOT SUPPORTED", gates=g, detail=detail,
               horizons_secondary_except_primary=H, unreliable_stocks=bad, sensitivity=sens,
               by_stock={s: dict(n=int(len(v)), net=float(v.mean())) for s, v in z["R"].dropna().groupby(E["sym"])},
               by_size=z["R"].groupby(size_bins(E), observed=False).agg(["size", "mean"]).to_dict("index"),
               excess_by_size=z["excess"].groupby(size_bins(E), observed=False).agg(["count", "mean"]).to_dict("index"),
               excess_by_surprise_sign_descriptive=z["excess"].groupby(np.sign(E["surprise"])).agg(["count", "mean"]).to_dict("index"),
               path=dict(intraday_gross=float(W["intraday"].mean()), overnight_gross=float(W["overnight"].mean()),
                         share_gap_over={str(t): float((W["worst_gap"] > t).mean()) for t in (1, 2, 3)},
                         gap_quantiles={str(q): float(W["worst_gap"].quantile(q)) for q in (.5, .75, .9, .95, .99, 1)}),
               overlay={**book(z.loc[keep, "R"]), "per_week": len(keep) / len(weeks)}, events_per_week=len(ok) / len(weeks))
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    L = E[["sym", "S", "time", "timing", "r0", "year"]].join(z).join(W)
    L["overlay"] = L.index.isin(keep)
    L.to_csv(OUT / "events.csv", index=False)
    with rec.open("a") as f:
        f.write(json.dumps({"event": "completed", "utc": now(), "verdict": out["verdict"]}) + "\n")
    print(json.dumps({k: out[k] for k in ("verdict", "gates", "detail", "sensitivity", "overlay")}, default=str))


if __name__ == "__main__":
    {"quality": quality, "count": counts, "freeze": freeze, "evaluate": evaluate}[sys.argv[1]]()
