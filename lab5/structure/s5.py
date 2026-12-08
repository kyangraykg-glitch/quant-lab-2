"""S5: nested structure. Major = N = 3 fractal pivots on the pair's higher timeframe, internal = on
its lower timeframe inside the current major leg (Q41). Default pair 1h/15m. Context: the same
fractal on the context timeframe. At its default, S5 computes the same swings as S0 (Q54)."""
from .fractal import pivots


def detect(cfg, bars, p):
    major_tf, internal_tf = p["pair"].split("/")
    return {"major": pivots(bars, major_tf, p["pivot_n_bars"]),
            "internal": pivots(bars, internal_tf, p["pivot_n_bars"]),
            "context": pivots(bars, cfg["bars.context_tf"], p["pivot_n_bars"])}
