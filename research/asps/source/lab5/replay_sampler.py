"""Replay sampler (docs/lab5_replay_protocol.md, frozen and hashed before this runs). Strata use only
the daily bars up to the close before each candidate start. Draws come from one seed split into
streams (official, reserve, practice, held-out split). Episode files are anonymized: relative
session numbers, ET minute of day, prices rescaled so the last close before the episode is 100,
no symbol, date, weekday or volume. Nothing after 2024-12-31 16:00 ET is read."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from lab2.indicators import atr as wilder_atr

from . import config as c5
from . import replay_exclusion as rx

TFS = ("5m", "15m", "1h", "4h")


class SamplerStop(RuntimeError):
    pass


def check_protocol(cfg) -> str:
    path = c5.ROOT / cfg["replay.protocol"]
    want = (c5.ROOT / cfg["replay.protocol_hash"]).read_text().split()[0]
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want:
        raise SamplerStop("The replay protocol does not match its frozen hash; the sampler refuses to run.")
    return got


def daily(minutes: pd.DataFrame) -> pd.DataFrame:
    g = minutes.groupby("session")
    d = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last()})
    d.index = pd.DatetimeIndex(d.index)
    return d


def strata_table(cfg, d: pd.DataFrame) -> pd.DataFrame:
    """One row per session i: the stratum of an episode starting at i, from sessions before i only."""
    p = cfg["replay.strata"]
    n = p["lookback_sessions"]
    c = d["close"].to_numpy(float)
    a = wilder_atr(d, p["daily_atr_length"])
    vol = a / c
    rows = []
    for i in range(len(d)):
        j = i - 1                                         # the close before the start
        if j - n < 0 or np.isnan(a[j]):
            rows.append((None, np.nan, np.nan, np.nan, np.nan))
            continue
        w = c[j - n:j + 1]                                # 21 closes, 20 changes (Q68)
        path = np.abs(np.diff(w)).sum()
        er = abs(w[-1] - w[0]) / path if path > 0 else 0.0
        ret_atr = abs(w[-1] - w[0]) / a[j]
        hist = vol[max(0, j - p["vol_trailing_sessions"] + 1):j + 1]
        hist = hist[~np.isnan(hist)]
        if len(hist) < p["vol_min_history"]:
            rows.append((None, er, ret_atr, vol[j], np.nan))
            continue
        pct = (hist <= vol[j]).mean()
        if pct >= p["vol_top_quantile"]:
            s = "high_volatility"
        elif er >= p["er_trending_min"] and ret_atr >= p["trend_return_atr_min"]:
            s = "trending"
        elif er <= p["er_ranging_max"]:
            s = "ranging"
        else:
            s = "ambiguous"
        rows.append((s, er, ret_atr, vol[j], pct))
    return pd.DataFrame(rows, index=d.index, columns=["stratum", "er", "ret_atr", "vol", "vol_pct"])


def candidates(cfg, sessions: pd.DatetimeIndex, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Eligible starts: within the pool, 31 earlier sessions, the three episode sessions present."""
    k = cfg["replay.episode_sessions"]
    look = cfg["replay.lookback_sessions"]
    lo, hi = pd.Timestamp(cfg["replay.pool_start"]), pd.Timestamp(cfg["replay.pool_end"])
    pos = {s: i for i, s in enumerate(sessions)}
    out = []
    for sym, tab in tables.items():
        have = set(tab.index)
        for i, s in enumerate(sessions):
            if i < look or i + k - 1 >= len(sessions) or s < lo or sessions[i + k - 1] > hi:
                continue
            if not all(sessions[i + q] in have for q in range(k)) or s not in have:
                continue
            st = tab.at[s, "stratum"]
            if st is None:
                continue
            out.append((sym, i, str(s.date()), st))
    del pos
    return pd.DataFrame(out, columns=["symbol", "pos", "start", "stratum"])


def _free(pos: int, taken: list[int], k: int, gap: int) -> bool:
    return all(pos - (t + k - 1) - 1 >= gap or t - (pos + k - 1) - 1 >= gap for t in taken)


