"""Alpha Vantage EARNINGS for the 40-stock universe (amendment 8c). The key comes from ALPHAVANTAGE_API_KEY and is never
printed or logged. Free tier: at most 25 requests per UTC day; stops on any rate-limit or error message. Never overwrites.
  python fetch_av.py check   key present? (prints yes/no and length only)
  python fetch_av.py pull    fetch missing symbols, within today's budget"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
CACHE = ASPS / "dev/data/cache/stocks/earnings"
LOG = HERE / "evidence/av_log.jsonl"
QUERY_AS = {"FB": "META", "PCLN": "BKNG"}          # renamed issuers; AV indexes them under current tickers
DAILY = 25


def log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    kw["utc"] = pd.Timestamp.utcnow().isoformat()
    with LOG.open("a") as f:
        f.write(json.dumps(kw) + "\n")


def used_today():
    if not LOG.exists():
        return 0
    d = pd.Timestamp.utcnow().date().isoformat()
    return sum(1 for x in LOG.read_text().splitlines() if json.loads(x).get("kind") == "request" and json.loads(x)["utc"][:10] == d)


def check():
    k = os.environ.get("ALPHAVANTAGE_API_KEY", "")
    print(json.dumps({"present": bool(k), "length": len(k)}))


def pull():
    import requests
    key = os.environ.get("ALPHAVANTAGE_API_KEY", "")
    if not key:
        sys.exit("ALPHAVANTAGE_API_KEY not in this session's environment")
    syms = [x["symbol"] for x in json.loads((ASPS / "stocks/universe.json").read_text())["universe"]]
    CACHE.mkdir(parents=True, exist_ok=True)
    left = DAILY - used_today()
    got = []
    for sym in syms:
        p = CACHE / f"AV_{sym}.json"
        if p.exists():
            continue
        if left <= 0:
            break
        q = QUERY_AS.get(sym, sym)
        r = requests.get("https://www.alphavantage.co/query", params={"function": "EARNINGS", "symbol": q, "apikey": key}, timeout=60)
        left -= 1
        log(kind="request", symbol=sym, query=q, status=r.status_code)
        j = r.json() if r.ok else {}
        if not r.ok or "Information" in j or "Note" in j or "Error Message" in j:
            msg = next((k for k in ("Information", "Note", "Error Message") if k in j), f"http {r.status_code}")
            log(kind="stop", symbol=sym, reason=msg)
            if msg == "Error Message":          # unknown symbol (e.g. delisted): record as a coverage gap, continue
                p.write_text(json.dumps({"coverage_gap": True, "query": q}))
                continue
            break
        p.write_text(json.dumps(j))
        got.append(sym)
        time.sleep(13)                           # free tier also limits requests per minute
    missing = [s for s in syms if not (CACHE / f"AV_{s}.json").exists()]
    log(kind="pull_done", fetched=len(got), missing=len(missing))
    print(json.dumps({"fetched": got, "missing": missing}))


if __name__ == "__main__":
    {"check": check, "pull": pull}[sys.argv[1]]()
