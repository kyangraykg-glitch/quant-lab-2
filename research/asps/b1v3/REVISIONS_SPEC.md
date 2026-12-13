# B1 V3 breakout revisions: frozen rules and evaluation (before outcomes)

**Basis**
- Owner directive: "B1 V3 — Corrective Review Decisions and Evaluation Authorization". It resolves Q1–Q6 of `REVISIONS_REVIEW.md` (b67d487).
- Code: `rev.py`, frozen here together with this file, `revisions_spec.json`, `rev_feasibility.py`, `test_rev.py` and the feasibility output.

**Scope**
- SPY/QQQ 2016–2021 development data, reserved-session masks.
- Long breakouts (setup A) only. Continuation suspended.
- Three-session holding. Corrected execution, stressed costs.
- No sweeps, no allocation optimization, no new setups or entry restrictions.

## 1. Entries

| Rule | Status |
|---|---|
| Recognition (`fam_a`): close beyond a significant area edge or 1H trendline by 0.15 ATR15; duplicate-level suppression; retest rows unused | kept |
| 1H "structure **and** EMA against" rejection (Q1) | **removed**, via a neutral 1H EMA array in `opportunities_no_e1`. 1H and 4H structure are recorded only. |
| Trigger: close of the bar after j > T | kept |
| Extension: close − T ≤ 0.5·ATR15[q] | kept |
| Breakout-candle acceptance: body ≥ 0.3, close location > 0.5; trigger close location > 0.5 | kept |
| 15m EMA5 > EMA9, EMA warm-up flag | **removed** |
| Displacement: close − EMA20 ≥ 0.5 ATR; 15m EMA-classifier "consolidation" (Q2) | **removed**; no replacement filter |
| ATR availability, 15m/1H structure, area inventory and trendlines (non-EMA initialization) | kept |
| Capped plan: natural minimum, 2.5 ATR cap, room rule, cap = close + 0.25ρ; original stop I − 0.05·ATR15 (Q6) | kept unchanged |

**Checks**
- `rev.intents(..., ema_gates=True)` reproduces `b1v2.intents_a` exactly: verified on 749 intents and 974 pre-events.
- Every intent records its EMA flags (warm, mom, disp, st15_cons) for diagnosis only.
- EMA values stay computed as context.

## 2. Targets and allocation (decision time; Q5)
- **TP1** = anchor + ρ.
- **TP2** = the near edge of the nearest significant area (strength ≥ 2) whose near edge lies above TP1.
- **TP3** = the near edge of the nearest significant area whose near edge lies above the far edge of TP2's area.
- All three come from `zones[jd]`.

**Allocation**

| Targets available | Allocation |
|---|---|
| 3 | 1/3 each |
| 2 | 1/2 each |
| 1 | 100% at TP1 |

- Same total size and initial stop, so the same initial risk. Portions always sum to 1.
- Fractional portions stand in for options contracts; contract rounding is not modelled.

## 3. Stops and exits (one stop per portion)

### Before TP1
Every portion uses the original stop S0.

### Structural reference hierarchy (Q3)
Evaluated at the minute k in which a target executes, using information at or before the start of k (time t₀).

**Tier 1, 15m.** The latest 15m two-bar-fractal swing low that meets all of:
- its extreme is at or after the breakout bar;
- its confirming bar closed ≤ t₀;
- it is **intact**: no 15m close strictly below it up to the last 15m close ≤ t₀.

**Tier 2, 5m (breakout expansion).** The bullish protected low of the audited `sss.structure.track`, run on the 5m bars from the breakout bar's first 5m bar to the last 5m bar closed ≤ t₀:
- a 5m higher low confirmed by a later 5m close above a 5m swing high;
- not closed through since.

A plain 5m fractal does not qualify.

**Candidate stop.** Reference − 0.05·ATR15 at the decision, the same buffer as the initial stop. A tier is **valid** only if all three hold:
1. it is strictly above the portion's current stop (tighter);
2. it is strictly below the low of minute k, so it is below every executable price when it activates at k + 1;
3. it meets the protection requirement below.

If tier 1 is missing or invalid, tier 2 is tried. If neither is valid, the remaining portions exit at the open of minute k + 1, less $0.02.

**Correction room** is defined by structure: the stop sits beyond a confirmed, intact swing. It is never placed at a financial threshold, and no ATR distance threshold is imposed.

### At TP1 (Q4)
The remaining portions all take the selected stop from minute k₁ + 1. The requirement:

> Protected net R = realized TP1 R·w₁ + (remaining weight)·(S − $0.02 − fill)/ρ − $0.04/ρ > 0

### At TP2 (three-target trades)
TP3 must receive a new valid stop:
- strictly tighter than its current stop;
- with protected net R strictly greater than the protected net R just before TP2 executed.

Otherwise TP3 exits at the open of k₂ + 1.

### Same minute
- If TP1 and TP2 execute in the same minute, the two steps are applied in order with the same t₀. TP3 then usually closes, because its stop must tighten again.
- Seen in 7 of 86 feasibility trades. This is conservative and reported.

### Other exits and precedence (frozen `model.evaluate_exit` semantics, per portion)
1. Stop gap at the open → open − $0.02.
2. Target gap → capped at the target.
3. Scheduled exit → open − $0.02, five minutes before the close of the 3rd session.
4. Stop when the minute low ≤ the stop → stop − $0.02. A stop has priority over a target in the same minute.
5. Target on a trade-through of +$0.01.

