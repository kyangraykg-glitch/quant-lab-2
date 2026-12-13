"""B1 V3 chart-evidence package for independent review (authorized SPY/QQQ 2016-2021 development data only).
Selection is predetermined (SELECTION below, written before any chart was drawn): ledger-defined categories, 5 examples each,
chosen at evenly spaced chronological positions; an example already chosen is replaced by the next unused one in time order.
Each example gets a decision-time chart (bars completed at the decision only, no outcome) and a separate outcome chart.
Run from research/asps/source: python ../b1v3/chart_pkg.py ../b1v3/evidence/chart_package"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import rev  # noqa: E402

MIN = rev.MIN
PER_CATEGORY = 5
SELECTION = """Categories (A0 x R3 setup ledger unless stated), in this order:
 1 successful        : TP1 reached and net R > 0
 2 fast_failure      : MFE < 0.25R and exit at the original stop (stop / stop_gap)
 3 ordinary_stop     : original-stop exit while the broken boundary held on 15m closes, TP1 price reached later in the window
 4 failure_2016      : 2016 trade with net R <= 0
 5 bearish_1h        : 1H structure bearish at the trigger bar (the +15.6R cohort)
 6 delayed_entry     : trigger 3 or more 15m bars after the breakout bar
 7 early_entry       : lowest tercile of fill distance above the broken boundary (ATR)
 8 natural_rejected  : A0 opportunity rejected only by the natural-risk minimum (no other plan failure); not executed
 9 ema_excluded_win  : opportunity excluded by A0's EMA gates, executed in the previous EMA-free arm (N1, R1 management)
                       with net R > 0 (previously observed; R1 not R3 management)
