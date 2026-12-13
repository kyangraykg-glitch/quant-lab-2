# B1 V3 breakout strategy revisions: corrective review, proposed rules and evaluation plan

Owner directive: "B1 V3 — Breakout Strategy Revisions".

**Status: review and design only.** No new strategy outcome was computed, and no historical evaluation was run. The evidence comes from three sources:
- decision-level counts, which are outcome-blind;
- the existing Phase 1, focused and Phase 2 ledgers;
- a feasibility check of the proposed post-TP1 stop, which uses each trade's path only up to its TP1 fill.

Script: `rev_review.py`. Output: `evidence/revisions_review/` (`review.txt`, `gate_funnel.csv.gz`, `quality_A0.csv.gz`, `runner_stop_feasibility.csv.gz`).

**Scope.** Breakout only (setup A, long). Continuation remains suspended. Data: SPY/QQQ 2016–2021 development data, reserved-session masks. All benchmarks, code and evidence are preserved.

## 1. Summary

1. **EMA dependencies.** The breakout path has five mandatory EMA dependencies:
   - a 1H EMA term in the recognition rejection;
   - 15m EMA5 > EMA9 momentum;
   - the EMA warm-up flag;
   - 20 EMA displacement;
   - the EMA-classifier "consolidation" state.

   There is also the 15m EMA exit. All six are removed in the proposed rules (§3). Removing the entry gates admits **247 more decision opportunities** (726 vs 479). After the unchanged plan checks, **282 vs 177** qualify.
2. **The 1H thesis and consolidation avoidance are implemented through EMAs today.** Removing the EMA part leaves two owner decisions (§7, Q1–Q2):
   - The 1H rule rejects only when the 1H structure **and** the 1H EMA are both against the trade.
   - The consolidation state comes from the EMA classifier.
3. **2016.** The consolidation check was **inactive for every 2016 trade**. The EMA classifier needs 250 sessions of history, so its state is "unavailable" throughout 2016, the first data year. 2016 has a 34% TP1 rate, against 55–67% in other years. Regime and this missing check cannot be separated, but removing the check makes every year like 2016 in this respect. This is the main risk of the EMA removal.
4. **Breakout quality.** For A0, the trades that reached TP1 and those that did not look alike at entry:
   - breakout-candle body and close location;
   - entry extension;
   - stop distance;
   - pre-break compression;
   - volatility.

   48 of the 68 failures never reached +0.5 R. The existing evidence does not support adding any new confirmation rule. The weak patterns (§4) are hypotheses.
5. **Initial stops.** Of the 62 A0 stop-outs:
   - 25 were genuine failures;
   - 18 were stop placement (a deeper structure held);
   - 13 were ordinary penetrations (no 15m close below the reference);
   - 6 were premature entries.

   Stop distance does not separate the classes: medians 1.31–1.49 ATR. A uniform change is not justified. No initial-stop change is proposed for this cycle (§5).
6. **Foreseeable design flaw, corrected before testing.** The audited 15m *protected* low at the moment of TP1 lies below the original stop in most trades (median 2.2 R below the fill). Used as the runner stop, it would be feasible in only **12 of 63** runner trades.

   The corrected reference is the latest confirmed 15m swing low formed after the breakout bar. It is feasible in **25 of 63**; the other 38 runner trades would close at TP1 under the owner's fallback. A 5m reference would be feasible in **40 of 63**, but the directive specifies 15m (Q3).

## 2. EMA dependency inventory (breakout path, as executed by A0)

| # | Dependency | Where | Effect today | Proposed |
|---|---|---|---|---|
| E1 | Opportunity rejected if the 1H structure is bearish **and** the 1H EMA alignment is −1 | `engine_v2.fam_a` (recognition) | 825 of 6,124 long opportunities rejected | Remove the EMA term (Q1 decides the structure term) |
| E2 | 15m EMA5 > EMA9 at the trigger bar | `engine_v2._trigger` (`_mom`) | Binds on 192 of the 247 newly admitted opportunities | Remove |
| E3 | EMA warm-up flag (first 100 bars after a data restart) | `engine_v2._trigger` (`warm`) | Indirect EMA dependency | Remove |
| E4 | Close − EMA20₁₅ ≥ 0.5·ATR15 (displacement) | `engine_v3.chk_displacement` | Binds on 212 of the 247 | Remove |
| E5 | 15m EMA-classifier state ≠ "consolidation" | `engine_v3.chk_displacement` | Binds on 53 of the 247; unavailable for all of 2016 | Remove the EMA classifier (Q2 decides any price replacement) |
| E6 | Exit at the first opposing 15m EMA alignment | `model.evaluate_exit` (`al15`) | 6 A0 exits; cuts 18 Phase 2 runners | Remove |
| — | `gradeA` (1H EMA, 4H state) | recorded only | No decision effect | Keep as a record |

