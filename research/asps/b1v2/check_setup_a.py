"""Setup A reproduction on development data (identity results only; no performance is computed or printed).

1  b1v2.prepare equals reconcile.prepare in every computed value (contexts, minute arrays, opportunities, mask).
2  the frozen capped replay (capped.replay_capped) on this data reproduces the saved capped evidence ledgers.
3  Setup A intents through b1v2.replay are identical to the frozen capped engine fed the same intents (both books).
4  the Setup A-only book vs the saved capped book's immediate-breakout rows: every difference is attributed to a
   cross-family interaction in the saved run (a Family B or non-immediate Family A event in the same 15-minute
   submission window, the same capacity, or the same opportunity).
Run from research/asps/source with PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2"""
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import b1v2 as B
import model as F
import reconcile
from capped import replay_capped

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEV = ROOT / "dev"
SAVED = ROOT / "capped_entry/evidence/run"
KEY = ["instrument", "opp", "t"]


def csv_bytes(df):
    s = io.StringIO()
    df.to_csv(s, index=False)
    return s.getvalue().encode()


def same_values(x, y):
    if isinstance(x, pd.DataFrame):
        return x.shape == y.shape and list(x.columns) == list(y.columns) and all(
            same_values(x[c].to_numpy(), y[c].to_numpy()) for c in x.columns)
    if isinstance(x, dict):
        return x.keys() == y.keys() and all(same_values(x[k], y[k]) for k in x)
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(same_values(a, b) for a, b in zip(x, y))
    if isinstance(x, (pd.Index, pd.Series, pd.api.extensions.ExtensionArray)):
        x, y = np.asarray(x), np.asarray(y)
    if isinstance(x, np.ndarray) and not isinstance(y, np.ndarray):
        y = np.asarray(y)
    if isinstance(x, np.ndarray):
        if x.dtype.kind == "f" or (y.dtype.kind == "f"):
            return x.shape == y.shape and np.array_equal(x, y, equal_nan=True)
        return x.shape == y.shape and bool((pd.Series(x).fillna("<na>") == pd.Series(y).fillna("<na>")).all())
    if isinstance(x, float) and isinstance(y, float):
        return x == y or (np.isnan(x) and np.isnan(y))
    r = x == y
    return bool(np.all(r)) if not isinstance(r, bool) else r


