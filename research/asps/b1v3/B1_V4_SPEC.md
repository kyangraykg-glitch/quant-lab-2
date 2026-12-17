# B1 V4: consolidated breakout strategy specification

**Status: revision 3, for final independent review.**
- Not frozen, implemented, configuration-tested or backtested.
- No historical evaluation, outcome computation or geometry computation was run to prepare it.
- Freezing it would not authorize execution.
- Continuation remains suspended.

**Basis**
- Owner directive "B1 V4 — Consolidated Strategy Development Directive".
- The reviewer's "B1 Blind Chart Review — Overall Answers".
- The owner's rejection of revision 1.
- The owner's review of revision 2: "improvement, not yet approved", with final design corrections 1–7.

**Frozen benchmark: A0 × R3**

| Book | Trades | Net R | Per trade | Profitable | PF | Max DD |
|---|---|---|---|---|---|---|
| Setup | 153 | +14.65R | +0.096R | 56.9% | 1.19 | 22.45R |
| Portfolio | 146 | +16.10R | | | | 18.64R |

**Scope**
- SPY/QQQ, long breakouts, 2016–2021 development data.
- Corrected execution contract and portfolio constraints, unchanged.
- No restricted data accessed: validation instruments, 2022–2024, 2025–2026, or the sealed lab5 material.

**Principle of this revision.** Revision 3 strengthens the B1 foundation; it is not a new framework.
- The breakout recognition, trigger, momentum conditions, execution contract and R3 target hierarchy stay.
- Revision 2's coordinated risk design stays: the thesis exit is separate from the protective stop, and TP1 is tied to the thesis.
- Three things are developed:
  - which structure *controls* the trade;
  - what the complete position can realistically earn against it;
  - how the runner is protected by structure rather than by a tightened stop.

---

## 0. What changed from revision 2

| # | Owner correction | Revision 2 | Revision 3 |
|---|---|---|---|
| 1 | Controlling vs ordinary swings; 4H and 1H used meaningfully | Most recent confirmed 1H high used as the obstacle | **Controlling levels** come from the engine's own structure-break logic: the protected swing and the range bounds, on both 1H and 4H. Ordinary internal swings are not obstacles (§3.1) |
| 2 | Practical transition / trend / range interpretation | External or internal role only | **Three breakout types.** Each is defined by the structural event the break represents and by what price must do for it to pay. The type sets the controlling obstacle and the thesis. No scoring (§3.2) |
| 3 | Coordinate opportunity, momentum, location | Trigger plus a 0.5R TP1 room check | Location is judged by **structural reward remaining against thesis risk**, not by distance or bar count. Earlier and later entries are treated alike (§3.3, §4.E) |
| 4 | Normal corrections must not invalidate | Thesis exit on one 15m close back inside | Thesis exit requires **acceptance**: a close back inside that the next bar does not reclaim. The protective stop is bounded by the broken area's base, so risk is not widened beyond structure (§4.D) |
| 5 | Whole-position reward; near obstacles not ignored | TP1-only room check; obstacles within 0.25 ATR ignored | **Position reward ≥ thesis risk**, computed over all three portions. An obstacle at the entry means the trade is still inside supply, so there is no trade (§3.4, §4.E) |
| 6 | Last 15m low not meaningful; net-positive is not guaranteed | TP1-bar low added as runner reference | TP1-bar low **withdrawn**. When the real structure is deeper than the net-positive floor, the runner is **resized to fit the structure** instead of being closed or given an artificial stop. Protection is stated as conditional on execution (§4.F) |
| 7 | Complete the per-chart comparison | Blocked | **Still blocked:** no CSV has reached this session (§1) |

---

## 1. Per-chart blind-review comparison (correction 7)

### 1.1 Status
The review says "the supplied CSV", but **no CSV has reached this session**. This is the fourth request. Before writing this revision I searched again:
- the repository;
- the remote branch (head `68b56ee`);
- the upload and attachment folders (both empty);
- every recently modified file on the machine.

