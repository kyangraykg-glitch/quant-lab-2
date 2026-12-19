# B1 D5: Direct 5m Breakout Entry. Specification, Critical Review and Plan (pre-test)

**Status:** Option B approved by the owner (2026-12-19), with the amendments in §8. Frozen with `b1d5_contract.json` / `b1d5_freeze.sha256`.

**Original status:** proposal for owner approval. **No historical evaluation has been run.** The only data work is an
outcome-blind activation and geometry count (`d5_feasibility.py`, `evidence/d5_feasibility/`): candidate
counts, distances and planned risk. No exit, P&L, MFE/MAE or trade ledger was read.

**Benchmark:** frozen B1 V3, A0 × R3. V4 stays rejected. Continuation stays suspended.

---

## 0. Bottom line: one owner decision is required before freezing

The feasibility count found a conflict that would make the requested design inert or self-contradictory unless one rule is changed.

**Why the requested design cannot work as stated**
- The §5 instructions require two things together:
  - keep "the risk requirements" and the 15m structural stop, without tightening it;
  - enter on the 5m breakout candle itself.
- The preserved natural-risk minimum requires the decision close to be more than 1·ATR15 above the stop.
- The structural stop sits 0.30·ATR15 below the broken edge, so the rule forces the entry close to be **at least about 0.70·ATR15 above the edge**.
- The inherited extension limit, measured from the level (§2.6), allows at most 0.5·ATR15.
- **Both rules cannot hold at once.** On development data, 0 of 492 qualifying candles within the extension limit pass the natural minimum.

| Option | What it is | Activation (2016–2021, SPY+QQQ, all gates) | Assessment |
|---|---|---|---|
| **A. Preserve everything** | Natural minimum and extension limit both kept | **0 trades.** Without the extension limit: 44 trades, median close 0.88 ATR above the edge, i.e. the large, already extended candles | Inert, or tests the opposite of the intent. Not worth running |
| **B. D5 as intended** *(recommended if a test is wanted)* | Drop only the "close − stop > 1·ATR" clause. Keep the existing floor max(0.4·ATR, $0.20), swing cap, room rule and every other requirement | **311 candidates**: SPY 179, QQQ 132; by year 2016 42, 2017 2, 2018 56, 2019 53, 2020 74, 2021 84 | The only form that tests the hypothesis. Evidence predicts cost and noise problems (§4) |
| **C. Do not test** | Close the entry-timing line now | — | Defensible: four earlier-entry tests (APv1, E5, A1, N) did not succeed |

**Recommendation**
- If the owner wants the 5m hypothesis settled, approve **Option B** for one evaluation under the frozen criteria in §5.
- My forecast is that B will **not** meet the objectives. The test is still cheap (about one working day), and it closes the entry-timing question definitively.
- The natural-clause change is a disclosed deviation from "preserve the risk requirements". It is the same clause Configuration N removed; it is not a new mechanism.

---

## 1. Evidence assessment

Labels: **S** = supported finding (consistent across tests or mechanically verified); **D** = descriptive observation (in-sample, small, or a confidence interval crossing zero); **H** = unresolved hypothesis.

### 1.1 What distinguishes profitable breakouts from failures?

- **S. Profit comes from follow-through, which is not visible at entry.**
  - 15 post-TP1 overnight runners earn **+29.08R**. The other 138 trades are **−14.43R** (N report §2).
  - Two pre-TP1 failure categories (67 trades) cost **−79.0R**. 48 of their 66 initial stops were structural failures: a 15m close back below the edge (N report §3).
- **S. Fast failures and winners look alike at decision time.**
  - On edge distance, EMA20 distance, timing and planned risk they differ by only hundredths of an ATR (EA audit §4; restoration review §1.3; Phase 1).
  - No measured pre-entry feature separates them.
- **D. Bearish-1H (= "transition") breakouts.**
  - 44 trades, +15.61R.
  - The only cohort that stays positive without the runners: +6.51R over 40 trades; the expectancy gap CI is [−0.04, +0.81].
- **D. Other cohorts.**
  - Fresh levels beat previously violated levels.
  - Resistance-polarity zones beat zones built from swing lows.
  - Low volatility is the worst tercile.
  - All of these are runner-driven or small.

