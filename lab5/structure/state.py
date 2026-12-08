"""Trend readings, protected levels and BOS / CHoCH markers (docs/rules_lab5.md sections 2 and 4).

trend() is a pure function of an alternated swing list known at t. timeline() walks the 15m closes
in order; at each close it uses only the major swings confirmed by then (c <= close) and that
close's ATR15, so every row is what was knowable at that close (Q57):
- a major level breaks once: upward at the first 15m close >= level + buffer x ATR15, downward at
  the first close <= level - buffer x ATR15;
- BOS up: in a bullish state, the break upward of the last known major high; the protected low
  becomes the last known major low whose extreme is before the BOS bar (Q8). BOS down mirrors it;
- CHoCH down: in a bullish state, the break downward of the protected low (CHoCH up mirrors it);
- the protected level is cleared when it is broken or when the state is no longer the one it was
  set in. Before the first BOS in a state there is no protected level.
No forward price is read: the walk stops at the last close at or before the cut."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.config import ns

READINGS = ("last_two_pivots", "last_three_pivots", "dominant_leg")


def _monotone(x: np.ndarray, n: int) -> int:
    if len(x) < n:
        return 0
    d = np.diff(x[-n:])
    return 1 if (d > 0).all() else (-1 if (d < 0).all() else 0)


TAIL = 8   # the readings need at most the last three highs and lows (six alternating swings)


def trend(sw: pd.DataFrame, reading: str) -> str:
    """'bullish', 'bearish' or 'neutral' from an alternated swing list (rules section 4, Q7, Q42)."""
    return trend_arrays(sw["type"].to_numpy()[-TAIL:], sw["price"].to_numpy(float)[-TAIL:], reading)


def trend_arrays(typ: np.ndarray, price: np.ndarray, reading: str) -> str:
    if reading in ("last_two_pivots", "last_three_pivots"):
        n = 2 if reading == "last_two_pivots" else 3
        hs, ls = _monotone(price[typ == 1], n), _monotone(price[typ == -1], n)
        return "bullish" if hs == ls == 1 else ("bearish" if hs == ls == -1 else "neutral")
    if reading == "dominant_leg":
        up = dn = None
        for k in range(len(typ) - 1, 0, -1):
            size = abs(price[k] - price[k - 1])
            if typ[k] == 1 and typ[k - 1] == -1 and up is None:
                up = size
            if typ[k] == -1 and typ[k - 1] == 1 and dn is None:
                dn = size
            if up is not None and dn is not None:
                break
        if up is None or dn is None or up == dn:
            return "neutral"
        return "bullish" if up > dn else "bearish"
    raise ValueError(f"unknown trend reading {reading}")


def timeline(raw_major: pd.DataFrame, bars15: pd.DataFrame, buffer_atr: float, reading: str,
             upto_ns: int | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """One row per 15m close up to upto_ns: state, protected level (type, price, raw id) and the
    break events, each from what was known at that close."""
    end = ns(bars15["end"])
    start = ns(bars15.index)
    close = bars15["close"].to_numpy(float)
    atr = bars15["atr"].to_numpy(float)
    last = len(end) if upto_ns is None else int(np.searchsorted(end, upto_ns, side="right"))
    c = raw_major["c"].to_numpy()
    typ = raw_major["type"].to_numpy()
    price = raw_major["price"].to_numpy(float)
    e = raw_major["e"].to_numpy()
    alt: list[int] = []                       # raw ids of the alternated list, built incrementally
    broken: set[int] = set()
    state, prot = "neutral", None             # prot = (type, price, raw id)
    rows, events = [], []
    p = 0
    last_h = last_l = None
    for j in range(last):
        changed = False
        while p < len(c) and c[p] <= end[j]:
            if alt and typ[alt[-1]] == typ[p]:
                q = alt[-1]
                if (price[p] > price[q]) if typ[p] == 1 else (price[p] < price[q]):
                    alt[-1] = p
                    changed = True
            else:
                alt.append(p)
                changed = True
            p += 1
        if changed:
            tail = alt[-TAIL:]
            state = trend_arrays(typ[tail], price[tail], reading)
            last_h = next((k for k in reversed(tail) if typ[k] == 1), None)
            last_l = next((k for k in reversed(tail) if typ[k] == -1), None)
        if prot is not None and ((prot[0] == -1 and state != "bullish") or (prot[0] == 1 and state != "bearish")):
            prot = None
        a = atr[j]
        if not np.isnan(a):
            buf = buffer_atr * a
            if prot is not None and prot[2] not in broken:
                if prot[0] == -1 and close[j] <= prot[1] - buf:
                    broken.add(prot[2])
                    events.append({"end": int(end[j]), "kind": "CHoCH", "dir": -1, "level": prot[1], "id": prot[2]})
                    prot = None
                elif prot[0] == 1 and close[j] >= prot[1] + buf:
                    broken.add(prot[2])
                    events.append({"end": int(end[j]), "kind": "CHoCH", "dir": 1, "level": prot[1], "id": prot[2]})
                    prot = None
            if last_h is not None and last_h not in broken and close[j] >= price[last_h] + buf:
                broken.add(last_h)
                if state == "bullish":
                    events.append({"end": int(end[j]), "kind": "BOS", "dir": 1, "level": price[last_h], "id": last_h})
                    k = next((k for k in reversed(alt) if typ[k] == -1 and e[k] < start[j]), None)
                    prot = (-1, price[k], k) if k is not None else None
            if last_l is not None and last_l not in broken and close[j] <= price[last_l] - buf:
                broken.add(last_l)
                if state == "bearish":
                    events.append({"end": int(end[j]), "kind": "BOS", "dir": -1, "level": price[last_l], "id": last_l})
                    k = next((k for k in reversed(alt) if typ[k] == 1 and e[k] < start[j]), None)
                    prot = (1, price[k], k) if k is not None else None
        rows.append((int(end[j]), state, *(prot if prot is not None else (0, np.nan, -1))))
    tl = pd.DataFrame(rows, columns=["end", "state", "prot_type", "prot_price", "prot_id"])
    return tl, events


def at(tl: pd.DataFrame, t_ns: int) -> dict:
    """The timeline row of the last 15m close at or before t."""
    k = int(np.searchsorted(tl["end"].to_numpy(), t_ns, side="right")) - 1
    if k < 0:
        return {"state": "neutral", "prot_type": 0, "prot_price": float("nan"), "prot_id": -1}
    r = tl.iloc[k]
    return {"state": r["state"], "prot_type": int(r["prot_type"]), "prot_price": float(r["prot_price"]),
            "prot_id": int(r["prot_id"])}