def draw(cfg, cands: pd.DataFrame) -> dict:
    k, gap = cfg["replay.episode_sessions"], cfg["replay.min_gap_sessions"]
    order = cfg["replay.strata.order"]
    syms = cfg["replay.symbols"]
    streams = np.random.SeedSequence(cfg["replay.seed"]).spawn(4)
    ix = cfg["replay.seed_streams"]
    rng = {name: np.random.default_rng(streams[i]) for name, i in ix.items()}
    taken: list[int] = []
    log, slot = [], 0

    def one(stream, stratum):
        nonlocal slot
        pref = syms[slot % len(syms)]
        slot += 1
        for sym in (pref, *[s for s in syms if s != pref]):
            pool = cands[(cands["symbol"] == sym) & ((cands["stratum"] == stratum) if stratum else True)]
            pool = pool[[_free(int(p), taken, k, gap) for p in pool["pos"]]]
            if len(pool):
                r = pool.iloc[int(rng[stream].integers(len(pool)))]
                taken.append(int(r["pos"]))
                log.append({"stream": stream, "stratum": r["stratum"], "symbol_fallback": sym != pref})
                return {"symbol": sym, "pos": int(r["pos"]), "stratum": r["stratum"]}
        raise SamplerStop(f"no eligible start left for stream {stream}, stratum {stratum}")

    official = [one("official", s) for s in order for _ in range(cfg["replay.official_per_stratum"])]
    n_res = cfg["replay.reserve_episodes"]
    reserve = [one("reserve", order[q % len(order)]) for q in range(n_res)]
    practice = [one("practice", None) for _ in range(cfg["replay.practice_episodes"])]
    # anonymized ids: official ids in a shuffled order so an id reveals nothing
    perm = rng["official"].permutation(len(official))
    for n, q in enumerate(perm):
        official[q]["id"] = f"R{n + 1:02d}"
    for n, e in enumerate(reserve):
        e["id"] = f"X{n + 1:02d}"
    for n, e in enumerate(practice):
        e["id"] = f"P{n + 1}"
    # held-out split: within each stratum, 3 / 2 alternately (Q70)
    split = {}
    for si, s in enumerate(order):
        eps = [e for e in official if e["stratum"] == s]
        eps = [eps[q] for q in rng["holdout_split"].permutation(len(eps))]
        n_fit = (len(eps) + 1) // 2 if si % 2 == 0 else len(eps) // 2
        for q, e in enumerate(eps):
            split[e["id"]] = "fit" if q < n_fit else "held_out"
    return {"official": official, "reserve": reserve, "practice": practice, "split": split, "log": log}


def with_sessions(ep: dict, sessions: pd.DatetimeIndex, k: int) -> dict:
    return {**ep, "first_session": str(sessions[ep["pos"]].date()),
            "last_session": str(sessions[ep["pos"] + k - 1].date())}


def _frame(b: pd.DataFrame, sess_no: dict, scale: float) -> dict:
    st = b.index
    en = pd.DatetimeIndex(b["end"])
    return {"s": [int(sess_no[pd.Timestamp(x)]) for x in b["session"]],
            "t": (st.hour * 60 + st.minute).astype(int).tolist(),
            "e": (en.hour * 60 + en.minute).astype(int).tolist(),
            **{k[0]: np.round(b[k].to_numpy(float) * scale, 4).tolist() for k in ("open", "high", "low", "close")}}


def episode_file(cfg, ep: dict, bars: dict, sessions: pd.DatetimeIndex, kind: str) -> dict:
    """Anonymized episode data. History sessions are numbered -31..-1, episode sessions 1..3."""
    k, look = cfg["replay.episode_sessions"], cfg["replay.lookback_sessions"]
    i = ep["pos"]
    hist = list(sessions[i - look:i])
    epi = list(sessions[i:i + k])
    sess_no = {s: n - look for n, s in enumerate(hist)} | {s: n + 1 for n, s in enumerate(epi)}
    m1 = bars["1m"]
    last_close = float(m1[m1["session"] == hist[-1]]["close"].iloc[-1])
    scale = cfg["replay.scale_to"] / last_close
    out = {"schema": "lab5-replay-episode-1", "id": ep["id"], "kind": kind, "scale": scale,
           "price_note": "rescaled: real price = price / scale", "sessions": [], "bars": {}}
    keep = set(hist) | set(epi)
    for s in hist + epi:
        day = m1[m1["session"] == s]
        last = day.index[-1] + pd.Timedelta(minutes=1)
        out["sessions"].append({"n": sess_no[s], "open": int(day.index[0].hour * 60 + day.index[0].minute),
                                "close": int(last.hour * 60 + last.minute)})
    for tf in TFS:
        b = bars[tf]
        b = b[b["session"].isin(keep)]
        out["bars"][tf] = _frame(b, sess_no, scale)
    e1 = m1[m1["session"].isin(set(epi))]
    out["m1"] = {"s": [int(sess_no[pd.Timestamp(x)]) for x in e1["session"]],
                 "t": (e1.index.hour * 60 + e1.index.minute).astype(int).tolist(),
                 **{k[0]: np.round(e1[k].to_numpy(float) * scale, 4).tolist() for k in ("open", "high", "low", "close")}}
    for tf, need in cfg["replay.min_history_bars"].items():
        n_hist = sum(1 for s in out["bars"][tf]["s"] if s < 0)
        if n_hist < need:
            raise SamplerStop(f"episode {ep['id']}: only {n_hist} history bars on {tf}, need {need}")
    return out


def sha_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fractions(cfg, drawn: dict, sessions: pd.DatetimeIndex) -> dict:
    buf = cfg["replay_exclusion.buffer_sessions"]
    frac = rx.excluded_fraction(drawn, sessions, buf)
    look = cfg["replay.lookback_sessions"]
    widened = {g: [{**e, "first_session": str(sessions[max(0, e["pos"] - look)].date())} for e in drawn[g]]
               for g in ("official", "reserve", "practice")}
    return {"excluded_fraction": frac, "excluded_fraction_if_history_reserved":
            rx.excluded_fraction(widened, sessions, buf)}