### 1.2 Why do transition breakouts beat range expansions?

- **D. The observed difference.**
  - V3: transition +0.387R per trade (42 trades) against −0.016R for range expansion (63).
  - V4: +0.236R against −0.076R.
  - "Transition" is by definition the bearish-1H cohort (1H bearish, alignment ≠ −1).
- **H. Explanation 1: late labels.**
  - A 1H swing is confirmed a median of **1,118 minutes** after its extreme (EA audit §3).
  - A "bearish" label at entry therefore often describes a market that has already turned. The breakout would be an early leg of a new move, with room above it.
- **H. Explanation 2: capped ranges.**
  - Range expansions in neutral structure break into nearby 1H/4H range highs that cap follow-through.
  - V4 added obstacle handling for this, and its range-expansion cohort still lost (−7.38R over 97 trades).
- **Neither explanation is established.** The type is recorded, not filtered.

### 1.3 Which characteristics are observable before entry?

All of the following are observable:
- level type and strength;
- breakout distance;
- candle body and close location;
- EMA momentum and displacement;
- consolidation state;
- 1H/4H structure state;
- room to the next area;
- planned risk in ATR and dollars;
- stressed cost as a share of risk;
- time of day;
- volatility tercile.

**S.** None of these, individually, has separated fast failures from winners.

### 1.4 Which entry requirements add value, and which are redundant or too restrictive?

| Requirement | Finding | Label | Source |
|---|---|---|---|
| EMA momentum and displacement | They remove losers that price action admits. N1 admissions that failed momentum lost −16.8R; those that failed displacement lost −14.1R. Momentum is almost a subset of displacement (10 rows fail momentum only) | **S**, mild redundancy | Restoration review §1.3 |
| Consolidation gate | The only period without it (2016, "unavailable") is the worst. C1 (gate removed) was rejected | **D** | Restoration review §1.4; C1 |
| Swing cap 2.5 ATR | Consistently removes losers | **S** | Phase 1 counterfactuals |
| Room rule | Its rejections had a 62% win rate and +13.4R; A2 (rule removed) gave +3.45R but a deeper drawdown | **D**: possibly too restrictive, not proven | Phase 1; A2 |
| Natural minimum (> 1 ATR) | For immediate breakouts it only sets the entry distance (≥ 0.69 ATR above the edge). Its historical benefit came from retests. It mechanically rejects every earlier entry. Removing it (N) added break-even, cost-heavy trades | **S** as mechanism; **D** as value | EA audit §2; N report §1 |
| $0.20 / 0.4 ATR floor | Removes nearly all low-volatility 2017 candidates (D5 feasibility: 2017 has 2 candidates) | **S** as mechanism | §3 below |

### 1.5 Why do failing trades lack favourable movement?

- **S. The breakout fails structurally.** Price closes back below the edge within the session: 48 of 66 initial stops; 45 same-session pre-TP1 failures cost −49.1R.
- **S. Overnight gaps make failures worse.** Category 2 trades (held overnight without reaching TP1) lost −29.86R, including 6.68R through stop gaps.
- **H. Many breakouts lack participation.** It is not observable with the current inputs.

### 1.6 Why did the earlier-entry and 5m experiments fail?

| Experiment | Change | Result | Failure mechanism (**S** unless marked) |
|---|---|---|---|
| APv1 | Recognition from 5m pivots | Failed | Lower-timeframe noise |
| E5 | 5m trigger inside the next 15m bar after the 15m breakout | −0.90R vs A0 +3.22R (R1 management) | 197 natural-minimum rejections vs 82; 57 A0 trades lost (+3.79R); more trades with MFE < 0.25R; entries on the third 5m bar were worst |
| A1 | E5 plus an upper-half 5m close | −6.09R vs +3.22R | 30-minute MAE 0.42R vs 0.26R; 64 A0 trades lost (+9.22R) through no trigger, the candle check or the natural minimum |
| N | Natural clause removed (15m entries) | +15.93R vs +14.65R, but expectancy +0.084 vs +0.096 and DD 24.4R; not supported | The 36 added trades: friction 8.9%; the ≥ 10% friction band is negative before costs; R3 closes young runners at TP1 for lack of structure |
| V4 | Revised plan, obstacles and exits | Rejected | Gross +4.2R consumed by +5.1R of costs from small-risk entries; ≥ 10% friction band −21.1R over 38 trades |

