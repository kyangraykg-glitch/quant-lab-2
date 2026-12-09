"""Implementation conventions fixed before any outcome (A2 16.8). Constants come from config `a2.ema`.

Resolved here because the A2 Revision 2 text is not in the repository (each is a reproducible convention):
1. EMA: alpha = 2 / (n + 1), seeded with the first valid close after a restart; updated only on valid
   bars (bar coverage >= 50%: the existing low_coverage flag). An invalid bar carries the previous
   value and starts a 20-bar exclusion (excluded_primary). A missing exchange session (a session jump
   between consecutive bars of a timeframe) restarts the EMAs and the warm-up.
2. Warm-up: the first 100 valid bars after a (re)start are state "warmup".
3. Alignment (raw, always available after warm-up): loose bull = e5 > e9 and e5 > e20; loose bear =
   e20 > e5 and e20 > e9 (asymmetric, the owner's definition); strict bull e5 > e9 > e20; strict bear
   e20 > e9 > e5; mirrored loose (descriptive) bull = loose bull, bear = e5 < e9 and e5 < e20.
4. Triggers, defined per direction (not mirrored): bullish = e5 > e9 becomes true (the 5/9 cross);
   bearish = e20 > e5 becomes true (the 20 rises above the 5); for strict the same triggers are used.
   The raw-crossover timestamp is the close of the trigger bar.
5. Initial transition: from the trigger while not suppressed (warm-up, unavailable or consolidation)
   and inside the 5-bar transition window. It ends confirmed (alignment first appears within 5 bars
   of the trigger and then holds k more bars; the aligned bar is bar 0), canceled (the trigger
   condition reverses before confirmation) or expired (no alignment within 5 bars). If alignment
   holds on the trigger bar it is flagged immediate_alignment.
6. Confirmed alignment persists until alignment fails on 2 consecutive bars (hysteresis 2).
7. Weakening (inside confirmed alignment): the separation (bull e5 - e9; bear e20 - max(e5, e9)) is
   smaller than slope_lookback bars earlier on 2 consecutive bars; it ends when that fails on 2
   consecutive bars or alignment ends.
8. Established: at least 10 bars since the first aligned bar and the 20 EMA slope (change over 5 bars
   / ATR of the timeframe) beyond the flat band: above +band (bull), below -band (bear). Descriptive.
9. Consolidation: spread (max - min of the three EMAs) / ATR at or below its trailing 25th percentile,
   and at least 3 crossings of the 5 and 9 in the last 20 bars; entered at once, left after 2
   consecutive bars without the condition.
10. Percentiles (spread and |slope|): trailing window of 250 sessions of bars of that timeframe,
   prior bars only; until the window is full the classifier state is "unavailable" (raw alignment
   still reported). No shortened window, no backfill.
11. Precedence per bar: warmup, unavailable, consolidation, transition, weakening, established,
   aligned, unclassified. One primary label; the base alignment is stored beside it."""
from __future__ import annotations

BARS_PER_SESSION = {"4h": 2, "1h": 7, "15m": 26, "5m": 78}
STATES = ("warmup", "unavailable", "consolidation", "transition", "weakening", "established", "aligned",
          "unclassified")


def params(cfg) -> dict:
    return dict(cfg["a2.ema"])
