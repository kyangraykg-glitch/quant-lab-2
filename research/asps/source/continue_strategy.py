"""Run the fixed development sequence and record the selected configuration."""
import json
import sys
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import yaml

from reconcile import CHANGES, prepare
from scripts import strategy_v2 as S, strategy_v3 as S3, strategy_v4 as F
from strategy import continuation_engine as E, engine_v2 as V, engine_v3 as E3


@contextmanager
def momentum(symmetric):
    original = V._mom
    if symmetric:
        V._mom = lambda e5, e9, e20, d: (e5 - e9) * d > 0
    try:
        yield
    finally:
        V._mom = original


def pathway(R, R3, P, flags, direction, mode, cost=2, export=False):
    ts, states, attempts = [], [], []
    cfg = dict(R["configurations"]["V2_6"], mode=mode)
    with E3.applied(R3, CHANGES), momentum("F2" in flags):
        for sym, (X, minutes, opportunities, mask) in P.items():
            group = [o for o in opportunities if o["d"] == direction and mask[o["j0"]]]
            tr, st, at = E.run(R, X, minutes, group, cfg, mask, flags, cost)
            trades = tr[tr.fam.isin(["A", "B"])].copy().assign(instrument=sym)
            assert not trades["opp"].duplicated().any()
            assert mask[trades.jd].all()
            assert (minutes["t"][trades.e] >= trades.t).all()
            assert (minutes["t"][trades.e - 1] < trades.t).all()
            assert ((trades.fill - trades.stop) * direction - trades.risk).abs().max() < 1e-9
            if mode == "intraday":
                assert (minutes["sid"][trades.e] == minutes["sid"][trades.xi]).all()
                assert (trades.xi <= minutes["flat"][minutes["sid"][trades.e]]).all()
            ts.append(trades)
            if export:
                states.append(st[st.fam.isin(["A", "B"])].assign(instrument=sym, mode=mode))
                attempts.append(at[at.fam.isin(["A", "B"])].assign(instrument=sym, mode=mode))
    tr = pd.concat(ts, ignore_index=True)
    tr["cell"] = tr.fam + ("_long" if direction > 0 else "_short")
    tr["grade"] = tr.gradeA.map({True: "A", False: "acceptable"})
    return tr, states, attempts


def integrated(R, parts):
    trades = pd.concat(parts, ignore_index=True)
    trades["priority"] = trades.fam.map({f: i for i, f in enumerate(R["entry"]["duplicate_priority"])})
    trades["swing_priority"] = trades["mode"].map({"swing": 0, "intraday": 1})
    trades = trades.sort_values(["t", "swing_priority", "priority"], kind="stable")
    trades = trades.drop_duplicates(["instrument", "opp", "t"], keep="first")
    used, busy, retained, last = set(), {}, [], {}
    window = R["entry"]["duplicate_minutes"] * 60 * 10**9
    for row in trades.itertuples():
        key = row.instrument, row.opp
        side = row.instrument, row.d
        busy = {sym: end for sym, end in busy.items() if end > row.t}
        if key in used or row.instrument in busy or len(busy) >= R["portfolio"]["max_total"]:
            continue
        if row.t - last.get(side, -window) < window:
            continue
        retained.append(row.Index)
        used.add(key)
        busy[row.instrument] = row.exit_t
        last[side] = row.t
    return trades.loc[retained].reset_index(drop=True)


def standalone(m):
    years = m["total_by_year"]
    largest = max(years, key=years.get)
    gates = {
        "distinct_n_ge_100": m["n"] >= 100,
        "positive_expectancy": m["x2"] > 0,
        "pf_ge_1_20": m["pf_x2"] >= 1.20,
        "both_instruments": all(m["by_inst"].get(s, 0) > 0 for s in ("SPY", "QQQ")),
        "four_positive_years": sum(v > 0 for v in years.values()) >= 4,
        "positive_ex_best_year": sum(v for y, v in years.items() if y != largest) > 0,
        "positive_portfolio": m["port_x2"] > 0,
    }
    return {"criteria": gates, "promotable": all(gates.values()), "removed_year": largest}


def breakdown(R, tr, multiplier):
    paths = tr.assign(path=tr.setup_note.where(tr.fam != "B", "continuation"),
                      year=S._et(tr.t).year)
    results = {"overall": S.metrics(R, paths, multiplier),
               "portfolio": S.metrics(R, F.port_taken(R, paths), multiplier)}
    for col in ("path", "d", "instrument", "year", "mode", "cell"):
        results[col] = {str(k): S.metrics(R, v, multiplier, boot=False)
                        for k, v in paths.groupby(col)}
    for metrics, data in ((results["overall"], paths), (results["portfolio"], F.port_taken(R, paths))):
        metrics["drawdown_duration_days"] = S3.dd_duration_days(R, data, multiplier)
    return results