**Common root.**
- Earlier entries mean smaller risk, so the fixed $0.04 cost takes a larger share, and ordinary 5m noise reaches the stop.
- The natural minimum confounded A1 and E5, so neither tested timing cleanly.
- **D5 differs** because there is no 15m breakout close and no extra confirmation bar: it is the cleanest test of timing alone.

### 1.7 Root causes or symptoms?

- **Root cause (S): about 44% of trades fail before TP1, mostly by structural failure, and these failures are indistinguishable at entry.**
  - Entry timing changes the geometry of each trade (risk, TP1 distance, cost share). It does not change which breakouts follow through.
  - D5 therefore treats the "right moment" question (problem 2).
  - It does **not** address problems 1 and 3 (right breakouts, enough directional potential).
- **H. D5 may improve the R geometry of the same opportunities**, because the entry is about 0.8 ATR lower than A0's (median 0.31 vs 1.12 ATR above the edge).
  - Whether that is real improvement or just nearer targets and a smaller denominator is exactly what §5 is built to separate.

---

## 2. Exact D5 rules (Option B)

Everything not listed below is the frozen A0 × R3 configuration, unchanged:
- 4H/1H structure, zones and trendlines;
- EMAs, the consolidation classifier and the 1H-against rejection;
- the capped-entry contract (latency, slippage, trade-through, costs);
- R3 runner protection, three targets, the overnight and three-session rules;
- the portfolio constraints and the reserved-session mask.

The A0 15m trigger path is **replaced** by D5, not added to it.

### 2.1 Information set
- At 5m candle b, let k be the 15m bar that contains b, and q = k − 1 the last completed 15m bar.
- Only the following are used:
  - Z[q] (zones), TL[q] (1H trendline), and A[q], EMA5/9/20[q], st15[q], st1h[q], al1h[q];
  - the OHLC of 5m bars up to and including b.
- Nothing from bar k or later is used.

### 2.2 Level
- A significant zone's upper edge: strength ≥ 2 in Z[q], the same `significant_strength` as A0.
- Or the projected falling 1H trendline TL[q].
- Long only.

### 2.3 Recognition (one breakout candle)
All three must hold, with threshold θ = edge + 0.15·A[q] (the A0 `break_buffer_atr`, on the last completed 15m ATR):
- C5[b] ≥ θ;
- C5[b−1] < θ, so b is the first 5m close beyond;
- C[q] < θ, so the level was not already broken on the 15m chart.

### 2.4 Candle quality
The candle is its own confirmation, with the A0 breakout-candle constants:
- body (C5 − O5) / (H5 − L5) ≥ 0.30;
- close location (C5 − L5) / (H5 − L5) > 0.5.

### 2.5 Momentum and context
These are A0's rules, evaluated on bar q with the 5m close as price:
- EMA5[q] > EMA9[q], and EMA warm-up complete;
- displacement: C5[b] − EMA20[q] ≥ 0.5·A[q];
- st15[q] is not "consolidation";
- not (st1h[q] bearish and al1h[q] = −1).

### 2.6 Extension
- C5[b] − edge ≤ 0.5·A[q].
- This is A0's `max_extension_atr`, re-anchored: A0 measures from T (the breakout-bar high); D5 has no prior breakout bar, so the reference is the level.
- No new constant. It removes 112 of 604 gated candidates (median close 0.31 ATR above the edge).

### 2.7 Plan
Using `capped_plan` unchanged, except for the natural clause:
- I = edge − 0.25·A[q];
- stop = I − 0.05·A[q];
- anchor = C5[b] + $0.02; limit = C5[b] + 0.25·risk.

Rejections:
- risk floor max(0.4·A, $0.20);
- swing cap 2.5·A;
- room rule (a significant area inside 1R).

The "close − stop ≤ 1·A" clause is **removed** (Option B). The stop is never tightened.

### 2.8 Execution
- Decision time = end of b.
- One order at the next executable minute (latency 1 minute) under the capped-entry model.
- There is no extra confirmation candle.
- The 09:45–15:30 decision window and the last-bar rule apply as in A0.

