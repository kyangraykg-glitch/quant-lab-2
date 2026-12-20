"""HTC bar-source consistency check (owner approval 2026-12-20; HTC2_RESULTS.md review item 8).

The HTC2 reference run built 30m bars from 1-minute SIP bars (lab5_ref), while development used Alpaca's native 30m SIP
bars (dx). This check uses the overlapping years 2016-2021, where both sources exist locally for SPY and QQQ
(dev/data/cache/lab5 1-minute split-adjusted = raw for SPY/QQQ, no splits; dx native 30m raw), and compares:
  1. bar level: every regular-session 30m bar, OHLC agreement;
  2. recognition level: V30 scan statuses and signal identity (instrument, trigger bar end);
  3. execution level: management A trades per signal and the SPY+QQQ portfolio book.
The minute-derived bars are built exactly as htc2_eval.ref_inst builds the reference bars. Previously examined
development data only; no strategy rule is changed; no sealed or holdout data is read."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import htc
import htc2_eval as H

HERE = Path(__file__).resolve().parent
LAB5 = H.ASPS / "dev/data/cache/lab5"
OUT = HERE / "evidence/bar_source_check"
YEARS = range(2016, 2022)


def minute_b30(sym, sess):
    if sym not in H.SYMS:
        raise PermissionError("SPY/QQQ only")
    m = pd.concat([pd.read_csv(LAB5 / f"{sym}_sip_split_1m_{y}.csv.gz", index_col="start") for y in YEARS])
    m.index = pd.to_datetime(m.index, utc=True)
    m = m.sort_index()
    g = m.groupby(m.index.floor("30min"))
    x30 = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()})
    x30.index = x30.index.tz_convert(htc.B.TZ)
    r = htc.B.rth30(x30, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    return pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                         "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                         "s": sidx.reindex(r["session"]).to_numpy()})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sess = htc.B.sessions()
    res = {"bars": {}, "recognition": {}, "trades": {}}
    native, minute = {}, {}
    for sym in H.SYMS:
        native[sym] = htc.load(sym, sess)
        minute[sym] = htc.make_inst(sym, sess, minute_b30(sym, sess))
        a = native[sym].b30.set_index("t0")[["open", "high", "low", "close"]]
        b = minute[sym].b30.set_index("t0")[["open", "high", "low", "close"]]
        j = a.join(b, how="outer", lsuffix="_n", rsuffix="_m")
        both = j.dropna()
        d = {c: (both[f"{c}_n"] - both[f"{c}_m"]).abs() for c in ("open", "high", "low", "close")}
        res["bars"][sym] = {"native_bars": int(len(a)), "minute_bars": int(len(b)), "common": int(len(both)),
                            "only_native": int(j["open_m"].isna().sum()), "only_minute": int(j["open_n"].isna().sum()),
                            "all_ohlc_equal_share": float(np.mean(np.all([d[c] < 0.005 for c in d], axis=0))),
                            **{f"{c}_equal_share": float((d[c] < 0.005).mean()) for c in d},
                            **{f"{c}_max_abs_diff": float(d[c].max()) for c in d},
                            **{f"{c}_p999_abs_diff": float(d[c].quantile(0.999)) for c in d},
                            "daily_close_equal_share": float((np.abs(native[sym].d["close"] - minute[sym].d["close"]) < 0.005)[native[sym].d["close"].notna()].mean()),
                            "atr_max_rel_diff": float(np.nanmax(np.abs(native[sym].atr - minute[sym].atr) / native[sym].atr))}
    for name, insts in (("native", native), ("minute", minute)):
        T, status = H.run_trades(insts, "A", list(YEARS))
        res["recognition"][name] = status
        res["trades"][name] = {"T": T}
    Tn, Tm = res["trades"]["native"].pop("T"), res["trades"]["minute"].pop("T")
    sigs = {}
    for name, insts in (("native", native), ("minute", minute)):
        sigs[name] = set()
        for sym, I in insts.items():
            sc = htc.scan(I, "30m")
            sigs[name] |= {(sym, int(t)) for t in sc.loc[sc["status"] == "signal", "trig_end"]}
    res["recognition"]["signals_common"] = len(sigs["native"] & sigs["minute"])
    res["recognition"]["signals_only_native"] = len(sigs["native"] - sigs["minute"])
    res["recognition"]["signals_only_minute"] = len(sigs["minute"] - sigs["native"])
    m = Tn.merge(Tm, on=["sym", "trig_end"], how="outer", suffixes=("_n", "_m"), indicator=True)
    both = m[m["_merge"] == "both"]
    res["trades"]["common"] = int(len(both))
    res["trades"]["only_native"] = int((m["_merge"] == "left_only").sum())
    res["trades"]["only_minute"] = int((m["_merge"] == "right_only").sum())
    res["trades"]["same_exit_reason_share"] = float((both["exit_reason_n"] == both["exit_reason_m"]).mean())
    res["trades"]["R_abs_diff_max"] = float((both["R_n"] - both["R_m"]).abs().max())
    res["trades"]["R_abs_diff_mean"] = float((both["R_n"] - both["R_m"]).abs().mean())
    res["trades"]["differing_trades"] = [{"sym": r["sym"], "exit_reason_native": r.get("exit_reason_n"), "exit_reason_minute": r.get("exit_reason_m"),
                                          "R_native": r.get("R_n"), "R_minute": r.get("R_m"), "presence": r["_merge"]}
                                         for _, r in m.iterrows() if r["_merge"] != "both" or abs(r["R_n"] - r["R_m"]) > 0.01]
    for name, T in (("native", Tn), ("minute", Tm)):
        res["trades"][name]["portfolio"] = {k: v for k, v in H.stats(htc.portfolio(T), list(YEARS)).items()}
    (OUT / "bar_source_check.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=lambda v: round(v, 4) if isinstance(v, float) else str(v)))


if __name__ == "__main__":
    main()