**Further rules**
- A new stop takes effect from the minute after the target fill. There is no retroactive intrabar change.
- Stops are never loosened.
- No break-even, no trailing between targets, no EMA exit (R1–R3).

### Accounting
- Trade R = Σ wᵢRᵢ, measured on the planned ρ.
- Stressed costs are per share on the full position.
- Every stop event records realized R, remaining weight, remaining risk and protected net R.
- In the portfolio, capacity is held until the last portion exits.

## 4. Outcome-blind feasibility (pre-freeze; `evidence/revisions_freeze/feasibility.txt`)

Measured at each TP1 minute of the Phase 2 MT path (A0 entries, no EMA exit): 86 trades reached TP1, 64 of them with TP2 and 47 with TP3.

| Arm | Runners kept on 15m | Kept on 5m fallback | Closed at TP1 | Protected net R if kept (median) | Median room below the TP1-minute low |
|---|---|---|---|---|---|
| R2 (halves) | 30 | 18 | 16 | +0.30 | 1.75 ATR |
| R3 (thirds) | 22 | 14 | 28 | +0.27 | 1.68 ATR |

- In 11 runner trades, no structure exists at TP1 on either timeframe.
- R3 closes more, because with only a third realized the profit requirement needs a stop nearer the fill.

## 5. Arms

All arms: setup book and portfolio book (1 per instrument, 2 in total).

| Arm | Entries | Management |
|---|---|---|
| **R0** | A0 | Phase 2 C\*: 50/50 TP1/TP2, original stop, 15m EMA exit. Reproduction check vs Phase 2 T / C\* |
| **R1** | A0 | 50/50, original stop, no EMA exit. Reproduction check vs Phase 2 MT |
| **R2** | A0 | 50/50 + structural hierarchy after TP1 |
| **R3** | A0 | thirds, progressive stops after TP1 and TP2 |
| **N0** | EMA-free | R0 management, against A0 under R0 |
| **N1** | EMA-free | R1 management, against A0 under R1 |
| **NM** | EMA-free | the selected management M\* (if beyond R1) |
| **COMBO** | selected entries | M\*, portfolio, against A0 + R0 (Phase 2 C\*) and against A0 + M\* |

## 6. Acceptance and selection (frozen)

**Class** (`phase1.weekly_diff`; week-block bootstrap, 2,000 resamples, seed 7)

| Class | Conditions |
|---|---|
| Supported | Δ > 0, CI lower bound > 0, and expectancy ≥ the comparator's |
| Directionally supported | Δ > 0 and expectancy ≥ the comparator's, with the CI including 0 |
| Not supported | otherwise |

**Guards** (same book as the class, against the comparator):
- realized maximum drawdown not deeper;
- number of positive years not fewer;
- profitable-trade percentage not lower.

**Management M\***
- Start at R1. The removal of EMA exits is an owner decision; R1 vs R0 is only a reproduction.
- R2 is retained if R2 vs R1 (setup book) is at least directionally supported **and** passes all guards.
- R3 is then retained if R3 vs R2 (setup book) passes the same tests.
- Otherwise M\* is the last retained step.

**Entries E\***
- EMA-free if N1 vs A0-R1 (setup book) is at least directionally supported and passes all guards.
- Otherwise A0.

**COMBO**
- E\* × M\*, portfolio book.
- Classified against A0 + R0, with the guards reported.

**Not adopted on outcome:** nothing is adopted because total R or expectancy improved. Every revision is reported as retain, change or reject, with drawdown and its duration, win rate, profit protection, missed winners, added losers and consistency. No promotion.

## 7. Measurements

**Per arm and book**
- Profitable-trade %; TP1/TP2/TP3 attainment.
- Net expectancy; total R; average win and loss; PF.
- Realized and marked drawdown, and drawdown duration.
- Trade frequency; by year and instrument; MFE/MAE; CIs.

**Stop events**
- Counts by tier (15m, 5m, closed) after TP1 and TP2.
- Protected net R: distribution and sum.
- Remaining risk after each target.

**Exits after the targets**
- Giveback after each target, ex-post: MFE beyond the last target filled minus realized.
- Trades that reached TP1 and ended as net losses: expected zero under normal execution; gaps are reported.
- Premature runner stop-outs (ex-post: the runner's target reached later within the window).
- Missed TP2/TP3 among closed runners.

**Entries**
- Opportunity-matched comparisons: recovered winners and added losers.
- Newly admitted subgroups by the EMA gate they would have failed: EMA momentum/warm-up, displacement, **EMA consolidation state (Q2)**, and the removed 1H rejection.

## 8. Verification
- R0 and R1 reproduce the Phase 2 T and MT setup ledgers (legs, exits, R).
- `rev.intents(ema_gates=True)` reproduces A0 intents.
- The engine without adjustment matches `model.evaluate_exit` per leg (test). Synthetic tests cover:
  - the activation minute;
  - never loosening;
  - the 5m fallback;
  - closure;
  - TP3 tightening or closure;
  - stop priority in the same minute;
  - portions summing to 1.
- **On real runs:**
  - Every reference was confirmed and intact at t₀, and stops are below the event-minute low.
  - Both runners tighten after TP1; TP3 tightens again after TP2 or closes.
  - Protected net R is positive after TP1 and increases after TP2.
  - A future-data perturbation of the bars after the target minute leaves the selected stop unchanged (sampled).
  - Initial risk and portion sums are as specified.
  - Portfolio exits are held until the last portion closes.
  - Reserved-session, latency and fill-limit assertions pass.
- Independent critical audit after the run.