**Consequences**
- I have not compared any individual classification, and I will not infer or reconstruct one.
- §1.2 lists only what the answer key alone can establish.
- No design element in §3–§4 rests on the reviewer's ratings.

**How to supply it.** Paste the 45 rows as plain text in a message, or commit `B1_blind_review_answers.csv` to the branch. `review_eval.py` (committed in `006d8e3`) then runs the pre-registered comparison (§1.3) without changes. Its result is appended to this specification as an addendum before any freeze.

### 1.2 What the key alone establishes about the reviewer's overall answers

**1. Bearish-1H ratings.** The reviewer stated that no bearish-1H example was rated low.
- 18 of the 45 charts carry a bearish-1H footer.
- 4 of the 5 `ordinary_stop` losers (net −6.05R) are bearish-1H.
- So at least four losing bearish-1H trades were rated medium or high.

**2. The sample was selected, not drawn at random.**
- It is five charts per audit category; bearish-1H is 40% of the sample against 29% of A0 trades.
- The aggregate counts describe this sample, not the strategy: quality 12 high / 25 medium / 8 low; timing 8 early / 23 mid / 14 extended.

**3. The 45 charts fall into three evidence groups:**

| Group | Charts | What a rating can be compared with |
|---|---|---|
| Executed A0 × R3 trades | 35 | Trade outcome |
| EMA-excluded winners (another arm, other management) | 5 | Outcome under that arm only |
| Natural-rejected, never executed | 5 | The later price path only, never a trade result |

**4. Two unclear judgements cannot carry a rule.**
- "Progression unclear" in 23 of 45.
- The self-reported subjectivity of boundaries.

### 1.3 Pre-registered comparison (runs on receipt)
**Method**
- Groups are reported separately.

**Mistakes identified**
- Accepted losers: a high rating on a category 1–2 trade.
- Missed winners: a low rating on a category 3–6 trade.
- Confident mistakes: either of the above with high confidence.
- Bias: ratings by 1H state, by breakout type (§3.2), and internal vs controlling level.

**Discrimination**
- Spearman correlation of rating with net R.
- Pairwise successful-over-failed ranking, where 0.5 is chance, with small-sample intervals.

**Timing**
- The timing rating is compared with outcomes.
- Separately, it is compared with fill distance.
- Distance is never treated as timing.

**Admission rule**
- A finding enters V4 only as a correction of a design premise, never as a filter.
- It must also hold in the 35 executed trades with an interval that excludes chance.
- Anything weaker is recorded, not used.

---

## 2. Evidence, read correctly
All relationships below are descriptive, in-sample and unvalidated. None is a causal finding.

- **Distance is not timing.**
  - The fill-distance terciles (nearest −2.89R, middle +12.25R, farthest +5.29R) describe location relative to one level only.
- **The pre-TP1 failure rate is not a known cause.**
  - 44% of trades (67 trades, −79.0R) failed before TP1. That establishes an entry-quality problem, not that range movement caused it.
- **Initial stops.**
  - 48 of A0's 66 initial stops had closed back below the edge first.
  - In 18 the boundary held on closes, and 12 of those 18 later traded to the TP1 price.
- **S1, the breakout-candle stop.**
  - The arm lost overall (−4.55R) through a target set at 1R of the wider risk, and through overnight exposure.
  - On the 136 trades both arms filled, the stop location gained +4.38R.
  - S1T0, the same stop with A0's target price, made +5.80R with a 15.5R drawdown. It is a diagnostic only.
- **Room rule.** The trades it removed were of roughly average quality (Focused A2).
- **Runner closures (restoration review).** 46 portions were closed:
  - 16 had no structure yet;
  - 27 had a structure, but deeper than the net-positive floor (median 2.20 ATR for 15m and 1.52 ATR for 5m below the TP1-minute low, against a floor 1.83 ATR below);
  - 28 later reached their target, 17 of them without trading below the floor;
  - holding at the floor was judged likely negative.
