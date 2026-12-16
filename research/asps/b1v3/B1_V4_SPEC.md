# B1 V4: consolidated breakout strategy specification

**Status: draft for independent review.**
- Not frozen, not implemented, not backtested.
- Freezing it would not authorize execution.

**Basis:** owner directive "B1 V4 — Consolidated Strategy Development Directive" and the reviewer's "B1 Blind Chart Review — Overall Answers".

**Evidence used (existing only; no new historical evaluation):**
- every B1 V3 cycle report and ledger in `research/asps/b1v3/`;
- the blind-review key and outcome ledger.

**Frozen benchmark:** A0 × R3. Setup book: 153 trades, +14.65R, +0.096R per trade, 56.9% profitable, PF 1.19, max drawdown 22.45R. Portfolio book: 146 trades, +16.10R, max drawdown 18.64R.

**Scope:**
- SPY/QQQ, long breakouts only;
- continuation suspended;
- restricted data (validation instruments, 2022–2024, 2025–2026, sealed lab5 material) not accessed.

---

## 1. Evaluation of the blind chart review

### 1.1 What could and could not be evaluated
- **Not received:** the per-chart answers file (`B1_blind_review_answers.csv`), so the row-by-row comparison has **not** been run.
- **Ready for it:** `review_eval.py` (tested on synthetic answers) computes everything §1 of the directive asks:
  - outcomes by quality, timing, progression, boundary type and confidence;
  - accepted losers and missed winners;
  - confidence vs accuracy;
  - successful-vs-failure ranking;
  - bearish-1H rating bias;
  - agreement with the audit's mechanical classes.
- It separates three groups:
  - **35 executed A0 × R3 trades** (categories 1–7, primary evidence);
  - **5 EMA-excluded winners**, executed only in the earlier EMA-free arm under R1 management (secondary);
  - **5 natural-rejected opportunities**, never executed: subsequent path only, never a trade result.
- The V4 design below does **not** depend on that per-chart result. It is used to challenge §3B (structural recognition) once available.

### 1.2 The reviewer's overall conclusions, tested against existing evidence

| Reviewer observation | Verdict | Evidence |
|---|---|---|
| Structural differences are visible before entry | **Inconclusive** | The reviewer judged structural progression "unclear" in 23 of 45 charts. Every measured decision-time feature failed to separate the 30 fast failures from other trades (`EA_AUDIT_REPORT.md` §4). Only the per-chart comparison can show whether the visual classes do better |
| Entries frequently occur after substantial movement | **Supported descriptively** | Fill median 1.12 ATR above the broken edge and 2.48 ATR above EMA20. The breakout bar itself closed only 0.59 ATR above the edge |
| …and that late location is a problem ("conflict between confirmation and favourable location") | **Contradicted** | By fill distance above the edge (A0 × R3 terciles): nearest −2.89R (TP1 49%, initial stops 51%), middle +12.25R, farthest +5.29R. Configuration N's earlier entries (+0.036R per trade) were weaker than A0 (+0.096). The reviewer's own self-critique ("excessive penalties for extended entries") points the same way |
| The breakout definition does not separate directional expansion from temporary range movement | **Supported** | 44% of trades fail before TP1 (67 trades, −79.0R). 48 of the 66 initial stop-outs closed back below the broken edge first |
| Internal breakouts should not be excluded | **Supported, with a caveat** | Internal breakouts: +15.40R with the 15 overnight runners, but **−11.88R without them**. Not a reason to exclude them, and not a reason to favour them |
| Structural location is useful (controlling boundaries, previously broken areas, nearby opposing areas, move maturity) | **Mostly inconclusive; one part contradicted** | Fresh vs previously violated: +0.14R per trade gap, halving to +0.08 without the runners (CI crosses zero). Nearby opposing areas: removing the room rule was directionally *positive* (Focused A2, +8.60R setup), which contradicts "nearby opposing areas hurt". Move maturity: see the timing row |
| Structural location is not shown to beat candle or EMA confirmation | **Supported** | EMA momentum and displacement are the only entry components with strong evidence: EMA-free entries N0/N1 were −16R vs R1. Location has no comparable evidence |
| Possible bearish-1H bias | **Concern supported** | The 1H state is printed in each chart's footer, and the reviewer knew of the cohort. 18 of 45 charts are bearish-1H (40%, against 29% of A0 trades), because category 5 selected them. 4 of the 5 *ordinary-stop* examples (net −6.05R) are bearish-1H. If those were rated high, that is direct evidence of bias. Verifiable only with the per-chart file |
| "Controlling boundary" judgements are subjective | **Supported** | 1h major swings are confirmed a median 1,118 minutes after their extreme, so the visible "structure" often lags the decision |

