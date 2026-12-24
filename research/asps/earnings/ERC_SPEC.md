# ERC: earnings reaction continuation. Bounded premise test (frozen before any earnings outcome)

**Date:** 2026-12-24. **Authority:** owner directives of 2026-12-23 (bounded premise test; Alpha Vantage as primary earnings source; SEC deferred).

**Universe:** the 40 stocks of `stocks/universe.json`.

**Data:** cached 30-minute raw bars and daily data from HTCX; Alpha Vantage EARNINGS (amendment 8c).

**Development** runs 2016-2021 only. 2022-2024 stays untouched until a pass.

This is not a PEAD test. Vendor estimates may not be point-in-time, so surprise is descriptive only.

**No entry, stop or target strategy is built before directional advantage is shown.**

## 1. Events

**Event:** an Alpha Vantage quarterly report with `reportedDate` in 2016-01-04..2021-12-30.

**Reaction session S:**

| `reportTime` | S |
|---|---|
| `pre-market` | the report date, if it is a trading session; otherwise the next session |
| `post-market` | the next trading session |
| anything else | **ambiguous**: excluded and counted |

**Data-validity gates**, applied before any outcome:
- **Volume check:** S must have the highest daily volume within [S−1, S+1].
  - Events failing it are excluded and counted.
  - **If fewer than 90% of a stock's events pass, or fewer than 90% overall, stop and report before any outcome.**
- **Exclusions:** S is a lab5 replay-reserved session; S or the holding window contains a recorded discontinuity; S lacks 13 regular-session 30-minute bars; there is no prior session.

## 2. Signal, entry, horizons (causal)

| Item | Definition |
|---|---|
| Prior close | C₋₁ = last regular-session close before S |
| Initial reaction r₀ | (close of S's first 30-minute bar, 09:30–10:00, + dividend with ex-date S − C₋₁) / C₋₁. Known at 10:00. |
| Direction | d = sign(r₀); bullish if d > 0, bearish if d < 0; no event if r₀ = 0 |
| Entry | open of S's second 30-minute bar (10:00) + $0.02 in the direction d |
| Exit, horizon k | close of session S+k − $0.02 in the direction d, for k = 0 (intraday-flat, same-day close) and k = 1..5 |
| **Primary horizon** | **k = 3** (prespecified; the others are reported, not selectable) |
| Unit | 1R = daily ATR(14, Wilder, raw prices) at S−1. Directional net R = d × (exit − entry) / ATR, after the $0.04 stressed round trip. Dividends with ex-date in (S, S+k] are credited to longs and debited to shorts. |

## 3. Matched controls

For each event, every session c of the same stock in 2016-2021 that:
- is not within ±5 sessions of any event;
- is not reserved and not a discontinuity, and has 13 bars;
- has |r₀(c) − r₀(event)| ≤ 0.5 percentage points;
- has a prior 20-session realized volatility (daily log returns) within ±20% of the event's.

Each control uses the identical signal, entry, exit, horizon and unit.

**Event excess** = event net R − mean net R of its controls. Events with no control are reported and excluded from excess.

## 4. Frozen stopping rules (primary horizon, net)

| # | Rule | Timing |
|---|---|---|
| S0 | Feasibility: < 50 events with ≥ 1 control over 2016-2021 → stop | before outcomes (counts only) |
| S1 | Mean matched-control excess < +0.05R → stop | |
| S2 | Bullish and bearish mean excess of opposite signs → stop | |
| S3 | Mean excess positive in < 4 of 6 years → stop | |

**PASS** (all of S1–S3 hold) leads to a single confirmation on 2022-2024 with no modification, data acquired then.

**Otherwise:** the earnings direction closes, and cross-sectional relative strength is recommended (not started).

## 5. Reported (descriptive, frozen definitions)

**Per horizon k = 0..5:**
- gross and net directional R;
- share with net > 0;
- matched excess, with its month-block bootstrap 90% interval (5,000 reps, seed 0);
- bullish and bearish separately;
- per year and per stock.

**Frequency:**
- events per year, **by calendar month and quarter**;
- earnings-season concentration: share of events in the busiest 4 weeks of each quarter, and weeks with zero events;
- executable frequency under the one-position overlay (one position at a time, at most 3 a week, holding to k = 3).

**Overnight dependence:** for k ≥ 1, the share of net R from overnight gaps versus intraday moves after entry.

**Gap risk:**
- share of events whose largest adverse overnight gap during the hold exceeds 1R, 2R or 3R;
- the distribution of that gap in R.

This measures the R distortion a stop would suffer.

**Surprise (descriptive only):** excess by sign of the vendor surprise.

## 6. Procedure

1. Earnings acquisition, then validity gates and a data-status report (coverage, ambiguous count, volume check, month/quarter frequency).
2. S0 counts.
3. Freeze code (sha256), commit and push.
4. Single run.
5. Independent audit.
6. Report and ledger entry.
