"""Playbook visual review: detect every interaction, write interactions.csv, summary tables, a stratified
sample of 40 numbered charts and review.pdf. No strategy, no backtest, no P&L.

  python review.py analyse <dev> <out>     detection + tables + sample + charts
  python review.py pdf <out>               assemble review.pdf (tables, candidate rules, charts)
"""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import detect
from load import load, SYMBOLS

SEED = 20261210
QUOTA = {("rejected", s): 5 for s in SYMBOLS} | {("accepted", "SPY"): 5, ("accepted", "QQQ"): 4, ("accepted", "IWM"): 4} \
        | {("chop", s): 4 for s in SYMBOLS}
CACHE = "/tmp/claude-0/s/735424374163/scratchpad/pbr/cache"
NUM = ["area_width_atr", "area_strength", "area_age_oldest_sessions", "area_age_newest_sessions", "n_areas_entered",
       "dist_protected_1h_swing_atr", "ema15_e20_slope_atr_per_bar", "approach_speed_atr_per_bar", "bars_since_away",
       "prior_touches_30s", "close_loc_entry_bar", "depth_into_area_atr", "depth_beyond_area_atr", "close_loc_phase_mean",
       "bars_closing_inside", "phase_bars"]
DECISION_AT_K = set(NUM[:11])
CAT = ["side", "symbol", "ctx_router", "ctx_4h", "ctx_1h", "ctx_1h_with_side", "ctx_1h_against_side", "ctx_4h_with_side",
       "ctx_4h_against_side", "ema15_alignment", "ema5m_alignment", "area_kinds"]


def auc(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if not len(a) or not len(b):
        return np.nan
    r = pd.Series(np.r_[a, b]).rank().to_numpy()
    return float((r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)))


