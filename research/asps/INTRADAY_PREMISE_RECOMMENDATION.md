# Complementary intraday strategy for SPY/QQQ: premise recommendation (revision 1, NOT APPROVED 2026-12-20; superseded by INTRADAY_PREMISE_RECOMMENDATION_R2.md)

This document recommends a premise only. Nothing was evaluated, no data was accessed and no rules are frozen.

## What existing findings rule out

1. **Intraday price-structure entries have shown no edge after costs.** This covers:
   - pullback continuation (Lab 2; Strategy V1 setup A at −0.23 to −0.58R);
   - trend-line bounces;
   - BOS/CHoCH;
   - level touches;
   - breakouts and breakout-retests (Labs 3/3b/4, V1);
   - B1 15m/5m breakouts, including D5 at −0.086R per trade stressed.
2. **Price features add nothing to the trailing-return baseline at 60-minute or session-close horizons.** Lab 6 measured ΔIC ≤ 0.009, with every interval including 0.
3. **Where our long strategies made money, it came overnight.**
   - HTC V30: overnight +0.20R against intraday +0.01R per trade (all instruments); for SPY/QQQ under management A, overnight +0.53R against intraday +0.14R.
   - Protocol R: overnight +17.5R against intraday −8.4R.

   A flat-by-close strategy cannot rely on the drift that carried those results.
4. **Shorts in trend-pattern setups lost consistently,** at −0.18 to −0.37R per trade.

The conclusion is that a complementary intraday strategy should not be another chart-pattern entry. It needs a premise based on a documented intraday flow mechanism, unrelated to the structures already tested.

## Recommended premise: intraday momentum into the close (first half-hour → last half-hour)

**Premise.** The return from the prior close to 10:00 ET predicts the direction of the final half-hour (15:30–16:00).

**Evidence base.** This is documented for SPY in the academic literature on market intraday momentum (Gao, Han, Li and Zhou, 2018). The mechanisms put forward are:
- dealer and option-gamma hedging into the close;
- leveraged-ETF rebalancing;
- late-informed trading.

**Why it is the strongest practical choice:**
- **Not yet tested here.** Lab 6 pooled every 15m close of the day, with time of day and trailing returns only as baseline controls. It never tested this specific 10:00 → 15:30 rule, and no other lab conditioned on it.
- **Mechanical and objective.** One decision a day, with no subjective structure.
- **Adds frequency.** About 250 decision days a year per instrument, against HTC's 7 trades a year.
- **Complements HTC.** It is flat overnight and limited to the last 30 minutes, so it carries none of HTC's gap risk. Its timing is largely independent of HTC trades.
- **Needs no new data.** Existing local SPY/QQQ 1-minute 2016–2021 development data is sufficient.

## Proposed construction (to be frozen only on approval)

| Element | Rule |
|---|---|
| Signal | r1 = 10:00 price ÷ prior regular close − 1 |
| Direction | long if r1 > 0, short if r1 < 0; long and short reported separately |
| Entry | 15:30 bar open + slippage (last 30m bar before an early close) |
| Protective stop | entry ∓ 1.0 × 30m ATR(14); this defines 1R |
| Exit | stop, or the close of the last regular bar (market-on-close) |
| Exclusions | the sealed replay-reserved sessions, recorded discontinuities, and days with missing 10:00 or 15:30 bars |
| Costs | frozen contract: 0.04 round trip stressed, plus 0.02 slippage |
| Variant | none, or at most one, decided before freezing |
| Controls | random-direction trades and always-long trades in the same 15:30–16:00 window, plus matched-day controls |

## Expectations, stated before any outcome

- **Win rate:** if the effect exists, near 52–56%. That is below the 65–75% preference.
- **Per trade:** the edge is small. Profit factor 1.75 and +0.30R per trade are **unlikely** with a 30-minute hold and a symmetric stop. The strategy's contribution would show up as annual net R and smoother equity combined with HTC, not as per-trade quality.
- **Cost sensitivity:** high. The last-half-hour move is small relative to the 0.04 cost, so stressed costs will decide the result.
- **Decay:** the effect has reportedly weakened since publication. 2016–2021 development and the 2022–2024 reference period would test whether it persists.

## Owner decisions needed

1. Approve this premise for specification, or reject it.
2. Choose how to judge an intraday complement:
   - against the per-trade objectives (PF ≥ 1.75, ≥ +0.30R), which it will most likely fail by design; or
   - against portfolio-level criteria: positive stressed net R in most years, control excess, and correlation with HTC.

   This must be fixed before any outcome is computed.
3. **Shorts.** The premise is symmetric. Our short failures came from pattern setups fighting upward drift, which does not apply here, but the owner may prefer long-only.

**Alternatives considered and not recommended:**
- **Opening-range breakout:** a close relative of the failed B1 breakouts.
- **VWAP or level mean reversion:** level touches failed in Labs 1 and 5.
- **EMA-momentum intraday continuation:** V1 setup A failed, and the EMA lead/lag result (Lab 5 A09) is not tradable.
