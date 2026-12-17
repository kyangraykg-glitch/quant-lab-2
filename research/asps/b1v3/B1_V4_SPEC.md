# B1 V4: consolidated breakout strategy specification

**Status: revision 4, approved for integration; implementation verified; FROZEN** (hashes in `b1v4_freeze.sha256`, verification in `V4_VERIFICATION_REPORT.md`, contract in `b1v4_contract.json`).
- Revision 3 was conditionally approved as the V4 development design. Revision 4 made only the six pre-freeze corrections the owner required; there was no broad redesign.
- No V4 historical evaluation has been run, and none is authorized. Freezing does not authorize execution. Continuation remains suspended.
- The integration (§6.1) added no rule. Gaps the text left open were resolved as listed in §9 and disclosed.

**What was added in this revision**
- The per-chart blind-review comparison (§1).
- Corrected rule arithmetic (§3.4–3.6, §4).
- A decision-time rule module with synthetic tests, `b1v4_rules.py` and `test_b1v4_rules.py` (§6).
- The proposed frozen evaluation contract (§7).

**Objectives (preserved, unchanged)**

| Objective | Target |
|---|---|
| Win rate | 65–75% |
| Stressed expectancy | ≥ +0.30R |
| Profit factor | 1.75–2.0 |
| Maximum drawdown | ≤ 15R |

Passing the intermediate development criteria in §7.5 would **not** establish that V4 meets these objectives, that it is validated, or that it is ready for live trading.

**Frozen benchmark: A0 × R3**

| Book | Trades | Net R | Per trade | Profitable | PF | Max drawdown |
|---|---|---|---|---|---|---|
| Setup | 153 | +14.65R | +0.096R | 56.9% | 1.19 | 22.45R |
| Portfolio | 146 | +16.10R | | | | 18.64R |

**Scope**
- SPY/QQQ, long breakouts, 2016–2021 development data.
- The execution contract and its safeguards, and the portfolio constraints, are unchanged.
- No restricted data was accessed.

---

## 0. Corrections in this revision

| # | Owner requirement | Resolution | Where |
|---|---|---|---|
| 1 | Per-chart comparison from the supplied CSV | Done. No rating discriminates beyond chance. Reviewer mistakes are identified. Two premises are confirmed; no rule changes | §1 |
| 2 | Runner-sizing arithmetic | Accounts for realized partial proceeds, a conservative valuation of the closed part, market-exit slippage, stressed round-trip cost, remaining weights and target allocation. Never adds exposure and never loosens a stop. Identical to R3 wherever R3 keeps a runner | §3.6, §4.F |
| 3 | Area-bounded stop vs never tighter than A0 | Explicit precedence: never tighter than A0 first, then the breakout-bar low, then the area base | §3.5, §4.D |
| 4 | Theoretical reward vs expected reward, thesis risk and maximum protective risk | Four quantities defined separately, gross and stressed-net. Only the theoretical structural reward is gated; expected reward is measured, not assumed | §3.4 |
| 5 | Execution-price geometry | Synthetic tests found a flaw: the 0.25R cap on the wider risk admitted fills that broke the reward geometry. The cap now uses A0's risk unit, so it is never looser than A0's. TP1 and the swing cap are checked at the worst admissible fill | §3.4, §4.E, §6 |
| 6 | Baseline reproduction disables every V4 rule | Nine switches. With all off, the code reproduces the frozen capped plan and R3 targets exactly on a synthetic grid, and the frozen R3 runner-stop selection exactly on random states | §6 |

---

## 1. Per-chart blind-review comparison (correction 1)

### 1.1 Data and method
- **Answers:** the supplied CSV, stored at `evidence/chart_review_answers/B1_blind_review_answers.csv` (45 rows, none missing).
- **Joined to:** the key and outcome ledgers by `review_eval.py`.
- **Outputs:** `evidence/chart_review_eval/` (`review_joined.csv`, `review_eval.json`, `review_eval.txt`).
- **Statistical work:** bootstrap intervals (2,000 resamples, seed 7), done in this session from the joined file.
- **Evidence groups,** never pooled:

| Group | Charts | What it means |
|---|---|---|
| Executed A0 × R3 trades | 35 | Primary evidence |
| EMA-excluded winners | 5 | Executed only in the EMA-free arm |
| Natural-rejected | 5 | Never A0 trades. Their outcome under Configuration N is taken from the existing N ledger |

**Sample caveat.** The 35 executed charts were selected as five per audit category, so they over-represent failures: −15.28R in total. The figures below describe this sample, not the strategy.

### 1.2 Results (executed A0 × R3, n = 35)