**Sample caveat**
- The 45 examples were deliberately selected (5 per category, 27 overlapping), not sampled.
- Rating counts (high 12 / medium 25 / low 8; early 8 / mid 23 / extended 14) describe this sample, not the strategy.
- No visual class becomes a rule in V4, as instructed.

**Net effect on the design**
1. No structural-location filter is added.
2. Entries are **not** moved earlier.
3. The weak point is false breakouts. No decision-time discriminator for them has been found, so V4 attacks the losses that *can* be attributed (cost-dominated trades, structural artefacts in the plan) rather than inventing one.

---

## 2. Design principles drawn from all prior cycles

| What worked (corrected execution, in-sample) | What failed |
|---|---|
| 15m EMA5 > EMA9 momentum and EMA20 displacement on entry (N0/N1 EMA-free: strongly negative) | 5m entries: Phase 1 E5 and Focused A1, both negative |
| Runner management (Phase 2 T, R2 → R3: +14.65R vs +8.22R for R1) | Wider breakout-candle stop (Phase 1 S1) |
| No EMA exit (R1 > R0) | 1H-structure exit (Phase 2 M, no effect) and 4th session (no effect) |
| Overnight holding (post-TP1 runners +29.08R; overnight before TP1 +10.21R) | Retest and continuation entries: negative under capped pricing (A2 → B1 history); continuation suspended |
| Removing the room rule (Focused A2, directionally positive) | Earlier entries with smaller risk (Configuration N: lower quality; runners closed at TP1) |
| Removing the 15m EMA-classifier consolidation gate (C1, directionally positive; failed only the drawdown guard, by 0.90R) | Structural continuation rule (Focused B1) |

**Problems no tested change has solved**
- False breakouts: 44% fail before TP1.
- 2016–2017 losses.
- Profit concentration: 15 trades = +29.08R.
- Drawdown above 15R.

**Most of the drawdown sits in one place, in-sample.** The 23 A0 trades whose stressed cost is ≥ 10% of planned risk:
- are −17.35R net and −14.48R **before** costs;
- 18 of them are in 2016–2017 and 15 in the lowest-volatility tercile;
- TP1 is reached by only 22% of them.

---

## 3. The B1 V4 strategy

**Reading guide**
- Rules marked **[A0]** are unchanged.
- **[V4-R]** are redesigned.
- **[V4-N]** is new.
- **[–]** marks a removed rule.
- All bars are completed bars: 15m bar q is the decision bar.

**Indicators**
- ATR15 = 14-period ATR on 15m bars.
- EMAs are computed on closes.
- Areas, trendlines and structure states are the engine's existing causal definitions.

### A. Market context (classification plus one rejection)
**Definitions at the breakout bar k**
- **1H structure** (`st1h`): bullish, bearish or neutral, from the last two confirmed 1H swing pivots.
- **1H EMA alignment** (`al1h`): the engine's existing 1H EMA 5/9/20 alignment state, +1 / −1 / 0, as defined by the lab5 EMA specification (`strategy/engine.py`). It is not redefined here.
- **4H structure** (`st4h`): recorded only.

**Context classes** (recorded on every decision for review and reporting; they do not change the rules)

| Class | Condition |
|---|---|
| **Transition** | `st1h` bearish and `al1h` ≠ −1. Price is recovering against a still-bearish 1H structure: the strongest A0 cohort, +15.61R |
| **Trend expansion** | `st1h` bullish |
| **Range expansion** | `st1h` neutral |