- **Cost bands (preserved; no threshold).**
  - Stressed cost below 5% of risk: +20.20R. From 5% to 10%: +11.80R. At 10% or more: −17.35R, which was already −14.48R before costs.
  - Most of the last band falls in 2016–2017 and the low-volatility tercile.
- **Internal breakouts.** +15.40R with runners, −11.88R without them.

---

## 3. Design

### 3.1 Market structure: controlling levels (correction 1)
**The problem.** The most recently confirmed swing is often a minor internal pivot. A level controls the trade only if its break *changes the structure*. The engine already identifies such levels causally in `structure_pass`, for both 1H and 4H:

| Controlling level | Engine definition | Meaning |
|---|---|---|
| **Protected high** (bearish structure) | The swing high from which the last bearish break of structure (BOS) began (`prot`, type +1) | A close above it is a bullish CHoCH: the bearish structure is over |
| **Protected low** (bullish structure) | The swing low from which the last bullish BOS began (`prot`, type −1) | A close below it ends the bullish structure |
| **Structure high** (bullish structure) | The last swing high not yet broken (`last_high`) | A close above it is a bullish BOS: trend expansion |
| **Range high / low** (neutral structure) | The highest high and lowest low among the confirmed swings since the structure last became neutral | Leaving the range is a range expansion |

**Definitions used below**
- **Controlling high** on a timeframe (1H and 4H):
  - the protected high if the structure is bearish;
  - the structure high if it is bullish;
  - the range high if it is neutral.
- **Controlling low:** the protected low if bullish, the range low if neutral, and the last swing low if bearish.

**What is excluded**
- Ordinary swings between these levels are **not** obstacles, unless they coincide with a significant area (strength ≥ 2), which already includes 4H swings, prior-day and prior-week extremes.
- This removes revision 2's use of the last confirmed 1H high as an automatic ceiling.

**Timing caveat.** Confirmation is causal but late: 1H swings confirm a median of about 1,118 minutes after their extreme. A controlling level can be stale or not yet formed. This is reported as a limitation, not patched.

### 3.2 Breakout types (correction 2)
**Classification.** Each opportunity takes exactly one type, from the 1H structure at the breakout bar and where the broken level sits relative to the 1H controlling high:

| Type | 1H structure | What the break represents | What must happen for it to pay | Controlling obstacle (first ceiling) |
|---|---|---|---|---|
| **Transition** | Bearish, alignment not −1 (aligned bearish is rejected [A0]) | Recovery against a bearish structure | Price must travel to the 1H protected high | The 1H protected high. If the break itself closes above it, this is the CHoCH and the obstacle passes to the 4H controlling high |
| **Trend expansion** | Bullish | Continuation of an established up-structure | Price must extend the leg beyond the structure high | The 1H structure high if still above. Once broken (BOS), the 4H controlling high |
| **Range expansion** | Neutral | Price leaving balance | Price must leave the range | The 1H range high if still above. Once broken, the 4H controlling high |

**The 4H role**
- The 4H controlling high is always in the obstacle set (§4.A).
- So a 1H expansion that runs into 4H supply has its profit potential bounded there.
- There is no 4H alignment requirement and no 4H veto. 4H matters by limiting reward, which is what it does to price.

**What the type changes.** It is not a label: it sets which controlling high bounds the trade, and so the targets and the room check (§3.4).
- **No type is excluded.** The transition cohort (+15.61R) and internal breakouts are runner-dependent and descriptive.
- **No type gets a different trigger, momentum or confirmation rule.** Additional confirmation requirements are not added.

### 3.3 Entry: opportunity, momentum and location together (correction 3)
**Kept unchanged** [A0]
- Recognition, the trigger, momentum and displacement.
- One decision per opportunity: the first qualifying bar. A rejected plan ends the opportunity, because waiting only changes the price paid (chasing).