### 2.9 Opportunity lifecycle
- **One decision per breakout.** If candle b fails any rule in §2.4–§2.7, the opportunity ends. No later 5m candle can re-qualify, because b+1 cannot be "first beyond".
  - This deliberately removes E5's second- and third-bar entries, which were its worst.
- **Duplicate prevention.** A level within 0.25·A of a level recognised in the last 26 completed 15m bars (A0's `duplicate_level_bars`) is not recognised again.
- **Expiry and invalidation.** The opportunity exists for one decision only, so there is no window and no rearm.
  - An unfilled order (the open is outside the limit) ends it.
  - After entry, invalidation is the stop itself; A0 × R3 management is unchanged.
- **One entry per opportunity.** The replay's `opportunity_already_filled`, duplicate-window and portfolio rules are unchanged.

### 2.10 Recorded at decision (descriptive only, never filters)
- Breakout type: transition / trend expansion / range expansion, as in V4 §3.2 (from st1h[q], al1h[q]);
- candle body and close location; candle range / ATR;
- C5 − edge in ATR; C5 − EMA20 in ATR;
- planned risk in ATR and in dollars;
- stressed cost share;
- whether the containing 15m bar k later closed ≥ θ, recorded **after** the fact for the premature-entry diagnosis only.

---

## 3. Activation check (outcome-blind; `evidence/d5_feasibility/summary.json`)

| Stage | Candidates |
|---|---|
| First 5m closes beyond θ of a significant level (mask applied) | 3,559 |
| + candle quality | 2,973 |
| + momentum, displacement, consolidation, 1H rejection | 1,086 |
| + decision window, swing cap, room rule | 604 (the room rule removes 220) |
| + extension ≤ 0.5·A | 492 |
| + natural minimum (Option A) | **0** |
| + floor only (Option B) | **311** |

**Option B geometry (311 candidates)**
- Median close above the edge: 0.31 ATR. A0 fills median 1.12 ATR above the edge.
- Planned risk median **0.62 ATR / $0.38**. A0: 1.47 ATR.
- Stressed cost ≥ 10% of risk: **168 of 311 (54%)**.
- Median cost share by year: 2016 15%, 2017 16%, 2018 12.6%, 2019 12.3%, 2020 8.1%, 2021 8.5%.
- 232 of 311 fall in a 15m bar that also closes beyond θ, i.e. A0-type breakouts entered about 10 minutes earlier. **79 (25%) are 5m breaks the 15m bar does not confirm.**
- The floor ($0.20) removes 181 candidates, including almost all of 2017.

**Every D5 mechanism activates.** Cost exposure is the dominant foreseeable risk. Unlike V4, nothing is inert.

---

## 4. Independent critical review

### 4.1 Per change

| Item | Direct 5m recognition and entry (§2.3–2.8) | Natural clause removed (§2.7) | Extension re-anchored to the level (§2.6) |
|---|---|---|---|
| Problem solved | Entry about 0.8 ATR later than the breakout (A0 enters 1.12 ATR above the edge); the extended tercile was −3.71R | The clause makes any entry near the level impossible | No T exists in D5 |
| Supporting evidence | A0's lowest extension tercile +5.95R vs extended −3.71R (**D**). A0f first-bar entries +6.14R, delayed 15m entries negative (**D**) | EA audit: its benefit came from retests, not immediate breakouts | Same constant as A0 |
| Contradicting evidence | APv1, E5 and A1 all failed: noise, higher MAE, more MFE < 0.25R. 25% of candidates are unconfirmed 15m breaks | N not supported; ≥ 10% friction band negative before costs (N) and −21.1R (V4) | — |
| Similar prior tests | E5, A1 (5m triggers after a 15m breakout); N | N | — |
| Root cause? | Partly: timing only. Does not reduce the structural-failure rate | No: it is enabling | No |
| Unintended consequences | More false breakouts admitted; smaller risk → higher cost share; nearer TP1 in price → mechanically higher win rate; more trades → concentration in 2018–2021 | Cost-dominated trades | — |
| Simpler alternative | A0f (first 15m bar only) is simpler, but it is not an earlier-entry design | None that keeps D5 | — |
| Advances the objectives? | Win rate probably rises (nearer TP1); expectancy and PF are uncertain to negative after costs | — | — |
| Manually reproducible? | **Yes**: level, one 5m candle, three gates, structural stop | Yes | Yes |

### 4.2 Topics the owner asked to have reviewed

**Premature entries**
- 79 of 311 entries come on 5m breaks that the 15m bar does not confirm.
- Measured as "15m bar k closes < θ"; a separate cohort in §5.

**Delayed entries**
- Removed by design (single candle).
- Cost: winners whose first 5m break fails the candle check are lost. A1 lost 15 A0 winners this way. Measured as recovered and lost opportunities against A0.

**False breakouts**
- The stop is only 0.30·A below the edge. Any 15m close back at the edge is about −0.5R.
- A0's 48 structural stops suggest many such trades. Measured as false-breakout frequency (a 15m close ≤ edge before TP1).

**Lower-timeframe noise**
- Recognition uses 5m prices only for the candle and the price; all filters are 15m.
- MAE in the first 30 minutes is measured against A0 (A1: 0.42 vs 0.26R).

**Excessive restriction and missed winners**
- The room rule removes 220 candidates and the floor 181. Both are preserved per §4 of the brief and reported as counterfactual counts only.

**Tight stops**
- The stop is not tightened; risk is small because the entry is near the level.
- Results are reported in ATR units ("u") as well as R, so the smaller denominator cannot hide anything.

**Cost-dominated trades**
- 54% at ≥ 10% cost share. This is the single biggest risk.
- The criteria in §5 require D5 to remain better after excluding that band; no filter is added.

**Weak follow-through**
- Unchanged in mechanism; R3 may close young runners at TP1 (N finding).
- Measured as TP2 and TP3 rates and runner R.

**Concentration**
- Year distribution is skewed (2017: 2 candidates).
- Ex-top-15, by year and by instrument, are all in the criteria.

**Complexity**
- Lower than A0: one candle and no T/I rows.
- Code: one intents function (about 80 lines) reusing `b1v2.replay`.

### 4.3 Forecast (stated before testing)
- Win rate likely higher than A0, because TP1 is about 0.6 ATR away instead of about 1.5 ATR.
- Stressed expectancy most likely **at or below A0**, because of costs and false breakouts.
- Meeting +0.30R and PF 1.75: **unlikely**.

---

## 5. Frozen evaluation and selection criteria

**Run conditions**
- One run: D5 (Option B) and A0 × R3 reproduced in the same harness.
- SPY/QQQ 2016–2021, both books (setup, portfolio).
- Costs: gross, base $0.02, stressed $0.04.
- `b1v4_eval.py`-style integrity checks; script committed with its checksum before the run.

**Metrics.** All §8 items, including:
- win rate; gross and stressed net; expectancy; PF;
- drawdown and its duration; average win and loss;
- TP1/TP2/TP3 rates; MFE/MAE (60 min, session, swing) in R and in ATR units;
- false-breakout frequency; premature entries (unconfirmed 15m); overextended entries (top D5 extension tercile, cuts fixed now from the outcome-blind distribution: 0.254 / 0.390 ATR);
- opportunities recovered vs A0; added losers;
- cost share bands; context types; intraday vs overnight; years; instruments; ex-top-15; bootstrap CI of the expectancy gap.

**Same-opportunity attribution**
- Where D5 and A0 trade the same level (within 0.25·A, same session), compare the P&L of the two entries in ATR units per share.
- This separates better entry prices from nearer targets, the R denominator and extra exposure.

**Decision rules (stressed costs; both books unless stated)**
1. **Reject** if any of the following holds:
   - stressed net R ≤ A0's, or stressed expectancy ≤ A0's (+0.096 setup / +0.110 portfolio);
   - PF ≤ A0's (1.19 / 1.22);
   - max DD > A0's (22.45R / 18.64R);
   - either instrument has negative stressed net;
   - fewer than 4 of 6 years are positive (setup book);
   - ex-top-15 net ≤ A0's ex-top-15 (−21.01 / −19.45);
   - net R of the trades with cost share < 10% does not exceed A0's net R on its own < 10% trades;
   - the same-opportunity ATR-unit comparison is ≤ 0 (no genuine entry improvement).
2. **Retain as development candidate** (no validation) if rule 1 does not reject, but the objectives are not met.
3. **Proceed to validation (pending separate owner approval)** only if rule 1 does not reject **and** the portfolio book reaches stressed expectancy ≥ +0.30R, PF ≥ 1.75, max DD ≤ 15R and win rate ≥ 65%.

**Boundaries**
- No criterion will be changed after the run.
- No parameter is varied.
- Option A is not run.

---

## 6. Two-day plan and compute

| When | Step | Compute | Gate |
|---|---|---|---|
| Day 1 a.m. | Owner approves Option B, A or C | — | **Owner** |
| Day 1 | `b1d5.py`: D5 intents → `b1v2.replay` with R3; synthetic tests (recognition, first-beyond, candle, gates, extension, plan, lifecycle, duplicates); causality/prefix test; A0 reproduction in the harness; freeze (contract json + sha256) | prepare ~25 s; tests ~2 min; regression ~12 min | Verification report |
| Day 1 p.m. | Commit the evaluation script and checksum; **one** run | ~1–3 min | Owner authorisation of the run, if required separately |
| Day 2 | Report: criteria pass/fail, attribution, critical review; retain / reject / validate decision | ~5 min of descriptive scripts | **Owner** |
| Day 2 (only if justified and separately approved) | At most one revision. Otherwise final conclusion; manual playbook only if validation succeeds | — | — |

**If Option C is chosen**, Day 1 instead produces the final conclusion:
- no development candidate meets the objectives;
- A0 × R3 remains the reference, at a stressed portfolio expectancy of +0.110R, which is **not** a sufficiently profitable strategy.

---

## 7. Files
- `d5_feasibility.py`: the outcome-blind activation and geometry count (33 s).
- `evidence/d5_feasibility/summary.json`, `candidates.csv.gz`: candidate rows with gates and geometry only.

---

## 8. Amendments approved by the owner with Option B (2026-12-19; frozen before any D5 outcome)

The owner approved removing **only** the "close − stop > 1·ATR" clause. Unchanged:
- every other B1 V3 requirement;
- the structural stop formula;
- R3 management;
- the execution assumptions.

The rules in §2 are unchanged. The amendments below define measurement and attribution only. **None of them feeds back into any entry decision.**

**Notation**
- **ATR_q**: the ATR of the last completed 15m bar at decision.
- **edge**: the broken level. For A0 it is the opportunity's level; for D5 it is the recognised level.
- **Window**: the trade's three-session swing horizon, from the fill minute to the scheduled liquidation minute, independent of the actual exits.

### 8.1 Breakout validity (owner point 1)
**Classification.** Each trade, in both arms, is classified over the window:
- **follow-through**: a minute high ≥ fill + 1.0·ATR_q occurs first;
- **structural failure**: a completed 15m close ≤ edge − 0.15·ATR_q occurs first. This is A0's own "invalidated: failed breakout" rule (`engine_v2.fam_a`);
- **neither**.

**Use of the labels**
- **False breakout** = structural failure before follow-through.
- **Unconfirmed 5m breakout** = the containing 15m bar closes below the threshold. It is recorded only after the fact and is **not** labelled false. It is cross-tabulated against the three classes.
- The subsequent 15m candle has **no influence** on the entry: the decision is made at the 5m close, and the test `test_gates_use_bar_q_not_k` covers this.

### 8.2 Entry quality in common units (owner point 2)
**Per trade, both arms** (per share, in ATR_q units)
- fill − edge;
- forward move (close at horizon − fill) at +30 min, +60 min and the entry-session close;
- MFE and MAE at +60 min and over the session;
- TP1 distance from the fill;
- planned risk.

**Matched opportunities**
- A D5 trade matches an A0 trade on these conditions:
  - same instrument;
  - |edge difference| ≤ 0.25·ATR_q (the duplicate tolerance);
  - A0's breakout bar k_A within [k_D, k_D + 26) (the duplicate window).
- For matched pairs:
  - entry-price advantage, (A0 fill − D5 fill) / ATR;
  - D5's MAE before A0's fill minute, and whether D5 had exited before A0 filled;
  - forward moves and excursions of each;
  - **realised stressed net P&L per share in ATR units** (independent of the R denominator);
  - net R.
- **A higher win rate is never, on its own, evidence of a better entry.**

### 8.3 Transaction costs (owner point 4)
- Results are reported for the existing friction bands (< 5%, 5–10%, ≥ 10% stressed cost / planned risk), gross, base and stressed, for both arms.
- No cost filter is added.

### 8.4 Market structure (owner point 5)
- Each breakout type is reported for both arms: transition, trend expansion, range expansion, from st1h/al1h at the decision bar.
- Within each type, D5 trades are split into matched (A0 also traded) and D5-only, which answers "improves the promising contexts, or adds lower-quality ones?".

### 8.5 Attribution (owner point 6)
**What D5 changes.** D5 changes both the entry timing and the natural-minimum eligibility.

**What can be separated**
- **N** (committed, frozen, ledgers in `evidence/n/`) is A0's 15m entry without the natural clause.
  - It is re-run in the same harness and must reproduce its committed ledgers. It is a reference, not a new configuration.
- **Eligibility effect at 15m timing:** N − A0, as already evidenced (setup +15.93 vs +14.65R).
- **Timing effect with eligibility held constant:** D5 vs N on matched opportunities, both trading without the clause.

**D5 trades are grouped by their A0 counterpart**
- **M**: A0 traded the same opportunity (pure timing on the same opportunity);
- **E**: A0 rejected it on the natural minimum (eligibility-enabled);
- **F**: A0 had the opportunity but did not trade it for another reason (another plan rejection, no trigger, invalidation, capacity);
- **U**: no A0 opportunity (the 15m chart never closed beyond within the window).

The groups also report **L**, the A0 trades with no matched D5 trade.

### 8.6 Selection criteria (final wording of §5; frozen)
**Comparisons**
- Stressed costs.
- Both books unless stated.
- A0 values are those re-run in the harness (equal to the committed ones).

**Reject if any of the following holds**
1. Net R or expectancy ≤ A0's.
2. PF ≤ A0's.
3. Max DD > A0's.
4. Either instrument's net R < 0.
5. Setup book: fewer than 4 of 6 positive years.
6. Ex-top-15 net R ≤ A0's.
7. Net R summed over trades with cost share < 10% ≤ A0's sum over its own < 10% trades.
8. Matched pairs (setup book): mean D5 − A0 realised stressed net P&L per share in ATR units ≤ 0.

**Decision**
- **Retain as development candidate**: no reject condition.
- **Proceed to validation** (requires separate owner approval): no reject condition **and** the portfolio book reaches stressed expectancy ≥ +0.30R, PF ≥ 1.75, max DD ≤ 15R and win rate ≥ 65%.

**Boundaries.** One run. No other configuration, no parameter variation, no change to any criterion after the run.

### 8.7 Pre-freeze verification (`b1d5_verify.py`, `evidence/d5_verify/checks.json`; no D5 outcome computed)
**Synthetic tests** (`test_b1d5.py`): 21 passed. They cover:
- recognition, first-beyond and the "not already broken on 15m" rule;
- mask and significance;
- every gate, the extension boundary, and that bar k is not used;
- failed-candle termination and duplicates;
- trendlines, prefix causality, context types;
- the plan, with only the natural clause removed, plus the floor and room rules.

**Data-level checks**
- 3,559 recognised opportunities and 764 intents: **identical** to the outcome-blind feasibility set.
- `plan_d5` equals the frozen `capped_plan` wherever that accepts, and differs only on natural-minimum rejections; the stop, anchor and cap formulae are exact. 357 plans are accepted, every one enabled by the clause removal; 311 fall inside the decision window, as forecast.
- Prefix causality on real data: 40/40.
- A0 × R3 run through the same harness reproduces the committed setup and portfolio ledgers.

**In the evaluation run itself**, as in-run assertions on the D5 ledgers:
- execution timing (fill exactly 1 minute after the decision, fill ≤ limit);
- no reserved-session entries; one trade per opportunity;
- R3 runner-stop integrity (stop below the event-minute low, tighter than before, protected R positive).