**Rejection [A0]:** `st1h` bearish **and** `al1h` = −1. No other context requirement; no 4H alignment requirement.

### B. Structural opportunity recognition [A0]
1. **Area:** a significant area (strength ≥ 2) known at bar k−1.
   - Areas come from 1h swings (weight 1, live 30 sessions), 4h swings (weight 2, 60 sessions), prior-day high/low (1) and prior-week high/low (2).
   - Areas within 0.25 ATR merge, and their strengths add.
   - The level is the area's upper edge.
   - Or: a 1H trendline projected to bar k.
2. **Breakout bar k:**
   - C[k] − edge ≥ 0.15·ATR15[k], and C[k−1] − edge < 0.15·ATR15[k−1].
   - Candle: body ≥ 0.3 of its range, and close in the upper half.
3. **Duplicates:** a level within 0.25 ATR of one broken in the last 26 bars is a duplicate, not a new opportunity.
4. **Opportunity life:** bars k+1 … k+16. It ends at the first of:
   - a 15m close ≤ edge − 0.15·ATR15 (failed breakout);
   - a retest touch (low ≤ edge + 0.25·ATR15), after which no entry is taken: retests stay excluded;
   - a fill;
   - a canceled order;
   - bar k+16.
5. **Structure levels:** **T** = H[k] (breakout-bar high); **I** = edge − 0.25·ATR15[k] (invalidation).

### C. Entry execution
At each 15m bar q in the opportunity's life, **all** of the following must hold:

| # | Condition | Status |
|---|---|---|
| C1 | C[q] > T, and C[q] − T ≤ 0.5·ATR15[q] (trigger and extension) | [A0] |
| C2 | **Acceptance:** C[q] − edge ≥ 0.70·ATR15[q] | **[V4-R]**: replaces the natural-risk minimum (see below) |
| C3 | Trigger-bar close in the upper half of its range | [A0] |
| C4 | 15m EMA warm-up complete; EMA5 > EMA9; C[q] − EMA20 ≥ 0.5·ATR15[q] | [A0] |
| C5 | Decision time 09:45–15:30 ET; not the last bar of the session; session not reserved | [A0] |
| – | 15m EMA-classifier "consolidation" rejection | **[–] removed** |

**Failing C1–C4 on bar q is not terminal.** The opportunity stays alive and is re-evaluated on the next bar, within its life.

**Why C2 replaces the natural-risk rule.** The old rule `close − stop > ATR15`, with `stop = edge − 0.25·ATR_k − 0.05·ATR_q`, demanded a close about 0.70 ATR above the edge in disguise. It also made any failure **terminal**: an unchanged T and I made later bars "stale". C2:
- keeps the evidenced effect: entries nearer the edge were weaker, both in A0 terciles and in N;
- states it as a visible price-action rule: the market must *accept* the area by 0.7 ATR;
- lets an opportunity that accepts later still be taken. That ends the conflict between confirmation, extension and minimum risk.

### D. Risk and reward
**Planned levels**
- **Anchor** = C[q] + $0.02.
- **Stop** = I − 0.05·ATR15[q], i.e. 0.30 ATR below the broken edge [A0]: the invalidation point of the breakout itself.
- **Planned risk ρ** = anchor − stop. With C2 this is always ≥ ~1.0 ATR.

**Plan checks: an order is placed only if all hold**

| # | Check | Status |
|---|---|---|
| D1 | ρ ≤ 2.5·ATR15[q] (swing cap) | [A0] |
| D2 | **Cost viability:** stressed round-trip cost ≤ 10% of ρ, i.e. ρ ≥ $0.40 per share at $0.04 stressed cost | **[V4-N]**. **Owner decision required** (§6, item V) |
| – | Significant opposing area inside 1R (room rule) | **[–] removed.** TP2/TP3 already use the next significant areas as destinations |
| – | ρ ≥ max(0.4·ATR, $0.20) floor | Implied by C2 and D2; kept only as an asserted invariant |

**A plan-check failure is not terminal;** the next bar is re-evaluated.

