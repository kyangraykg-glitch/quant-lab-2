"""Restored-bar integrity (no post-entry return): new checksums, which session the provider back-filled in 2021, completeness,
and agreement of 30m bars with the separately downloaded daily bars."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ("stocks", "htc", "data_expansion")]
import bars as B  # noqa: E402
import htcx  # noqa: E402

C = htcx.CACHE
files = sorted([*C.glob("bars30*/*.parquet"), *C.glob("daily_*.parquet"), *C.glob("*dev*.json")])
(HERE / "evidence/price_manifest_restored.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} {p.relative_to(C)}\n" for p in files))
diff = json.loads((HERE / "evidence/price_verify.json").read_text())["row_count_differences"]
sess = B.sessions()
exp = B.expected_slots(sess)
D = {a: pd.concat([pd.read_parquet(C / f"daily_{a}_dev.parquet").query("symbol != 'BABA'"), pd.read_parquet(C / f"daily_{a}_dev_BABA_noasof.parquet")]) for a in ("raw",)}["raw"]
D["date"] = pd.DatetimeIndex(pd.to_datetime(D["timestamp"], utc=True).dt.tz_convert(htcx.TZ).dt.date)
cand, short, hl, cl, sessions_n = {}, {}, [], [], 0
for s in sorted(D["symbol"].unique()):
    x, _ = htcx.sane(htcx.load30(s, 2016, 2021))
    r = B.rth30(x, sess)
    n = r.groupby("session").size()
    e = exp.reindex(n.index)
    if (n < e).any():
        short[s] = {str(k.date()): int(v) for k, v in (e - n)[n < e].items()}
    if f"{s}_2021" in diff:
        y = x[x.index.year == 2021]
        tot = y.groupby(y.index.date).size()
        cand[s] = set(map(str, tot.index[(tot - diff[f"{s}_2021"]).between(0, 14)]))
    g = r.groupby("session")
    m = pd.DataFrame({"h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last()}).join(D[D["symbol"] == s].set_index("date")[["high", "low", "close"]], how="inner")
    sessions_n += len(m)
    hl.append(pd.DataFrame({"sym": s, "v": np.maximum(m["h"] / m["high"] - 1, 1 - m["l"] / m["low"])}))
    cl.append(pd.DataFrame({"sym": s, "v": (m["c"] / m["close"] - 1).abs()}))
hl, cl = pd.concat(hl), pd.concat(cl)
out = dict(files=len(files), incomplete_sessions=short, sessions_compared=sessions_n,
           bar_range_outside_daily_over_10bp=int((hl["v"] > .001).sum()), close_diff_median=float(cl["v"].median()),
           close_diff_over_50bp=int((cl["v"] > .005).sum()), close_diff_max=float(cl["v"].max()),
           close_worst=[(a.sym, str(i.date()), round(a.v, 4)) for i, a in cl.nlargest(8, "v").iterrows()],
           backfill_candidate_dates_common_to_all=sorted(set.intersection(*cand.values())))
(HERE / "evidence/price_backfill_check.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
# which single 2021 session best explains the added rows: old rows left on it (total - added) should be small and alike across stocks
W = pd.DataFrame({k.split("_")[0]: (lambda y: y.groupby(y.index.date).size())((lambda x: x[x.index.year == 2021])(htcx.load30(k.split("_")[0], 2021, 2021))) - v
                  for k, v in diff.items() if k.endswith("_2021")})
W = W[(W >= 0).all(axis=1)]
q = pd.DataFrame({"min": W.min(axis=1), "max": W.max(axis=1), "sd": W.std(axis=1)}).sort_values("sd")
y21 = lambda f: f[f.index.year == 2021]["v"]  # noqa: E731
out["backfill_best_dates"] = [(str(i), int(a), int(b), round(c, 2)) for i, a, b, c in q.head(5).itertuples()]
out["in_2021"] = dict(range_outside_over_10bp=int((y21(hl) > .001).sum()), close_diff_over_50bp=int((y21(cl) > .005).sum()), close_diff_max=float(y21(cl).max()))
out["close_diff_over_50bp_in_march_2020"] = int((cl["v"][(cl.index >= "2020-03-01") & (cl.index < "2020-04-01")] > .005).sum())
(HERE / "evidence/price_backfill_check.json").write_text(json.dumps(out, indent=1))
print({k: out[k] for k in ("backfill_best_dates", "in_2021", "close_diff_over_50bp_in_march_2020")})
R = hl[hl["v"] > .001]
out["range_outside"] = dict(max=float(R["v"].max()), over_1pct=int((R["v"] > .01).sum()), by_date={str(k.date()): int(v) for k, v in R.groupby(level=0).size().nlargest(5).items()},
                            by_stock=R["sym"].value_counts().head(5).to_dict(), worst=[(a.sym, str(i.date()), round(a.v, 4)) for i, a in R.nlargest(6, "v").iterrows()])
(HERE / "evidence/price_backfill_check.json").write_text(json.dumps(out, indent=1))
print(out["range_outside"])