| Reviewer rating | n | Net R | Per trade | Win rate |
|---|---|---|---|---|
| Quality high | 9 | −6.81 | −0.757 | 33% |
| Quality medium | 21 | −5.60 | −0.266 | 43% |
| Quality low | 5 | −2.87 | −0.573 | 40% |
| Progression "yes" | 17 | −13.14 | −0.773 | 29% |
| Progression "unclear" | 18 | −2.13 | −0.118 | 50% |
| Timing early | 4 | −0.19 | −0.047 | 50% |
| Timing mid | 18 | −9.25 | −0.514 | 33% |
| Timing extended | 13 | −5.84 | −0.449 | 46% |
| Boundary: internal level | 21 | −5.83 | −0.277 | 48% |
| Boundary: range | 10 | −7.68 | −0.768 | 30% |
| Boundary: trendline | 3 | −0.60 | −0.199 | 33% |

**Discrimination: none beyond chance**
- **Pairwise ranking:** a winner was rated above a loser 46.9% of the time; 50% is chance (95% CI 30.0–64.4%).
- **Spearman** correlation of quality with net R: −0.16 (95% CI −0.44 to +0.13).
- **Average quality score by category** (0 = low, 2 = high):
  - ordinary stop 1.6 (the highest);
  - early entry 1.4;
  - bearish 1H and fast failure 1.2;
  - successful 1.0;
  - failure 2016 0.8;
  - delayed entry 0.6.

**The reviewer's mistakes**
1. **Accepted losers:** 6 of 21 losers were rated high quality:
   - B07, B11 and B31, all ordinary stops;
   - B12, a fast failure;
   - B16, bearish 1H;
   - B43, an early entry (−2.76R).

   Only 3 of 21 losers were rated low. Ordinary stop-outs, the trades the stop redesign targets, received the *highest* average quality.
2. **The structural-progression premise is contradicted in this sample.** Charts judged to show meaningful progression lost more (−0.773R per trade, 29% wins) than charts judged "unclear" (−0.118R, 50%).
3. **Missed winners:** B23 (+0.14R) and B34 (+0.27R), both small. Among the other groups:
   - two of the five EMA-free winners were rated low (B02, B04);
   - B25, natural-rejected and rated low, was a winner under N (+1.06R).
4. **"Extended" was penalised without outcome support.** Extended entries did no worse than mid entries (−0.45 vs −0.51R per trade). The reviewer's self-critique was right on this point.

**Bias check: bearish 1H**
- Ratings of the 18 bearish-1H charts: 7 high, 11 medium, 0 low.
- They account for 7 of the 12 high ratings across all 45 charts.
- Among executed trades, the mean quality score was 1.33 for bearish 1H, 0.88 for bullish and 1.00 for neutral.
- In this sample, though, bearish-1H trades were not worse:

| 1H state | n | Net R | Win rate |
|---|---|---|---|
| Bearish | 15 | −3.30 | 47% |
| Bullish | 8 | −7.74 | 25% |
| Neutral | 12 | −4.23 | 42% |

- **Conclusion:** the rating pattern is consistent with the footer influencing judgement, but the sample does not show it as an error. It is recorded, not acted on.

**What the reviewer got right**
1. **Factual decision-time citations are accurate.** Eleven checked claims match the decision data, for example:
   - B02 "trigger below EMA20": −0.88 ATR;
   - B03 "4.21 ATR EMA distance";
   - B34 "eight-bar delay".
2. **Boundary recognition matches the engine.**
   - Every "internal level" rating (21/21) is internal in the audit.
   - 8 of the 10 "range boundary" ratings are external.
   - This supports the premise that the controlling vs internal distinction in §3.1 is visually reproducible.
3. **"Extended" tracks displacement and delay more than distance from the edge:**

| Timing rating | Median close − EMA20 (ATR) | Median bars after breakout | Median distance above edge (ATR) |
|---|---|---|---|
| Early | 1.55 | 1 | 1.02 |
| Mid | 1.88 | 1 | 0.96 |
| Extended | 3.28 | 2.5 | 1.34 |

   This is consistent with the owner's correction that distance is not timing.
4. **Calibration was cautious.**
   - No rating was given high confidence.
   - Both low-confidence charts (B10, B32) were the compressed-scale charts the reviewer flagged.

**Natural-rejected group** (outcomes under the existing N ledger, not A0 trades)

| Chart | Rating | Outcome under N |
|---|---|---|
| B21 | High | +1.05R |
| B25 | Low | +1.06R |
| B27 | Medium | +0.03R |
| B38 | Medium | −1.00R |
| B20 | High | Not executed under N either |