**Order and fill [A0]**
- Marketable limit = C[q] + 0.25ρ, submitted 1 minute after the bar.
- Fill = min(limit, arrival open + $0.02). Canceled if the arrival open is above the limit.
- One entry per opportunity.

**Targets [A0 = R3]**
- TP1 = anchor + ρ (1R).
- TP2 = near edge of the nearest significant area above TP1.
- TP3 = near edge of the nearest significant area above TP2's area.
- Equal thirds. Fall back to halves if only TP2 exists, and a single target if neither does.

**Costs [A0]:** $0.02 base and $0.04 stressed round trip, plus $0.02 market-exit slippage; target fills need a $0.01 trade-through.

### E. Position management [A0 = R3, unchanged]
- **Initial stop** as in D, hit on any minute low; a stop gap fills at the open.
- **After TP1 fills,** the runner stop is raised to the first valid reference:
  1. **15m:** the latest intact 15m two-bar-fractal swing low formed at or after the breakout bar, confirmed by a closed 15m bar.
  2. **5m:** otherwise, the 5m protected higher low of the breakout expansion.
  3. **Fallback:** if neither exists, or neither keeps the whole trade net-positive after stressed costs, the remaining portions close at the next open.

  A reference is valid if: reference − 0.05·ATR15 > current stop; it is below the TP1-minute low; and the whole trade stays net-positive at that stop.
- **After TP2,** the same hierarchy applies, and the protected R must increase.
- **Hold:** three sessions (the entry session is day 1). Overnight holding is allowed at every stage. Any remainder exits 5 minutes before the close of session 3.
- **Not used:** EMA exits, break-even moves, trailing stops, a 4th session.

**Why management is unchanged.**
- C2 keeps entries at A0-like distances, so the Configuration-N interaction (early entry, small risk, no structure at TP1, runner closed) is avoided by design rather than patched.
- The runner-closure rule was checked against the alternatives. Of 46 closed runner portions, 28 later hit their target, but only 17 stayed above the protection floor; 12 non-target portions breached it. Holding without structure would have traded a ~+1R closure for unprotected exposure.

### F. Portfolio [A0]
- One position per instrument, two in total, 1R planned risk each.
- 15-minute duplicate-submission window per instrument.

### G. Explicit no-trade conditions
No order is placed when any of the following holds.

**Context and recognition**
1. 1H structure bearish **and** 1H EMA alignment bearish at the breakout bar.
2. The level was not significant (strength < 2) and is not a 1H trendline.
3. The break is under 0.15 ATR.
4. The breakout candle fails body ≥ 0.3 or the upper-half close.
5. The break duplicates a level broken in the last 26 bars.

**Opportunity state**
6. The opportunity has ended: failed-breakout close, retest touch, 16 bars elapsed, already filled, or order canceled.

**Trigger, acceptance and momentum**
7. No trigger close above T, or the extension exceeds 0.5 ATR above T.
8. Close less than 0.70 ATR above the broken edge.
9. Trigger-bar close in its lower half.
10. 15m EMA warm-up incomplete, EMA5 ≤ EMA9, or close within 0.5 ATR of EMA20.

**Time and calendar**
11. Before 09:45 or after 15:30 ET, the session's last bar, or a reserved session.

**Plan**
12. Planned risk above 2.5 ATR, or below $0.40 per share (cost viability).

**Execution and capacity**
13. Arrival open above the capped limit.
14. Portfolio capacity full, or a duplicate submission on the instrument within 15 minutes.

**Out of scope:** short trades, retests and continuation.

---

## 4. Retained, removed and redesigned components