**Location is judged against the structure the opportunity is about**
- An early entry, near the broken edge, has a small thesis risk u and most of the structural room still ahead.
- A later entry has a larger u and less room.
- The room check (§3.4) compares the whole position's structural reward with u.
- Neither earlier nor later is preferred: the same rule admits an early entry with modest room and a late entry with large room, and rejects either when the remaining room no longer pays for the thesis risk.
- This replaces the hidden 0.70 ATR distance (not adopted; revision 2 §3.3 reasoning stands) and revision 2's TP1-only 0.5R check.

**Momentum** [A0]
- EMA5 > EMA9.
- Close at least 0.5 ATR above EMA20.
- Upper-half closes on the breakout and trigger bars.

These are the only entry components with independent support (the EMA-free arms N0/N1 were strongly negative). They are not duplicated or extended.

### 3.4 Profit potential of the complete position (correction 5)
**Why TP1 alone is the wrong test.** A higher win rate bought with smaller wins need not raise expectancy. Revision 2 tested TP1 only.

**V4 compares the structural reward of the whole position with the thesis risk**

```
W = (1/3)·(TP1 − anchor) + (1/3)·(TP2 − anchor) + (1/3)·(TP3 − anchor)
```

- The targets are those of §4.E.
- Where R3 merges portions because a target is missing, W uses the merged allocation. Example: a single target means W = TP1 − anchor.
- **Room check: W ≥ u.**
  - If the trade reaches its structural targets, the position must earn at least what it loses when the thesis fails.
  - This is the break-even relation between reward and the thesis loss, not a tuned number.
- **Consequence for the A0-like case.** With no obstacle, TP1 = anchor + u, the same TP1 price as A0, so the check passes exactly.
  - It fails only when obstacles cap the targets so that the whole position cannot earn back the thesis risk.

**Win size is not reduced in price**
- The uncapped TP1 price equals A0's.
- Average wins in R units are smaller only because R, the protective risk, is the denominator for sizing. Losses on thesis exits are expected near u, not R.
- So the R-unit comparison with A0 is like-for-like in account risk: both risk 1R per trade.
- The evaluation judges expectancy and drawdown, not win rate (§7.5).

**Near obstacles are not ignored**
- A significant area or controlling high whose near edge is within the engine's merge distance (0.25 ATR15) above the anchor means price is still inside that supply: the breakout has not cleared it. **No trade.**
- If that obstacle is later broken, its break is its own opportunity, recognized normally.
- Obstacles beyond the merge distance cap TP1 or set TP2/TP3.

### 3.5 Risk: thesis invalidation and protective stop (correction 4)
**Thesis invalidation is acceptance back inside the broken area**
- A 15m close ≤ edge − 0.15·ATR15[k], A0's own invalidation definition, marks a **test**.
- The thesis fails only if the **next** 15m bar also closes ≤ edge.
- A correction that dips into the area and is reclaimed on the next close is a normal retest and does not exit.
- This adds no threshold; it requires the close inside to be accepted.

**The protective stop sits at the breakout's structural origin, bounded by the area**
- Its level is the breakout-bar low, but never below the broken area's base and never above A0's stop.
- So risk is wider than A0's only where the breakout bar's own structure is lower.
- It is never wider than the area that was broken.
- For trendline breaks, which have no area, it is the breakout-bar low.

**Not S1**
- TP1 is not 1R of the wider risk; it stays at A0's price or the obstacle.
- Most failures should exit at the thesis level.
- Overnight gap exposure remains, and is reported (§7.4).

### 3.6 Runner protection (correction 6)
**Why the TP1-bar low is withdrawn.** It has no structural meaning: it would turn normal corrections into exits.

**The real conflict**
- Meaningful support (the 15m higher low, the 5m protected low) often lies deeper than the level at which the trade stays net-positive.
- R3 resolves this by closing the runner.
- Revision 2 resolved it by inventing a nearer stop.

