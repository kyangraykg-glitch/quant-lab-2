# Revised B1 V2: frozen strategy specification

**Frozen:** 2026-12-13, before any Setup B decision or outcome and before any new historical result.

**Machine-readable record:** `spec.json`. Its sha256 is recorded in `spec.sha256` and checked by the runner.

**Rationale and source comparison:** `REVIEW.md`.

**Scope:** long only. SPY and QQQ, 2016–2021 development data. Existing reserved-session masks.

**Configurations:** exactly three, with no parameter sweeps.
- **A:** Setup A only.
- **B:** Setup B only.
- **C:** Setup A and Setup B combined.

Each is evaluated in a setup book (standalone opportunities) and a portfolio book (1 position per instrument, 2 in total).

## Shared execution foundation (frozen code, unchanged)

- **Decisions.** Decisions happen at completed-candle closes inside 09:45–15:30 ET, never on a session's last 15m bar, and never in a reserved or out-of-period session.
- **Order.** A capped marketable order arrives at the next minute open:
  - anchor = close + $0.02;
  - stop = I − 0.05 ATR15;
  - ρ = anchor − stop;
  - target = anchor + ρ (+1R);
  - cap = close + 0.25ρ.
  - The order is cancelled if open + $0.02 > cap. Otherwise it fills at open + $0.02.
- **Qualification rejects** when:
  - close − stop ≤ ATR15, or close − stop < max(0.4 ATR15, $0.20);
  - ρ > 2.5 ATR15;
  - a significant zone edge lies inside the planned 1R.
- **Exits:**
  - stop, or an adverse gap at the open;
  - target, conservatively filled: price must trade +$0.01 through it, and a gap through it fills at the target;
  - the first 15m close with bearish loose EMA alignment, exited at the next open after latency;
  - the scheduled exit 5 minutes before the third session's close.
- **Costs:** $0.02 base and $0.04 stressed round trip per share; $0.02 market-exit slippage.
- **Per opportunity:** one filled entry. Rearm needs T or I to move by more than 0.1 ATR15.
- **Per instrument:** one submission per 15 minutes.
- **Intent ordering:** by (time, family priority B before A, instrument, id).

## Setup A: immediate structural breakout

Setup A uses exactly the original B1 immediate-breakout intents from the frozen `model.confirmed()` (`fam` A, note `immediate`). These comprise:

- **Context:** 4H/1H qualification.
- **Levels:** significant zones and 1h trendlines.
- **Breakout:** a 15m close beyond the edge by 0.15 ATR15.
- **Break bar:** body ≥ 0.3 and close location > 0.5.
- **Confirmation bar:**
  - close location > 0.5;
  - close above T (the break-bar high);
  - EMA5 > EMA9;
  - (close − EMA20) ≥ 0.5 ATR15;
  - not in consolidation;
  - extension ≤ 0.5 ATR15.
- **Invalidation:** I = edge − 0.25 ATR15. The opportunity is invalidated by a close back through the edge by 0.15 ATR15.
- **Window:** 16 bars.

The thresholds verified against the source are listed in `REVIEW.md` §1.

## Setup B: redesigned bullish continuation

1. **Context at every decision:**
   - 1H structure bullish;
   - 1H EMA alignment not bearish;
   - 4H structure not bearish.
   - No fresh breakout, retest or EMA crossover is required.
2. **Impulse:**
   - a confirmed 15m fractal high P0 at bar i0 that is the highest high of the last 26 bars;
   - it rises above the latest 15m swing high confirmed when the impulse began (the origin is the lowest low of those 26 bars);
   - 1H bullish and not EMA-bearish at confirmation.
   - The impulse size is recorded, not required.
3. **Correction:**
   - the decline after P0;
   - its extreme cl is measured on completed 5m bars;
   - no depth limits.
   - The opportunity is invalidated if a completed 5m low reaches the impulse-origin low or the last 1H swing low, or if the 1H structure stops being bullish.
   - It completes on a 15m close above P0, or when superseded by a newer identified leg.
   - It expires after bar i0 + 30.
4. **5m entry:**
   - The reference is the latest confirmed 5m fractal high inside the correction (after the P0 bar, before the correction extreme, below P0) whose height above the correction extreme is ≥ 0.5 ATR15.
   - Trigger: the first completed 5m close above that reference (the previous 5m close at or below it), with extension ≤ 0.5 ATR15.
   - EMA, rejection and candle measures are recorded only.
5. **Risk:**
   - I = the correction extreme at decision time;
   - stop = I − 0.05 ATR15, never widened;
   - frozen qualification as above;
   - also rejected if the previous impulse high P0 lies inside the planned 1R.
6. **Management:** identical to Setup A (frozen B1). No break-even or trailing.

## Combined configuration

Intents from both setups share one replay. It applies the frozen ordering and the 15-minute per-instrument submission window across pathways, plus first-come capacity in the portfolio book.

## Assessment (fixed before results; no promotion)

1. **Per-configuration gates** (portfolio, stressed):
   - ≥ 100 trades, and ≥ 25 per ETF;
   - positive SPY, QQQ and pooled expectancy;
   - PF ≥ 1.20;
   - ≥ 4 of 6 positive years;
   - week-block 95% CI lower bound > 0.
2. **Incremental value of continuation.** Δ = net R(C portfolio) − net R(A portfolio), with a week-block bootstrap CI:
   - **demonstrated:** Δ > 0 and the lower bound > 0;
   - **positive, not demonstrated:** Δ > 0 and the lower bound ≤ 0;
   - **not positive:** Δ ≤ 0.
3. **Breakout degradation.** It is material if the breakout pathway's stressed net R in C falls below A's by more than max(2 R, 25% of |A|), or if its fills fall below 90% of A's.

More trades alone never favour configuration C.