| Component | V4 status | Independently supported? | Evidence |
|---|---|---|---|
| 4H context | Recorded, no rule | No evidence of benefit | 4H neutral +11.45R, bullish +4.44, bearish −1.24; all runner-dependent |
| 1H combined rejection | Retained | **Integrated only** (never tested alone) | Part of A0; removing all EMA conditions (N1) was −16R |
| Significant areas, 1H trendlines | Retained | Integrated | Core of every positive arm. Trendlines are small (8 trades, −0.05R) |
| Breakout bar ≥ 0.15 ATR, candle acceptance | Retained | Integrated | Never isolated |
| 15m EMA5 > EMA9, EMA20 displacement | Retained | **Supported** | EMA-free entries strongly negative |
| 15m EMA-classifier consolidation gate | **Removed** | Its removal is directionally supported | C1 +2.59R. The gate is also not manually reproducible (250-session percentiles) and unavailable for all of 2016 |
| Natural-risk minimum (> 1 ATR) | **Redesigned → C2 acceptance, non-terminal** | Entry-distance evidence supports keeping the distance | N: closer entries lower quality. A0 nearest tercile −2.89R |
| Terminal rejection of an opportunity | **Removed** (except fill or cancel) | Untested | Logical fix of a demonstrated artefact: 54 opportunities ended on their first bar |
| Room rule | **Removed** | Directionally supported (single-target era) | Focused A2 +8.60R setup / +3.45R portfolio; deeper drawdown; gain concentrated in 2021 |
| Cost viability (ρ ≥ $0.40) | **New** | **In-sample only, heavily contaminated** | ≥ 10% band: 23 trades, −17.35R, gross-negative |
| Structural stop (edge − 0.30 ATR) | Retained | Supported against the alternative | S1 (wider) failed. 48 of 66 stop-outs are genuine failures |
| Capped marketable entry, costs, latency | Retained | Contract | Frozen execution contract |
| Three targets, progressive structural stops (R3) | Retained | **Supported** (directionally) | R3 +14.65 vs R1 +8.22 vs R0 +5.86 |
| Overnight flexibility, 3 sessions | Retained | Supported | Runners +29.08R; a 4th session had no effect |
| EMA exit | Stays removed | Supported | R1 > R0 |
| 5m entry refinement | Not used | Failed twice | E5, A1 |
| Retest and continuation entries | Not used | Failed | Negative under capped pricing; continuation suspended |

---

## 5. Recurring problems: how the design addresses each

| Problem | V4 treatment | Risk of recreating another problem |
|---|---|---|
| False breakouts | Not solved by a new filter: no evidenced decision-time discriminator exists. Partly reduced by D2, since low-ρ trades fail far more often (TP1 22%) | D2 is the only lever, and it is in-sample |
| Premature entries | C2 keeps the acceptance distance | – |
| Delayed entries | C2 is non-terminal, so acceptance on a later bar is allowed; extension stays capped at 0.5 ATR above T | Later fills can be more extended. Bounded by C1 and D1; reported by delay |
| Excessive restrictions | Two rules removed (consolidation, room); terminal rejection removed | More trades, possibly lower average quality (the N lesson). Measured by the shadow ledgers (§8) |
| Missed profitable opportunities | As above | – |
| Redundant confirmation | Classifier removed. The floor is implied by C2 and D2 | – |
| Lower-timeframe noise | No 5m entry; 5m used only for runner protection | – |
| Poor initial stops | Stop at the breakout's own invalidation, unchanged | A separate "failed-breakout close" exit was considered and rejected: the stop sits only 0.15 ATR beyond that close level, so it would add complexity for ≤ ~0.1R per trade |
| Premature exits and giveback | R3 unchanged. Closure only when no protective structure exists (evidence above) | – |
| Weak directional advantage | Honest limit: V4 does not create a new edge. It removes cost-dominated and artefact-rejected trades | See §7.2 |
| Profit concentration | Not structurally solved. Reported with and without the top 15 trades | – |
| Inconsistent profitability, drawdown | D2 targets 2016–2017 directly | In-sample |
| Complexity | One new rule, three removals, one re-expression | – |

---

## 6. Independent critical review

