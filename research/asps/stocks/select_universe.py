"""Frozen selection rule (UNIVERSE_SPEC.md §2, amendment 7a pool). Reads cached January-2016 daily bars; prints
symbols, names and ranks only (no prices). Writes universe_candidates.json (top 60 by rank, for the type check)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "dev/data/cache/stocks"
N = 40
EXAMINED = {"AAPL", "NVDA", "TSLA", "PLTR"}
BAD = ["ETF", "ETN", "FUND", "TRUST", "ISHARES", "SPDR", "PROSHARES", "DIREXION", "VANGUARD", "INVESCO", "POWERSHARES",
       "WISDOMTREE", "VELOCITYSHARES", "IPATH", "SELECT SECTOR", "INDEX", "ULTRA", "2X", "3X", "NOTES", "PREFERRED",
       "DEPOSITARY SHARES REPRESENTING", "WARRANT", "UNIT", "RIGHT"]


# Instrument-type corrections by January-2016 identity (asset-list names are current; tickers can be reused).
# Checked for every name-excluded or unnamed symbol above the rank-40 cut-off (evidence/universe_type_check.json).
TYPE_FIX = {"FB": ("include", "Facebook, Inc. Class A common (ticker now reused by an ETF)"),
            "PCLN": ("include", "The Priceline Group Inc. common (renamed Booking Holdings/BKNG 2018; ticker now reused by an ETF)"),
            "XIV": ("exclude", "VelocityShares Daily Inverse VIX Short-Term ETN (unnamed in the asset list; an ETN, not a stock)")}


def bad_name(n):
    u = n.upper()
    return any(re.search(r"(?<![A-Z0-9])" + re.escape(b) + r"(?![A-Z0-9])", u) for b in BAD)


def names():
    a = json.loads((CACHE / "assets.json").read_text())
    m = {x["symbol"]: x.get("name") or "" for x in a["inactive"]}
    m.update({x["symbol"]: x.get("name") or "" for x in a["active"]})
    return m


def rank():
    D = pd.concat([pd.read_parquet(p) for p in sorted((CACHE / "sel").glob("b*.parquet")) + sorted((CACHE / "sel5").glob("b*.parquet"))
                   if len(pd.read_parquet(p))], ignore_index=True)        # sel5: amendment 7b five-letter symbols
    g = D.groupby("symbol")
    S = pd.DataFrame({"sessions": g.size(), "med_close": g["close"].median(),
                      "med_dv": (D["volume"] * D["vwap"]).groupby(D["symbol"]).median()})
    nm = names()
    S["name"] = [nm.get(s, "") for s in S.index]
    steps = {"with_bars": len(S)}
    S = S[S["sessions"] >= 15]; steps["sessions_ge_15"] = len(S)
    S = S[S["med_close"] >= 10]; steps["median_close_ge_10"] = len(S)
    fix_in = S.index.isin([k for k, v in TYPE_FIX.items() if v[0] == "include"])
    fix_out = S.index.isin([k for k, v in TYPE_FIX.items() if v[0] == "exclude"])
    S = S[(~S["name"].map(bad_name) | fix_in) & ~fix_out]; steps["type_by_name_with_corrections"] = len(S)
    S = S[~S.index.isin(EXAMINED)]; steps["not_examined"] = len(S)
    S = S.sort_values("med_dv", ascending=False)
    stem = S["name"].map(lambda n: " ".join(n.upper().replace(",", " ").split()[:2]) if n else None)
    S = S[~(stem.notna() & stem.duplicated())]; steps["one_class_per_issuer"] = len(S)
    S["rank"] = range(1, len(S) + 1)
    return S, steps


if __name__ == "__main__":
    S, steps = rank()
    top = S.head(60)
    uni = [{"rank": int(r), "symbol": s, "asset_name_current": n} for s, r, n in zip(S.index[:N], S["rank"][:N], S["name"][:N])]
    (HERE / "universe.json").write_text(json.dumps({"rule": "UNIVERSE_SPEC.md section 2 with amendment 7a pool; January 2016 data only",
                                                     "type_corrections": TYPE_FIX, "steps": steps, "universe": uni}, indent=1))
    out = {"steps": steps, "candidates": [{"rank": int(r), "symbol": s, "name": n} for s, r, n in zip(top.index, top["rank"], top["name"])]}
    (HERE / "evidence").mkdir(exist_ok=True)
    (HERE / "evidence/universe_candidates.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(steps))
    for c in out["candidates"]:
        print(c["rank"], c["symbol"], c["name"][:60])