**An exploratory observation (post hoc, not admissible)**
- I coded the reviewer's free-text evidence afterwards for mentions of overhead, nearby or remaining levels. That coding was chosen after seeing outcomes.
- Executed charts with such mentions: 16 trades, +0.13R, 56% wins. Charts without them: 19 trades, −15.40R, 26% wins.
- This is not evidence for any rule. It agrees with Focused A2: perceived nearby obstacles did not mark losers.
- It is the reason the near-obstacle rule (§3.4) stays limited to price *inside* supply and is reported separately (§7.4).

### 1.3 What is incorporated
**The admission rule, set in advance:** a finding enters V4 only as a correction of a design premise, and only if it holds among the executed trades with an interval that excludes chance. **No finding meets it.**
- **No rule is added, removed or changed** because of the chart review.
- **Premises confirmed descriptively:**
  1. No timing or extension restriction is added.
  2. No structural-progression requirement is added.
- **Premise supported:** boundary classification agrees with the mechanical internal/external classes, so the controlling-level design is reproducible by eye.
- **Recorded, not acted on:** the bearish-1H rating tendency, and the high rating of ordinary stop-outs.

---

## 2. Evidence base (descriptive, in-sample; unchanged from revision 3)
- **Distance is not timing.** The fill-distance terciles are location relative to one level only.
- **Pre-TP1 failures have no known cause.** 44% of trades failed before TP1 (67 trades, −79.0R). That is an entry-quality problem; its cause is not identified.
- **Initial stops.** Of 66 initial stops:
  - 48 had already closed back below the edge;
  - in 18 the boundary held on closes, and 12 of those 18 later traded to the TP1 price.
- **S1 (Phase 1 wider stop).**
  - Overall: −4.55R, through a target set at 1R of the wider risk and through overnight exposure.
  - On common trades the stop location gained +4.38R.
  - The S1T0 diagnostic made +5.80R.
- **Room rule.** It removed trades of roughly average quality (Focused A2).
- **Runner closures (restoration review).** 46 portions were closed:
  - 16 had no structure yet;
  - 27 had structure deeper than the net-positive floor;
  - 28 later reached their target, 17 of them without trading below the floor.
- **Cost bands, kept as evidence only, with no threshold:**

| Stressed cost as share of risk | Net R |
|---|---|
| < 5% | +20.20R |
| 5–10% | +11.80R |
| ≥ 10% | −17.35R (−14.48R gross) |

---

## 3. Design

### 3.1 Controlling levels (unchanged from revision 3)
Controlling levels are computed with the engine's causal `structure_pass`, on 1H (`major` swings) and on 4H (`context` swings):

| 1H/4H structure | Controlling high | Controlling low |
|---|---|---|
| Bearish | Protected high (`prot`, type +1): a close above it is a bullish CHoCH | Last swing low |
| Bullish | Structure high (`last_high`): a close above it is a BOS | Protected low (`prot`, type −1) |
| Neutral | Range high: the highest confirmed swing high since the state became neutral | Range low |

- **Gap resolution (§9):** in a bearish state before any bearish BOS has set a protected high, the controlling high is the last swing high (the engine's nearest structural break level above, the same level used in bullish states). Symmetrically, a bullish state with no protected low uses the last swing low (lows are not used in plans).
- Ordinary internal swings are not obstacles unless they coincide with a significant area.
- Swing confirmation is late (median about 1,118 minutes for 1H); this is reported, not patched.

### 3.2 Breakout types (unchanged)

| Type | 1H structure | The type's controlling obstacle |
|---|---|---|
| Transition | Bearish, with alignment ≠ −1 | 1H protected high |
| Trend expansion | Bullish | 1H structure high |
| Range expansion | Neutral | 1H range high |

- Once the 1H controlling high is broken, the 4H controlling high takes its place as the next ceiling. The 4H controlling high is always an obstacle.
- The type sets the obstacles only. It is not a veto, a score, or an extra confirmation.

### 3.3 Entry (unchanged)
- A0 recognition, trigger, extension cap, candle rules and EMA momentum/displacement.
- One decision per opportunity: a rejected plan ends the opportunity.
- Location is judged by structural reward remaining against risk (§3.4), not by distance or delay. No early or late preference.

### 3.4 Reward and risk quantities (corrections 4 and 5)
**Units.** Per share. "Gross" excludes costs. "Net" adds the stressed round trip ($0.04) and, on market exits, the $0.02 slippage. Each quantity is computed at the anchor (decision close + $0.02) and at the capped limit (the worst admissible fill).

| Quantity | Definition | What it is | What it is not |
|---|---|---|---|
| **u, A0 reward unit** | anchor − S0, where S0 = edge − 0.25·ATR15[k] − 0.05·ATR15[q] | A0's planned risk. It sets TP1 (= anchor + u, A0's TP1 price) and the entry cap | Not V4's risk |
| **W, theoretical whole-position reward** | Σ wᵢ·(TPᵢ − entry), over R3's portions (thirds, halves or single as the targets exist) | The reward **if every target fills**: an upper bound | Not an expectation |
| **Expected reward** | Not computed at decision time | Measured only from realized trades in the evaluation (§7.4): realized R, MFE, target-hit rates | No probability is assumed anywhere in the rules |
| **Thesis risk θ** | entry − (edge − 0.15·ATR15[k]); net adds slippage and cost | Planned loss if the thesis exit executes at its trigger level | Not a bound. The exit fills at the next open after the acceptance close, possibly lower, and gaps can be worse |
| **Maximum protective risk R** | entry − S; net adds slippage and cost | Planned loss at the protective stop price. **Sizes the position:** 1R of account risk at the anchor (A0 convention) | Not a bound through gaps or fast moves |

