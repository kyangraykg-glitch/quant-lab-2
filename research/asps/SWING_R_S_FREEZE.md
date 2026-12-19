# Protocols R and S: final frozen specification (pre-implementation review resolved)

**Date:** 2026-12-19.

**Owner approval:** both protocols, with the corrections below. This document completes `REMAINING_DIRECTIONS_PROTOCOLS.md`, and where the two differ, this document governs.

**Status before freezing:**
- No outcome of either protocol had been computed.
- The checks that touched data were outcome-blind: daily-bar validity and prefix invariance for S, and the development re-run identity for R.
- No event counts or forward returns were looked at.

**Common governance:**
- Sealed validation instruments and the 2025–2026 holdout are not accessed.
- No data is downloaded or paid for. S uses the development cache. R uses the development cache plus the SPY/QQQ 2022–2024 bars already cached.
- Each authorised run happens once. The scripts refuse a second attempt in the same directory, and no other directory will be used.
- No optimisation, alternative configuration or criteria change.
- S feasibility runs first.

---

## Protocol S: daily swing premise P-S

### S-1. Premise (unchanged)
> In SPY, QQQ and IWM, take an established daily uptrend: bullish daily structure with daily momentum aligned at the start of the correction. A corrective pullback of at least 1.5 daily ATR reaches a significant daily structural area established before the correction, and is rejected: a daily close above the prior session's high while the area holds. That rejection marks the resumption of the trend. Returns over the next 10 sessions exceed passive drift and exceed the average uptrend session.

- Long only.
- This is one premise. A failure closes **this premise and definition only**. Broader swing concepts remain unproven.

### S-2. Review of each recognition condition (owner item 1)
"Ref session" says which session each input is measured at; t is the trigger session.

| # | Condition | Purpose | Ref session | Redundancy / restriction review | Decision |
|---|---|---|---|---|---|
| 1 | h = the most recent session before t whose high is the highest of the last 20 sessions | Defines the correction start and H | h | Needed to anchor the pullback | keep |
| 2 | t − h ≥ 3 | Multi-session correction, not a one-day dip | t | Distinct from depth: a fast 1.5 ATR drop in 1–2 sessions is a shock, not a correction | keep |
| 3 | Last two confirmed swing highs ascending, last two confirmed swing lows ascending | Bullish structure | h | Distinct from momentum: structure describes swing geometry | keep |
| 4 | Daily EMA9 > EMA20 | Momentum aligned at the correction start | h | Partly redundant with 3 (both describe trend). Kept because the owner's framework requires momentum confirmation, and the restriction is small: EMA9 > EMA20 almost always holds at a 20-session high in a HH/HL trend. | keep |
| 5 | H − L ≥ 1.5 ATR(h) | A real correction, not noise | ATR at h | Necessary for a swing-scale pullback | keep |
| 6 | L ≥ last confirmed swing low (as of h) − 0.25 ATR(h) | Structure not broken; a sweep is allowed | h | Distinct: separates a pullback from a reversal | keep |
| 7 | L within 0.5 ATR(h) of a significant area: a confirmed daily swing high from [h−120, h] below H, or the last confirmed swing low | The significant area | levels fixed at h | Core to the premise | keep |
| 8 | close_t > high(t−1) | Price-action rejection and momentum turn | t | Core trigger | keep |
| 9 | t − session(L) ≤ 3 | The rejection belongs to this interaction | t | Prevents stale triggers | keep |
| 10 | close_t ≥ the touched area level | "The area holds" | t | Not implied by 8 when L undercuts the area | keep |
| — | close_t above the last swing low | (draft) structure intact at t | — | **Removed:** redundant given 6 and 8 | removed |

- **Causality:** every input is measured at t or before. Context and areas are fixed at h, before the correction and the interaction (owner item 2).
- **Daily swings** are fractals with 2 sessions each side, usable from their confirmation session.
- **L** includes the low of session t, which is known at t's close.
- **One event per correction:** the first trigger only. A new 20-session high starts a new correction.
- **No event on a replay-reserved session.**
- **Restriction risk:** the conjunction of conditions 2–10 could be rare. The feasibility gate decides, and nothing is loosened if it fails.