def main(out):
    res = {}
    R, R3, P, FIVE, reserved = B.prepare(DEV)
    R0, R30, P0, reserved0 = reconcile.prepare(DEV)
    res["prepare_identical"] = {sym: {"context": same_values(P[sym][0]["cx"], P0[sym][0]["cx"]),
                                      "zones": same_values(P[sym][0]["zones"], P0[sym][0]["zones"]),
                                      "frac_tl_x5": same_values([P[sym][0][k] for k in ("frac", "tl", "x5")],
                                                                [P0[sym][0][k] for k in ("frac", "tl", "x5")]),
                                      "minutes": same_values(P[sym][1], P0[sym][1]),
                                      "opportunities": same_values(P[sym][2], P0[sym][2]),
                                      "mask": same_values(P[sym][3], P0[sym][3])} for sym in P}
    res["reserved_identical"] = bool(reserved.equals(reserved0))
    del P0
    C = F.Contract(**json.loads((ROOT / "execution_foundation/contract.json").read_text()))
    frozen = {}
    for book, pf in (("setup", False), ("portfolio", True)):
        tr, led = replay_capped(R, R3, P, C, pf)
        frozen[book] = (tr, led)
        st = gzip.decompress((SAVED / f"capped_entry_025R_{book}_trades.csv.gz").read_bytes())
        so = gzip.decompress((SAVED / f"capped_entry_025R_{book}_orders.csv.gz").read_bytes())
        res[f"frozen_capped_{book}_reproduces_saved"] = {"trades_bytes": csv_bytes(tr) == st,
                                                         "orders_bytes": csv_bytes(led) == so,
                                                         "trades": len(tr)}
    intents, pre = B.intents_a(R, R3, P)
    res["setup_a_intents"] = len(intents)
    for book, pf in (("setup", False), ("portfolio", True)):
        f1, l1 = B.replay(R, P, C, intents, pre, pf)
        f2, l2 = B.frozen_replay_with(R, R3, P, C, sorted(intents, key=lambda r: r["t"]), pre, pf)
        res[f"replay_identity_{book}"] = {"trades": csv_bytes(f1) == csv_bytes(f2), "orders": csv_bytes(l1) == csv_bytes(l2),
                                          "trades_n": len(f1)}
        # 4: A-only vs saved immediate rows
        ftr, fled = frozen[book]
        saved_imm = ftr[(ftr.fam == "A") & (ftr.setup_note == "immediate")]
        a = f1.set_index(KEY)
        s = saved_imm.set_index(KEY)
        both = a.index.intersection(s.index)
        cols = ["fill_ns", "fill", "exit_t", "exit", "R", "why", "stop", "target"]
        identical = int((a.loc[both, cols].astype(str) == s.loc[both, cols].astype(str)).all(axis=1).sum())
        only_a, only_s = a.index.difference(s.index), s.index.difference(a.index)
        attrib = []
        other = fled[~((fled.fam == "A") & (fled.setup_note == "immediate"))]
        win = R["entry"]["duplicate_minutes"] * F.MIN
        for k in only_a:
            row = fled.set_index(KEY).loc[[k]].iloc[0] if k in fled.set_index(KEY).index else None
            state = None if row is None else row["state"]
            near = other[(other.instrument == k[0]) & (other.t <= k[2]) & (other.t > k[2] - win)
                         & other.state.isin(["order_filled", "order_canceled"])]
            open_pos = ftr[(ftr.fill_ns <= k[2]) & (ftr.exit_t > k[2]) & ~((ftr.fam == "A") & (ftr.setup_note == "immediate"))]
            same_opp = fled[(fled.instrument == k[0]) & (fled.opp == k[1]) & (fled.t < k[2]) & (fled.setup_note != "immediate")]
            attrib.append({"side": "only_in_A_only_book", "key": [k[0], k[1], int(k[2])], "saved_state": state,
                           "other_family_submission_in_window": len(near), "other_family_position_open": len(open_pos),
                           "same_opp_non_immediate_earlier": len(same_opp)})
        for k in only_s:
            l1i = l1.set_index(KEY)
            state = l1i.loc[[k]].iloc[0]["state"] if k in l1i.index else None
            attrib.append({"side": "only_in_saved_book", "key": [k[0], k[1], int(k[2])], "a_only_state": state})
        diff_fields = [list(map(str, k)) for k in both
                       if not (a.loc[[k], cols].astype(str).to_numpy() == s.loc[[k], cols].astype(str).to_numpy()).all()]
        a_keys = {(k[0], k[1]) for k in a.index}
        unattributed = [d for d in attrib if (d["side"] == "only_in_A_only_book" and not (
            d["other_family_submission_in_window"] or d["other_family_position_open"] or d["same_opp_non_immediate_earlier"]))
            or (d["side"] == "only_in_saved_book" and not (d["a_only_state"] == "opportunity_already_filled"
                                                           and (d["key"][0], d["key"][1]) in a_keys))]
        res[f"vs_saved_immediate_{book}"] = {"unattributed_differences": len(unattributed),"a_only_trades": len(f1), "saved_immediate_trades": len(saved_imm),
                                             "matched_keys": len(both), "matched_identical": identical,
                                             "matched_differing": diff_fields, "differences": attrib}
    res["all_identity_checks_pass"] = bool(
        all(all(v.values()) for v in res["prepare_identical"].values()) and res["reserved_identical"]
        and all(res[f"frozen_capped_{b}_reproduces_saved"]["trades_bytes"] and res[f"frozen_capped_{b}_reproduces_saved"]["orders_bytes"]
                and res[f"replay_identity_{b}"]["trades"] and res[f"replay_identity_{b}"]["orders"]
                and res[f"vs_saved_immediate_{b}"]["unattributed_differences"] == 0
                and not res[f"vs_saved_immediate_{b}"]["matched_differing"] for b in ("setup", "portfolio")))
    out.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("vs_saved")}, indent=1, default=str))
    for b in ("setup", "portfolio"):
        v = res[f"vs_saved_immediate_{b}"]
        print(b, {k: (len(x) if isinstance(x, list) else x) for k, x in v.items()})
    return 0 if res["all_identity_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence/setup_a_reproduction.json"))