Typically u > θ, by 0.10·ATR15[k] + 0.05·ATR15[q] gross, and R ≥ u.

**The room check (gated): W_gross at the anchor ≥ u**
- It requires the obstacles to leave the whole position at least A0's own reward unit.
- With no obstacle (single uncapped target), W = u exactly and the check passes. A0's geometry is never rejected.
- It rejects a trade only when obstacles cap the targets so that the whole position's structural reward falls below what A0 would have targeted.
- It is a gross structural comparison, deliberately without costs.

**Why revision 3's "W ≥ thesis risk" was replaced.** The synthetic tests showed two defects:
1. **At the capped limit it rejects every uncapped single-target trade.** At the worst fill, W shrinks and θ grows by the same entry shift.
2. **With costs included it becomes a hidden volatility threshold.** Uncapped W − θ = 0.10·ATR_k + 0.05·ATR_q − slippage − 2 × cost, which is negative whenever the 15m ATR is below about $0.67. That would reintroduce an outcome-like cost filter the owner prohibited.

**Execution geometry at the worst admissible fill (gated).** The frozen safeguards are kept: marketable limit cap, 1-minute latency, fill = min(cap, arrival open + $0.02), cancel above the cap. With the V4 stop wider than A0's, a cap of 0.25·R would have allowed worse fills than A0 permits. So:

| Rule | Definition | Effect |
|---|---|---|
| **Entry cap** | close + 0.25·u | Identical to A0's cap when S = S0, never looser in price |
| **TP1 above every admissible fill** | TP1 > cap + $0.01 trade-through | – |
| **Swing cap at the cap price** | cap − S ≤ 2.5·ATR15[q] | – |
| **Entry inside supply** | No obstacle's near edge below cap + 0.25·ATR15 | Price must not still be inside supply at any admissible fill |

All four quantities are recorded at both the anchor and the cap for every plan (§7.4).

**Tests** (§6) confirm the following over 3,000 random plans × 7 fills between the anchor and the cap:
- reward remains ahead of every admissible fill;
- TP1 lies above every admissible fill;
- the swing cap holds;
- fills are bounded by the A0-unit cap.

### 3.5 Risk: thesis exit and protective stop (correction 3)
**Thesis exit** (unchanged)
- A 15m close ≤ edge − 0.15·ATR15[k] is a test.
- The next 15m close ≤ edge confirms acceptance back inside, and the position exits at the following minute open.
- A test that is reclaimed on the next close is a normal correction: no exit.

**Protective stop: resolved precedence**

```
S = min( S0 , max(L_k , Z_base) − 0.05·ATR15[q] )        (area breakouts)
S = S0                                                    (trendline breakouts: no area to bound widening)
```

The rules apply in this order:
1. **Never tighter than A0.** S ≤ S0 always.
2. **At the breakout's origin.** If the breakout-bar low lies below S0, the stop goes there.
3. **Never below the broken area's base,** unless rule 1 requires it. If the bar came from below the area, the stop is the area base − buffer, not the bar low.

**Resolved conflict.** When the area is so thin that its base lies above S0, rule 1 wins and S = S0. The area bound never makes the stop tighter than A0, and is inactive in that case. Trendline breaks keep S0, since they have no area to bound how far the stop could widen.

**Tests** (§6) cover the five precedence cases by name, plus 5,000 random cases of the invariants:
- S ≤ S0;
- S ≥ min(S0, Z_base − buffer);
- S = the formula.

### 3.6 Runner protection (correction 2)
**R3, unchanged where R3 keeps a runner**
- At a target fill, the R3 reference hierarchy is: 15m fractal low, then 5m protected low.
- A reference is valid if it is:
  - strictly tighter than the current stop;
  - strictly below the target-minute low;
  - at a level where the *whole* remaining runner keeps the trade's planned protected value above the requirement:
    - after TP1, need = 0;
    - after TP2, need = the protected value before TP2.
- If a reference passes, the whole runner is kept: R3 exactly. Tested against `rev.select_stop` on 5,000 random states.

