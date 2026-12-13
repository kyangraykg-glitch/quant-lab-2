# B1 V3: selective EMA restoration, R3 runner review and bounded plan

**Basis**
- Owner directive: "B1 V3 — Selective EMA Restoration and Strategy Improvement", after independent review of `44c4021`.

**Status: review and proposal only.**
- No new configuration was evaluated and no new strategy outcome was computed.
- Sources:
  - the existing R3 setup ledger, re-run only to recover per-portion stops and stop logs (identical to the committed ledger on every compared column);
  - outcome-blind decision counts;
  - the committed `evidence/revisions/` ledgers.
- Script: `rev2_review.py`. Output: `evidence/restoration_review/` (`review.txt`, `r3_trade_events.csv.gz`, `r3_runner_portions.csv.gz`, `a0_r3_context.csv.gz`).

**Scope**
- SPY/QQQ 2016–2021 development data, reserved masks.
- Long breakouts only; continuation suspended.

**In-sample caveat.** Every figure here comes from data already used for development. R3 itself was preferred after its results were seen. Nothing below is independent validation.

## 1. Corrective review findings

### 1.1 What "restoring" means
The original A0 entry already is the requested set:
- 15m EMA5 > EMA9 as a *state*, with the EMA warm-up flag (100 bars);
- displacement: close − EMA20₁₅ ≥ 0.5 ATR15;
- the combined 1H rejection (1H structure bearish **and** 1H EMA alignment against);
- the 15m EMA-classifier consolidation gate.

A0 has none of the following, and none is added:
- no fresh-crossover requirement (`engine_v2._mom` tests e5 > e9, not a cross);
- no all-timeframe alignment requirement (4H is recorded only, in `gradeA`).

With R3 management there is no EMA exit. **The development comparison A0 × R3 is the arm already evaluated as "R3"**: +14.65R setup book, +16.10R portfolio book. That figure is in-sample.

### 1.2 Runner management (R3 path)
Basis: setup book, 153 A0 trades; 86 reached TP1; 64 had at least 2 targets.

| After TP1 | Trades |
|---|---|
| Runner stops raised to a 15m reference | 23 |
| Raised to a 5m expansion reference | 12 |
| Closed, no valid stop | 24 |
| TP1 and TP2 filled in the same minute | 5 |

**Why runners closed at TP1 (24 trades)**

| Reason | Trades | Notes |
|---|---|---|
| No confirmed structure yet on either timeframe | 10 | TP1 arrives fast: closed trades median 7 15m bars after the breakout vs 13 for kept trades |
| Structure present but deeper than the protection floor (the lowest stop that keeps the whole trade net-positive after costs) | 13 | |
| Structure present but not below the TP1-minute price | 1 | |

The thirds allocation drives the floor: only 1/3 is banked at +1R, so the floor sits at fill − 0.41R (median) vs fill − 0.79R with halves. Measured below the TP1-minute low, that is 1.83 ATR (thirds) vs 2.70 ATR (halves). References that were kept sat a median 1.92 ATR (15m) / 1.26 ATR (5m) below that low. References that were too deep sat 2.20 / 1.52 ATR below.

**Raised-stop exits (24 runner portions)**
- **None was an ordinary correction then target.** By the classification rule, all 24 saw a 15m close below the reference before the target or the end of the window.
- 10 closed below the reference within the same 15m bar as the stop.
- Only 4 reached their target later anyway; 2 of those 4 were wick-only stop-outs.
- Room at activation: median 1.5 ATR below the TP1-minute low. Stops were **not** placed inside normal correction territory.

**The "35 premature runner stops" reported earlier are mostly entry failures**, not runner management. 81 of the 105 runner-portion stop-outs happened at the original stop **before** TP1.

**Closed runner portions (46)**

| Path after closure | Portions | Of which the path stayed above the protection floor until the target |
|---|---|---|
| Target later reached before the original stop | 28 | 17 |
| Original stop later reached | 11 | 0 |
| Neither | 7 | 6 |

- By reason: "no structure yet" 16 portions (12 later reached target, 8 of them above the floor); "structure present" 27 portions (15 later reached target, 8 above the floor).
- Closed portions realized a mean of +1.05R per portion (exit near TP1).

