# P-MR3: confirmation of shallow daily pullbacks outside HTC bullish structure. Specification (frozen before any 2022–2026 outcome)

**Date:** 2026-12-20.

**Authority:** owner directive of 2026-12-20: "Proceed with a focused confirmation of the pullback opportunities outside HTC's bullish-structure context… Freeze the exact hypothesis and criteria before examining 2022–2026 outcomes… Do not introduce additional filters or optimize parameters after seeing results."

**Data:** allocation amendment 4 (SPY/QQQ 2022-01-03..2026-12-18). These sessions have never been used for any pullback premise: Candidate B stage 2 was not run.

**Preserved:**
- P-MR (INFEASIBLE) and Candidate B (NOT SUPPORTED, closed) stand unchanged.
- Their code is reused, not modified: `pmr.py`, `pmr2.py`.

## 1. Origin and honesty statement

- **The hypothesis comes from a post-hoc subset.** Candidate B's pre-registered context diagnostic on 2016–2021 found:
  - non-bullish pullbacks: +0.201 ATR excess, n 132, q05 +0.017;
  - bullish pullbacks: −0.306.
- **That number cannot count as evidence for itself.** Only the 2022–2026 result below decides.
- **Expected size of a real effect:** the development estimate is likely inflated by selection, so a real effect should be expected to be smaller. The gates are set no lower than Candidate B's.

## 2. Hypothesis (H-NB)

On SPY/QQQ, a P1 episode start occurring while HTC D1 bullish structure is **absent** is followed over 3 sessions by a total return that:
- exceeds matched non-bullish control sessions by more than stressed costs;
- is positive in most cases.

## 3. Definitions (no new parameter)

| Item | Definition |
|---|---|
| Daily series | `pmr2.stage2_inst(sym)`: RTH daily bars 2021–2026-12-18; ATR Wilder 14; reconciled dividends; reserved sessions excluded |
| P1 event | `pmr2.events`: P_t < P_{t−1} < P_{t−2} on total-return closes, P1(t−1) false, not reserved, ATR finite, t+5 present |
| C(t) | `htc_eval.d1_simple`: the last two daily fractal highs **and** lows, confirmed by close t, both rising |
| **NB event** | P1 event with C(t) false, 2022-01-03 ≤ t ≤ 2026-12-18 |
| **Matched control** | Sessions of the same instrument-year that are: C false; not a P1 event; not reserved; complete 5-session window. Excess_h = fwd_h − the control mean. |
| Secondary control | All non-event sessions of the instrument-year: Candidate B's control, for comparability with the +0.20 development figure |

**Structure state (descriptive only).** Built from the same fractals as C(t), mirrored. No new parameter.
- **bullish:** C true.
- **bearish:** last two fractal highs and last two fractal lows both falling.
- **mixed:** any other combination with ≥ 2 fractals of each.
- **insufficient:** otherwise.

The existing classification cannot separate "ranging" from "transitional": both fall under *mixed*. No neutral or ranging definition is invented.

## 4. Measurements

All in ATR_d(t) units; cost = 0.04/ATR_d (stressed round trip, shares).

| Horizon | Measures |
|---|---|
| **h = 3 (primary)** | fwd3; matched excess; share with fwd3 − cost > 0; MAE before the first close above close_t (≤ 5 sessions); MFE3; next-open variant (entry at open t+1) |
| **h = 1 (next session; potential intraday use)** | fwd1; matched excess; share with fwd1 − cost > 0. Overnight part (close t → open t+1) and intraday part (open t+1 → close t+1). MFE1 = (high_{t+1} − close_t)/ATR; MAE1 = (close_t − low_{t+1})/ATR. |
| h = 2, 5 | Matched excess (descriptive) |

**Also reported:**
- frequency: events per year per instrument, and per week pooled;
- by year, by instrument, by structure state (bearish/mixed);
- stress windows: 2022-01-03..2022-10-12 and 2025-02-19..2025-04-21;
- cost as % of price.

**Bootstrap:** calendar-month blocks 2022-01..2026-12 (60 months), both instruments pooled, 5,000 replications, seed 0.

## 5. Gates (2022–2026, h = 3), frozen

| Gate | Condition |
|---|---|
| G0 (counts first, outcome-blind) | ≥ 60 NB events pooled, and on average ≥ 8 a year per instrument. Failure → INFEASIBLE. |
| G1 | Mean matched excess ≥ 2 × mean cost, and month-block q05 > 0 |
| G2 | Matched excess > 0 in ≥ 3 of 5 years (2026 counts as a year), and > 0 for each instrument |
| G3 | Share with fwd3 − cost > 0 is ≥ 0.60 |

**Verdict:**
- **CONFIRMED** if G0–G3 pass.
- **CLOSED** otherwise, with no variant, no other horizon and no structure-state subset selected afterwards.

**Repeatability of the difference (D, reported with the verdict).** Compute, with the secondary control as in development:

  mean excess(NB events) − mean excess(bullish P1 events)

with month-block q05/q95.
- **REPEATED** if the mean > 0 and q05 > 0; otherwise **NOT REPEATED**.
- D alone cannot confirm the premise: an inside-structure loss does not make outside-structure pullbacks profitable.

**Development re-expression (descriptive, not a test).** The same measurements with the matched non-bullish control on 2016–2021. This shows whether the +0.20 survives the matched control on the data it came from.

## 6. Executable step (only if CONFIRMED)

The simplest executable form, fixed now:
- NB event at close t;
- buy at open t+1 + $0.02;
- sell at close t+3 − $0.02;
- dividends with ex-date t+2..t+3 credited;
- long only; one trade per event.

Report the trade-level win rate, mean and median net return, and worst trade on 2022–2026.

These are the same data, so this is a description. The next step would be prospective paper observation, never live trading.

**If CLOSED, nothing proceeds.**

## 7. Run

`pmr3_eval.py count` gives outcome-blind counts. `pmr3_eval.py evaluate` is the single run. It refuses:
- a second run;
- changed checksums (`pmr3_freeze.sha256`);
- uncommitted files.