"Binds" counts the 247 opportunities that are admitted only without the EMA gates; several gates often bind together. The EMA5/9/20 values and classifier states stay **recorded at every decision and exit** as context, with no decision effect.

Kept unchanged:
- 4H/1H structure records;
- significant areas and trendlines;
- breakout recognition: close beyond the edge by 0.15 ATR;
- breakout-candle acceptance: body ≥ 0.3, close in the upper half, trigger close in the upper half;
- extension ≤ 0.5 ATR beyond T;
- original structural stop;
- room rule, natural minimum and 2.5 ATR cap;
- corrected execution and costs.

**4H context does not bind in today's breakout path.** It is only used in `gradeA`. Making it binding would be a new restriction, so none is proposed.

## 3. Proposed exact rules (pending answers to Q1–Q6)

### 3.1 Entry
- Unchanged A0 recognition, acceptance, extension and plan checks, minus E1's EMA term and E2–E5.
- **Q1:** the 1H thesis without EMA.
- **Q2:** consolidation avoidance without EMA.
- No 5m entry.

### 3.2 Position, targets and allocation (decision time only)

**Targets**
- **TP1** = the planned target, anchor + ρ (+1 R).
- **TP2** = the near edge of the nearest significant area (strength ≥ 2) whose near edge lies above TP1. This is Phase 2's TP2.
- **TP3** = the near edge of the nearest significant area whose near edge lies above the **far edge of TP2's area**.
- All three come from the decision-time inventory `zones[jd]`, with no R multiple.

**Allocation**

| Targets available | Allocation | Share of A0 runner trades (Phase 2 trades that reached TP1) |
|---|---|---|
| 3 | 1/3, 1/3, 1/3 | 46 of 63 |
| 2 | 1/2, 1/2 | 17 of 63 |
| 1 | 100% at TP1 | — |

Total size and initial stop are unchanged, so initial risk is unchanged. The portions always sum to the position.

### 3.3 Stops (one per portion)
- **Before TP1:** every portion uses the original stop S0 = I − 0.05·ATR15.
- **At the TP1 fill** (minute k₁):
  1. **Reference L₁:** the price of the latest 15m two-bar-fractal swing low whose extreme bar is at or after the breakout bar and whose confirming bar closed at or before the start of minute k₁. This is the first higher low of the breakout leg, known before the fill. Candidate S₁ = L₁ − 0.05·ATR15, using the same buffer and ATR as the initial stop.
  2. **Valid if** S₁ > S0 (tighter), S₁ < TP1, and the profit floor holds:

     w₁·(TP1 − fill)/ρ + (1 − w₁)·(S₁ − $0.02 − fill)/ρ − $0.04/ρ > 0

     where w₁ is the TP1 share. This means the whole trade is net positive after stressed costs if the runners stop normally.
  3. **If valid:** both runners take S₁ from minute k₁+1. Nothing changes retroactively within minute k₁.
  4. **If not valid,** or no such swing low exists: the remaining portions exit at the open of minute k₁+1, less $0.02. This is the owner's "close the affected remaining portion" fallback. The stop is never placed at the financial floor itself.
- **At the TP2 fill** (minute k₂, TP3 portion only):
  - L₂ = the latest such swing low confirmed at or before the start of k₂; S₂ = L₂ − 0.05·ATR15.
  - New stop = max(current stop, S₂) when S₂ < TP2. It is never loosened.
  - Effective from k₂+1.
  - The protected profit rises automatically, because TP2 is realized above the runner's stop.
- **Ruled out:** break-even moves, continuous trailing, EMA exits, stops widened after entry.