**Profit giveback, quantity-weighted** (Σ wᵢ·(highest high from entry to portion i's exit − its exit price)/ρ)

| Trades that reached TP1 | Median | Sum |
|---|---|---|
| All TP1 trades | 0.23R | 43.8R |
| Single target | 0.09R | |
| Halves | 0.51R | |
| Thirds | 0.25R | |

**Realized profit and remaining risk**
- At TP1 the median realized R is +0.33 (thirds) / +0.49 (halves). Remaining risk after TP1: median 0.23R.
- After TP2 the median remaining risk is −0.13R: the TP3 stop sits above the fill.
- Median protected net R is +0.28 after TP1 and +1.06 after TP2 (13 TP2 events: 5 kept on 15m, 5 on 5m, 3 closed).

**Causality, with structure regenerated.** The 15m two-bar fractals are regenerated from perturbed 15m bars, and the 5m swings from perturbed 5m bars, with all bars after t₀ replaced by nonsense. 40/40 sampled TP1 stop events select the same 15m and 5m references. This closes the gap noted in `REVISIONS_REPORT.md` §3.6.

### 1.3 Entry quality (A0 entries, existing ledgers; descriptive)
- **Immediate failure.** 30 of 153 trades never reached +0.25R and 48 never reached +0.5R. This repeats Phase 1 and the corrective review: winners and failures look alike at entry.
- **2016.** 29 trades, −13.45R, TP1 34.5%; 10 never reached +0.25R. Both instruments lose (QQQ −5.86, SPY −7.59).
  - In every one of these trades the EMA-classifier state is "unavailable" (250-session warm-up), so the consolidation gate was inactive throughout 2016.
  - The "unavailable" group is the worst st15 group: −13.45R, 34.5% TP1, 34.5% never reaching +0.25R, against 56–64% TP1 for the classified states.
  - Regime and the missing gate cannot be separated.
- **Higher-timeframe context.**
  - st1h: bearish +15.6R (44 trades, 66% TP1), bullish −0.8R, neutral −0.1R. This contradicts any mandatory 1H alignment and supports the owner's decision not to require it.
  - st4h: bearish −1.2R, neutral +11.4R, bullish +4.4R. No evidence for a 4H rule.
- **Premature vs delayed entries** (entry above T, by tercile):

| Tercile | Median entry above T | Net R | TP1 |
|---|---|---|---|
| Low | 0.14 ATR | +6.0 | 51% |
| Mid | 0.34 ATR | +12.4 | 63% |
| High | 0.51 ATR | −3.7 | 55% |

  A delayed-entry hypothesis only. The earlier 5m earlier-entry attempt (focused cycle A1) was not supported.
- **SPY vs QQQ.** Under A0 entries the two are similar: SPY +9.35R, QQQ +5.36R. The large divergence (QQQ −26.5R) belonged to the EMA-free admissions, which are now withdrawn. 7 sessions had trades on both instruments (14 trades, +4.72R). No instrument rule is justified.
- **Time of day.** Nothing material: 76 fills 10–12 h ET +11.2R; 49 fills 12–14 h +4.3R; 26 fills 14–16 h +1.5R.

**Redundancy** (outcome-blind; 1,097 EMA-free candidate rows that pass breakout-candle acceptance)
- 243 fail momentum/warm-up, 298 fail displacement and 80 are in the consolidation state.
- Only 10 rows fail momentum while passing displacement; 65 fail displacement while passing momentum. **Momentum is almost a subset of displacement.**
- Neither is redundant with candle acceptance: every row counted here passes candle acceptance.
- Outcome evidence (previously observed, N1): the momentum- and displacement-failing admissions lost −16.8R and −14.1R. The EMA gates remove losers that the price-action checks admit.

### 1.4 The consolidation-classifier gate (Configuration 1)
- **Correction to the earlier evidence.** The "21 trades, +7.0R" group in `REVISIONS_REPORT.md` overlapped the other removed gates. With momentum, displacement and the 1H rejection restored, **only 7** of the previously observed N1 trades are admitted solely by removing the consolidation gate (+2.17R, 4 profitable, R1 management). That is small and not independent.
- **Outcome-blind effect:**
  - 479 → 513 opportunities with an intent;
  - **34 new opportunities**, all 2017–2021 (2016 unchanged because the classifier is unavailable): 20 SPY, 14 QQQ;
  - in 4 A0 opportunities the first intent moves to an earlier row, which changes those entries.
- **Contradictory evidence.** The one period without the gate (2016, "unavailable") is the worst period. This is confounded with regime, but it is the only direct observation of trading without the gate.

## 2. Exact proposed revisions

| # | Revision | Exact rule |
|---|---|---|
| E | Entries = original A0 | Recognition with the combined 1H structure-and-EMA rejection; trigger close > T; EMA warm-up; 15m EMA5 > EMA9; extension ≤ 0.5 ATR; candle acceptance; displacement ≥ 0.5 ATR from EMA20. No EMA exit, crossover requirement or all-timeframe alignment. 4H/1H EMA and structure recorded as context. |
| M | Management = R3 unchanged (`rev.py` `R3`, frozen at 560a421) | TP1 = +1R planned; TP2/TP3 = next distinct significant structural destinations; thirds / halves / full fallbacks; independent stops; after TP1 the 15m → 5m hierarchy with protected net > 0, else close; after TP2, TP3 tighter with protected net increasing, else close; never loosened; original initial stop; corrected execution; three sessions; portfolio 1/instrument, 2 total. |
| C1 | Remove only the EMA-classifier consolidation gate | As E, without `st15 ≠ consolidation`. The EMA20 displacement half of `chk_displacement` stays. Everything else unchanged. |
| C2 | Runner correction | **Not proposed** (§3.2). |
| C3 | Combination | **Not proposed** (C2 absent). |

**Implementation.** `rev.intents` cannot express C1. A new module `rev2.py` would add an `intents` variant whose gates are A0's minus the consolidation state, and must reproduce `B.intents_a` exactly when the gate is kept (a test). `rev.py` stays frozen.

## 3. Supporting and contradictory evidence

### 3.1 C1, remove the consolidation gate
| | Evidence |
|---|---|
| **Root cause addressed** | An EMA-derived regime classifier that blocks breakouts labelled "consolidation". Its 250-session warm-up leaves 2016 ungated. It is an opaque, hard-to-reproduce manual rule. |
| **Supporting** | 7 previously observed trades, +2.17R (in-sample, small). Simplification: one fewer EMA-classifier dependency, better manual reproducibility. |
| **Contradictory** | The only ungated period (2016) is the worst; confounded with regime. |
| **Previous attempts** | E5 removed with all EMA gates (N1): rejected overall. The consolidation subgroup was the only positive one, but overlapped other gates. |
| **Redundancy** | Partial: compression is already partly addressed by displacement (≥ 0.5 ATR from EMA20). 80 candidate rows are in the consolidation state. |
| **Unintended consequences** | 4 A0 entries move earlier, changing A0 trades as well as adding new ones. |
| **Added losers / missed winners** | 34 new opportunities; outcomes unknown beyond the 7. |
| **Simpler alternative** | Keep A0 unchanged. |
| **Advances the objective?** | Only marginally. At most a few R on 34 opportunities. It cannot move win rate or PF materially toward the targets. |

### 3.2 C2, runner correction: evidence insufficient, not proposed
- **Best candidate considered:** when no valid structural stop exists at TP1, hold the runners at the protection floor until a structural reference forms, instead of closing them.
- **For:** 17 of the 46 closed portions later reached their target without trading below the floor.
- **Against:** 23 would have traded below the floor first, or later hit the original stop. Each of those would turn a closure banked near +1R into a portion at the floor, where the whole trade ends roughly flat. 6 portions end with neither; their outcome is unknown.
- **Further problems:**
  - The floor is a financial level, not structure, which conflicts with the owner's "do not force stops into normal correction territory / no arbitrary floor".
  - It also would not address the 10 no-structure cases differently from the 13 deep-structure cases.

**Other runner candidates**

| Candidate | Why not |
|---|---|
| Wider or close-based runner stops | Unsupported: no raised-stop exit was an ordinary correction then target, only 4 of 24 reached their target later, and room was already 1.5 ATR |
| Accepting plain 5m fractals | Owner-excluded (Q3); 16 no-structure portions is too few |
| Special handling of same-minute TP1/TP2 | 7 trades |

**Conclusion:** R3's runner stops are mostly doing what they were designed to do. Its remaining weakness is the 24 closures at TP1. The evidence does not show a better rule without trading profit protection for runner reach. **Configurations 2 and 3 are therefore not proposed**, as the directive requires.

### 3.3 Entry quality
No new filter is proposed.
- No feature separates the 30 immediate failures from winners at entry: Phase 1, the corrective review and §1.3 agree.
- The leads are hypotheses: delayed entries (high extension tercile), the 2016 "unavailable" state, and the st1h bearish strength.
- Each would be a new mandatory restriction fitted to outcomes already seen.

## 4. Recurring problems and regressions

| Problem | Status |
|---|---|
| 2016 losses (−12 to −16R in every A0 arm) | **Unresolved.** No proposed change addresses them, and C1 leaves 2016 unchanged |
| Drawdown 2016–2019 (16.6–22.6R, about 1,700–1,850 underwater days) | Unresolved; above the 15R objective |
| Entry failures (30 of 153 never +0.25R) | Unresolved; the primary weakness |
| TP1-then-net-loss | Resolved by the R3 protection rule (13 → 0) |
| Runner reach (TP2 21.6%, TP3 13.3% under R3) | Structural limitation of protected runners. 24 closures at TP1 |
| EMA-free regressions (QQQ −26.5R, DD 42R) | Withdrawn by restoring the gates |
| **Objectives** | A0 × R3 portfolio: 57.5% / +0.110R / PF 1.22 / DD 18.6R, against 65–75% / +0.30R / 1.75–2.0 / ≤ 15R. **C1 cannot close this gap.** The gap lies in entry quality, which no current evidence lets us improve with a justified rule. |

## 5. Bounded evaluation plan (if authorized)
- **Comparison:** A0 × R3 (development candidate).
- **Benchmarks:** A0 × R1 (previously selected) and A0 × R0 (Phase 2 C\*).
- **One new configuration:** C1 × R3.
- Setup and portfolio books; SPY/QQQ 2016–2021 development data, reserved masks.
- Original initial stop, corrected execution, stressed costs, three sessions, portfolio 1/instrument and 2 total. No sweeps.
- **Verification**
  - `rev2.intents` with the gate kept reproduces A0 intents exactly.
  - A0 × R3 reproduces the committed R3 ledgers (setup and portfolio).
  - Stop-event audits as in the last cycle.
  - Perturbation with structural regeneration (15m fractals and 5m swings).
  - Portion sums, initial risk, reserved sessions, latency and fill-limit checks.
- **Measurements:** as in `REVISIONS_SPEC.md` §7, plus:
  - quantity-weighted giveback;
  - realized and remaining risk after each target;
  - C1-only trades (new opportunities and moved entries) by year and instrument, with MFE/MAE.

## 6. Predetermined selection and rejection criteria (C1 vs A0 × R3, setup book)

**Retain C1 only if all of these hold:**
1. Class at least "directionally supported" (`phase1.weekly_diff`, week-block bootstrap, 2,000 resamples, seed 7).
2. Realized maximum drawdown not deeper.
3. Positive years not fewer.
4. Profitable-trade percentage not lower.
5. The C1-only trades (new and moved) have positive net R in aggregate.

**Otherwise:** reject C1 and keep A0 entries.
- The portfolio book is reported with the same guards; a failure there is flagged for review.
- Nothing is promoted. Any result is in-sample and is not presented as validation, because 7 of the admitted trades have already been observed.

## 7. Unresolved questions
1. **Is C1 worth running at all?** Its maximum effect is small (34 opportunities), it is partly pre-observed, and it cannot materially move the objectives. The alternative is to keep A0 entries and use the cycle on entry-quality research.
2. **The 4 moved A0 entries.** Removing the gate lets 4 A0 opportunities fire on an earlier row. Proposed treatment: part of C1, reported separately. Confirm.
3. **Configuration 2.** It is not proposed because the evidence is mixed (17 for, 23 against). Does the owner want the "hold at the protection floor until structure forms" rule tested anyway, as an explicit hypothesis test?
4. **The momentum gate** is almost a subset of displacement (it binds alone on 10 rows). The owner asked to restore it; it is kept. Should a later simplification remove it for manual reproducibility?
5. **Entry quality, 2016 and drawdown.** These remain the binding constraints on the objectives. A further entry cycle would need a hypothesis from outside the already-used 2016–2021 outcomes, or authorization to use reserved validation data. The latter is not requested here.