**V4 keeps the meaningful stop and sizes the runner to it**
- At TP1, find the R3 reference, 15m first and then 5m, using R3's validity tests apart from net-positivity.
- If the full runner would remain net-positive there, keep it [R3].
- If not, keep only the **fraction** of the runner whose loss at that stop the realized TP1 profit covers after costs. The rest closes at the next open.
- The stop stays at real structure, so the corrections that structure allows are allowed. The banked profit is protected by **position size**, not by a tighter stop.

**Unchanged from R3**
- If no structural reference exists yet ("no structure", 16 of 46 closures), the runner closes [R3].
- Holding at the financial floor stays rejected.

**Protection is conditional on execution**
- A stop is a trigger, not a price.
- An overnight gap or a fast move through the stop can fill below it and turn the trade net-negative.
- V4 does not claim the trade stays net-positive. It claims the planned loss at the stop does not exceed the realized profit.
- The evaluation reports every protected exit that realized a net loss, and its cause (§7.4).

---

## 4. The B1 V4 strategy (complete rules)

**Tags**
- **[A0]**: unchanged.
- **[R3]**: unchanged R3.
- **[V4]**: new or redesigned.
- **[–]**: removed.

**Conventions**
- Completed 15m bars; k is the breakout bar and q the decision bar.
- ATR15 is the 14-period 15m ATR.
- Structure, areas, trendlines and EMA states use the engine's existing causal definitions (`structure_pass` on the 1H `major` and 4H `context` swings).

### A. Context and structural map
1. **Rejection [A0].** At bar k, 1H structure bearish **and** 1H EMA alignment −1 means no opportunity.
2. **Controlling levels [V4].** At bar q, the controlling high and low on 1H and on 4H, as in §3.1.
3. **Breakout type [V4].** Transition, trend expansion or range expansion, as in §3.2.
4. **Obstacle set at bar q [V4].** Only the following; ordinary internal swings are excluded. Each obstacle's level is its near (lower) edge, and obstacles within 0.25·ATR15 of each other merge at the lower edge.
   - every significant area (strength ≥ 2) whose near edge is above the anchor;
   - the 1H controlling high, if above the anchor;
   - the 4H controlling high, if above the anchor.
5. **Recorded, not rules:** 4H state; area freshness; and position in the 1H leg (ATR(1H) from the 1H controlling low).

### B. Opportunity recognition [A0]
1. **Level:** the upper edge of a significant area (strength ≥ 2, known at k−1), or a 1H trendline at bar k.
2. **Breakout bar:**
   - C[k] − edge ≥ 0.15·ATR15[k], with the previous close not past it;
   - body at least 0.3 of the range;
   - close in the upper half.
3. **Duplicate:** within 0.25 ATR of a level broken in the last 26 bars.
4. **Life:** bars k+1 … k+16. It ends at the first of:
   - a close ≤ edge − 0.15·ATR15[k];
   - a retest touch (low ≤ edge + 0.25·ATR15);
   - a decision;
   - k+16.
5. **Breakout-bar values:** T = H[k] and L_k = L[k]. For an area, Z_base = the area's lower edge.

### C. Entry
The decision bar is the **first** bar in the opportunity's life with all four conditions:

| # | Condition | Tag |
|---|---|---|
| C1 | C[q] > T and C[q] − T ≤ 0.5·ATR15[q] | [A0] |
| C2 | Trigger-bar close in the upper half of its range | [A0] |
| C3 | EMA warm-up complete; EMA5 > EMA9; C[q] − EMA20 ≥ 0.5·ATR15[q] | [A0] |
| C4 | 09:45–15:30 ET; not the last bar; not a reserved session | [A0] |
| – | Consolidation-classifier gate; natural-risk clause | [–] |

- If C1–C4 fail, the next bar is tried [A0].
- At the decision bar the plan (§4.D–E) is computed once. If it is rejected, the opportunity ends [V4].

### D. Risk [V4]
**Levels**

