"""Manual-versus-engine practice for frozen V2_6, outcomes never shown (checklist: docs/strategy_v2_playbook.md).

  python scripts/strategy_v2_manual.py --make 20     20 random engine decision points (breakout/continuation longs,
                                                     2016-2021): blind charts in docs/manual_v2/blind/, engine
                                                     charts in docs/manual_v2/engine/ (open only after deciding),
                                                     and docs/manual_v2/decisions.csv to fill in
  python scripts/strategy_v2_manual.py --compare     your decisions vs the engine's (take/skip, reason, stop, target)
Blind charts show areas, EMA 5/9/20, 1h/4h structure, raw EMA alignment and the classifier state, the trigger T
and invalidation I, but not the engine's verdict, stop or targets. No chart shows anything after the decision."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from scripts import strategy_v2 as S  # noqa: E402
from strategy import engine_v2 as V  # noqa: E402

OUT = c5.ROOT / "docs" / "manual_v2"
KEY = OUT / "engine" / "engine_decisions.json"


def make(n):
    import matplotlib.figure as mf
    R, c = S.rules(), c5.load()
    fz = S.ledger()["frozen"]
    cfg = R["configurations"][fz["config"]]
    P, reserved, sess = S.prepare(R, c)
    pts = []
    for sym, d in P.items():
        al = S.allowed_mask(R, d["X"], R["selection"]["design_years"], sess, reserved)
        tr, lg = V.run(R, d["X"], d["m"], d["opps"], cfg, al)
        byid = {o["id"]: o for o in d["opps"]}
        for r in tr[(tr["d"] == 1) & tr["fam"].isin(["A", "B"]) & ~tr["duplicate"]].to_dict("records"):
            pts.append((sym, byid[r["opp"]], r["j"], r["T"], r["I"], r["setup_note"], "take", None))
        for rec in lg.to_dict("records"):
            if rec["d"] != 1 or rec["fam"] not in ("A", "B") or not isinstance(rec.get("rej_detail"), list):
                continue
            for rd in rec["rej_detail"]:
                pts.append((sym, byid[rec["id"]], rd["j"], rd["T"], rd["I"], "", "skip", rd["reason"]))
    rng = np.random.default_rng(7)
    pick = [pts[i] for i in rng.choice(len(pts), size=min(n, len(pts)), replace=False)]
    (OUT / "blind").mkdir(parents=True, exist_ok=True)
    (OUT / "engine").mkdir(parents=True, exist_ok=True)
    rows, key = [], {}
    orig = mf.Figure.suptitle
    for k, (sym, o, j, T, I, note, act, reason) in enumerate(pick, 1):
        d = P[sym]
        cx = d["X"]["cx"]
        trig, _ = V._trigger(R, d["X"], j, T, 1, cfg["entry"])
        ent, rej = V.qualify(R, d["X"], d["m"], o, trig, I, cfg["mode"], None)
        raw = (f"raw EMA alignment 15m {int(cx['al15'].iat[j]):+d}, 1h {int(cx['al1h'].iat[j]):+d} "
               f"(+1 bull, -1 bear, 0 intertwined) | 4h structure {cx['st4h'].iat[j]}")
        base = {"o": o, "fam": o["fam"], "j": j, "T": T, "I": I, "note": f"{note} | {raw}" if note else raw, "trig": trig}
        mf.Figure.suptitle = lambda self, t, **kw: orig(self, t.replace("SKIPPED: decision hidden", "DECISION HIDDEN: apply the checklist"), **kw)
        S.draw(R, c, d, {**base, "ent": None, "rej": "decision hidden"}, OUT / "blind" / f"{k:02d}.png")
        mf.Figure.suptitle = orig
        S.draw(R, c, d, {**base, "ent": ent, "rej": rej}, OUT / "engine" / f"{k:02d}.png")
        et = pd.Timestamp(int(trig[0]), tz="UTC").tz_convert("America/New_York")
        rows.append({"id": k, "symbol": sym, "decision_et": f"{et:%Y-%m-%d %H:%M}", "family": o["fam"],
                     "your_decision(take/skip)": "", "your_stop": "", "your_target": ""})
        key[k] = {"decision": "take" if ent else "skip", "reason": rej, "stop": ent and ent["stop"], "target": ent and ent["target"],
                  "plus_1R": ent and ent["fill"] + ent["risk"], "fill": ent and ent["fill"], "risk": ent and ent["risk"]}
    pd.DataFrame(rows).to_csv(OUT / "decisions.csv", index=False)
    KEY.write_text(json.dumps(key, indent=1, default=str) + "\n")
    print(f"{len(rows)} decision points: {OUT / 'blind'}; fill in {OUT / 'decisions.csv'}")


def compare():
    you = pd.read_csv(OUT / "decisions.csv")
    key = json.loads(KEY.read_text())
    out = []
    for r in you.itertuples(index=False):
        e = key[str(r.id)]
        mine = str(r[4]).strip().lower()
        row = {"id": r.id, "you": mine, "engine": e["decision"], "agree": mine == e["decision"], "engine_reason": e["reason"]}
        if e["decision"] == "take" and mine == "take":
            for k, v in (("stop", r[5]), ("target", r[6])):
                try:
                    row[f"{k}_diff_R"] = round((float(v) - e[k]) / e["risk"], 2)
                except (TypeError, ValueError):
                    row[f"{k}_diff_R"] = None
        out.append(row)
    df = pd.DataFrame(out)
    print(df.to_string(index=False))
    print(f"agreement {df['agree'].mean():.0%} on {len(df)} decisions")


if __name__ == "__main__":
    a = sys.argv[1:]
    make(int(a[1]) if len(a) > 1 else 20) if a[0] == "--make" else compare()
