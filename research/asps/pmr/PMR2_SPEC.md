# Candidate B (P-MR2): context-free shallow daily pullback. Specification (frozen before any count or outcome)

**Date:** 2026-12-20.

**Authority:** owner directive of 2026-12-20: "evaluating the primary shallow daily pullback definition without mandatory bullish-context qualification. Market context should be evaluated diagnostically."
- This is option 3 of `PMR_RESULTS.md`.
- Data: allocation amendment 4.

**Relation to P-MR:** this reuses the P-MR definitions and code (`pmr.py`) unchanged, except for two things:
- no context condition;
- controls without context.

P-MR's own result (INFEASIBLE) is unchanged.

## 1. Premise

After two consecutive lower total-return daily closes, SPY/QQQ total returns over the next 3 sessions exceed those of other sessions by more than stressed costs, and most outcomes are positive.

## 2. Definitions (as P-MR §3–4, except where stated)

- **Event:** P1(t) and not P1(t−1). Also required: t not replay-reserved; ATR_d(t) finite; sessions t+1..t+5 present. **No context condition.**
- **Measurements:** unchanged.
  - fwd_h for h = 1, 2, 3, 5, with primary h = 3.
  - Cost: 0.04/ATR_d.
  - Also: the overnight/intraday split, MAE, MFE3, and the next-open variant.
- **Matched control:** every session of the same instrument-year that is:
  - not reserved;
  - not an event day;
  - complete forward window.

  Excess = fwd_h − the control mean. Drift is reported as before.
- **Bootstrap:** calendar-month blocks, both instruments pooled, 5,000 replications, seed 0.

**Context diagnostic (reported, never a gate).** Split events by HTC D1 bullish structure C(t) (`htc_eval.d1_simple`). For each group, report:
- n;
- mean excess;
- bootstrap q05;
- share with net > 0.

Also report the difference between the two groups' mean excess, with month-block q05/q95.

## 3. Stage 1: development, SPY/QQQ 2016–2021 (`htc.load`)

Gates are the same as P-MR, applied to the context-free P1 at h = 3:

| Gate | Condition |
|---|---|
| G0 (counts first, outcome-blind) | Per instrument: mean ≥ 15 episodes a year, and ≥ 8 in every year |
| G1 | Mean excess ≥ 2 × mean cost, and bootstrap q05 > 0 |
| G2 | Pooled mean excess > 0 in ≥ 4 of 6 years, and > 0 for each instrument |
| G3 | Share with fwd_3 − cost > 0 is ≥ 0.60 |

Verdicts: SUPPORTED (all pass) / NOT SUPPORTED / INFEASIBLE.
- **NOT SUPPORTED** closes Candidate B with no variants.
- **A2/A3:** not re-run. P-MR froze them as descriptive alternatives, and none is selected here.

## 4. Stage 2: confirmation, SPY/QQQ 2022-01-03..2026-12-18 (run only if Stage 1 is SUPPORTED)

**Daily bars**
- 2022–2024: RTH daily bars from the consolidated harness `periods.htc_inst(sym, "reference")`. These span 2021–2024; 2021 serves as warm-up.
- 2025-01-02..2026-12-18: `periods.htc_inst(sym, "recent")`.
- ATR is recomputed (Wilder 14) on the joined series.
- **Dividends:**
  - 2021: the reconciled dev record.
  - 2022–2026: the amendment-4 cash-dividend record (ex-date → rate).
- **Reserved sessions:** the union of both harnesses' masks.

**Gate**

| Gate | Condition |
|---|---|
| G0 (counts first) | Mean ≥ 15 a year per instrument |
| G1 | As stage 1, over 60 months |
| G2 | Pooled mean excess > 0 in ≥ 3 of 5 years (2026 partial counts as a year), and > 0 for each instrument |
| G3 | As stage 1 |

Verdict: **CONFIRMED** or **NOT CONFIRMED**. The context diagnostic is reported in the same way.

## 5. Executable trade rule (for the account simulation only; not a gate)

The premise defines a 3-session hold and no stop. The simplest executable form is:

| Step | Rule |
|---|---|
| Signal | Event at close t, known after the close |
| Entry | Open of t+1, at open + $0.02 (stressed) |
| Exit | Close of t+3, at close − $0.02. Dividends with an ex-date in t+2..t+3 are credited (buying at the open of t+1 does not receive an ex-date-t+1 dividend). |
| Stop | None on the underlying (the premise has none). The options version uses the owner's −20% premium stop. |
| Direction | Long only. One trade per event. |

The trade return is net_ret = (exit + dividends − entry)/entry. A trade is a win if net_ret > 0.

The trade list covers stage 1. Stage 2 is included only if stage 1 is SUPPORTED, because a NOT SUPPORTED premise does not proceed to confirmation data.

## 6. Run

- `pmr2_eval.py count stage1`: counts only.
- `pmr2_eval.py evaluate`: a single run. It performs stage 1, then stage 2 if stage 1 is SUPPORTED. It writes:
  - `evidence2/results.json`;
  - event CSVs;
  - `evidence2/trades_B.csv`.
- It refuses:
  - a second run;
  - changed checksums (`pmr2_freeze.sha256`);
  - uncommitted files.
