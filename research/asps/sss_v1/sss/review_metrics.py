"""Focused-review measurements for the correction pass (synthetic only; C1 configuration, both interpretations).

    python -m sss.review_metrics --out output_c1

(a) retest stops relative to the frozen zone's adverse edge; (e) same-bar multi-crossings: chosen boundary vs aliases;
(g) emerging-unassigned swing reference reachability; stop/ATR distances by pathway and horizon.
Item (c), earlier 5m development, is not measured: the synthetic generator scripts the minute path inside each
candle, so any intrabar 5m timing it produced would be an artifact of the generator, not evidence."""
import argparse
import collections
import json
from pathlib import Path

import numpy as np

from . import engine as EN, inherited as I
from .attribution import worlds
from .run import VARIANTS, _json, _write, guard, run_world

CAP = {}


def _patch():
    orig = EN.Engine._decide

    def _decide(self, L, j, evt):
        r = orig(self, L, j, evt)
        CAP[(self.M.instrument if hasattr(self.M, "instrument") else "SYN", self.d, j, L.lineage)] = {
            "ref_px": evt.get("ref_px"), "lo": L.boundary.lo if L.boundary else None,
            "hi": L.boundary.hi if L.boundary else None, "kind": L.boundary.kind if L.boundary else None,
            "eng": self}
        return r
    EN.Engine._decide = _decide


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(I.PKG / "output_c1"))
    a = ap.parse_args(argv)
    cfg = I.load_config()
    guard(cfg, "synthetic")
    _patch()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rep = {v: collections.Counter() for v in VARIANTS}
    stop_atr = {v: collections.defaultdict(list) for v in VARIANTS}
    rows = []
    for wname, m, s in worlds():
        CAP.clear()
        M, res = run_world(wname, m, s, cfg, None)
        for v in VARIANTS:
            r = res[v]
            filled = {(o["d"], o["j"], o["lineage"]) for o in r["orders"] if o["state"] == "filled"}
            for x in r["decisions"]:
                if x["action"] != "enter":
                    continue
                key = (x["d"], x["j"], x["lineage"])
                cap = CAP.get(("SYN",) + key, {})
                E = cap.get("eng")
                stop, anchor = x.get("plan_stop"), x.get("plan_anchor")
                if E is not None and stop is not None:
                    risk = anchor - stop
                    atr_j = float(E.M.tf["15m"].A[x["j"]])
                    stop_atr[v][f"{x['pathway']}|{x.get('plan_horizon')}"].append(risk / atr_j if atr_j else np.nan)
                # (a) retest stop vs zone adverse edge
                if x["pathway"] == "retest" and cap.get("lo") is not None and cap["kind"] == "zone":
                    wide = cap["hi"] - cap["lo"] > 1e-9
                    inside = stop > cap["lo"] + 1e-9
                    rep[v]["retest_entries"] += 1
                    rep[v]["retest_entries_wide_zone"] += wide
                    rep[v]["retest_stop_inside_zone"] += inside
                    rep[v]["retest_stop_inside_zone_filled"] += inside and key in filled
                    if inside:
                        rows.append({"world": wname, "variant": v, "d": x["d"], "j": x["j"], "lineage": x["lineage"],
                                     "item": "a_retest_stop_inside_zone", "stop": stop, "zone_lo": cap["lo"],
                                     "zone_hi": cap["hi"], "anchor": anchor})
                if str(x.get("plan_stop_ref", "")).endswith("emerging_unassigned"):
                    rep[v]["emerging_unassigned_entries"] += 1
                if "|5m_" in str(x.get("plan_stop_ref", "")):
                    rep[v]["entries_with_5m_stop"] += 1
            # (e) same-bar multi-crossings
            ev = r["events"]
            chosen = {(e["d"], e["j"]): e for e in ev if e["kind"] == "crossing"}
            for e in ev:
                if e["kind"] == "crossing_same_bar_alias":
                    ch = chosen.get((e["d"], e["j"]), {})
                    rep[v]["same_bar_aliases"] += 1
                    rep[v][f"chosen_vs_alias_significance:{ch.get('significance')}>{e.get('significance')}"] += 1
                    rows.append({"world": wname, "variant": v, "d": e["d"], "j": e["j"], "lineage": e.get("lineage"),
                                 "item": "e_same_bar_alias", "chosen": ch.get("ref_version"),
                                 "chosen_significance": ch.get("significance"), "alias": e.get("ref_version"),
                                 "alias_significance": e.get("significance")})
    for v in VARIANTS:
        for k, xs in stop_atr[v].items():
            xs = np.array([x for x in xs if np.isfinite(x)])
            if len(xs):
                rep[v][f"stop_atr15_median|{k}"] = float(np.median(xs))
                rep[v][f"stop_atr15_n|{k}"] = int(len(xs))
    _write(rows, out / "review_items.csv.gz")
    json.dump({v: dict(sorted(rep[v].items())) for v in VARIANTS}, open(out / "review_metrics.json", "w"),
              indent=1, default=_json)
    print(json.dumps({v: dict(sorted(rep[v].items())) for v in VARIANTS}, indent=1, default=_json))


if __name__ == "__main__":
    main()
