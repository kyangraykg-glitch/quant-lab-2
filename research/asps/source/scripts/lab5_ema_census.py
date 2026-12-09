"""A2 Stage C: outcome-blind EMA census on development data minus the replay reservation. No
returns and no outcomes: state shares, durations, transition matrix, transition endings, joint
4h/1h/15m states, coverage. Writes results/lab5_ema_census.json and the definition hashes
results/lab5_ema.sha256."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import replay_exclusion as rx  # noqa: E402
from lab5.ema import core, spec  # noqa: E402

OUT = c5.ROOT / "results" / "lab5_ema_census.json"
HASH = c5.ROOT / "results" / "lab5_ema.sha256"


def states_for(cfg, bars: dict, sess: pd.DataFrame, variant="loose", k=None) -> dict[str, pd.DataFrame]:
    p = spec.params(cfg)
    out = {}
    for tf in p["timeframes"]:
        b = bars[tf].copy()
        b.attrs["calendar"] = sess.index
        out[tf] = core.classify(b, tf, p, variant=variant, k=k)
    return out


def runs(lbl: np.ndarray) -> dict:
    ch = np.r_[True, lbl[1:] != lbl[:-1]]
    starts = np.flatnonzero(ch)
    lens = np.diff(np.r_[starts, len(lbl)])
    df = pd.DataFrame({"s": lbl[starts], "n": lens})
    return {s: {"median": float(g.n.median()), "mean": round(float(g.n.mean()), 2), "episodes": int(len(g))}
            for s, g in df.groupby("s")}


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    manifest = json.loads((c5.ROOT / cfg["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    reserved = rx.reserved_sessions(manifest, sess.index, cfg["replay_exclusion.buffer_sessions"])
    out = {"note": "Outcome-blind: no returns or outcomes. Replay-reserved sessions removed after classification "
                   "(states are computed on the continuous series so recursion is causal).",
           "variant": "loose", "k": cfg["a2.ema.k_primary"], "by": {}}
    for sym in cfg["instruments.primary"]:
        bars = data.build_bars(cfg, data.load_minutes(cfg, sym), sess)
        st = states_for(cfg, bars, sess)
        res = {}
        for tf, df in st.items():
            keep = ~pd.DatetimeIndex(bars[tf]["session"]).isin(reserved)
            d = df[keep]
            lab = (d["state"] + np.where(d["dir"] > 0, "+", np.where(d["dir"] < 0, "-", ""))).to_numpy()
            nxt = pd.crosstab(pd.Series(lab[:-1], name="from"), pd.Series(lab[1:], name="to"), normalize="index")
            ev = pd.DataFrame(df.attrs["episodes"])
            ev = ev[keep[ev["raw"].to_numpy()]] if len(ev) else ev
            res[tf] = {"bars": int(len(d)),
                       "coverage": {"raw_alignment": round(float((~d["state"].isin(["warmup"])).mean()), 4),
                                    "full_classifier": round(float((~d["state"].isin(["warmup", "unavailable"])).mean()), 4),
                                    "excluded_primary_after_invalid_bar": round(float(d["excluded_primary"].mean()), 4)},
                       "state_share": {k: round(v, 4) for k, v in pd.Series(lab).value_counts(normalize=True).items()},
                       "alignment_share": {str(k): round(v, 4) for k, v in d["alignment"].value_counts(normalize=True).items()},
                       "strict_share_of_aligned": round(float(d.loc[d["alignment"] != 0, "strict_too"].mean()), 4),
                       "durations_bars": runs(lab),
                       "transition_matrix": {r: {c: round(float(v), 3) for c, v in row.items() if v > 0}
                                             for r, row in nxt.iterrows()},
                       "transitions": {f"{'bull' if dd == 1 else 'bear'}": {
                           "total": int(len(g)), **{str(k): int(v) for k, v in g["end"].fillna("open").value_counts().items()},
                           "immediate_alignment": int(g["immediate"].sum()),
                           "suppressed_no_initial": int(g["initial"].isna().sum()),
                           "established": int(g["established"].notna().sum())} for dd, g in ev.groupby("dir")}}
        # joint states at 15m closes (higher timeframes as of their last closed bar)
        j = []
        for tf in ("4h", "1h", "15m"):
            df = st[tf]
            j.append(pd.Series((df["state"] + np.where(df["dir"] > 0, "+", np.where(df["dir"] < 0, "-", ""))).to_numpy(),
                               index=pd.DatetimeIndex(df["end"]), name=tf).sort_index())
        base = j[2].to_frame()
        for s in j[:2]:
            base = pd.merge_asof(base, s.to_frame(), left_index=True, right_index=True)
        keep = ~pd.DatetimeIndex(bars["15m"]["session"]).isin(reserved)
        base = base[keep]
        top = base.value_counts(normalize=True).head(15)
        res["joint_4h_1h_15m_top15"] = {"|".join(k): round(float(v), 4) for k, v in top.items()}
        res["joint_all_available_share"] = round(float((~base.isin(["warmup", "unavailable"])).all(axis=1).mean()), 4)
        out["by"][sym] = res
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    files = sorted((c5.ROOT / "lab5" / "ema").glob("*.py"))
    HASH.write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(c5.ROOT).as_posix()}\n"
                            for f in files), encoding="utf-8")
    print(json.dumps({s: {tf: {k: r[tf][k] for k in ("coverage", "state_share", "transitions")} for tf in ("4h", "1h", "15m")}
                      for s, r in out["by"].items()}, indent=0)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