### 3.4 Exits and precedence
- Frozen minute semantics apply to every portion:
  - a stop gap at the open exits at the open − $0.02;
  - a target gap is capped at the target;
  - a stop is hit when the minute low ≤ the stop, filled at the stop − $0.02, and takes priority over a target in the same minute;
  - a target fills only on a trade-through of +$0.01.
- Several targets can fill in one minute: resting limits.
- Scheduled exit: 5 minutes before the close of the 3rd session, retained.

### 3.5 Accounting
- Trade R = Σ wᵢ·Rᵢ.
- Stressed costs are per share on the full position.
- Realized R and remaining risk are recorded at every event.
- Portfolio capacity is held until the last portion closes.
- Fractional portions stand in for options contracts:
  - 3 targets need at least 3 contracts;
  - with fewer, the allocation must be rounded; for example, 2 contracts gives 1/2 and 1/2.
  - Contract execution is not modelled.

## 4. Breakout quality: existing evidence (A0, 153 setup trades)

Sources: the Phase 2 G0 ledger and decision-time features in `quality_A0.csv.gz`.

**TP1 reached (85) vs not (68): medians at entry**

| Feature | Reached TP1 | Did not | Interpretation |
|---|---|---|---|
| Breakout-candle body and close location | 0.77 / 0.87 | 0.73 / 0.87 | No difference |
| Entry above T | 0.35 ATR | 0.34 ATR | No difference |
| Stop distance | 1.46 ATR | 1.39 ATR | No difference |
| 16-bar range before the break | 4.5 ATR | 4.1 ATR | Tight pre-break ranges were weaker: lowest tercile 47% TP1 vs about 60% (hypothesis) |

**Follow-through**
- The failures failed fast: median MFE 0.29 R, MAE 1.08 R.
- 48 of the 68 never reached +0.5 R, and 30 never reached +0.25 R.
- These are breakouts that did not expand. Management cannot fix them.

**Patterns (hypotheses, small samples, multiple comparisons)**

| Pattern | TP1 rate |
|---|---|
| Decision before 10:00 ET (17 trades) | 29% |
| Decision 10:00–11:00 (33 trades) | 48% |
| Decision after 11:00 | about 60% |
| 1H structure bearish at entry (44 trades) | 64% |
| 1H structure bullish (47 trades) | 53% |
| 1H EMA against (26 trades) | 65% |
| Breakout candle larger than 1.3 ATR | 53% |
| Breakout candle smaller than 1 ATR | 65% |

These patterns mean:
- Breakouts against 1H structure (reversal breakouts) did **not** underperform.
- Large breakout candles did **not** help, which argues against a momentum gate.
- None of them justifies a new restriction.

**2016**
- 29 trades, 34% TP1, −12.7 R in the setup book.
- 2016 trades had slightly lower extension and compression; nothing distinguishes them structurally.
- The 15m consolidation state was "unavailable" for **all 29**. The classifier needs 250 sessions, so the consolidation check never applied in 2016.
- Within 2016, trades with bullish 4H (6 trades) and bullish 1H (8 trades) had the lowest TP1 rates: 17% and 25%.
- **Hypothesis, not a finding:** in 2016, breakouts out of compression (unfiltered) and in a choppy regime were weaker. No year-specific rule is proposed.
- The evaluation will report the outcomes of decisions that the EMA consolidation state blocks in 2017–2021 and that the no-EMA arm admits. That tests this hypothesis directly.

**Existing rules: insufficient, redundant or too restrictive?**
- **Room rule:** removes trades of average quality (Phase 2 A2). Kept by owner decision.
- **2.5 ATR cap:** removes losers consistently (Phase 1).
- **Natural minimum:** neutral.
- **EMA gates:** restrict about a third of decisions. Their value is untested on outcomes; this cycle tests it.

## 5. Initial stop placement (existing A0 stop-out classes, focused cycle)

| Class (definition, ex-post) | n | Median stop distance |
|---|---|---|
| Genuine failure: target never regained within the window | 25 | 1.39 ATR |
| Stop placement: closes below the reference, but price held above a deeper structural reference before regaining | 18 | 1.35 |
| Ordinary penetration: wick through the stop, no 15m close below I, target later regained | 13 | 1.31 |
| Premature entry | 6 | 1.49 |