| Level | Definition |
|---|---|
| Anchor | C[q] + $0.02 [A0] |
| S0 | A0's stop = edge − 0.25·ATR15[k] − 0.05·ATR15[q] |
| u | thesis unit = anchor − S0 |
| S | protective stop = min(S0, max(L_k, Z_base) − 0.05·ATR15[q]). For a trendline: min(S0, L_k − 0.05·ATR15[q]) |
| R | anchor − S. Position size = 1R of account risk [A0 convention] |

**Before TP1**
- **Protective stop:** any minute low ≤ S. A gap through the stop fills at the open [A0 contract].
- **Thesis exit:**
  - a 15m close ≤ edge − 0.15·ATR15[k], followed by the next 15m close ≤ edge, closes the position at the following minute open;
  - this is a market exit with the contract's slippage;
  - it is evaluated on completed bars in every session held, the session boundary included.

**After TP1:** the thesis exit no longer applies; §4.F governs the position.

### E. Targets and room [V4]
**Entry inside supply.** If an obstacle's near edge is within 0.25·ATR15[q] above the anchor, there is **no trade**.

**Targets**

| Target | Price |
|---|---|
| TP1 | min(anchor + u, O1 − $0.01), where O1 is the lowest obstacle |
| TP2 | The next obstacle at least 0.25·ATR15 above TP1 |
| TP3 | The next obstacle at least 0.25·ATR15 above TP2 |

**Portions [R3]**
- Thirds.
- Halves if there is no TP3.
- A single target if there is no TP2.

**Plan checks.** Any failure ends the opportunity.

| # | Check | Tag |
|---|---|---|
| P1 | R ≤ 2.5·ATR15[q] | [A0] |
| P2 | R ≥ max(0.4·ATR15[q], $0.20) | [A0] |
| P3 | **Position room:** W ≥ u (§3.4) | [V4]; replaces revision 2's 0.5R TP1 check and the original room rule |

**Order [A0]**
- Limit = C[q] + 0.25R, submitted one minute after the bar.
- Fill = min(limit, arrival open + $0.02).
- Cancelled if the arrival open is above the limit.

**Costs [A0]**
- $0.02 base / $0.04 stressed round trip, plus $0.02 market-exit slippage.
- $0.01 trade-through for target fills.

### F. Runner management [R3 with structural sizing]
**At the TP1 fill**
1. **Reference** [R3]:
   - the latest intact 15m two-bar fractal low formed at or after k and confirmed by a closed 15m bar;
   - otherwise, the 5m protected higher low of the breakout expansion.
2. **Validity** [R3]:
   - reference − 0.05·ATR15 is above the current stop;
   - it is below the TP1-minute low.
3. **Sizing** [V4]. Let P1 be the realized TP1 profit after stressed costs, and L the planned loss per share at the reference stop including stressed costs.
   - If the whole remaining runner's L ≤ P1, keep the whole runner [R3].
   - Otherwise keep floor(P1 ÷ L) shares, capped at the runner's size, and close the rest at the next minute open.
4. **No valid reference:** close the runner at the next minute open [R3].

**After TP2** [R3]
- The same steps, with the realized profit to date.
- The protected net R must increase.

**Hold** [A0]
- Three sessions; overnight allowed at every stage.
- Exit 5 minutes before the close of session 3.
- No EMA exit, break-even move, trailing stop or 4th session.

**Protection** applies at the stop *price*. Gap and slippage fills may realize a net loss (§3.6).

### G. Portfolio [A0]
- At most 1 position per instrument and 2 in total.
- A 15-minute duplicate-submission window.

### H. No-trade conditions
1. 1H structure bearish with 1H alignment −1.
2. Recognition fails: a non-significant level that is not a trendline; a break of less than 0.15 ATR; the candle body or close fails; or a duplicate.
3. The opportunity has ended:
   - an invalidation close;
   - a retest touch;
   - 16 bars elapsed;
   - a decision already made.
4. Trigger, extension, trigger-bar close or EMA conditions fail; or the bar is outside the time window, the session's last bar, or a reserved session.
5. An obstacle within 0.25·ATR15 above the anchor (entry inside supply).
6. R outside [max(0.4·ATR15, $0.20), 2.5·ATR15].
7. Whole-position structural reward W < thesis risk u.
8. Arrival open above the limit; capacity full; or a duplicate submission.

