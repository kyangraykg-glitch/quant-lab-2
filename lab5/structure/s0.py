"""S0, baseline: N-bar fractal pivot (N = 3); the last two pivots set the trend. Major on 1h,
internal on 15m inside the current major leg, context on 4h (Q39)."""
from .fractal import pivots


def detect(cfg, bars, p):
    return {"major": pivots(bars, cfg["bars.major_tf"], p["n_bars"]),
            "internal": pivots(bars, cfg["bars.internal_tf"], p["n_bars"]),
            "context": pivots(bars, cfg["bars.context_tf"], p["n_bars"])}
