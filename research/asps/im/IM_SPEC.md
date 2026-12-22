# IM: session-flow continuation (intraday momentum). Specification (frozen before any outcome)

**Date:** 2026-12-22.

**Authority:** owner directive of 2026-12-22 (clarified requirements; "Continue with the authorized intraday momentum evaluation"). Data: allocation amendment 6. Plan: `NEXT_DIRECTION_2026-12.md` §2.

**Unchanged:** HTC-A, HTC-B and every earlier result.

**Starting account capital is not a requirement.** Dollar goals are additional measurements, not replacements for win rate, expectancy, PF, drawdown and consistency.

## 1. Premise

On SPY/QQQ, the direction of the move from the prior close to 10:00 ET predicts the direction of the last half hour (15:30 → 16:00) by more than stressed costs. This holds both against zero (a random-sign baseline) and against simply holding long through the last half hour.

## 2. Data

**30-minute regular-session bars (`Inst.b30`):**
- 2016–2021: `htc.load`.
- 2022-01-03..2026-12-18: `consolidated.periods.htc_inst(sym, "reference")` for sessions ≤ 2024-12-31 and `htc_inst(sym, "recent")` after.

**Dividends:**
- 2016–2021: `htc.load`.
- 2021–2026: `pmr2.stage2_inst`.

**Decision sessions must:**
- have all 13 half-hour bars (half-day sessions excluded);
- not be replay-reserved;
- have a prior session.

## 3. Definitions

Session t, with half-hour bars k = 0..12, where bar 0 is 09:30–10:00 and bar 12 is 15:30–16:00.

| Item | Definition |
|---|---|
| Prior close | C_{t−1} = close of the last bar of session t−1 |
| Signal r1 | (close of bar 0 + div_t − C_{t−1}) / C_{t−1}. div_t is the dividend with ex-date t. Known at 10:00. |
| Direction | d = sign(r1). No trade if r1 = 0. |
| Last half hour r_last | (close of bar 12 − open of bar 12) / open of bar 12 |
| Directional gross return | g = d × r_last |
| Stressed cost | c = 0.04 / open of bar 12 ($0.02 entry + $0.02 exit per share, round trip) |
| Net return | n = g − c |
| Excursions within the hold | Long: MFE = (high12 − open12)/open12, MAE = (open12 − low12)/open12. Mirrored for shorts. |
| Descriptive | r11 = bar-11 (15:00–15:30) return. \|r1\| terciles (per instrument-year). Daily-ATR terciles. Long vs short. HTC D1 context state. |

**Executable reading:**
- Decide at 10:00.
- At 15:30, enter at market in direction d (fill = open of bar 12 ± $0.02).
- Exit at the close: market-on-close or 15:59 market (fill = close of bar 12 ∓ $0.02).
- No stop in version 1.

The setup book trades every qualifying session. Every per-trade figure is a return on position notional.

## 4. Gates

**Stage 1: development 2016–2021, both instruments pooled**

| Gate | Condition |
|---|---|
| G0 (counts first) | ≥ 150 qualifying sessions per instrument-year |
| G1 | Mean g ≥ 2 × mean c, and month-block bootstrap q05 of mean n > 0 (calendar-month blocks, 5,000 replications, seed 0) |
| G2 | Mean n > 0 in ≥ 4 of 6 years, and for each instrument |
| G3 | Share with n > 0 is ≥ 0.50 |
| G4 (beats long drift) | Mean (g − r_last) > 0. The signal must add to simply being long the last half hour. |

Verdict: **SUPPORTED** if G0–G4 all pass; otherwise **NOT SUPPORTED → IM closed, no variants.**

**Stage 2: confirmation 2022-01-03..2026-12-18** (only if SUPPORTED)
- Same gates, except G2 needs ≥ 3 of 5 years (2026 counts).
- Verdict: **CONFIRMED** or **NOT CONFIRMED** (closed).

**No subset** (direction, tercile, instrument, context) may be selected after results.

## 5. Strategy-performance metrics (setup book; each stage reached)

| Metric | Definition |
|---|---|
| Trades | Count, and per week |
| Win rate | Share with n > 0 |
| Expectancy | Mean n, in bp of notional |
| Median | Median n |
| Profit factor | Σ positive n / Σ \|negative n\| |
| Max drawdown | Of cumulative n per unit notional, in % |
| Consistency | By year; longest losing streak |
| Payoff | Average win / average loss |
| Directions | Long and short separately |

## 6. Account-goal measurements (each stage reached)

The owner's schedule and rules are applied as measurements. **No starting balance is imposed.**

**Schedule:** designated trading capital per trade (notional) by account month:

| Month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10–12 |
|---|---|---|---|---|---|---|---|---|---|---|
| Capital ($) | 500 | 500 | 1,000 | 2,000 | 4,000 | 8,000 | 10,000 | 20,000 | 40,000 | 40,000 |

- Weekly goal = 60% of designated capital. Monthly goal = 4 × weekly goal.
- Unleveraged: P&L = notional × n. There is no equity check; capital is not a restriction.

**Rules, in order, per qualifying signal:**
1. One position at a time. SPY and QQQ on the same session count as one opportunity; the trade goes to the larger |r1|.
2. At most 3 entries per calendar week. The first qualifying sessions of the week are taken.
3. No entry once realized net P&L in the week is ≥ the weekly goal, or after two consecutive losing trades in the week.
4. No entry once realized net P&L in the account month is ≥ the monthly goal.

**Windows:** rolling 12-month windows starting each calendar month with 12 full months of data in the stage.

**Reported:**
- % of weeks and % of months meeting the goal;
- mean and median weekly and monthly net P&L;
- losing weeks and months (%);
- mean shortfall versus goal in weeks and months that missed;
- the longest run of consecutive goal-met weeks (consistency);
- cumulative 12-month net P&L;
- return on designated capital (%);
- max drawdown ($ and % of maximum designated capital);
- longest recovery period (sessions from a drawdown start to a new equity high);
- max capital exposure (largest notional);
- skip counts by reason.

**Constant-notional version (per $10,000):** the same rules with a fixed $10,000 notional and goals scaled to $6,000 a week and $24,000 a month. This isolates percentage performance from the ladder.

**Capital required for each target** (from actual performance; not used to size anything):
- the notional at which **mean** weekly net P&L equals the weekly goal of each schedule month;
- the notional at which the **median** weekly net P&L equals it;
- the drawdown that notional implies;
- the same for monthly goals.

Reported alongside the required leverage, if the notional exceeds a plausible cash account.

**Account-rule effect:** unrestricted setup-book totals versus account-rule totals.

## 7. Run

- `im_eval.py count`: G0, counts only.
- `im_eval.py evaluate`: single run of stage 1, then stage 2 if SUPPORTED, then the metrics for each stage reached.
- It refuses:
  - a second run;
  - changed checksums (`im_freeze.sha256`);
  - uncommitted files.