**Out of scope:** shorts, retests and continuation.

---

## 5. Component status

| Component | V4 | Support | Notes |
|---|---|---|---|
| 1H combined rejection | Kept | Integrated | Never isolated |
| Controlling levels (1H/4H) | **New use of existing engine logic** | None | Replaces "latest swing". Swings confirm late |
| Breakout type | **New** | None | Sets the controlling obstacle. Adds no veto or confirmation |
| Recognition, trigger, extension, candle | Kept | Integrated | |
| EMA momentum / displacement | Kept | **Supported** | N0/N1 |
| Consolidation gate, natural-risk clause | Removed | Directional (C1) / mixed (N) | Simplification |
| One decision per opportunity | Kept, explicit | Integrated | No chasing |
| Thesis exit (acceptance) + protective stop | **Redesigned** | Partial: the 18 held-boundary stops; S1 common trades | Untested combination |
| TP1 = min(A0 price, obstacle) | **Redesigned** | Diagnostic (S1T0) | Same price as A0 when uncapped |
| Room rule | **Replaced** by entry-inside-supply plus W ≥ u | The old veto removed average trades | W ≥ u is a break-even relation, unvalidated |
| R3 targets, thirds, hold | Kept | **Supported** | |
| Runner structural sizing | **New** | Restoration counts (27 too-deep closures) | Untested |
| TP1-bar low, 0.5R check, $0.40 rule, 0.70 ATR | Withdrawn | – | |
| Execution contract, portfolio | Unchanged | Contract | |

