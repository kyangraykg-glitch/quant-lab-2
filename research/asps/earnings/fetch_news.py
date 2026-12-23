"""Amendment 8: headline-only Alpaca news for earnings-date identification. Never prints headlines or credentials.
  python fetch_news.py probe     N0: 3 symbol-months, counts only
  python fetch_news.py pull      N1: 40 symbols 2016-2021, per symbol-year files, budget 30,000 requests"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
CACHE = ASPS / "dev/data/cache/stocks/news"
LOG = HERE / "evidence/news_log.jsonl"
BUDGET = 30_000
URL = "https://data.alpaca.markets/v1beta1/news"


def log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    kw["utc"] = pd.Timestamp.utcnow().isoformat()
    with LOG.open("a") as f:
        f.write(json.dumps(kw, default=str) + "\n")


def session():
    import requests
    k, s = os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_API_SECRET", "")
    if not k or not s:
        raise RuntimeError("Alpaca keys missing")
    ss = requests.Session()
    ss.headers.update({"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
    return ss


def pages(ss, sym, start, end, counter):
    """All headline-only news items for one symbol and window (oldest first)."""
    items, token = [], None
    while True:
        p = {"symbols": sym, "start": start, "end": end, "limit": 50, "sort": "asc", "include_content": "false"}
        if token:
            p["page_token"] = token
        r = ss.get(URL, params=p, timeout=60)
        counter[0] += 1
        if r.status_code in (401, 402, 403):
            log(kind="fatal", status=r.status_code, symbol=sym)
            raise SystemExit(f"stopped: HTTP {r.status_code}")
        if r.status_code == 429:
            time.sleep(5)
            continue
        r.raise_for_status()
        j = r.json()
        for n in j.get("news", []):
            items.append({"id": n["id"], "created_at": n["created_at"], "headline": n.get("headline", ""),
                          "symbols": n.get("symbols", [])})
        token = j.get("next_page_token")
        if not token:
            return items
        if counter[0] >= BUDGET:
            raise SystemExit("budget reached")
        time.sleep(0.3)


def probe():
    ss, c = session(), [0]
    out = {}
    for sym, a, b in (("FB", "2016-01-01", "2016-01-31"), ("ORCL", "2016-03-01", "2016-03-31"), ("WMT", "2016-02-01", "2016-02-29")):
        it = pages(ss, sym, a + "T00:00:00Z", b + "T23:59:59Z", c)
        eps = sum("EPS" in x["headline"] for x in it)
        out[sym] = {"items": len(it), "eps_headlines": eps}
    out["requests"] = c[0]
    log(kind="probe", **out)
    print(json.dumps(out))


def pull():
    ss, c = session(), [0]
    syms = [x["symbol"] for x in json.loads((ASPS / "stocks/universe.json").read_text())["universe"]]
    CACHE.mkdir(parents=True, exist_ok=True)
    for sym in syms:
        for y in range(2016, 2022):
            p = CACHE / f"{sym}_{y}.json"
            if p.exists():
                continue
            it = pages(ss, sym, f"{y}-01-01T00:00:00Z", f"{y}-12-31T23:59:59Z", c)
            p.write_text(json.dumps(it))
            log(kind="pull", symbol=sym, year=y, items=len(it), requests_total=c[0])
    log(kind="pull_done", requests=c[0])
    print(json.dumps({"requests": c[0]}))


if __name__ == "__main__":
    {"probe": probe, "pull": pull}[sys.argv[1]]()