def main(root, reconciled, out):
    out.mkdir(exist_ok=True)
    rules = yaml.safe_load(Path("continuation_rules.yaml").read_text())
    original = json.loads((reconciled / "reconciliation.json").read_text())
    assert original["A2"]["promotion"]["promotable"] and original["B1"]["promotion"]["promotable"]
    R, R3, P, _ = prepare(root)
    F.EXP = out
    core = ("A1", "A2", "B1")
    ledger = {}
    spec = {}
    frame = {n: pd.read_csv(reconciled / f"{n}_trades.csv.gz", float_precision="round_trip")
             for n in ("V3_D", "B1")}
    metrics = {k: F.exact(R, tr) for k, tr in frame.items()}
    summaries = {k: {"base": breakdown(R, tr, 1), "stress": breakdown(R, tr, 2)}
                 for k, tr in frame.items()}

    def write_checkpoint():
        (out / "ledger.json").write_text(json.dumps(ledger, indent=2))
        (out / "breakdowns.json").write_text(json.dumps(summaries, indent=2))

    def backtest(name, paths, parent, gate):
        spec[name] = paths
        results = {}
        for cost in (2, 1):
            parts, states, attempts = [], [], []
            for flags, direction, mode in paths:
                tr, st, at = pathway(R, R3, P, flags, direction, mode, cost, export=cost == 2)
                parts.append(tr)
                states.extend(st)
                attempts.extend(at)
            tr = integrated(R, parts) if len(parts) > 1 else S.distinct(parts[0]).copy()
            results[cost] = tr
            F.write(tr, f"{name}_trades_{cost}x")
            if states:
                F.write(pd.concat(states), f"{name}_states")
                F.write(pd.concat(attempts), f"{name}_attempts")
            if "management_events" in tr.columns:
                events = [{"instrument": r.instrument, "opp": r.opp, "entry_ns": r.t, **e}
                          for r in tr.itertuples()
                          for e in (r.management_events if isinstance(r.management_events, list) else [])]
                F.write(pd.DataFrame(events), f"{name}_management_{cost}x")
        tr = frame[name] = results[2]
        m = metrics[name] = F.exact(R, tr)
        b = metrics[parent]
        if gate == "standalone":
            p = standalone(m)
        elif gate == "integration":
            gates = {"total": m["port_total_x2"] > b["port_total_x2"],
                     "expectancy": m["port_x2"] > b["port_x2"], "drawdown": m["port_dd_x2"] <= b["port_dd_x2"]}
            p = {"criteria": gates, "promotable": all(gates.values())}
        else:
            p = F.promotion(m, b)
            if name == "E1":
                a0 = S.net_R(R, frame[parent].query("fam == 'B'"), 2)
                a1 = S.net_R(R, tr.query("fam == 'B'"), 2)
                p["criteria"]["family_B_positive_and_improved"] = bool(a1.sum() > 0 and a1.mean() > a0.mean())
                p["promotable"] = all(p["criteria"].values())
        ledger[name] = {"paths": paths, "benchmark": parent, "metrics": m, "promotion": p}
        if parent in frame:
            a = frame[parent]
            matches = F.match(R, a, tr, parent, name)
            F.write(matches, f"{name}_matched")
            ledger[name]["matched_counts"] = matches.category.value_counts().to_dict()
            portfolio = F.match(R, F.port_taken(R, a), F.port_taken(R, tr), parent, name)
            F.write(portfolio, f"{name}_portfolio_matched")
        summaries[name] = {"base": breakdown(R, results[1], 1), "stress": breakdown(R, tr, 2)}
        write_checkpoint()
        print(name, m["n"], round(m["x2"], 6), p["promotable"], flush=True)

    def choose(names):
        good = [n for n in names if ledger[n]["promotion"]["promotable"]]
        if not good:
            return None
        best = max(good, key=lambda n: metrics[n]["x2"])
        close = [n for n in good if metrics[best]["x2"] - metrics[n]["x2"] < 0.02]
        return min(close, key=lambda n: (metrics[n]["port_dd_x2"], names.index(n)))

    check, _, _ = pathway(R, R3, P, core, 1, "swing")
    baseline = F.exact(R, S.distinct(check))
    if any(abs(baseline[k] - metrics["B1"][k]) > 1e-9 for k in ("n", "x2", "total_x2", "port_total_x2")):
        raise ValueError(f"Continuation adapter changed B1: {baseline}")
    parent = "B1"
    for stage in ("C", "D", "E"):
        names = rules["stages"][stage]
        for name in names:
            backtest(name, [(core + (name,), 1, "swing")], parent, "change")
        if (picked := choose(names)):
            core += (picked,)
            parent = picked
    for name in ("F1", "F2"):
        backtest(name, [(core + (name,), -1, "swing")], parent, "standalone")
    bear = choose(["F1", "F2"])
    backtest("G1", [(core, 1, "intraday")], parent, "standalone")
    if bear:
        backtest("G2", spec[bear][:-1] + [(core + (bear,), -1, "intraday")], bear, "standalone")
    else:
        ledger["G2"] = {"skipped": "No bearish swing pathway qualified."}
    paths = [(core, 1, "swing")]
    if bear:
        paths += spec[bear]
    for n in ("G1", "G2"):
        if ledger[n].get("promotion", {}).get("promotable"):
            paths += spec[n]
    if len(paths) > 1:
        backtest("H1", paths, parent, "integration")
        selected = "H1" if ledger["H1"]["promotion"]["promotable"] else parent
    else:
        ledger["H1"] = {"skipped": "No qualifying additional pathway."}
        selected = parent
    final = {"selected": selected, "core": parent, "bearish": bear,
             "paths": spec[selected] if selected != "B1" else [(core, 1, "swing")]}
    (out / "final_selection.json").write_text(json.dumps(final, indent=2))
    write_checkpoint()

if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
