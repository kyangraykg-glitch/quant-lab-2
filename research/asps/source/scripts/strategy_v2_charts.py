"""Strategy V2 playbook charts (after the evaluation; frozen files untouched): a winning and a losing
example per frozen cell and instrument (median trade of each), and skipped decisions with one example
per rejection reason, all from 2016-2021. Decision-time panels show only bars closed at the decision;
the outcome panel is drawn separately below them. Writes docs/playbook_v2/."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from scripts import strategy_v2 as S  # noqa: E402
from strategy import engine_v2 as V  # noqa: E402


def main() -> int:
    R, c = S.rules(), c5.load()
    fz = S.ledger()["frozen"]
    P, reserved, sess = S.prepare(R, c)
    cfg = R["configurations"][fz["config"]]
    made = []
    for sym in R["instruments"]:
        d = P[sym]
        al = S.allowed_mask(R, d["X"], R["selection"]["design_years"], sess, reserved)
        tr, lg = V.run(R, d["X"], d["m"], d["opps"], cfg, al)
        tr = tr[~tr["duplicate"]].copy()
        tr["cell"] = tr["fam"] + np.where(tr["d"] > 0, "_long", "_short")
        tr = tr[tr["cell"].isin(fz["cells"])]
        byid = {o["id"]: o for o in d["opps"]}
        for kind in ("win", "loss"):
            g = tr[(tr["R"] > 0) if kind == "win" else (tr["R"] <= 0)]
            for cell, gg in g.groupby("cell"):
                r = gg.iloc[int((gg["R"] - gg["R"].median()).abs().argmin())]
                det = {"o": {**byid[r["opp"]], "area": r["area"]}, "fam": r["fam"], "j": int(r["j"]), "T": r["T"], "I": r["I"], "note": r["setup_note"],
                       "trig": (int(r["t"]), r["trigger_close"], r["atr"], int(r["zj"]), int(r["jd"])), "ent": r.to_dict(), "rej": None}
                name = f"{sym}_{cell}_{kind}.png"
                S.draw(R, c, d, det, S.PB / name, outcome=r.to_dict())
                made.append(name)
        seen = set()
        for rec in lg.to_dict("records"):
            rds = rec.get("rej_detail")
            if not isinstance(rds, list) or rec["fam"] not in ("A", "B") or rec["d"] != 1:
                continue
            for rd in rds:
                if rd["reason"] in seen:
                    continue
                o = byid[rec["id"]]
                trig, _ = V._trigger(R, d["X"], rd["j"], rd["T"], o["d"], cfg["entry"])
                if trig is None:
                    continue
                seen.add(rd["reason"])
                det = {"o": o, "fam": rd["fam"], "j": rd["j"], "T": rd["T"], "I": rd["I"], "note": "", "trig": trig, "ent": None,
                       "rej": rd["reason"]}
                name = f"{sym}_skipped_{len(seen)}.png"
                S.draw(R, c, d, det, S.PB / name)
                made.append(name)
    print(made)
    return 0


if __name__ == "__main__":
    sys.exit(main())
