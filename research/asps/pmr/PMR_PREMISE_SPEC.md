# P-MR: daily trend-filtered short-term pullback premise. Event-study specification (frozen before any count or outcome)

**Date:** 2026-12-20.

**Authorization:** owner, "Continue with the authorized daily pullback evaluation". This implements steps 1–2 of `PROJECT_REVIEW_2026-12.md` §7.

**What this is:** a premise test. It measures forward returns only, against matched controls. It defines no trade rules, no stop and no exit; those come only after a SUPPORTED verdict, as a separately frozen step.

**Owner decisions assumed from the review (§4, §7 step 0), unless the owner corrects them:**
- **Binding objectives:** expectancy, PF, drawdown, consistency and realistic execution.
- **Win rate:** 65–75% is preferred, and only if the premise itself produces it.
- **Bearish response:** stand aside.
- **Stopping rule:** if P-MR fails here, it is closed with no variants.

## 1. Premise

In a daily bullish-structure context, after a short pullback in closing prices, SPY/QQQ total returns over the next few sessions exceed those of matched bullish-context days by more than stressed costs, and most outcomes are positive.

## 2. Data and scope

- **Instruments:** SPY and QQQ.
- **Period:** development 2016–2021 only. 2022–2026 is reserved for the one confirmation run after a SUPPORTED verdict, and is not read here.
- **Daily bars:** regular session, from the frozen HTC construction (`htc.load`: dx raw 30m, 09:30–16:00). Raw equals split-adjusted for these ETFs.
- **Dividends:** the reconciled set already in `htc.load` (verified "both_directions" records only).
- **Replay-reserved sessions** (development list) are excluded as decision sessions, for events and controls alike.

## 3. Definitions

All are causal at the close of decision session *t*.

| Item | Definition |
|---|---|
| Total-return close P | P_t = P_{t−1} × (close_t + div_t) / close_{t−1}, where div_t is the dividend with ex-date t. This removes ex-dividend drops from every condition and outcome. |
| ATR_d | Wilder ATR(14) of the daily bars, including session t (`htc` ATR) |
| **Context C(t)** | HTC daily bullish structure, `htc_eval.d1_simple`: the last two daily fractal highs and the last two daily fractal lows, each confirmed by close t, are both rising. This is the project's existing context with demonstrated value, so no new parameter is introduced. |
| **Primary pullback P1(t)** | P_t < P_{t−1} < P_{t−2}: two consecutive lower total-return closes |
| Pre-declared alternative A2(t) | RSI(2) of P (Wilder smoothing) < 10 |
| Pre-declared alternative A3(t) | P_t < min(P_{t−5..t−1}): a 5-session closing low |
| **Event (episode start)** | C(t) and cond(t) and not cond(t−1); t not reserved; ATR_d(t) finite; sessions t+1..t+5 exist in the development data |

The conditions number two: context and pullback. Pullback depth is not capped (no tuning). Overlap with HTC setups is a portfolio matter, outside this test.

## 4. Measurements

Entry reference = the close of t (market-on-close). A next-open reference is reported descriptively.

- **Forward return at h = 1, 2, 3, 5 sessions, in ATR units:** fwd_h = (P_{t+h}/P_t − 1) × close_t / ATR_d(t).
  - **Primary horizon: h = 3.**
- **Stressed round-trip cost in ATR units:** 0.04 / ATR_d(t).
- **Net:** fwd_h − cost.
- **Components:** overnight (P open/close gaps, dividends included) and intraday (open → close) parts of fwd_h.
- **MAE before the first positive close (≤ 5 sessions):** the lowest low from t+1 up to the first close above close_t, minus close_t, in ATR_d(t).
- **MFE within 3 sessions:** the highest high over t+1..t+3, minus close_t, in ATR_d(t).

**Controls:**
- **Matched control:** all sessions u of the same instrument and calendar year with C(u) true, u not reserved, u not an event day of the same definition, and a complete 5-session forward window.
  - The event's excess is fwd_h(t) minus the mean control fwd_h for its instrument-year.
- **Drift:** the same calculation over all non-reserved sessions of the instrument-year.
- **Bootstrap:** calendar-month blocks over 2016–2021 (72 months), both instruments pooled, 5,000 replications, seed 0. The statistic is the mean event excess.

## 5. Gate (frozen; primary P1 at h = 3)

| Gate | Condition |
|---|---|
| **G0 feasibility (outcome-blind, first)** | Per instrument: on average ≥ 15 episodes a year over 2016–2021, and ≥ 8 in every year. Failure → **INFEASIBLE**, stop without loosening. |
| **G1 excess** | Mean excess ≥ 2 × mean stressed cost (ATR units), and bootstrap q05 of the mean excess > 0 |
| **G2 consistency** | Pooled mean excess > 0 in ≥ 4 of 6 years, and > 0 for each instrument |
| **G3 majority outcome** | Share of events with net forward return (fwd_3 − cost) > 0 is ≥ 0.60 |

**Verdicts:**
- **SUPPORTED** = G0–G3 pass. The next step is the simplest rule set, frozen separately.
- **NOT SUPPORTED** = G0 passes and any of G1–G3 fails. P-MR closes with no variants.
- **INFEASIBLE** = G0 fails.

**Alternatives A2 and A3** get the same measurements, descriptively, as robustness. They cannot rescue a failed primary, and no definition is selected after results.

**Stress windows** are reported (event count, mean fwd_3, mean MAE): 2018-10-01..2018-12-24 and 2020-02-19..2020-03-23. They are descriptive here, and decision-relevant at the rule stage.

**Also reported:**
- excess at h = 1, 2, 5;
- by year and by instrument;
- the overnight/intraday split;
- MAE and MFE distributions (quartiles);
- the next-open variant;
- excess over drift.

## 6. Principle map (unified intraday–swing framework)

This test examines framework principles at swing scale. It does not test intraday.

| Principle | P-MR instance | What an intraday analogue would need to show later (not tested here) |
|---|---|---|
| Context / directional advantage | Daily bullish structure (HTC D1) | Whether higher-scale context tilts intraday forward returns. HCR found no tilt from the same daily context on intraday corrections; that finding stands. |
| Opportunity recognition | Short pullback measured on closes, without areas or levels | Whether a short-horizon return extreme within session context reverts by more than intraday costs (about 5–10% of R at intraday scale) |
| Entry timing | Decision at the close; no confirmation | Same principle at a bar close |
| Invalidation and risk | Not set here. To be derived from the measured MAE distribution if SUPPORTED. | Same derivation from intraday MAE |
| Profit-taking and management | Not set here. Horizon profile h = 1–5 informs it. | Session-bounded horizon profile |

The MAE/MFE and horizon measurements are recorded so that the same quantities can later be compared with an intraday measurement, if the owner authorizes one.

## 7. Single run

`pmr_eval.py feasibility` is outcome-blind and computes counts only. `pmr_eval.py evaluate` runs once and refuses if `evidence/results.json` exists, if the checksums in `pmr_freeze.sha256` differ, or if the files are uncommitted.