def tables(df):
    T = {}
    T["counts"] = df.groupby(["symbol", "side", "label"]).size().unstack(fill_value=0)
    T["label_share_by_year"] = pd.crosstab([df.symbol, df.year], df.label, normalize="index").round(3)
    T["label_share_by_context"] = pd.crosstab([df.side, df.ctx_router], df.label, normalize="index").round(3).join(
        df.groupby(["side", "ctx_router"]).size().rename("n"))
    rows = []
    for f in NUM:
        g = df.groupby("label")[f]
        q = g.quantile([.25, .5, .75]).unstack()
        rows.append({"feature": f, "known": "at k (close of entry bar)" if f in DECISION_AT_K else "after phase end",
                     **{f"{lab}_median": q.loc[lab, .5] if lab in q.index else np.nan for lab in ("rejected", "accepted", "chop")},
                     **{f"{lab}_IQR": f"{q.loc[lab, .25]:.2f}..{q.loc[lab, .75]:.2f}" if lab in q.index else "" for lab in ("rejected", "accepted")},
                     "AUC_rej_vs_acc": auc(df.loc[df.label == "rejected", f], df.loc[df.label == "accepted", f]),
                     "AUC_long": auc(df.loc[(df.label == "rejected") & (df.d > 0), f], df.loc[(df.label == "accepted") & (df.d > 0), f]),
                     "AUC_short": auc(df.loc[(df.label == "rejected") & (df.d < 0), f], df.loc[(df.label == "accepted") & (df.d < 0), f])})
    T["numeric_by_label"] = pd.DataFrame(rows).set_index("feature").round(3)
    cats = []
    for c in CAT:
        x = pd.crosstab(df[c], df.label)
        x = x.assign(n=x.sum(axis=1), rejected_share=(x.get("rejected", 0) / x.sum(axis=1)).round(3),
                     accepted_share=(x.get("accepted", 0) / x.sum(axis=1)).round(3))
        x.index = [f"{c}={v}" for v in x.index]
        cats.append(x[["n", "rejected_share", "accepted_share"]])
    T["categorical_by_label"] = pd.concat(cats)
    trig = []
    for name in detect.TRIGGERS:
        p = name[:2] + "_"
        for lab in ("all", "rejected", "accepted", "chop"):
            s = df if lab == "all" else df[df.label == lab]
            f = s[s[p + "fired"] == True]
            if not len(s):
                continue
            trig.append({"trigger": name, "label": lab, "n": len(s), "fired_share": round(len(f) / len(s), 3),
                         "min_from_touch_med": f[p + "minutes_from_touch"].median(),
                         "min_from_extreme_med": f[p + "minutes_from_extreme"].median(),
                         "dist_from_extreme_atr_med": f[p + "dist_from_extreme_atr"].median(),
                         "dist_beyond_near_edge_atr_med": f[p + "dist_above_near_edge_atr"].median(),
                         "dist_next_opp_area_atr_med": f[p + "dist_next_opposing_area_atr"].median(),
                         "mfe_same_sess_med": f[p + "after_mfe_same_session_atr"].median(),
                         "mae_same_sess_med": f[p + "after_mae_same_session_atr"].median(),
                         "mfe_2s_med": f[p + "after_mfe_2_sessions_atr"].median(),
                         "mae_2s_med": f[p + "after_mae_2_sessions_atr"].median(),
                         "P_fav_1atr": f[p + "after_reached_fav_1atr"].mean(),
                         "P_adverse_1atr_first": f[p + "after_adverse_1atr_first"].mean(),
                         "P_extreme_broken_before_fav_1atr": f[p + "after_extreme_broken_before_fav_1atr"].mean()})
    T["triggers"] = pd.DataFrame(trig).set_index(["trigger", "label"]).round(3)
    sy = []
    for (sym, yr), s in df.groupby(["symbol", "year"]):
        for name in ("T1", "T3"):
            f = s[s[name + "_fired"] == True]
            sy.append({"symbol": sym, "year": yr, "trigger": name, "n": len(s), "rejected_share": (s.label == "rejected").mean(),
                       "fired": len(f), "P_fav_1atr": f[name + "_after_reached_fav_1atr"].mean(),
                       "P_adverse_1atr_first": f[name + "_after_adverse_1atr_first"].mean()})
    T["triggers_by_symbol_year"] = pd.DataFrame(sy).set_index(["trigger", "symbol", "year"]).round(3)
    geo = []
    for lab in ("all", "rejected"):
        s = df if lab == "all" else df[df.label == lab]
        for name in ("T1", "T3"):
            f = s[s[name + "_fired"] == True]
            qs = lambda c: "/".join(f"{v:.2f}" for v in f[c].quantile([.25, .5, .75]))
            geo.append({"set": lab, "trigger": name, "n": len(f),
                        "trigger_to_extreme_atr (natural invalidation) p25/50/75": qs(name + "_dist_from_extreme_atr"),
                        "trigger_to_nearest_15m_swing_atr": qs(name + "_dist_nearest_15m_swing_atr"),
                        "next_opposing_area_atr": qs(name + "_dist_next_opposing_area_atr"),
                        "mfe_before_extreme_break_atr": qs(name + "_after_mfe_before_extreme_break_atr"),
                        "mfe_same_session_atr": qs(name + "_after_mfe_same_session_atr"),
                        "mfe_2_sessions_atr": qs(name + "_after_mfe_2_sessions_atr")})
    T["geometry_invalidation_targets"] = pd.DataFrame(geo).set_index(["set", "trigger"])
    d2 = df.assign(close_loc_bin=pd.cut(df.close_loc_entry_bar, [-.01, .25, .5, .75, 1.01]).astype(str),
                   approach_speed_quartile=pd.qcut(df.approach_speed_atr_per_bar, 4).astype(str),
                   area_has_width=(df.area_width_atr > 0))

    def fx(s):
        r = {"n": len(s), "rejected_share": (s.label == "rejected").mean(),
             "T0_P_adverse_1atr_first": s.T0_after_adverse_1atr_first.mean(),
             "T0_mfe_2s_med": s.T0_after_mfe_2_sessions_atr.median(), "T0_mae_2s_med": s.T0_after_mae_2_sessions_atr.median()}
        for p in ("T1", "T3"):
            f = s[s[p + "_fired"] == True]
            r.update({f"{p}_fired_share": len(f) / len(s), f"{p}_P_adverse_1atr_first": f[p + "_after_adverse_1atr_first"].mean(),
                      f"{p}_P_extreme_broken_first": f[p + "_after_extreme_broken_before_fav_1atr"].mean()})
        return pd.Series(r)
    T["label_separators_vs_excursions"] = pd.concat(
        [d2.groupby(c, observed=True)[d2.columns.tolist()].apply(fx).rename(index=lambda v, c=c: f"{c}={v}")
         for c in ("close_loc_bin", "approach_speed_quartile", "ema5m_alignment", "ema15_alignment", "area_has_width", "side")]).round(3)
    T["T3_by_side_and_context"] = pd.concat(
        [d2.groupby(["side", c], observed=True)[d2.columns.tolist()].apply(fx).rename(index=lambda v, c=c: f"{c}={v}", level=1)
         for c in ("ctx_router", "ctx_4h_with_side", "ctx_1h_with_side")]).round(3)[["n", "T3_fired_share", "T3_P_adverse_1atr_first", "T3_P_extreme_broken_first"]]
    lt = d2[(d2.side == "long") & (d2.ctx_router == "trend")]
    T["long_trend_T3_by_year_symbol"] = pd.concat([lt.groupby("year")[lt.columns.tolist()].apply(fx).rename(index=lambda v: f"year={v}"),
                                                   lt.groupby("symbol")[lt.columns.tolist()].apply(fx).rename(index=lambda v: f"symbol={v}")]).round(3)[
        ["n", "T3_fired_share", "T3_P_adverse_1atr_first", "T3_P_extreme_broken_first"]]
    T["extreme_beyond_far_edge"] = pd.DataFrame({lab: df.loc[df.label == lab, "depth_beyond_area_atr"].quantile([.25, .5, .75, .9])
                                                 for lab in ("rejected", "accepted", "chop")}).round(3)
    return T