**What the reference is.** The initial reference I is the broken level − 0.25 ATR. This is a breakout-failure reference: back under the broken area means the breakout failed. It is meaningful for the thesis "the break holds".

**What the classes show**
- 37 of the 62 stop-outs later regained the target. 31 of them were stop placement or ordinary penetration.
- Stop distance does not distinguish them, so a uniform wider or tighter stop cannot help. This is consistent with S1's failure.
- The 13 ordinary penetrations suggest a **close-based** invalidation (exit on a 15m close below I) with a farther catastrophe stop. That is a separate, risk-changing design (gap and tail exposure) and **not proposed for this cycle**. The owner's instruction is to preserve the initial stop during management comparisons.
- It is listed as a candidate for a later, isolated test (Q6).

## 6. Evaluation plan (not run; for authorization)

All arms use A0's corrected execution, stressed costs and 3 sessions.

**Matched-entry management ladder** (identical A0 setup-book entries; original initial stop)

| Arm | Management | Status |
|---|---|---|
| R0 | Phase 2 C\*: 50/50 TP1/TP2, 15m EMA exit | **Previously observed**: reproduction check only, not validation |
| R1 | R0 without the EMA exit | **Previously observed** as Phase 2 cell MT: reproduction only |
| R2 | R1 + post-TP1 structural runner stop (§3.3; 2 targets) | New |
| R3 | R2 with TP3: 1/3 allocations, progressive stops after TP1 and TP2 (§3.2–3.3) | New |

**Comparisons and classes**
- Comparisons: R2 vs R1, R3 vs R2, and R3 vs R0.
- Classes as in Phase 1 §4: week-block bootstrap, 2,000 resamples, seed 7.

| Class | Conditions |
|---|---|
| Supported | Δ > 0, CI lower bound > 0, and expectancy ≥ the comparator's |
| Directionally supported | Δ > 0 and expectancy ≥ the comparator's, with the CI including 0 |
| Not supported | otherwise |

**Entry change (not matched)**
- **N0:** EMA-free entries (§3.1, after Q1/Q2) under R0 management, vs A0 under R0.
- Opportunity-matched:
  - winners recovered and losers admitted;
  - changed decision bars;
  - the separate subgroup "blocked by the EMA consolidation state in 2017–2021".
- **N1:** N0 entries under the management selected below. Descriptive, unless the rules below select it.

**Combination (portfolio, chronological)**
- The selected management = the deepest ladder step where every step from R1 onward is at least directionally supported. R1 qualifies only by reproduction.
- The selected entries = N0 if it is at least directionally supported vs A0, else A0.
- That one combination is run in the portfolio book against A0 + R0 and A0 + Phase 2 C\*.

**Metrics** (directive §9)
- Profitable-trade % and TP1/TP2/TP3 attainment, reported separately.
- Expectancy, net R, average win and loss, PF.
- Maximum drawdown and its duration.
- Giveback after each target.
- TP1-then-net-loss trades.
- Premature runner stop-outs, and missed TP2/TP3 (ex-post labels).
- Runner fallback closures (§3.3, step 4) and their later paths.
- Recovered winners and admitted losers.
- Trade frequency; by year and instrument; MFE/MAE; CIs.

**Integrity checks**

*Reproduction and equivalence*
- R0 and R1 reproduce Phase 2 C\* and MT exactly.
- A new multi-leg exit engine, with stop adjustment disabled, reproduces `model.evaluate_exit` leg by leg.

*Synthetic tests*
- Stop updates take effect only from the minute after the target fill.
- Stops are never loosened.
- Stop priority holds in the same minute.
- Targets in one minute.
- Gaps through a raised stop.
- The fallback closure.
- Portions sum to the position.

*Causal references*
- L₁ and L₂ are confirmed strictly before their minute.
- A future-data perturbation leaves the references unchanged.
- TP1/TP2/TP3 equal the decision-time inventory.

*Risk and accounting*
- Initial risk is unchanged.
- Realized and remaining R are accounted at every event.
- Portfolio capacity is held until the final portion closes.

**What this plan does not do**
- No sweeps.
- No allocation optimization.
- No new setups.
- No 4-session holding (retained at 3).
- No initial-stop change.

## 7. Unresolved questions (owner / independent review)