**New parameters: none.**
- Every distance reuses an existing engine or A0 value: 0.15, 0.25 and 0.05 ATR.
- The two new relations are logical rather than tuned:
  - W ≥ u (break-even of reward against thesis loss);
  - runner loss ≤ realized profit (R3's own net-positive principle).

---

## 6. Critical review

| Element | Problem addressed | Mechanism | Evidence against / risk | Prior attempt | Redundant or restrictive? | Simpler alternative |
|---|---|---|---|---|---|---|
| Controlling levels | The latest swing mistaken for the ceiling | The structure-break logic identifies which level changes structure | Late confirmation; a protected high can be far, overstating room | None | No: changes targets only | Significant areas only, ignoring 1H/4H structure |
| Breakout types | Context as labels | The type picks the controlling obstacle | Type outcomes are runner-dependent and descriptive | Cohorts only | No veto | One obstacle rule for all |
| W ≥ u room check | Trades whose whole structure cannot repay the thesis loss | Break-even relation | May remove trades of average quality, as the room veto did. Unvalidated | Room rule, A2 | Partly overlaps entry-inside-supply (complementary: near vs total) | No check, as in A2: more trades, deeper drawdown |
| Entry-inside-supply | Close obstacles ignored | Price has not cleared supply | Reuses the merge distance; may reject breakouts that would resolve through | None | Small | Ignore (revision 2) |
| Acceptance-based thesis exit | Normal retests ending trades | Exit needs the close inside to be accepted | One more bar of exposure on true failures; untested | None | – | Single-close exit (revision 2) or A0 stop |
| Area-bounded protective stop | Room without artificial widening | Structural origin, capped by the area base | Wider R lowers R-unit expectancy; overnight gaps (S1) | S1 | – | A0 stop |
| Runner structural sizing | Premature closures without fake stops | Keeps the real stop, protects profit by size | Small kept fractions may add little; gaps can produce net losses | Restoration "hold at floor" (rejected) | – | R3 closure |

**Honest limits**
1. **False breakouts are not prevented.** V4 changes the controlling structure, the exits and the room, not the trigger. The 44% pre-TP1 failure rate may change little.
2. **The objectives are unlikely to be reached in-sample** (65–75% wins, +0.30R, PF ≥ 1.75, drawdown ≤ 15R). No evidence supports them, and the R-unit denominator grows where the protective stop widens.
3. **2016–2017 and low-volatility losses** are not addressed by any threshold, by instruction. They are reported by friction band.
4. **Concentration** may increase if runner sizing keeps more runners.
5. **Sample size:** roughly 120–190 trades on two correlated instruments. Every prior confidence interval has crossed zero.
6. **Late 1H/4H confirmation** limits how current the controlling levels are.

---

## 7. Evaluation plan (one run; only after explicit authorization)

### 7.1 Freeze before outcomes
Commit and push, with hashes, before any outcome is computed:
- this specification;
- `b1v4.py` (plan, exit and management over the frozen engine and contract);
- unit tests;
- criteria and the attribution plan.

### 7.2 Integrity tests
**Synthetic unit tests** for every rule in §4 and every no-trade condition, including:
- controlling-level selection;
- the type rule;
- W with merged portions;
- the acceptance exit;
- the area-bounded stop;
- runner sizing, including the zero-share case.

**A0 reproduction.** With the following settings, the code must reproduce A0 × R3 exactly:
- S = S0, and the thesis exit off;
- TP1 = anchor + R;
- the room rule, gate and natural clause restored;
- runner sizing off.

**Causality and perturbation**, with structure regeneration.

**Audits**
- Reserved sessions, duplicates, latency and fill limits.
- Thesis-exit timing.
- Runner-reference validity and sizing arithmetic.

### 7.3 Run
- One run: SPY/QQQ 2016–2021.
- Setup and portfolio books, separately.
- Base, stressed and 1.5× stressed costs.

### 7.4 Pre-registered reporting (descriptive)
**Both books**
- Trades, win rate, TP1 rate, expectancy, PF, net R, drawdown and underwater time.
- MFE/MAE.
- By year and instrument.

**Breakout types and obstacles**
- By breakout type.
- By controlling obstacle (area, 1H, 4H).
- By W/u band.

**Exits**
- Thesis exits vs tests that were reclaimed.
- Protective stops and gaps.
- Overnight exposure before TP1.

**Runners**
- Runner actions: kept whole, kept partially (fraction), closed with no reference.
- Giveback.
- **Every protected exit that realized a net loss**, with its cause.

**Concentration and cohorts**
- Results with and without the top 15 winners.
- The N-type cohort: entries A0 rejected through its natural clause.
- Friction bands.
- Trigger delay.

**Attribution vs A0 × R3, by matched opportunity**
- Same entry, different plan.
- New entries, by admitting rule.
- Lost entries, by rejecting rule (entry inside supply, W check, cap, floor).
- Shadow trades for rejected plans are simulated under the same contract and **never** mixed into results.

**Reserved-session exits:** reported separately.

### 7.5 Frozen decision criteria
V4 may be proposed for validation only if **all** of the following hold, in both books:
1. Stressed expectancy ≥ A0's + 0.05R (both use 1R of account risk).
2. Stressed PF ≥ 1.35.
3. Maximum drawdown not deeper than A0's (22.45R setup / 18.64R portfolio).
4. Positive years not fewer than A0's, and both instruments net-positive.
5. Net R without the top 15 winners ≥ A0's equivalent.
6. Net R > 0 at 1.5× stressed costs.
7. At least 110 setup trades.
8. All integrity checks pass.

**Not gates.** The objectives are reported against, and win rate is never a gate on its own.

**On failure**
- No promotion.
- No salvage cycle.
- The attribution goes to owner review.

### 7.6 Validation
Out-of-sample confirmation needs separate authorization and is subject to the owner's data rules.

---

## 8. Governance
- **Preserved:** A0 × R3, every benchmark, ledger and checksum, and the execution contract.
- **Unchanged:** restricted-data boundaries.
- **Not done:** nothing here is implemented, configured or run.
- **Next:** V4 requires final independent review and explicit authorization. §1 is completed by addendum when the per-chart answers reach this session.