| Component | Problem it solves | Why it should help | Evidence for / against | Similar attempts | Redundancy or over-restriction | Simpler alternative | Manually reproducible | Effect on objectives |
|---|---|---|---|---|---|---|---|---|
| **A. Context classes plus one rejection** | Interpretation; avoid trading into an aligned bearish 1H | Keeps the one context rule that is part of the positive A0 | For: bearish-1H transition is the only cohort surviving runner removal (+0.38R per trade, CI [−0.04, +0.81]). Against: no isolated test of the rejection | 4H alignment never tested; universal alignment excluded by directive | None (classes add no rules) | Drop the classes: but they cost nothing and serve evaluation | Yes: swing pivots and the EMA alignment state | Neutral to small |
| **B. Recognition** | Defines the opportunity | Unchanged positive core | Integrated in every positive arm | – | The duplicate rule and the significance threshold are untested | – | Mostly: area construction needs rules applied by hand (weights, merge 0.25 ATR) | – |
| **C2. Acceptance ≥ 0.70 ATR, non-terminal** | Hidden geometry rule; terminal loss of opportunities | Same evidenced distance, made explicit; later acceptance allowed | For: tercile evidence, N. Against: the delayed-acceptance trades are **untested**. A0 trades triggering 3–4 bars late were weak (15 trades, +0.39R); ≥ 5 bars better (11, +2.19R) | N removed the distance (worse); no test of a non-terminal version | Bounded by C1 / D1 | Keep the old rule unchanged (terminal): simpler, but keeps the artefact | **Yes**: a ruler on the chart | Small ±; adds opportunities |
| **C4. EMA momentum and displacement** | Weak breakouts without momentum | Strongest evidenced entry component | N0/N1 | – | Overlaps slightly with C2 (both distance-like): 102 of 148 natural-fail rows passed displacement, so not redundant | – | Yes | Positive |
| **Removed classifier gate** | Redundant, irreproducible confirmation | C1 +2.59R | Failed C1's drawdown guard by 0.9R | C1 | – | – | Improves reproducibility | Small + |
| **Removed room rule** | Over-restriction; destinations already in R3 | A2 directionally + | A2 had deeper drawdown, a 2021-concentrated gain, CI [−17, +24]; tested under single-target management only | A2 | – | Keep it: fewer trades, less drawdown risk | Improves | Uncertain |
| **D2. Cost viability ρ ≥ $0.40** | Fixed per-share costs swamp small-risk trades; 2016–2017 losses | Economic: a +0.30R objective is unreachable when costs are ≥ 10% of R | For (in-sample): ≥ 10% band gross-negative in A0 **and** in N's new trades; removing it from A0 × R3 gives 130 trades, +32.0R, +0.246R per trade, 63.1% profitable, PF 1.56, **DD 7.6R** (portfolio 125, +30.9R, DD 7.35R). Against: **selected after seeing outcomes**; contradicts the earlier instruction "do not introduce cost thresholds based on these outcomes"; removes most of 2016–2017 | None tested | Partly overlaps volatility (15 of 23 in the lowest-volatility tercile) | An ATR/price volatility floor: same contamination, less direct | Yes: dollar risk vs $0.40 | **Largest in-sample effect; validity unknown until out-of-sample** |
| **Stop at edge − 0.30 ATR** | Structural invalidation | It is the breakout's failure point | 48 of 66 stops are genuine failures; S1 wider failed | S1 | – | – | Yes | – |
| **E. R3 unchanged** | Profit capture | Best tested management | R ladder | R0–R2 | – | R1 (simpler, but −6.4R) | Moderately: 15m fractals yes; the 5m protected low is hard by hand | Positive |

### Weaknesses corrected before submission
1. **Rejected:** an early "failed-breakout close" exit. Negligible benefit, plus more complexity and premature-exit risk.
2. **Rejected:** moving TP1 closer to raise the win rate. MFE data show 31% never reach +0.5R; a closer TP1 trades average win for hit rate, and it recreates the N runner-closure problem.
3. **Rejected:** a freshness, polarity or "internal-level" filter. Its advantages are runner-driven or within noise.
4. **Rejected:** a mandatory bearish-1H or transition requirement. That would be 44 trades: excessive restriction, and a likely biased observation.

### Overall challenges
**I. V4 is close to A0.**
- That is deliberate: every larger redesign in this project failed (5m entries, wider stops, continuation rules, earlier entries).
- The cost is that V4 does not create a new directional edge. Gross expectancy per trade stays roughly A0's (+0.16R).