**Q1. The 1H thesis without EMA.** Today's rule rejects a breakout only when the 1H structure **and** the 1H EMA are both bearish.
- **(a) Drop the rejection.** This is the literal removal of the EMA requirement; the 1H state is recorded only.
- **(b) Reject whenever the 1H structure is bearish.** This *adds* rejections: 1,406 currently admitted opportunities, plus 825 already rejected.

Evidence: A0 trades taken with a bearish 1H structure reached TP1 at 64%, the best subgroup. **Recommendation: (a)**, because (b) is a new restriction that contradicts the evidence. The 1H "directional thesis" then rests on the breakout of a significant area itself.

**Q2. Consolidation avoidance without the EMA classifier.**
- **(a) Rely on the existing price-based recognition:** a significant area or trendline closed beyond by 0.15 ATR with an accepted candle, and no separate state.
- **(b) A price-only analogue** of the frozen definition: 15m range compression at or below its trailing 25th percentile. This adds a 250-session warm-up and a new restriction.
- **(c) A structural test:** close above the latest confirmed 15m swing high. It removes 323 of 726 decisions, so it is over-restrictive.

**Recommendation: (a)**, with the 2016 caveat (§4) tested explicitly through the "blocked by st15" subgroup.

**Q3. Runner-stop reference timeframe.** The directive specifies 15m. With 15m, about 60% of runner trades (38 of 63) have no feasible structural stop at TP1 and would close their runners at TP1. A 5m post-breakout swing low is feasible in 40 of 63, with a median stop 0.14 R below the fill and 1.6 ATR of room. **Recommendation:** keep 15m as directed. Count the fallback closures and report their later paths, so the owner can decide on 5m in a later cycle. Testing both now would be a variant search.

**Q4. Profit floor.** Strictly > 0 after stressed costs under normal stop execution (stop − $0.02), with no extra margin. Confirm this, or specify a margin.

**Q5. Fallback when TP3 or TP2 is missing.** Use 1/2–1/2 or 100% as in §3.2. Confirm this rather than, for example, 1/3 at TP1 with 2/3 at TP2.

**Q6. Close-based initial invalidation** (§5). Defer to a separate, isolated cycle?

## 8. Independent critical review (pre-implementation)

**Root causes**
- The EMA removal addresses the owner's design principle and a measured restriction: a third of decisions.
- It does not address the fast-failure root cause: 48 of 68 failures never reached +0.5 R. No evidence-backed entry fix for that exists yet.
- The runner and stop changes address giveback and the EMA cuts (Phase 2: 18 runners cut, 6 later reached TP2). They do not address TP1 failures.

**Supporting and contradicting evidence**
- *Supporting:* Phase 2 showed the runner adds value, and more so without the EMA exit.
- *Contradicting:*
  - The A2 experience: more trades of average quality bring deeper drawdown, and EMA removal adds about 105 qualified decisions.
  - 2016, the year with the consolidation check inactive, is the worst year.

**Previous similar changes**
- Partial profits failed in ASPS Strategy A and MPO, on losing entries.
- A 1H protected-structure stop failed to bind (Phase 2). That is why the runner stop uses a post-breakout swing, not the protected low (§1.6).

**Foreseeable flaws already corrected**
- The protected-low reference: feasible in only 12 of 63.
- The TP3 overlap: TP3 is defined beyond the far edge of TP2's area, not the near edge.

**Remaining risk: a too-tight stop**
- The 15m post-breakout swing low sits a median 0.32 R below the fill and about 1.9 ATR below TP1. That is wide enough for ordinary corrections, but it is still a hypothesis.
- The 5m alternative (0.14 R below the fill) is tighter and was not chosen.

**Complexity and reproducibility**
- Three targets, two stop updates and a fallback can be reproduced by hand from 15m fractals and the area list.
- It is more complex than Phase 2's 50/50. The R3 vs R2 comparison must justify that complexity.

**Progress toward the objectives**
- The best observed configuration (Phase 2 MTH, +0.080 R/trade portfolio) remains far from +0.30 R, PF 1.75 and a 65–75% win rate.
- Management changes cannot close that gap. Entry quality (§4) remains the main unresolved problem, and no validated fix exists.

Stopped for independent ChatGPT review and owner authorization. No historical evaluation will be run before authorization.
