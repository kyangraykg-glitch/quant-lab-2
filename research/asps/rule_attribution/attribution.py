"""Rule attribution from EXISTING ledgers only. No strategy is re-run, no data is
loaded, no thresholds are varied, no validation or holdout files are read.
Net = R - 0.04/risk (stressed 2x round-trip cost), the convention of every source book."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "evidence"
EF = ROOT / "execution_foundation/release_evidence"
CE = ROOT / "capped_entry/evidence"
rng = np.random.default_rng(20261210)


def fam(note):
    note = str(note)
    if note.startswith("area"):
        return "B_continuation"
    return {"immediate": "A_immediate", "retest": "A_retest"}.get(note, "other")


def boot(x, n=4000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return [np.nan, np.nan]
    m = rng.choice(x, (n, len(x))).mean(1)
    return [round(float(np.quantile(m, .025)), 4), round(float(np.quantile(m, .975)), 4)]


def stats(R, net):
    R, net = np.asarray(R, float), np.asarray(net, float)
    if len(R) == 0:
        return {"n": 0}
    pos, neg = net[net > 0].sum(), -net[net < 0].sum()
    return {"n": int(len(R)), "win": round(float((net > 0).mean()), 3),
            "gross_mean": round(float(R.mean()), 4), "net_mean": round(float(net.mean()), 4),
            "net_sum": round(float(net.sum()), 2), "pf_net": round(float(pos / neg), 3) if neg else None,
            "net_ci95": boot(net)}


def book(df, note_col="setup_note", R="R", risk="risk"):
    df = df.copy()
    df["family"] = df[note_col].map(fam)
    df["net"] = df[R] - 0.04 / df[risk]
    out = {"ALL": stats(df[R], df.net)}
    for f, g in df.groupby("family"):
        out[f] = stats(g[R], g.net)
    yr = pd.to_datetime(df["session"]).dt.year
    for lab, msk in (("2016-18", yr <= 2018), ("2019-21", yr >= 2019)):
        out[lab] = {f: round(float(g.net.sum()), 2) for f, g in df[msk].groupby("family")}
    return out, df


res = {}
books = {
    "V3_D_setup_historical": ROOT / "reconciled/V3_D_trades.csv.gz",
    "A1_setup_historical": ROOT / "reconciled/A1_trades.csv.gz",
    "A2_setup_historical": ROOT / "reconciled/A2_trades.csv.gz",
    "B1_setup_historical": EF / "frozen_B1_setup_trades.csv.gz",
    "B1_portfolio_historical": EF / "frozen_B1_portfolio_trades.csv.gz",
    "B1_setup_target_cap_only": EF / "target_cap_only_setup_trades.csv.gz",
    "B1_portfolio_target_cap_only": EF / "target_cap_only_portfolio_trades.csv.gz",
    "B1_setup_fixed_trade_conservative": EF / "fixed_trade_conservative_setup_trades.csv.gz",
    "B1_portfolio_fixed_trade_conservative": EF / "fixed_trade_conservative_portfolio_trades.csv.gz",
    "corrected_setup": EF / "corrected_execution_foundation_setup_trades.csv.gz",
    "corrected_portfolio": EF / "corrected_execution_foundation_portfolio_trades.csv.gz",
    "capped_setup": CE / "run/capped_entry_025R_setup_trades.csv.gz",
    "capped_portfolio": CE / "run/capped_entry_025R_portfolio_trades.csv.gz",
    "adaptive_integrated_full_exit": ROOT / "adaptive_cycle/evidence/integrated_trades.csv.gz",
    "adaptive_partial_matched": ROOT / "adaptive_cycle/evidence/partial_matched.csv.gz",
    "adaptive_partial_overnight_flat_matched": ROOT / "adaptive_cycle/evidence/overnight_matched.csv.gz",
}
frames = {}
for k, p in books.items():
    res[k], frames[k] = book(pd.read_csv(p))
for k in ("retest", "immediate", "continuation"):
    res[f"adaptive_{k}_pathway_setup"], _ = book(pd.read_csv(ROOT / f"adaptive_cycle/evidence/{k}_setup.csv.gz"))

# Strategy A and MPO (their own frozen ledgers; families are separate hypotheses)
for k, p in {"strategyA_setup": "continuation_a/evidence/standalone/setup_trades.csv.gz",
             "strategyA_portfolio": "continuation_a/evidence/standalone/portfolio_trades.csv.gz"}.items():
    d = pd.read_csv(ROOT / p)
    d = d[d.R.notna()]
    d["net"] = d.R - 0.04 / d.risk
    yr = pd.to_datetime(d.session).dt.year
    res[k] = {"ALL": stats(d.R, d.net),  # leg contributions: see continuation_a/REPORT.md (R = 1/2 R1 + 1/2 R2)
              "2016-18": round(float(d.net[yr <= 2018].sum()), 2), "2019-21": round(float(d.net[yr >= 2019].sum()), 2),
              "overnight_held": int((pd.to_datetime(d.exit_t).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.date.astype(str) != d.session).sum())}
for pol in "ABC":
    d = pd.read_csv(ROOT / f"mpo/evidence/run/{pol}_setup_trades.csv.gz")
    d = d[d.R.notna()]
    d["net"] = d.R - 0.04 / d.risk
    yr = pd.to_datetime(d.session).dt.year
    res[f"MPO_{pol}_setup"] = {"ALL": stats(d.R, d.net), "2016-18": round(float(d.net[yr <= 2018].sum()), 2),
                               "2019-21": round(float(d.net[yr >= 2019].sum()), 2),
                               "price_sacrifice_usd_mean": round(float(d.price_sacrifice_usd.mean()), 4)}

# ---- intraday vs overnight -------------------------------------------------
B1 = frames["B1_setup_historical"]
dur = pd.read_csv(ROOT / "root_audit/evidence/duration_only_pairs.csv.gz")
dur = dur.merge(B1[["opp", "t", "family"]].drop_duplicates(["opp", "t"]), left_on=["opp", "t_B1"], right_on=["opp", "t"], how="left")
on = {}
for f, g in dur.groupby("family"):
    on[f] = {"n": len(g), "swing_net_sum": round(float(g.net_B1.sum()), 2), "same_day_net_sum": round(float(g.net_audit.sum()), 2),
             "overnight_contribution": round(float(g.net_B1.sum() - g.net_audit.sum()), 2)}
on["ALL"] = {"n": len(dur), "swing_net_sum": round(float(dur.net_B1.sum()), 2), "same_day_net_sum": round(float(dur.net_audit.sum()), 2)}
res["historical_B1_setup_swing_vs_sameday_identical_entries"] = on
for name, p, bk in (("corrected_portfolio", CE / "overnight/control_portfolio_decomposition.csv.gz", "corrected_portfolio"),
                    ("capped_portfolio", CE / "overnight/capped_entry_025R_portfolio_decomposition.csv.gz", "capped_portfolio"),
                    ("capped_setup", CE / "overnight/capped_entry_025R_setup_decomposition.csv.gz", "capped_setup")):
    d = pd.read_csv(p).merge(frames[bk][["opp", "t", "family"]].drop_duplicates(["opp", "t"]), on=["opp", "t"], how="left")
    o = {}
    for f, g in list(d.groupby("family")) + [("ALL", d)]:
        held = g.n_nights > 0
        o[f] = {"n": len(g), "held_overnight": int(held.sum()), "in_session_R": round(float(g.in_session_R.sum()), 2),
                "overnight_R": round(float(g.overnight_R.sum()), 2), "slippage_R": round(float(g.slippage_R.sum()), 2),
                "expected_drift_R": round(float(g.expected_drift_R.sum()), 2),
                "gross_intraday_only_trades": round(float(g.R[~held].sum()), 2), "gross_overnight_held_trades": round(float(g.R[held].sum()), 2)}
    res[f"overnight_decomposition_{name}"] = o

# ---- matched rule changes V3_D -> A1 -> A2 -> B1 (historical) ------------
def keyed(df):
    return df.assign(key=df.opp + "|" + df.t.astype(str)).drop_duplicates("key").set_index("key")


def capR(df):  # price-only sensitivity: root-audit target-cap definition
    return df.R.where(~((df.why == "early_gap") & (df.R > 1)), 1.0) - 0.04 / df.risk


steps = {}
seq = ["V3_D_setup_historical", "A1_setup_historical", "A2_setup_historical", "B1_setup_historical"]
labels = {"A1_setup_historical": "trigger candle closes in upper half (trigger quality)",
          "A2_setup_historical": "breakout bar body >= 0.3 and upper-half close (breakout candle quality)",
          "B1_setup_historical": "natural stop risk > 1 ATR (natural stop distance)"}
for a, b in zip(seq, seq[1:]):
    A, B = keyed(frames[a]), keyed(frames[b])
    rem, add = A.loc[A.index.difference(B.index)], B.loc[B.index.difference(A.index)]
    s = {"rule": labels[b], "removed_n": len(rem), "added_n": len(add),
         "removed_net_sum": round(float(rem.net.sum()), 2), "added_net_sum": round(float(add.net.sum()), 2),
         "removed_net_sum_target_capped": round(float(capR(rem).sum()), 2), "added_net_sum_target_capped": round(float(capR(add).sum()), 2),
         "book_change_net": round(float(B.net.sum() - A.net.sum()), 2),
         "book_change_net_target_capped": round(float(capR(B).sum() - capR(A).sum()), 2)}
    s["removed_by_family"] = {f: [len(g), round(float(g.net.sum()), 2), round(float(capR(g).sum()), 2)] for f, g in rem.groupby("family")}
    steps[f"{a}->{b}"] = s
res["matched_rule_steps_historical"] = steps
res["target_cap_validation_B1_setup"] = round(float(capR(frames["B1_setup_historical"]).sum()), 2)  # expect +18.08

# ---- cancellations and price sacrifice (corrected contract) ----------------
o = pd.read_csv(EF / "corrected_execution_foundation_portfolio_orders.csv.gz")
sub = o[o.state.isin(["order_canceled", "order_filled"])].copy()
sub["family"] = sub.setup_note.map(fam)
sub["gap_R"] = (sub.arrival_open - sub.trigger_close) * np.where(sub.fam.notna(), 1, 1) / sub.risk
hist = keyed(frames["B1_portfolio_historical"])
hs = keyed(frames["B1_setup_historical"])
sub["key"] = sub.opp + "|" + sub.t.astype(str)
sub["hist_net"] = sub.key.map(hs.net)
sub["hist_net_capped"] = sub.key.map(capR(hs))
canc = {}
for (st, f), g in sub.groupby(["state", "family"]):
    canc[f"{st}|{f}"] = {"n": len(g), "arrival_gap_R_mean": round(float(g.gap_R.mean()), 4),
                         "matched_to_B1_setup": int(g.hist_net.notna().sum()),
                         "B1_historical_net_sum": round(float(g.hist_net.sum()), 2),
                         "B1_historical_net_sum_target_capped": round(float(g.hist_net_capped.sum()), 2),
                         "B1_historical_win_rate": round(float((g.hist_net.dropna() > 0).mean()), 3) if g.hist_net.notna().any() else None}
res["corrected_cancellations"] = canc
m = pd.read_csv(EF / "corrected_execution_foundation_portfolio_matched.csv.gz")
m["family"] = m.frozen_B1_note.fillna(m.corrected_execution_foundation_note).map(fam)
res["frozen_B1_to_corrected_matched"] = {f"{c}|{f}": [len(g), round(float(g.frozen_B1_net_2x.fillna(0).sum()), 2),
                                                     round(float(g.corrected_execution_foundation_net_2x.fillna(0).sum()), 2)]
                                         for (c, f), g in m.groupby(["category", "family"])}
m = pd.read_csv(CE / "run/matched_portfolio.csv.gz")
m["family"] = m.capped_note.fillna(m.control_note).map(fam)
res["control_to_capped_matched"] = {f"{c}|{f}": [len(g), round(float(g.control_net_2x.fillna(0).sum()), 2),
                                                round(float(g.capped_net_2x.fillna(0).sum()), 2)]
                                    for (c, f), g in m.groupby(["category", "family"])}

# ---- management: full exit vs partial vs partial+overnight flat (matched 102) --
full, part, flat = (keyed(frames[k]) for k in ("adaptive_integrated_full_exit", "adaptive_partial_matched", "adaptive_partial_overnight_flat_matched"))
mg = {}
for f in ("A_immediate", "A_retest", "B_continuation"):
    ks = full.index[full.family == f]
    mg[f] = {"n": len(ks), "full_exit": round(float(full.net.reindex(ks).sum()), 2), "partial_runner": round(float(part.net.reindex(ks).sum()), 2),
             "partial_runner_flat_overnight": round(float(flat.net.reindex(ks).sum()), 2)}
res["adaptive_management_matched"] = mg

OUT.mkdir(exist_ok=True)
(OUT / "attribution.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
print(json.dumps(res, indent=1, default=float))