**II. Expected result, honestly.**
- In-sample, V4 will look much better than A0, mostly because of D2: up to roughly +0.25R per trade, about 63% profitable, PF about 1.5, drawdown under 10R.
- That improvement is **not evidence of a better strategy** until it survives data V4 was not designed on.
- Even in-sample, V4 is unlikely to reach a 65–75% win rate or +0.30R.

**III. Profit concentration is unaddressed.** The top 15 trades still carry about 36R.

**IV. Sample size.** Roughly 130–170 trades over six years on two correlated instruments. Every CI so far has crossed zero.

**V. Owner decision required.** D2 conflicts with the earlier instruction against cost thresholds. If it is not accepted, V4 without D2 is expected (in-sample) to be about A0 plus the small C1 / A2 effects. The objectives would then be clearly out of reach.

---

## 7. Comprehensive historical evaluation plan (one run; only after authorization)

### 7.1 Procedure
1. **Freeze before outcomes:**
   - this specification, with the owner's D2 decision;
   - the implementation (`b1v4.py`, a plan and intent layer over the frozen engine and contract);
   - tests, criteria and the attribution plan.
   - Commit and push, with hashes.
2. **Pre-run tests:**
   - synthetic unit tests for every C, D and G rule;
   - V4 with the A0 settings restored (classifier gate, room rule, terminal rejection; D2 off; natural rule) must reproduce A0 × R3 exactly;
   - causality and perturbation with structure regeneration;
   - reserved-session, duplicate, latency and fill-limit audits;
   - R3 stop-event audits.
3. **One run:** SPY/QQQ 2016–2021 development data, setup and portfolio books, base / stressed / 1.5× stressed costs.
4. **Shadow ledgers (same run, never mixed into results).** Opportunities rejected **only** by a V4-specific rule (D2; C2 on a bar where the old terminal rule would have ended it) are simulated under identical execution and reported separately. This gives the contribution of each change from the single run, without separate configurations.
5. **Attribution vs A0 × R3:** unchanged, moved (with delay), new (by admitting rule: classifier removal, room removal, non-terminal acceptance) and lost (by rejecting rule: D2, capacity, duplicates).

### 7.2 Frozen decision criteria
**Advance to validation (request authorization)** only if **all** hold, in both books:
1. Stressed expectancy ≥ max(+0.15R, A0 + 0.05R).
2. Stressed PF ≥ 1.35.
3. Realized maximum drawdown not deeper than A0's (22.45R setup / 18.64R portfolio).
4. Positive years not fewer than A0's, and both instruments net-positive.
5. Net R excluding the 15 largest winners ≥ A0's equivalent (concentration not worse).
6. Net R > 0 at 1.5× stressed costs.
7. ≥ 110 trades in the setup book (guards against over-restriction).
8. All integrity checks pass.

**Reported against the objectives, not used as gates:** win rate 65–75%, +0.30R, PF 1.75–2.0, drawdown ≤ 15R.

**D2 transparency:** results are reported with and without the D2 shadow trades. If V4 passes **only** because of D2, the report says so.

**If the gate fails:**
- V4 is not promoted;
- no salvage cycle of isolated tweaks;
- the attribution table goes to owner review.

### 7.3 Validation (separate authorization; not part of this plan's run)
If the gate passes, a single out-of-sample confirmation of the frozen V4 would be the decisive test, especially of D2. It would use the reserved validation instruments and/or 2022–2024, under the owner's data rules. No restricted data has been touched.

### 7.4 Reporting
**Setup and portfolio books, separately,** each with:
- MFE/MAE;
- by year, instrument and context class;
- by trigger delay;
- by friction band;
- the outcome categories from `tradefeat.py`;
- concentration with and without the top 15;
- reserved-session exits listed separately;
- drawdown and underwater periods.

---

## 8. Governance
- A0 × R3 and every prior benchmark and ledger are preserved.
- Restricted-data boundaries are unchanged.
- Continuation remains suspended.
- Nothing in this document is implemented or run. **V4 requires independent review and explicit authorization.**
- The D2 decision is the owner's.