### S-3. Data and daily bars
- SPY, QQQ, IWM, 2016–2021, from the development 1-minute cache.
- Daily OHLC from regular-hours minutes. Each session's start and end come from the XNYS calendar, early closes included.
- Indicators: ATR is Wilder's over 14 sessions. EMA warm-up is 60 sessions.
- **Verification passed** (`swing/evidence/verify/verify.json`): bars valid, prefix invariance at 4 cuts per instrument, no reserved-session events, one event per correction.

### S-4. Matched controls (owner item 3)
Controls are recognised with the same causal state machine. Every control session s satisfies all of the following:
- s is not reserved;
- s is not an event session;
- s is not a post-event session of a correction that has already fired;
- ATR at s is available;
- the 10-session forward window ends by 2021-12-31.

| Control | Sessions |
|---|---|
| C0 (drift) | all such sessions |
| C1 (trend-matched, **primary**) | those where the uptrend context (conditions 3–4) holds at s |
| C2 (attribution) | those in a valid pullback state (conditions 1–2, 3–4 at h, 5–6), with no qualifying area or trigger at s |

- **Matching:** the event's excess = event return − the mean of the control set in the **same instrument and calendar year**.
- **Disclosed:** the control mean is a contemporaneous benchmark, not a tradable signal. It averages the whole year. No control or event *recognition* uses future information.
- **Volatility check (descriptive):** excess against C1 within the same instrument's realised-volatility tercile (20-session).

### S-5. Returns, execution and costs (owner item 5)
- **Entry:** open of session t+1. The close-to-open gap (close_t → open_{t+1}) is recorded for events and controls; it is neither earned nor paid.
- **Sensitivity:** entry at close_t, as a market-on-close order.
- **Exit:** close of session t+k.
- **Costs:** $0.07 per share is deducted from every event and control return. That is the stressed round trip of $0.04, plus $0.02 entry slippage at the open, plus $0.01 exit trade-through. A wider structural risk does not remove execution costs; at this scale they are about 0.01 daily ATR, and they are still charged.
- **Units:** daily ATR at decision (primary) and percent.
- **Path race (descriptive):** from the entry, using regular-hours minutes.
  - Stop first if both are touched in the same minute.
  - A gap through the invalidation fills at the open, and an entry already below the invalidation counts as a loss.
  - The probability of +1R before −1R, and of +2R before −1R, within 20 sessions.
  - Event invalidation is L − 0.1 ATR(h). C1 controls use the event median's risk in ATR.
- **Overnight and intraday:** each 10-session return is split into overnight and intraday components, and the excess is reported for each.

### S-6. Horizons (owner item 6)
- **Primary:** 10 sessions.
- **Consistency conditions:** 5 sessions.
- **Descriptive only:** 1, 2, 3 and 20 sessions. These do not affect the verdict.

### S-7. Statistics (owner item 4)
- **Primary CI:** block bootstrap (10,000 draws) on **two-month calendar blocks**, pooling instruments. SPY, QQQ and IWM events on the same dates stay together, and 10-session windows rarely cross more than one block boundary.
- **Sensitivity:** three-month blocks for the primary measure, and for the 20-session horizon.
- **Instrument independence is not assumed.**

### S-8. Verdict (development 2016–2021; owner item 7)

**Step 1, feasibility (outcome-blind, run first).** Required: at least 90 events with a full 10-session window, at least 25 per instrument, and events in at least 5 of the 6 years.

**Step 2, evaluation** (only if feasible, and only after the feasibility record is committed):

| Verdict | Condition | Meaning and consequence |
|---|---|---|
| **INFEASIBLE** | step 1 fails | Too rare to test as defined. Closes this definition without loosening. Not evidence against the premise. |
| **SUPPORTED** | T1 excess₁₀ vs C1 ≥ +0.30 daily ATR; T2 95% CI lower bound > 0; T3 excess₁₀ vs C2 > 0; T4 excess₅ vs C1 > 0; T5 positive in at least 4 of 6 years; T6 positive in all 3 instruments; T7 positive without the top 5% of events | Directional advantage established on development data. Strategy construction and reference confirmation would each need separate approval. |
| **CONTRADICTED** | excess₁₀ vs C1 ≤ 0 **and** CI upper bound < +0.30 | Meaningful contradictory evidence: an economically useful effect is ruled out at 95%. Closes this premise and definition. |
| **INSUFFICIENT EVIDENCE** | anything else | Neither established nor ruled out. A negative point estimate alone falls here. Closes this definition without optimisation. |