**V4 runner sizing: only where R3 would close the runner**
- Take the first reference that is tighter and below price.
- Keep the largest weight k of the remaining weight w_r such that the planned whole-trade value is at least the requirement:

```
V(k) = realized
     + k · (s − slip − fill) / R
     + (w_r − k) · (m_low − slip − fill) / R
     − cost_R                                  ≥ need
```

**Terms**

| Term | Meaning |
|---|---|
| realized | Weighted R of all portions already exited, at their actual exit prices. That includes the actual proceeds of any earlier partial closure |
| s | The reference stop |
| m_low | The low of the target-fill minute. It conservatively values the closed part, which actually exits at the next open |
| slip | Market-exit slippage on both the kept stop and the closed part |
| cost_R | Stressed round-trip cost per share ÷ planned R, charged once for the whole original quantity (as in R3) |
| R | Planned risk per share |

**Properties**
- V is linear in k, so k = min(w_r, (V(0) − need) ÷ ((m_low − s) / R)).
- If V(0) < need, then k = 0: close, as in R3.

**What the rule guarantees**
- **Never more exposure:** 0 ≤ k ≤ w_r.
- Integer shares are rounded **down**.
- **Never a looser stop:** s > the current stop.
- The kept quantity's targets keep R3's allocation in proportion; the kept weight is spread over the remaining targets.
- After a partial closure, the next decision (after TP2) uses the **actual** next-open proceeds in "realized", not the valuation.

**Protection is conditional on execution**
- V ≥ need holds at the planned stop price and the planned valuation of the closed part.
- An overnight gap, a gap at the next open or a fast move can execute below either and realize a net loss.
- Every protected exit that realized a loss is reported, with its cause (§7.4).

**No structure yet:** close the runner (R3). The TP1-bar low and the financial-floor hold are both rejected.

**Tests (§6)**
- The worked example is exactly protected at the solved k, and any larger k is not.
- 20,000 random runner states:
  - k is within [0, w_r];
  - k + closed weight = w_r;
  - the stop is never loosened and is below price;
  - V ≥ need;
  - the result is identical to R3 wherever R3 keeps a runner.

---

## 4. The B1 V4 strategy (complete rules)

**Tags**
- **[A0]:** unchanged.
- **[R3]:** unchanged R3.
- **[V4]:** new or redesigned; each has an implementation switch (§6).

### A. Context
1. **Rejection [A0].** 1H structure bearish **and** 1H EMA alignment −1 at the breakout bar → no opportunity.
2. **Controlling levels [V4: `controlling_obstacles`].** As in §3.1, at bar q.
3. **Breakout type [V4].** As in §3.2.
4. **Obstacle set [V4: `controlling_obstacles`].**
   - Members:
     - significant areas (strength ≥ 2) whose upper edge is above the anchor;
     - the 1H controlling high and the 4H controlling high, if above the anchor.
   - Obstacles are merged when the gap between them is less than 0.25·ATR15[q].
   - Each obstacle's level is its near (lower) edge.
5. **Recorded only:** 4H state, area freshness, position in the 1H leg.

### B. Recognition [A0]
- **Level:** a significant area's upper edge (known at k−1), or a 1H trendline.
- **Breakout bar:**
  - close ≥ edge + 0.15·ATR15[k], with the previous close not at or past that threshold;
  - body ≥ 0.3 of the bar's range;
  - close in the upper half of the bar.
- **Duplicates:** a level within 0.25 ATR of one broken in the last 26 bars is not a new opportunity.
- **Opportunity life:** bars k+1…k+16. It ends at the first of:
  - an invalidation close (≤ edge − 0.15·ATR15[k]);
  - a retest touch (low ≤ edge + 0.25·ATR15);
  - a decision;
  - bar k+16.
- **Values kept:** T = H[k], L_k = L[k], Z_base = the broken area's lower edge.

### C. Entry
- The decision bar is the first bar in the opportunity's life with all of:
  - **trigger** [A0]: C[q] > T and C[q] − T ≤ 0.5·ATR15[q];
  - **trigger-bar close** in the upper half [A0];
  - **EMA** [A0]: warm-up complete; EMA5 > EMA9; C[q] − EMA20 ≥ 0.5·ATR15[q];
  - **window** [A0]: 09:45–15:30 ET, not the session's last bar, not a reserved session.
- **Removed:** the consolidation-classifier gate and the natural-risk clause.
- **One decision [V4: `one_decision`].** The plan is computed once, at the first triggered bar. A rejected plan ends the opportunity.

### D. Risk [V4: `protective_stop`, `thesis_exit`]
**Levels**
- Anchor = C[q] + $0.02.
- S0 = edge − 0.25·ATR15[k] − 0.05·ATR15[q].
- u = anchor − S0.
- S as in §3.5.
- R = anchor − S; the position is sized to 1R of account risk.