def sample(df):
    rng = np.random.default_rng(SEED)
    picks = []
    for (lab, sym), n in QUOTA.items():
        cell = df[(df.label == lab) & (df.symbol == sym)]
        groups = [g for _, g in cell.groupby(["year", "ctx_router"])]
        order = rng.permutation(len(groups))
        used, i = set(), 0
        while len([p for p in picks if p[0] == (lab, sym)]) < min(n, len(cell)):
            g = groups[order[i % len(groups)]]
            free = [x for x in g.index if x not in used]
            if free:
                x = free[rng.integers(len(free))]
                used.add(x)
                picks.append(((lab, sym), x))
            i += 1
    idx = [x for _, x in picks]
    s = df.loc[idx].sort_values(["symbol", "t"])
    return s.index.tolist()


def candles(ax, o, h, l, c, x0=0, w=.6):
    for i in range(len(o)):
        col = "#2a7" if c[i] >= o[i] else "#c44"
        ax.plot([x0 + i, x0 + i], [l[i], h[i]], color=col, lw=.6)
        ax.add_patch(__import__("matplotlib").patches.Rectangle((x0 + i - w / 2, min(o[i], c[i])), w,
                                                                max(abs(c[i] - o[i]), 1e-4), color=col))


def chart(D, r, no, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    X = D["X"]
    cx = X["cx"]
    k = int(r.k)
    t = cx.t.to_numpy()
    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 2.2, 2.2], width_ratios=[1.4, 1])
    # ---- context strip (1H candles ending at bar k)
    b1 = D["bars"]["1h"]
    e1 = pd.DatetimeIndex(b1["end"]).tz_convert("UTC").asi8
    j1 = int(np.searchsorted(e1, t[k], "right"))
    w1 = b1.iloc[max(0, j1 - 40):j1]
    ax0 = fig.add_subplot(gs[0, :])
    candles(ax0, *(w1[c].to_numpy() for c in ("open", "high", "low", "close")))
    ax0.axhspan(r.area_lo, r.area_hi, color="#46c", alpha=.2)
    bar = cx.iloc[k]
    for v, lab_ in ((bar.lo1h, "1H protected low"), (bar.hi1h, "1H swing high")):
        if np.isfinite(v):
            ax0.axhline(v, color="#777", lw=.7, ls=":")
            ax0.text(len(w1), v, f" {lab_} {v:.2f}", fontsize=7, va="center")
    ax0.set_title(f"#{no}  {r.symbol} {r.side.upper()} interaction {r.timestamp_et} ET | context: 4H {r.ctx_4h}, 1H {r.ctx_1h} "
                  f"(EMA {r.ctx_1h_ema}), router {r.ctx_router} | 1H candles up to the interaction bar", fontsize=9, loc="left")
    ax0.set_xlim(-1, len(w1) + 8)
    # ---- Panel A: 15m decision view (k-40 .. k+4)
    a0, a1 = max(0, k - 40), min(len(cx) - 1, k + 4)
    w = cx.iloc[a0:a1 + 1]
    ax = fig.add_subplot(gs[1, 0])
    candles(ax, w.O.to_numpy(), w.H.to_numpy(), w.L.to_numpy(), w.C.to_numpy())
    for col, cl in (("e5", "#f90"), ("e9", "#a3c"), ("e20", "#333")):
        ax.plot(range(len(w)), w[col].to_numpy(), color=cl, lw=.8, label=col.replace("e", "EMA"))
    ax.axhspan(r.area_lo, r.area_hi, color="#46c", alpha=.2, label=f"area s{r.area_strength:.0f} {r.area_sources}")
    if r.area_hi == r.area_lo:
        ax.axhline(r.area_lo, color="#46c", lw=1.2)
    for dd, mk in ((1, "v"), (-1, "^")):
        idx = X["frac"][dd][0]
        known = idx[(idx >= a0) & (idx + 2 <= a1)]
        px = cx.H.to_numpy()[known] if dd > 0 else cx.L.to_numpy()[known]
        ax.plot(known - a0, px, mk, color="#555", ms=5)
    ax.axvline(k - a0, color="k", lw=.8, ls=":")
    ax.set_xlim(-1, len(w) + 1)
    marks = {"T0": "#000", "T1": "#d60", "T2": "#09c", "T3": "#c0c"}
    note = []
    for name in detect.TRIGGERS:
        p = name[:2]
        if not getattr(r, p + "_fired"):
            note.append(f"{p}: not fired")
            continue
        tt, px = int(getattr(r, p + "_t")), getattr(r, p + "_price")
        note.append(f"{p} {getattr(r, p + '_time_et')[11:]} @ {px:.2f} ({getattr(r, p + '_dist_from_extreme_atr'):.2f} ATR off extreme)")
        if tt <= t[a1]:
            xi = int(np.searchsorted(t, tt, "left")) - a0      # the 15m bar holding the trigger
            ax.plot(xi, px, "o", color=marks[p], ms=7, mfc="none", mew=1.6)
            ax.text(xi, px, " " + p, color=marks[p], fontsize=8, fontweight="bold")
    ax.set_title("Panel A: decision view, 15m to interaction + 4 bars (confirmed 15m swings, EMA5/9/20, triggers)", fontsize=8, loc="left")
    ax.legend(fontsize=6, loc="upper left")
    ax.text(.01, .02, "\n".join(note), transform=ax.transAxes, fontsize=7, va="bottom",
            bbox=dict(facecolor="white", alpha=.8, lw=0))
    # ---- 5m view
    f5 = D["bars"]["5m"]
    e5 = pd.DatetimeIndex(f5["end"]).tz_convert("UTC").asi8
    b0, b1_ = int(np.searchsorted(e5, t[k] - 3 * 3600 * 10**9, "left")), int(np.searchsorted(e5, t[a1], "right"))
    w5 = f5.iloc[b0:b1_]
    ax5 = fig.add_subplot(gs[1, 1])
    candles(ax5, *(w5[c].to_numpy() for c in ("open", "high", "low", "close")))
    x5 = X["x5"]
    i5 = np.searchsorted(x5["end"], e5[b0:b1_])
    for col, cl in (("e5", "#f90"), ("e9", "#a3c"), ("e20", "#333")):
        ax5.plot(range(len(w5)), x5[col][np.minimum(i5, len(x5["end"]) - 1)], color=cl, lw=.8)
    ax5.axhspan(r.area_lo, r.area_hi, color="#46c", alpha=.2)
    kk = int(np.searchsorted(e5[b0:b1_], t[k] - 15 * detect.MIN, "right"))
    ax5.axvline(kk - .5, color="k", lw=.8, ls=":")
    for name in detect.TRIGGERS:
        p = name[:2]
        if getattr(r, p + "_fired") and int(getattr(r, p + "_t")) <= t[a1]:
            xi = int(np.searchsorted(e5[b0:b1_], int(getattr(r, p + "_t")), "left"))
            ax5.plot(xi, getattr(r, p + "_price"), "o", color=marks[p], ms=7, mfc="none", mew=1.6)
            ax5.text(xi, getattr(r, p + "_price"), " " + p, color=marks[p], fontsize=8, fontweight="bold")
    ax5.set_title("5m to interaction + 4 15m bars (3h lead-in)", fontsize=8, loc="left")
    # ---- Panel B: what followed (k .. end of next session)
    wend = int(np.searchsorted(X["scode"], X["scode"][k] + 2, "left")) - 1
    wb = cx.iloc[k:wend + 1]
    axb = fig.add_subplot(gs[2, :])
    candles(axb, wb.O.to_numpy(), wb.H.to_numpy(), wb.L.to_numpy(), wb.C.to_numpy())
    axb.axhspan(r.area_lo, r.area_hi, color="#46c", alpha=.2)
    sess = pd.DatetimeIndex(wb.session)
    for i in np.flatnonzero(sess[1:] != sess[:-1]) + 1:
        axb.axvline(i - .5, color="#999", lw=.8)
    if np.isfinite(r.label_bar_offset):
        axb.axvline(r.label_bar_offset, color="#c0c" if r.label == "rejected" else "#c44", lw=1, ls="--")
    ex = []
    for name in detect.TRIGGERS:
        p = name[:2]
        if getattr(r, p + "_fired") and np.isfinite(getattr(r, p + "_after_mfe_2_sessions_atr", np.nan)):
            ex.append(f"{p}: MFE {getattr(r, p + '_after_mfe_same_session_atr'):.2f} / MAE {getattr(r, p + '_after_mae_same_session_atr'):.2f} ATR same session; "
                      f"MFE {getattr(r, p + '_after_mfe_2_sessions_atr'):.2f} / MAE {getattr(r, p + '_after_mae_2_sessions_atr'):.2f} ATR 2 sessions; "
                      f"{'adverse 1 ATR first' if getattr(r, p + '_after_adverse_1atr_first') else 'no adverse-first'}")
    axb.text(.01, .98, f"label: {r.label.upper()}" + ("" if not np.isfinite(r.label_bar_offset) else f" (resolved {int(r.label_bar_offset)} bars after entry)")
             + "\n" + "\n".join(ex), transform=axb.transAxes, fontsize=7, va="top", bbox=dict(facecolor="white", alpha=.85, lw=0))
    axb.set_title("Panel B: what followed: 15m bars, the interaction session and the next session (excursions in ATR; no P&L)", fontsize=8, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def analyse(dev, out):
    out.mkdir(parents=True, exist_ok=True)
    rows, data = [], {}
    for sym in SYMBOLS:
        D = load(dev, sym, CACHE)
        data[sym] = D
        rows += detect.detect(D["R"], D, sym)
        print(sym, len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.insert(0, "interaction_id", [f"{r.symbol}|{r.side}|{r.t}" for r in df.itertuples()])
    assert df.interaction_id.is_unique
    pick = sample(df)
    df["chart_no"] = pd.NA
    for i, x in enumerate(pick, 1):
        df.loc[x, "chart_no"] = i
    df.to_csv(out / "interactions.csv", index=False)
    T = tables(df)
    md = []
    for name, tab in T.items():
        md.append(f"### {name}\n\n```\n" + tab.to_string(float_format=lambda v: f"{v:.3f}") + "\n```\n")
    (out / "summary_tables.md").write_text("\n".join(md))
    (out / "tables.json").write_text(json.dumps({k: v.reset_index().to_dict("records") for k, v in T.items()}, default=str))
    (out / "charts").mkdir(exist_ok=True)
    for i, x in enumerate(pick, 1):
        r = df.loc[x]
        chart(data[r.symbol], r, i, out / "charts" / f"chart_{i:02d}_{r.symbol}_{r.side}_{r.label}.png")
    print(df.groupby(["symbol", "side", "label"]).size().unstack(), flush=True)


def pdf(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    import textwrap

    def text_pages(pp, title, text, size=6.2, lines=95, width=None):
        ls = []
        for line in text.replace("**", "").splitlines():
            if width and len(line) > width:
                ind = " " * (len(line) - len(line.lstrip(" -|")) + 2)
                ls += textwrap.wrap(line, width, subsequent_indent=ind)
            else:
                ls.append(line)
        for p in range(0, max(len(ls), 1), lines):
            fig = plt.figure(figsize=(16.5, 11.7))
            fig.text(.03, .985, title + (f" (cont.)" if p else ""), fontsize=11, weight="bold", va="top")
            fig.text(.03, .965, "\n".join(ls[p:p + lines]), fontsize=size, family="monospace", va="top")
            pp.savefig(fig)
            plt.close(fig)

    df = pd.read_csv(out / "interactions.csv")
    with PdfPages(out / "review.pdf") as pp:
        text_pages(pp, "ASPS playbook visual review: summary", (out / "summary.md").read_text(), size=7.5, lines=82, width=215)
        text_pages(pp, "Summary tables", (out / "summary_tables.md").read_text(), size=5.2, lines=118, width=330)
        for f in sorted((out / "charts").glob("chart_*.png")):
            img = plt.imread(f)
            fig = plt.figure(figsize=(16, 11))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.imshow(img)
            ax.axis("off")
            no = int(f.name.split("_")[1])
            r = df[df.chart_no == no].iloc[0]
            fig.text(.99, .005, f"chart #{no} = interactions.csv row interaction_id {r.interaction_id} (chart_no {no})",
                     ha="right", fontsize=8)
            pp.savefig(fig)
            plt.close(fig)


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        pdf(Path(sys.argv[2]))
