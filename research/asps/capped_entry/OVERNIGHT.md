# Overnight decomposition of capped-portfolio gross R (analysis of existing evidence only)

This is an owner-directed follow-up from 2026-12-09.
- No new configuration was run.
- Inputs: the existing `capped_entry_025R` trades (`evidence/run`) and the 2016–2021 RTH minute bars.
- Script: `overnight.py`. Output: `evidence/overnight/`.

**Owner decision: P1 and P2 are not run.** P1 is confounded with calendar regime. Planned risk below $0.80 covers 93.9% of the
2016 and 100% of the 2017 capped portfolio trades, the two worst years. On this data it cannot be told apart from a date filter.

## Method
- **Overnight component, per trade:** Σ (09:30 open − prior 15:59 close)/ρ over every session open inside the holding, from the bar after the fill to the exit bar.
  - On a `target_gap_capped` exit, the realized price at that open is the target, not the full print.
  - `stop_gap` exits take the full open.
  - Exit slippage ($0.02 on market or stop exits) is a separate bucket.
  - In-session = gross − overnight − slippage. The identity is exact for every trade.
- **Matched baseline (simple long drift):** every overnight the trades held is replaced by random long overnights of the same ETF, the same year and the same gap type (one night versus a weekend or holiday). Each is scaled by the trade's own ρ.
  - 10,000 draws give the null for total overnight R.
  - Expected drift = Σ stratum-mean gap / ρ.
  - The confidence interval of the excess resamples entry weeks.
- The data is split-adjusted but not dividend-adjusted. Ex-dividend gaps sit in both the trades and the baseline.
- Pool: 1,510 overnights per ETF. The mean gap is SPY +$0.127 (+4.0 bp) and QQQ +$0.128 (+5.8 bp).

## Result: capped portfolio, 338 trades (gross, before the stressed $0.04 round trip)

| Component | R |
|---|---|
| Gross | **+4.69** |
| In-session movement | +7.84 |
| Overnight gaps (realized) | +2.63 over 115 overnights in 112 trades (+0.023 R per night) |
| Exit slippage | −5.77 |
| Matched long-drift expectation for the same overnights | +19.01 (+0.165 R per night) |
| **Overnight excess over drift** | **−16.38**, week-block 95% CI [−42.39, +7.20] |
| Random-overnight null | mean +19.21, 5–95% [−28.3, +64.2]; P(null ≥ actual) = 0.73 |

**The overnight component does not exceed simple overnight drift.** Point estimate: it captured about 14% of the drift that random long overnights would have earned. The difference is not statistically distinguishable from drift in either direction.

Where it goes:

| Exit | Overnight R | Excess over drift |
|---|---|---|
| Stop gap | −34.65 | −38.21 |
| Target gap capped | +36.85 | +30.37 |
| Other exits | ≈ +0.4 combined | – |

- The fixed 1R bracket truncates favorable gaps at the target but takes adverse gaps in full beyond the stop. Holding overnight under this bracket is therefore structurally short the gap tails relative to plain drift.
- Raw (untruncated) gap movement, reported in `REPORT.md` §2 as +56.15 R, is not realized P&L. The realized overnight contribution is +2.63 R.

By year (overnight R vs drift):

| Year | Overnight R | Drift |
|---|---|---|
| 2016 | −6.87 | +0.40 |
| 2017 | −3.00 | +2.66 |
| 2018 | +5.62 | +2.40 |
| 2019 | +3.68 | +1.46 |
| 2020 | +5.38 | +5.94 |
| 2021 | −2.18 | +6.16 |

By ETF:

| ETF | Overnight R | Drift |
|---|---|---|
| SPY | +0.92 | +9.70 |
| QQQ | +1.71 | +9.31 |

Trades held overnight make +10.56 R gross, of which +9.28 R is in-session. The 226 intraday-only trades make −5.87 R gross.

## Other books

| Book | Gross | In-session | Overnight | Drift expectation | Excess (95% CI) | P(null ≥ actual) |
|---|---|---|---|---|---|---|
| Capped setup book (387) | +1.96 | +3.95 | +4.80 | +23.63 | −18.83 [−46.5, +7.0] | 0.74 |
| Control portfolio (201) | −7.86 | −11.74 | +7.74 | +14.66 | −6.92 [−25.2, +9.7] | 0.63 |

Stopping here. No new configurations until the owner's real trades are supplied for the recall check.