**Plan checks [A0]**
- Floor: C[q] − S ≥ max(0.4·ATR15[q], $0.20).
- Swing cap: R ≤ 2.5·ATR15[q].

**Before TP1**
- **Protective stop:** any minute low ≤ S. A gap opening below the stop fills at the open [contract].
- **Thesis exit:** as in §3.5. It is a market exit, with slippage. It is evaluated on completed bars in every session held.

**After TP1:** §4.F governs the position.

### E. Targets, room and execution geometry [V4: `obstacle_targets`, `entry_inside_supply`, `position_room`, `limit_geometry`]
**Cap**
- Cap = C[q] + 0.25·u (the frozen 0.25 fraction, applied to A0's unit).
- Fill = min(cap, arrival open + $0.02). Cancel if the arrival open is above the cap [contract].

**Targets**

| Target | Rule |
|---|---|
| TP1 | anchor + u, or the first obstacle's near edge − $0.01 if that is lower |
| TP2 | The next merged obstacle beyond TP1's: beyond O1 if TP1 is obstacle-capped, else the first obstacle above anchor + u |
| TP3 | The merged obstacle after TP2's |

**Portions [R3]:** thirds, halves or a single target, as the targets exist.

**No trade (terminal) if any of:**
- an obstacle's near edge lies below cap + 0.25·ATR15[q] (entry inside supply);
- TP1 ≤ cap + $0.01;
- cap − S > 2.5·ATR15[q];
- W_gross at the anchor < u.

### F. Runner management [R3 + V4: `runner_sizing`]
- As in §3.6, after TP1 and after TP2.

**Hold [A0]**
- Three sessions; overnight holding allowed.
- Exit 5 minutes before the close of session 3.
- None of: EMA exit, break-even move, trailing stop, fourth session.

### G. Portfolio [A0]
- At most 1 position per instrument and 2 in total.
- A 15-minute duplicate-submission window.

### H. No-trade conditions
1. 1H bearish structure with 1H alignment −1.
2. Recognition fails.
3. The opportunity has ended.
4. Trigger, extension, trigger-bar close, EMA or time-window conditions fail.
5. Floor or swing cap fails, at the anchor or at the cap.
6. Entry inside supply.
7. TP1 not above the cap.
8. Whole-position structural reward below u.
9. Arrival open above the cap; capacity full; or a duplicate submission.

**Out of scope:** shorts, retests, continuation.

---

## 5. Critical review of the corrections
1. **Runner sizing may keep only small fractions.**
   - Where structure is deep, k can be a small share of the runner.
   - The benefit over R3's closure is then small; the downside is bounded by V ≥ need, except through gaps.
   - Reported: the distribution of k and the realized value of sized runners.
2. **The A0-unit cap.**
   - It keeps the frozen safeguard's price bound.
   - It may cancel some fills that a 0.25·R cap would have accepted. These are reported as cancellations by reason.
3. **The room check compares with A0's own target.** It is a structural, not economic, test. The economics are judged by the evaluation, not assumed.
4. **Trendline breaks keep S0.** That forgoes wider structural stops on 8-trade-scale cohorts, in exchange for no unbounded widening.
5. **The objectives remain unlikely to be met in-sample** (revision 3, §6 limits stand):
   - false breakouts are not prevented;
   - the R-unit denominator grows where S < S0;
   - the 2016–2017 low-volatility losses are not targeted by any threshold.

---

## 6. Implementation verification (synthetic; no market data)

**Module:** `b1v4_rules.py`. Decision-time pure functions:
- `Flags`;
- `protective_stop`;
- `obstacle_set`;
- `geometry`;
- `plan`;
- `thesis_exit_due`;
- `runner_keep` / `runner_decision`;
- `scale_portions`;
- `shares`.

The module reads no data and simulates nothing.

**Tests:** `test_b1v4_rules.py`. **20 passed.** Run from `research/asps/source` with the repository's standard environment.

| Test | Checks |
|---|---|
| `test_a0_flags_disable_every_v4_rule` | All nine V4 switches are off in A0 mode, and A0's three rules are restored (natural clause, 1R room rule, classifier gate). Together these cover every flag |
| `test_a0_mode_reproduces_frozen_capped_plan_and_r3_targets_exactly` | On 2,430 synthetic plans (areas, closes, ATRs, invalidations, differing ATR_k), A0 mode returns exactly `capped.capped_plan` and `rev.targets_for`, including rejection reasons. Controlling highs and a far breakout-bar low are supplied and have no effect |
| `test_protective_stop_precedence` (5 cases) | Origin above the area base; bar from below the area; bar low above S0; thin area base above S0; trendline |
| `test_protective_stop_randomised_invariants` | 5,000 cases: never tighter than S0; never below the area base unless S0 requires it; exact formula |
| `test_geometry_quantities_are_distinct_and_ordered` | Worked example: u, cap from u, TP1 at A0's price. W, θ and R gross/net at the anchor and the cap; θ < R; W = u when uncapped |
| `test_cap_never_looser_than_a0` | 3,000 cases: V4 cap ≤ A0 cap |
| `test_room_rejects_when_obstacles_cap_the_whole_position` | An obstacle-capped single target is rejected. The same TP1 cap is accepted when TP2/TP3 compensate |
| `test_any_fill_at_or_below_the_limit_keeps_accepted_geometry` | 3,000 random plans × 7 fills: reward ahead, TP1 above the fill, swing cap holds, fill ≤ the A0-unit cap |
| `test_entry_inside_supply_uses_the_limit_and_counts_controlling_highs` | Controlling high near the cap → rejected; a non-significant area is ignored; the switch removes controlling highs |
| `test_obstacles_merge_and_targets_follow_them` | Merging under 0.25 ATR; TP2/TP3 from areas and the 1H high |
| `test_thesis_exit_needs_acceptance` | Test-and-reclaim keeps the trade; test-and-accept exits |
| `test_runner_r3_behaviour_unchanged_when_full_runner_is_protected` | V4 = R3 when R3 keeps the runner |
| `test_runner_sizing_arithmetic` | The solved k is exactly protected, a 1% larger k is not, and R3 would close |
| `test_runner_sizing_randomised_invariants` | 20,000 states: exposure bound, weights, stop never loosened and below price, V ≥ need, equal to R3 where R3 keeps |
| `test_rev_select_stop_matches_runner_decision_in_r3_mode` | 5,000 states: identical to the frozen `rev.select_stop` |
| `test_allocation_preserved_and_integer_shares_round_down` | Proportional allocation; shares rounded down |

**Defect found and fixed by these tests:** the room and cap geometry (§3.4). Revision 3's room check, evaluated at the 0.25·R cap, rejected all uncapped single-target plans.

### 6.1 Integration and data-level verification (done at freeze)
- `b1v4.py` runs the rules over the frozen engine (`b1v2.replay`, capped entry, `rev` R3 exits) and contract. `test_b1v4.py` (217 synthetic exit-engine test cases: 17 tests, the equivalence test over 200 random paths) and `b1v4_verify.py` (41 data-level checks, development data only) pass. Results: `V4_VERIFICATION_REPORT.md`, `evidence/v4_verify/checks.json`.

**Originally listed here as to be written before freezing (now done):**
- The integration layer `b1v4.py`, which runs these rules over the frozen engine and contract:
  - controlling levels from `structure_pass`, including the neutral range bounds;
  - the thesis exit inside the per-portion exit loop;
  - runner sizing inside `rev.run_portions` semantics.
- Its tests:
  - the data-level A0 reproduction (all switches off must reproduce the committed A0 × R3 ledgers exactly);
  - the causality and perturbation tests.

  These tests run on development data. They compare ledgers but compute no V4 outcome. Running them requires your authorization (§7.2).

---

## 7. Frozen evaluation contract (proposed for approval)

### 7.1 Freeze (after approval, before any V4 outcome)
Commit and push, with SHA-256 hashes:
- this specification;
- `b1v4_rules.py` and `b1v4.py`;
- all tests;
- `b1v4_contract.json`, containing the criteria below;
- the attribution plan.

No change after freezing without a new owner decision.

### 7.2 Pre-run integrity (must all pass)
- The synthetic suite (§6).
- **Data-level A0 reproduction:** all switches off reproduces the A0 × R3 setup and portfolio ledgers exactly.
- Causality and perturbation, with structure regeneration.
- **Audits:**
  - reserved sessions;
  - duplicates;
  - latency;
  - fill ≤ cap;
  - thesis-exit timing;
  - runner reference validity;
  - k ≤ w_r;
  - stop monotonicity.

### 7.3 One run
- SPY/QQQ, 2016–2021.
- Setup and portfolio books.
- Costs: base, stressed, and 1.5× stressed.

### 7.4 Pre-registered reporting (descriptive)
**Both books**
- Trades, win rate, TP1 rate, expectancy, PF, net R, drawdown and underwater time.
- MFE and MAE.
- Results by year and by instrument.

**Geometry**
- Distributions of u, W, θ and R at the anchor and at the cap.
- Realized fill vs cap.
- Realized loss on thesis exits vs θ, and on stops vs R.
- **Expected reward measured:** realized R and target-hit rates by W/u band.

**Exits**
- Thesis exits; tests that were reclaimed; protective stops; gaps.
- Overnight exposure before TP1.

**Runners**
- How each runner decision went: kept whole, sized (with the distribution of k), or closed.
- Giveback.
- **Every protected exit that realized a net loss, with its cause.**

**Cohorts**
- By breakout type and by controlling obstacle.
- Entry inside supply (shadow).
- N-type entries.
- Friction bands.
- Trigger delay.

**Concentration:** results with and without the top 15 winners.

**Attribution vs A0 × R3, by matched opportunity**
- Same entry, different plan.
- New entries, by admitting rule.
- Lost entries, by rejecting rule.
- Shadow trades are simulated under the same contract and never mixed into results.

**Reserved-session exits:** reported separately.

**Required distinctions (added at freeze, owner's approval of revision 4).** Exact definitions are in `b1v4_contract.json` → `reporting.required_distinctions`:
1. **Entry quality vs nearer targets.** Entry quality is measured independently of targets: MFE/MAE in A0 units u and +1u before −1u. TP1 rates are reported separately for obstacle-capped and uncapped TP1, and at A0's vs V4's TP1 price on matched opportunities.
2. **Avoided unnecessary stop-outs vs larger losses on genuine structural failures.** Matched-opportunity avoided stops with their subsequent outcome; the extra loss when both stop; structural failure defined as a 15m close below the area base.
3. **Runner retention vs overnight exposure.** Hold time, sessions held, overnight gap R on runner portions, intraday vs overnight runner contribution.
4. **Profitability vs sizing and the R denominator.** Results in R, in u and in constant dollar risk; the change vs A0 is decomposed into price outcome and the denominator effect.
5. **Whole-position profitability vs target-hit rates.** Net R by target-hit pattern, and trades that hit TP1 but finished net negative.
6. **Practical runner quantities vs fractional positions.** Integer-share accounting at $100 and $1,000 per 1R, rounded down, and its difference from fractional accounting.

### 7.5 Development criteria (all must hold, in both books)
1. Stressed expectancy ≥ A0's + 0.05R.
2. Stressed PF ≥ 1.35.
3. Maximum drawdown not deeper than A0's: 22.45R setup / 18.64R portfolio.
4. Positive years not fewer than A0's, and both instruments net-positive.
5. Net R without the top 15 winners ≥ A0's equivalent.
6. Net R > 0 at 1.5× stressed costs.
7. At least 110 setup trades.
8. All integrity checks pass.

**Meaning of the result**
- **Passing:** only permits a request for separately authorized validation on data V4 was not designed on. It does **not** show the objectives are met, and is not a promotion or a live-trading decision.
- **Objectives:** reported against, alongside the criteria, with the gap stated plainly.
- **Failing:** no promotion, no salvage cycle, attribution goes to owner review.

---

## 8. Governance
- Preserved: A0 × R3, every benchmark, ledger and checksum, and the execution contract with its safeguards.
- Restricted-data boundaries are unchanged. Continuation remains suspended.
- No historical evaluation was run. The only computations in this revision:
  - the chart-review join on existing ledgers;
  - the synthetic rule tests.
- Integration, verification and freezing were authorized for revision 4. The data-level checks used development data only, for A0 reproduction and integrity. V4 books were replayed in memory for mechanics audits; no V4 performance statistic was computed or reported.
- **Next decision:** authorization of the single comprehensive V4 historical evaluation (§7.3, `b1v4_contract.json`).

---

## 9. Implementation resolutions and disclosures (freeze)
1. **Bearish state with no protected high.** The controlling high is the last swing high (§3.1). It is active at 191 of 513 V4 decisions. Removing it would change the targets of 5 plans and no accept/reject decision. This is a plan-level count with no outcomes.
2. **Bullish state with no protected low.** The controlling low is the last swing low. It is reported only.
3. **Thesis exit timing.** The exit is at the open of the minute t15[j] + 1 min, the frozen 1-minute latency convention.
4. **Thesis exit rarely reachable.**
   - The test level (edge − 0.15·ATR_k) lies only about 0.15 ATR above S0.
   - In the in-memory V4 replay, all 119 acceptance signals over the swing horizon came after the trade had already exited by stop, target or flat. The rule therefore never executed.
   - It is implemented, tested synthetically and perturbation-tested on data. It is not changed (no new rule).
5. **One decision per opportunity.** As in A0, T and I are constant per opportunity, so a rejected plan is terminal. The frozen stale-rearm rule implements this; it was verified on all V4 decisions.
6. **Fractional portions.** The backtest uses fractional portion weights. Integer quantities are audited (the median 1R budget for one share per kept runner portion is about $2.6) and will be reported per distinction 6.
7. **Evaluation reporting script.** It does not exist yet. It must be committed with its hash before the authorized run, and may compute only what the contract defines.