- **Reported, not gated:**
  - win rates against C1;
  - the race probabilities;
  - the exposure book against buy-and-hold: non-overlapping 10-session holds, equal 1/3 sleeves, time in market, return per exposure-day, Sharpe ratio, max drawdown;
  - the volatility terciles;
  - by year and by instrument;
  - the close-entry sensitivity.

### S-9. Critical review carried forward
- **Power:** SUPPORTED effectively needs about 0.6 daily ATR, and CONTRADICTED needs a point estimate below about −0.25 daily ATR. INSUFFICIENT EVIDENCE is the most likely outcome.
- The thresholds are my own advance choices, frozen here.
- Possible volatility premium.
- 2016–2021 was dip-friendly.
- The adjacent evidence (Lab 5 B01 and B05, Lab 6) leans negative, but none of it was measured on daily structure.

---

## Protocol R: unchanged B1 V3 (A0 × R3), 2020–2024

- **Candidate:** as in `REMAINING_DIRECTIONS_PROTOCOLS.md` R2. Contract `b1v3/b1r_contract.json`.
- **Identity verified:** the development re-run equals the committed `evidence/d5_eval/A0_{setup,portfolio}_trades.csv.gz`, trade for trade, with net R to 1e-9 (`b1v3/evidence/r_verify/verify.json`). The one authorised run repeats this check and stops before reading reference data if it fails.
- **Reported, both books (portfolio primary):**
  - 2022–2024 reference;
  - **2020–2024 combined**;
  - each year 2016–2024 (2016–2019 is historical comparison, re-run identically from the committed evidence);
  - segments 2016–2019, 2020–2021 and 2022–2024;
  - change against 2016–2021 and against 2019–2021, with CIs.
- **Attribution of differences** (owner request; per segment and per year):

  | Driver | Measures |
  |---|---|
  | Direction | excess returns at +60 min, session flat and next open; forward 60-minute return; follow-through share |
  | Volatility | median ATR as a percentage of price; risk in ATR |
  | Costs | cost R per trade; median cost share; gross vs stressed expectancy |
  | Overnight | overnight trades and their net R vs intraday; gap R vs drift; drift-adjusted; excluding excess gaps |
  | Management | TP1, TP2 and TP3 rates; TP1-then-loss count; median MFE and MAE |

- **Context types:** trend expansion, range expansion and transition, descriptive only. Eligibility is unchanged.
- **Verdict on the 2022–2024 portfolio book:**
  - **RECENT STRENGTH:** expectancy ≥ +0.20R, PF ≥ 1.30, DD ≤ 15R, positive without the top 5, at least 2 of 3 years ≥ 0, both instruments ≥ 0, drift-adjusted > 0, and excluding excess gaps > 0.
  - **FAILS:** expectancy ≤ 0 or PF ≤ 1.0.
  - **NOT MATERIALLY DIFFERENT:** otherwise.
- The owner's ultimate objectives (win ≥ 65%, expectancy ≥ +0.30R, PF ≥ 1.75, DD ≤ 15R) are reported alongside.
- **RECENT STRENGTH permits consideration of further validation. It authorises nothing.**
- **Disclosed prior exposure:**
  - 16 transition trades from 2022–2024 are already known;
  - V3_D was evaluated on 2022–2024;
  - 2020–2021 is in-sample.

---

## Frozen files
- **S:** `swing/ps.py`, `swing/test_ps.py` (20 pass), `swing/ps_verify.py`, `swing/ps_contract.json`, recorded in `swing/ps_freeze.sha256`. Separately, `swing/ps_eval.py` is recorded in `swing/ps_eval.sha256`.
- **R:** `b1v3/b1r_contract.json` plus the frozen dependencies, recorded in `b1v3/b1r_freeze.sha256`. Separately, `b1v3/b1r_eval.py` is recorded in `b1v3/b1r_eval.sha256`.
- **Regression:** `test_b1d5.py` and `test_b1t.py` give 29 passed and 1 expected failure. `test_reference_refused_without_authorization` asserts that the B1 T authorisation file is absent; it fails by design since the owner's B1 T approval.
