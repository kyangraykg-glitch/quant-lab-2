# H1 bullish structural range fade: stopped at the feasibility check

**H1 was not run.** The outcome-blind feasibility check (§6 of the directive, frozen in 2f96ece) finds **1** qualifying
opportunity in 2016–2021: SPY, 2016. That is against the required ≥ 100 portfolio-eligible opportunities and ≥ 25 per ETF.

As registered:
- No H1 trade was simulated. The prefix check, which would simulate H1 outcomes on a sub-period, was not run.
- No definition was loosened.
- Neither the 2022–2024 reference run nor the GLD/TLT/IWM/XLE confirmation run took place, and no confirmation data was downloaded.

**H1 therefore does not meet the win-rate goal, the expectancy goal or any other gate. None of them could be evaluated.**

## What was verified before stopping
- `verify_h1.py`: `replay_generic` with the frozen intents, plan and exit injected reproduces the corrected control exactly. That covers the setup book (217 trades) and the portfolio (201 trades), both trades and order states.
- Context verdicts recomputed on truncated frames agree for all 472 triggered signals.
- Unit tests `test_h1.py`: 5/5. The full repository suite passes (259).

## Attrition (decision-time data only)

| Stage | Signal rows | Opportunities |
|---|---|---|
| Bullish family-C rejection opportunities, eligible sessions | – | 2,844 |
| Completed 15m triggers (close > T, EMA5 > EMA9, ≤ 0.5 ATR beyond T) | 472 | 362 |
| Router state = range | 49 | 39 |
| 4H not strongly bearish | 49 | 39 |
| Active 1H range | 49 | 39 |
| **Support zone at the range's lower boundary** | **2** | **2** |
| Close inside the range | 2 | 2 |
| Decision window and final-60-minute rule | 2 | 2 |
| Plan qualifies (floor, cap, cost < 10%, target ≥ 0.5R) | 1 | 1 (the other failed the 2.5 ATR cap) |

Router states of the 472 triggers: trend 233, transition 190, range 49.

The binding constraint is location:
- In the range state, family-C rejection zones sit mid-range. Their median position is 0.50 of the range height (IQR 0.39–0.62).
- The latest confirmed 1H swing low is a median 4.4 ATR *below* the zone. It lies below in 46 of 49 cases and above in 1.

So the inherited rejection detector fires on interior zones, and the range's lower boundary is rarely a zone where a rejection is detected.
I checked these distributions to rule out an implementation error. They are reported only as context and were not used to change anything.

Bearish mirror (recognition only): 322 triggers, of which 9 rows and 8 opportunities pass the mirrored context.

## Status
- The breakout/retest/continuation line is closed. Prior implementations and evidence are unchanged.
- H1 is closed as infeasible on the development data. No other hypothesis was started.

Evidence:
- `evidence/feasibility/feasibility.json`
- `evidence/feasibility/signals.csv.gz` (decision-time fields only)
- `evidence/verify.log`