Within a category: candidates sorted by decision time; picks at indices round(linspace(0, n-1, 5)); a pick already used by an
earlier category is replaced by the next unused candidate in time order (wrapping). Overlaps are reported for every pick."""


def pick(cands, used, k=PER_CATEGORY):
    cands = cands.sort_values("t").reset_index(drop=True)
    n = len(cands)
    if n == 0:
        return []
    out = []
    for i in np.unique(np.round(np.linspace(0, n - 1, min(k, n))).astype(int)):
        for step in range(n):
            j = (i + step) % n
            key = (cands.instrument.iat[j], cands.opp.iat[j])
            if key not in used and key not in [x[:2] for x in out]:
                out.append((key[0], key[1], j))
                break
    return [(a, b, cands.iloc[j]) for a, b, j in out]


def candles(ax, b, w=0.6):
    x = np.arange(len(b))
    up = b.close.to_numpy() >= b.open.to_numpy()
    ax.vlines(x, b.low, b.high, color="#555", lw=.6, zorder=2)
    for c, msk in (("#2b8a3e", up), ("#c92a2a", ~up)):
        ax.bar(x[msk], (b.close - b.open).to_numpy()[msk], bottom=b.open.to_numpy()[msk], width=w, color=c, zorder=3,
               edgecolor=c, linewidth=.3)
    step = max(1, len(b) // 6)
    ax.set_xticks(x[::step])
    ts = [pd.Timestamp(t) for t in b.index[::step]]
    ts = [(t if t.tzinfo else t.tz_localize("UTC")).tz_convert("America/New_York") for t in ts]
    ax.set_xticklabels([t.strftime("%y-%m-%d %H:%M") for t in ts],
                       fontsize=6, rotation=0)
    ax.tick_params(axis="y", labelsize=6)


def ema(v, n):
    return pd.Series(v).ewm(span=n, adjust=False).mean().to_numpy()


def draw(path, title, panels, levels, zones, notes, mark=None, decision=True, legs=None):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(panels), 1, figsize=(11, 3.1 * len(panels)))
    axes = np.atleast_1d(axes)
    for ax, (name, b, extra) in zip(axes, panels):
        if not len(b):
            ax.set_title(f"{name}: no completed bars", fontsize=8)
            continue
        candles(ax, b)
        x = np.arange(len(b))
        for lab, (vals, col) in extra.get("lines", {}).items():
            ax.plot(x, vals, lw=.8, color=col, label=lab)
        lo_y, hi_y = b.low.min(), b.high.max()
        for z in zones:
            sig = z[2] >= 2
            ax.axhspan(z[0] - 1e-3, z[1] + 1e-3, color="#e8590c" if sig else "#adb5bd", alpha=.18 if sig else .08, zorder=1)
            if sig and lo_y - 2 * (hi_y - lo_y) < z[0] < hi_y + 2 * (hi_y - lo_y):
                ax.text(x[-1] + .5, z[0], f"S{int(z[2])} {extra.get('kinds', lambda v: '')(z[3])}", fontsize=5, color="#e8590c", va="bottom")
        for lab, (v, col, ls) in levels.items():
            if v is None or not np.isfinite(v):
                continue
            ax.axhline(v, color=col, ls=ls, lw=.8)
            ax.text(0, v, lab, fontsize=6, color=col, va="bottom")
        for lab, (xi, col) in extra.get("marks", {}).items():
            if xi is not None and 0 <= xi < len(b):
                ax.axvline(xi, color=col, lw=.7, ls=":")
                ax.text(xi, hi_y, lab, fontsize=6, color=col, rotation=90, va="top")
        vals = [v for v, _, _ in levels.values() if v is not None and np.isfinite(v)]
        ymin, ymax = min([lo_y] + vals), max([hi_y] + vals)
        pad = .05 * (ymax - ymin)
        ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_title(name, fontsize=8, loc="left")
        if extra.get("lines"):
            ax.legend(fontsize=5, loc="upper left")
    fig.suptitle(title, fontsize=9)
    fig.text(.01, .002, notes, fontsize=6, family="monospace", va="bottom")
    fig.tight_layout(rect=(0, .06, 1, .97))
    fig.savefig(path, dpi=85)
    plt.close(fig)


def main(out):
    import matplotlib
    matplotlib.use("Agg")
    import b1v2 as B
    import model as F
    from cont import lows5
    from lab5 import data
    out = Path(out)
    (out / "decision").mkdir(parents=True, exist_ok=True)
    (out / "outcome").mkdir(parents=True, exist_ok=True)
    store = []
    orig = data.build_bars
    data.build_bars = lambda *a, **k: (store.append(orig(*a, **k)) or store[-1])
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    data.build_bars = orig
    BARS = dict(zip(P, store))
    END = {s: {tf: np.array([pd.Timestamp(v).value for v in BARS[s][tf]["end"]], dtype=np.int64) for tf in ("4h", "1h", "15m", "5m")} for s in P}
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = {(s, o["id"]): o for s in P for o in P[s][2]}
    ss = R["areas"]["significant_strength"]
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    legs = {}
    with rev.managed("R3", legs, sym_of, refs):
        tr, _ = B.replay(R, P, C, ia, pre, False)
    base = pd.read_csv(HERE / "evidence/c1/BASE_setup_trades.csv.gz", float_precision="round_trip")
    assert len(tr) == len(base) and (tr.R.to_numpy() == base.R.to_numpy()).all()
    dec = pd.read_csv(HERE / "evidence/ea_audit/decomposition_setup.csv.gz")
    geo = pd.read_csv(HERE / "evidence/ea_audit/geometry_rows.csv.gz")
    st = pd.read_csv(HERE / "evidence/ea_audit/structure_a0_r3.csv.gz")
    a = base.merge(dec[["instrument", "opp", "fill_above_edge_atr", "trigger_close_above_edge_atr"]], on=["instrument", "opp"]) \
            .merge(st[["instrument", "opp", "polarity", "violated_prior_5_sessions", "kinds"]], on=["instrument", "opp"])
    a["k"] = [int(OI[s, o]["j0"]) for s, o in zip(a.instrument, a.opp)]
    a["bars_after"] = a.jd - a.k
    a["st1h"] = [P[s][0]["cx"].st1h.iat[int(j)] for s, j in zip(a.instrument, a.jd)]
    a["orig_stop_exit"] = a.portion_why.astype(str).str.split("|").str[0].isin(["stop", "stop_gap"]) & ~a.tp1_hit.astype(bool)
    # ordinary stop: boundary held on 15m closes until the stop, TP1 price later in window
    ordin = []
    for r in a.itertuples():
        ok = False
        if r.orig_stop_exit:
            X, m = P[r.instrument][0], P[r.instrument][1]
            t15, C15 = X["cx"].t.to_numpy(), X["cx"].C.to_numpy()
            lv = OI[r.instrument, r.opp]["level"]
            i0, i1 = int(np.searchsorted(t15, r.fill_ns, "right")), int(np.searchsorted(t15, r.exit_t, "left"))
            s0 = int(m["sid"][r.e])
            end = int(m["flat"][min(s0 + 2, len(m["flat"]) - 1)])
            ok = (not (C15[i0:i1 + 1] < lv).any()) and bool((m["high"][int(r.xi) + 1:end] >= r.target + .01).any())
        ordin.append(ok)
    a["ordinary_stop"] = ordin
    third = a.fill_above_edge_atr.quantile(1 / 3)
    cats = {
        "successful": a[a.tp1_hit.astype(bool) & (a.net_R > 0)],
        "fast_failure": a[(a.mfe_R < .25) & a.orig_stop_exit],
        "ordinary_stop": a[a.ordinary_stop],
        "failure_2016": a[(pd.DatetimeIndex(a.session).year == 2016) & (a.net_R <= 0)],
        "bearish_1h": a[a.st1h == "bearish"],
        "delayed_entry": a[a.bars_after >= 3],
        "early_entry": a[a.fill_above_edge_atr <= third],
    }
    nr = geo[geo.nat_fail & ~geo.cap_fail & ~geo.zone_fail].drop(columns=["T", "I"])
    bo = pd.read_csv(HERE / "evidence/c1/BASE_setup_orders.csv.gz", float_precision="round_trip")
    nr = nr.merge(bo[["instrument", "opp", "t", "trigger_close", "atr", "T", "I"]], on=["instrument", "opp", "t"], how="left")
    assert nr.trigger_close.notna().all()
    cats["natural_rejected"] = nr
    n1 = pd.read_csv(HERE / "evidence/revisions/N1_setup_trades.csv.gz")
    r1 = pd.read_csv(HERE / "evidence/revisions/R1_setup_trades.csv.gz")
    ex = n1[~n1.set_index(["instrument", "opp"]).index.isin(r1.set_index(["instrument", "opp"]).index) & (n1.net_R > 0)]
    cats["ema_excluded_win"] = ex
    member = {}
    for c, d in cats.items():
        for s, o in zip(d.instrument, d.opp):
            member.setdefault((s, o), []).append(c)
    used, chosen = set(), []
    for c, d in cats.items():
        for s, o, row in pick(d, used):
            used.add((s, o))
            chosen.append((c, s, o, row))
    kindname = lambda b: "+".join(k for k, v in {"1h": 1, "4h": 2, "PD": 4, "PW": 8}.items() if int(b) & v)
    led_dec, led_out = [], []
    nr_open = {}
    for n, (cat, sym, opp, row) in enumerate(chosen, 1):
        X, m = P[sym][0], P[sym][1]
        cx = X["cx"]
        bars = BARS[sym]
        o = OI.get((sym, opp))
        if o is None:                                   # N1 opportunity absent from A0 opps (E1-rejected in A0)
            o = next(x for x in rev.opportunities_no_e1(R, X) if x["id"] == opp)
        k, q = int(o["j0"]), int(row["jd"])
        t0 = int(cx.t.iat[q])
        A = float(cx.A.iat[q])
        lv = float(o["level"])
        Ival = float(row["I"])
        stop = Ival - R["risk"]["stop_buffer_atr"] * A
        anchor = float(row["trigger_close"]) + C.entry_limit_tolerance_per_share
        risk = anchor - stop
        tps = rev.targets_for(X["zones"][q], anchor + risk, ss, 3)
        z = X["zones"][q]
        tl = X["tl"][1]
        tag = f"{n:02d}_{cat}_{sym}_{opp.replace(':', '_').replace('+', 'p')}"
        # ---- decision-time panels: bars with end <= t0
        def done(tf, nmax):
            b = bars[tf]
            e = END[sym][tf]
            b = b[e <= t0].tail(nmax)
            return b
        b4, b1, b15, b5 = done("4h", 60), done("1h", 80), done("15m", 110), done("5m", 72)
        e15 = cx.set_index(pd.to_datetime(cx.t, utc=True))
        j15 = np.flatnonzero(cx.t.to_numpy() <= t0)[-len(b15):] if len(b15) else []
        lines15 = {"EMA5": (cx.e5.to_numpy()[j15], "#1971c2"), "EMA9": (cx.e9.to_numpy()[j15], "#f08c00"),
                   "EMA20": (cx.e20.to_numpy()[j15], "#862e9c"), "1H trendline (d=+1)": (tl[j15], "#495057")}
        pan = [("4H (completed bars; display EMA 5/9/20)", b4, {"lines": {f"EMA{n_}": (ema(b4.close.to_numpy(), n_), c) for n_, c in ((5, "#1971c2"), (9, "#f08c00"), (20, "#862e9c"))}}),
               ("1H (completed bars; display EMA 5/9/20)", b1, {"lines": {f"EMA{n_}": (ema(b1.close.to_numpy(), n_), c) for n_, c in ((5, "#1971c2"), (9, "#f08c00"), (20, "#862e9c"))}}),
               ("15m (engine EMA5/9/20, 1H trendline projection)", b15, {"lines": lines15, "kinds": kindname,
                                                                          "marks": {"breakout": (len(b15) - 1 - (q - k), "#1864ab"), "trigger": (len(b15) - 1, "#2b8a3e")}}),
               ("5m detail", b5, {})]
        lev = {"broken edge": (lv, "#1864ab", "-"), "T (breakout-bar high)": (float(row["T"]), "#2b8a3e", "--"),
               "I (invalidation)": (Ival, "#c92a2a", "--"), "initial stop": (stop, "#c92a2a", "-"), "entry anchor": (anchor, "#000", ":"),
               "TP1": (tps[0], "#2f9e44", ":")}
        for i_, tp in enumerate(tps[1:], 2):
            lev[f"TP{i_}"] = (tp, "#2f9e44", "-.")
        notes = (f"{sym} {opp} | decision {pd.Timestamp(t0, tz='UTC').tz_convert('America/New_York'):%Y-%m-%d %H:%M} ET | area {o['area']} "
                 f"strength {o['strength']} kinds {kindname(o['kinds'])} | 1H {cx.st1h.iat[q]} 4H {cx.st4h.iat[q]} 15m-classifier {cx.st15.iat[q]}\n"
                 f"trigger close {(row['trigger_close'] - lv) / A:+.2f} ATR above edge; close-EMA20 {(row['trigger_close'] - cx.e20.iat[q]) / A:+.2f} ATR; "
                 f"planned risk {risk / A:.2f} ATR (${risk:.2f}); bars after breakout {q - k}; natural risk close-stop {(row['trigger_close'] - stop) / A:.2f} ATR")
        draw(out / "decision" / f"{tag}.png", f"[{cat}] decision-time view (no outcome shown)", pan, lev, z, notes)
        led_dec.append({"example": n, "category": cat, "all_categories": "|".join(member.get((sym, opp), [cat])), "instrument": sym, "opp": opp,
                        "decision_et": str(pd.Timestamp(t0, tz="UTC").tz_convert("America/New_York")), "area": o["area"], "strength": o["strength"],
                        "kinds": kindname(o["kinds"]), "st1h": cx.st1h.iat[q], "st4h": cx.st4h.iat[q], "st15": cx.st15.iat[q],
                        "edge": lv, "T": row["T"], "I": Ival, "stop": stop, "anchor": anchor, "planned_risk_atr": risk / A,
                        "trigger_close_above_edge_atr": (row["trigger_close"] - lv) / A, "close_minus_e20_atr": (row["trigger_close"] - cx.e20.iat[q]) / A,
                        "bars_after_breakout": q - k, "tps": json.dumps([round(v, 2) for v in tps]), "chart": f"decision/{tag}.png"})
        # ---- outcome panels: 15m and 5m from breakout to exit (or 3 sessions for non-executed)
        executed = cat != "natural_rejected"
        if cat in ("ema_excluded_win",):
            fill, xi_end, exits = float(row["fill"]), int(row["xi"]), [("exit (R1)", float(row["exit"]), "#000")]
        elif executed:
            Pp, log = legs[sym, int(row["e"])]
            fill, xi_end = float(row["fill"]), max(p["xi"] for p in Pp)
            exits = [(f"portion {i + 1} {p['why']}", p["px"], "#000") for i, p in enumerate(Pp)]
            exits += [(f"stop after {l['after']} ({l['source']})", l["stop"], "#e03131") for l in log if l["stop"] is not None]
        else:
            fill = None
            s0 = int(m["sid"][int(np.searchsorted(m["t"], t0 + MIN, "left"))])
            xi_end = int(m["flat"][min(s0 + 2, len(m["flat"]) - 1)])
            exits = []
        t_end = int(m["t"][min(xi_end, len(m["t"]) - 1)])
        def span(tf, pre_bars):
            b = bars[tf]
            e = END[sym][tf]
            i0 = max(0, int(np.searchsorted(e, int(cx.t.iat[k]), "left")) - pre_bars)
            i1 = int(np.searchsorted(e, t_end, "right")) + 4
            return b.iloc[i0:i1]
        o15, o5 = span("15m", 30), span("5m", 30)
        lev2 = dict(lev)
        if fill is not None:
            lev2["fill"] = (fill, "#000", "-")
        for lab, px, col in exits:
            lev2[lab] = (px, col, ":")
        notes2 = (f"{sym} {opp} | {'EXECUTED' if executed else 'NOT EXECUTED (rejected by natural minimum): path shown for review only, no fill'} | "
                  f"category {cat}\n" + (f"net R {row['net_R']:+.2f} ({'R1' if cat == 'ema_excluded_win' else 'R3'} management); why {row['why']}" if executed else "levels are the rejected plan's"))
        draw(out / "outcome" / f"{tag}.png", f"[{cat}] OUTCOME view (separate from the decision view)",
             [("15m", o15, {"lines": {}}), ("5m", o5, {})], lev2, z, notes2)
        led_out.append({"example": n, "category": cat, "instrument": sym, "opp": opp, "executed": executed,
                        "net_R": row["net_R"] if executed else None, "why": row["why"] if executed else "not executed",
                        "mfe_R": row.get("mfe_R") if executed else None, "chart": f"outcome/{tag}.png"})
    pd.DataFrame(led_dec).to_csv(out / "decision_ledger.csv", index=False)
    pd.DataFrame(led_out).to_csv(out / "outcome_ledger.csv", index=False)
    ov = pd.DataFrame(led_dec)
    (out / "SELECTION.txt").write_text(SELECTION + "\n\nCategory sizes: " + json.dumps({c: int(len(d)) for c, d in cats.items()}) +
                                       f"\nExamples: {len(chosen)}; with more than one category: {int((ov.all_categories.str.count('[|]') > 0).sum())}\n")
    print(len(chosen), {c: int(len(d)) for c, d in cats.items()})


if __name__ == "__main__":
    main(sys.argv[1])
