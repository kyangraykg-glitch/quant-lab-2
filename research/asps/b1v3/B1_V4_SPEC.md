# B1 V4: revised breakout strategy specification

**Status: revision 2, for independent review.**
- Not frozen, implemented, configuration-tested or backtested. No historical evaluation was run to prepare it.
- Freezing it would not authorize execution. Continuation remains suspended.

**Basis**
- Owner directive "B1 V4 — Consolidated Strategy Development Directive".
- The reviewer's "B1 Blind Chart Review — Overall Answers".
- The owner's rejection of revision 1 ("B1 V4 is not approved for freezing, implementation or backtesting"), with required corrections 1–7 and corrections to how evidence was interpreted.

**Evidence used:** existing B1 V3 reports and ledgers only, all in `research/asps/b1v3/`. No new outcome or geometry computation was run.

**Frozen benchmark: A0 × R3**

| Book | Trades | Net R | R per trade | Profitable | PF | Max drawdown |
|---|---|---|---|---|---|---|
| Setup | 153 | +14.65 | +0.096 | 56.9% | 1.19 | 22.45R |
| Portfolio | 146 | +16.10 | | | | 18.64R |

**Scope**
- SPY/QQQ, long breakouts, 2016–2021 development data.
- Corrected execution contract and portfolio constraints, unchanged.
- No restricted data (validation instruments, 2022–2024, 2025–2026, sealed lab5 material) accessed.

**What changed from revision 1**

| Revision 1 | Revision 2 |
|---|---|
| $0.40 cost-viability rule (D2) | **Withdrawn.** Cost findings kept as evidence only (§2.4) |
| 0.70 ATR acceptance distance | **Not adopted** (§3.3) |
| Context as labels | Context sets the obstacles that decide the first target and whether there is room for a trade (§4.A, §4.E) |
| Stop and management unchanged | Stop redesigned as a structural invalidation pair (§4.D) and coordinated with TP1, targets and runner protection (§4.E–F) |
| Room rule removed | Replaced by an obstacle-aware target structure (§4.E) |
| Causal readings of descriptive evidence | Withdrawn (§2.1) |

---

## 1. Per-chart blind-review evaluation (correction 1)

### 1.1 Status: blocked on one missing file
- `B1_blind_review_answers.csv` has **not reached this session**. It was looked for:
  - in the repository and the remote branch;
  - in the upload and attachment folders;
  - in recently modified files.
- I have not evaluated, and cannot evaluate, any individual classification. Nothing below claims a per-chart result.
- **To unblock:** paste the 45 rows as text in a message, or commit the CSV to the branch. `review_eval.py` (committed `006d8e3`) then runs at once and adds the results to this section. The design does not wait on it; §1.3 says what the results can and cannot change.

### 1.2 Challenges to the reviewer's overall classifications, from the key alone
These use only the key, which the reviewer did not see, and the reviewer's own aggregate statements.

1. **Bearish-1H rating.** The reviewer reported that no bearish-1H example was rated low quality.
   - 18 of the 45 charts show a bearish 1H state in their footer.
   - 4 of the 5 `ordinary_stop` examples (net −6.05R) are bearish-1H.
   - So at least four losing bearish-1H trades were rated medium or high. The reviewer named the bias risk; the key makes it concrete.
   - The per-chart file shows whether those four were rated high.
2. **Sample composition.** The 45 charts were drawn as five per audit category, not at random. Bearish-1H is 40% of the sample against 29% of A0 trades.
   - The rating counts (quality 12 high / 25 medium / 8 low; timing 8 early / 23 mid / 14 extended) describe this sample only.
   - They are not the strategy's rates.
3. **Evidence groups differ.** Of the 45:
   - 35 are executed A0 × R3 trades;
   - 5 are EMA-excluded winners, executed only in an earlier EMA-free arm under different management;
   - 5 are natural-rejected opportunities, never executed.
   - A rating on the last 5 can be compared only with the subsequent price path, never with a trade result.
4. **"Extended" is a location judgement, not a timing judgement.** The reviewer's timing scale looks at the position within the visible move. Distance from the broken boundary is a different quantity (§2.1). The two are compared separately in §1.3; neither is taken as a proxy for the other.
5. **"Progression unclear" in 23 of 45.** When half the charts cannot be classified on the reviewer's main structural question, that question cannot carry a rule. The reviewer's self-critique (subjective boundaries, compressed panels) points the same way.

### 1.3 Pre-registered per-chart protocol (runs when the file arrives)
**Join and group**
- Join each answer to the key and outcome ledger with `review_eval.py`.
- Report the three evidence groups separately, never pooled.

**Mistakes counted**
- **Accepted losers:** high-quality ratings on category 1–2 trades (failed before TP1).
- **Missed winners:** low-quality ratings on category 3–6 trades.
- **Confidence errors:** high confidence on either kind of mistake.
- **Bias checks:** ratings by 1H state, and by internal vs external breakout.

**Discrimination**
- Spearman correlation between the quality rating and net R.
- Pairwise ranking: how often a successful trade is rated above a failed one (0.5 = chance).
- Small-sample intervals throughout: n ≤ 35 executed trades.

**Timing kept separate from distance**
- Compare the reviewer's timing class with outcomes.
- Separately, compare it with fill distance above the boundary.
- Do not equate the two.

**What the result can change (only design premises, never filters)**
- If high-quality ratings rank winners above losers clearly beyond chance (lower bound of the pairwise score > 0.5), the premise "no decision-time discriminator of false breakouts is known" is revised. That would justify a separately authorized study of the visual features the reviewer cited.
- If "extended" ratings rank no worse than "early" ones, the premise that V4 should avoid adding a timing restriction is confirmed.
- If the bearish-1H charts are systematically rated higher than their outcomes justify, the bias is recorded. No bearish-1H preference enters V4 (none does now).
- No classification becomes a mandatory filter, as directed.

---

## 2. Evidence as it stands, read correctly

### 2.1 Corrections adopted
1. **Distance is not timing.**
   - Fill distance above the broken boundary (median 1.12 ATR) measures location relative to *one level*.
   - It says nothing about where the entry sits in the broader directional move.
   - The fill-distance tercile result (nearest −2.89R, middle +12.25R, farthest +5.29R) is descriptive only. It is not evidence about entry timing.
   - V4 adds no rule based on it.
2. **The pre-TP1 failure rate is not a causal finding.**
   - 67 of 153 trades (44%, −79.0R) failed before TP1. That establishes an entry-quality problem.
   - It does **not** establish that temporary range movement caused those failures.
   - V4 does not claim to cure a cause it has not identified.
3. **All cohort and band relationships are descriptive.** This covers:
   - 1H state;
   - internal vs external, fresh vs violated;
   - friction bands, delay, distance.

   None is presented as validated, and none is turned into a rule.

### 2.2 What prior cycles established (corrected execution, in-sample)

| Established, directionally or better | Failed or not supported |
|---|---|
| 15m EMA5 > EMA9 momentum and EMA20 displacement at entry (EMA-free N0/N1 about −16R vs R1) | 5m entry refinement (Phase 1 E5, Focused A1) |
| R3 management: R0 +5.86 < R1 +8.22 < R2 +8.71 < R3 +14.65 | Wider stop with a target 1R of the wider risk (Phase 1 S1, −4.55R vs A0, CI [−30.5, +17.9]) |
| Consolidation-gate removal (C1 +2.59R; failed only the drawdown guard) | Retest and continuation entries; continuation suspended |
| Room-rule removal (Focused A2: +8.60R setup / +3.45R portfolio; deeper drawdown; gain concentrated in 2021). The trades it removed were of roughly average quality, not "insufficient-room" losers | Earlier entries via the natural-risk clause (Configuration N: positive but lower quality, 36 new trades +1.28R) |
| Overnight holding of post-TP1 runners (15 trades, +29.08R) | 1H-structure exit, 4th session (Phase 2 M, H: no effect) |

### 2.3 Specific observations the redesign is built on
These are descriptive. They make a mechanism plausible; they do not validate it.

**Initial stops**
- 66 A0 × R3 trades hit the initial stop:
  - 48 had closed below the broken edge first;
  - 18 had not: the boundary held on a closing basis, and the stop came from an intrabar excursion.
- 12 of those 18 later traded to the TP1 price.

**S1 decomposition (Phase 1)**
- On the 136 opportunities both arms filled, the breakout-candle stop location improved ΔR by +4.38.
- The arm as a whole lost, through:
  - the farther target, set at +1R of the wider risk;
  - longer, overnight exposure (overnight −6.47R on 64 trades; stop gaps −29.5R vs −19.8R).
- S1T0 (the S1 stop with A0's target price; a diagnostic): +5.80R vs A0 +1.26R, drawdown 15.5R. Average win +0.84R, average loss −1.13R.

**Runner closures (restoration review)**
- 46 runner portions were closed for lack of a valid protective structure:
  - 16 had no structure yet;
  - 27 had a structure, but below the protection floor.
- 28 later reached their target, but only 17 without first trading below the floor.
- With thirds, the floor sits a median 1.83 ATR below the TP1-minute low. References too deep to use sat 2.20 ATR (15m) and 1.52 ATR (5m) below it.
- Holding at the financial floor was assessed as likely negative and conflicts with the "no arbitrary floor" instruction.

**Room rule:** the trades it removed performed about average (Focused §4).

### 2.4 Cost findings, preserved as evidence only (correction 2)
Stressed round-trip cost as a share of planned risk, A0 × R3 base:

| Band | Trades | Net R | Notes |
|---|---|---|---|
| < 5% | 72 | +20.20 | |
| 5–10% | 58 | +11.80 | |
| ≥ 10% | 23 | −17.35 | −14.48R before costs; 18 in 2016–2017; 15 in the lowest-volatility tercile; TP1 reached by 22% |

**What follows from this**
- **No threshold:** the band boundaries were chosen after outcomes were seen, so any threshold drawn from them would be outcome-selected.
- **Cost is not the full explanation:** the ≥ 10% band is negative even before costs.
- **Treatment in V4:**
  - V4 sizes risk on structural invalidation (§4.D), so no rule pushes risk down toward the cost floor.
  - The friction bands are a pre-registered report (§7.4), not a gate.
  - The low-volatility 2016–2017 problem is stated as unsolved (§6).

---

## 3. Design reasoning

### 3.1 What V4 is
**One coherent plan per breakout.**
- **Recognition** finds a significant boundary break and reads, from the 1H structure, where the next obstacles are.
- **Entry** requires the breakout bar's high to be accepted, with momentum.
- **The stop** separates *thesis invalidation* (price accepted back inside the area) from *protective risk* (the breakout's origin).
- **Targets** are where the structure says price can realistically go.
- **Runner protection** keeps R3's net-positive guarantee but no longer gives up a runner merely because the structure is too deep.

**Simplifications**
- The classifier gate goes.
- The natural-risk clause goes.
- The room veto is replaced by target placement.

### 3.2 What V4 deliberately does not do
- No new discriminator of false breakouts: none has been demonstrated (§2.1).
- No subjective chart classification as a filter.
- No bullish-alignment requirement.
- No zone-age or resistance-only rule.
- No cost threshold.
- No scoring system.
- No changes to the execution contract.

### 3.3 The 0.70 ATR acceptance requirement: not adopted (correction 3)
**Why revision 1 proposed it**
- The natural-risk clause `close − (edge − 0.30·ATR) > ATR` is a hidden rule: the close must sit about 0.70 ATR above the edge.
- Restating it openly, and making it non-terminal, looked like a clarification.

**Why that does not improve recognition**
- **It is the minimum-risk restriction under another name.** With the stop fixed 0.30 ATR below the edge, any minimum entry distance is a minimum risk. The 0.70 figure measures nothing about the market's acceptance of the level. It came from a risk rule, not from price action.
- **It recreates delayed entry.** Made non-terminal, it waits for price to travel farther before entering. It rewards bars that have moved away from the boundary, which is the chasing the extension cap was meant to stop. A0 trades that triggered 3–4 bars late were weak (15 trades, +0.39R). That is descriptive only, but nothing supports waiting.
- **It measures the wrong thing.** Acceptance of a breakout means price holds above the broken area and its breakout bar, not that it is some distance from it (§2.1, distance is not timing).

**What V4 uses instead**
- Acceptance is the **trigger**: a completed 15m close above the breakout bar's high T, within 0.5 ATR of it, with the A0 candle and EMA conditions. That is price-action acceptance of the breakout bar.
- Risk size is set by structure (§4.D), not by how far the entry sits from the edge.
- Whether the trade is worth taking is decided by **room to the obstacles** (§4.E), not by distance.

**The open question:** V4 admits entries close to the boundary, the kind the natural-risk clause used to reject. Configuration N showed such entries were positive but lower quality under A0's tight stop. V4 changes their stop, target and exit together. It does not claim they become better. They are a pre-registered cohort (§7.4).

### 3.4 Why the stop changes and S1 is not repeated (correction 5)
**What actually invalidates a long breakout**
- Price is *accepted back inside the broken area*: a completed 15m close below the edge by more than noise.
- A0's I uses that definition for the opportunity (close ≤ edge − 0.15 ATR). Its stop, though, is an intrabar level at edge − 0.30 ATR.

**What that does**
- A wick into the area that closes back above the edge is a normal retest, but it stops the trade out.
- That happened in 18 of A0's 66 initial stops; 12 of those later reached the TP1 price (descriptive).

**V4's structural invalidation pair**
- **Thesis exit:** a completed 15m close ≤ edge − 0.15·ATR15[k] (A0's own invalidation definition) exits at the next minute open.
- **Protective stop:** below the breakout's origin, the low of the breakout bar, or A0's stop if that is lower. Price there has erased the whole breakout bar.
- Room for normal corrections comes from **structure**, not from an ATR multiple: the stop is never inside the breakout bar, and nothing is added beyond the bar low except the 0.05 ATR buffer A0 already used.

**What differs from S1**
- **TP1 is not 1R of the wider risk.** S1's loss came through the farther target and longer exposure. In V4, TP1 is set by the breakout's own thesis unit and by the obstacles (§4.E). This is the coordination S1T0 pointed to, and S1T0 is a diagnostic, not a validated result.
- **Most failures exit on the thesis close, not at the wider stop.** The wider stop is reached only by fast intrabar collapses and gaps.
- **The overnight risk S1 added remains a risk.** It is reported separately (§7.4), not assumed away.

### 3.5 Coordination of entry, risk, targets and protection (correction 6)

| Element | Set by | Consequence |
|---|---|---|
| Entry | Trigger close above T, with momentum | Same location logic as A0, minus the hidden distance rule |
| Thesis unit u | anchor − A0 stop (edge − 0.25 ATR_k − 0.05 ATR_q) | The distance at which the breakout thesis has failed. It sets the *target* scale |
| Risk R | anchor − protective stop (≥ u) | Maximum loss per trade. Sets *position size*: 1R of account risk, as now |
| TP1 | min(anchor + u, first obstacle) | First reward is symmetric to the thesis, and capped where the structure says price will meet supply |
| TP2, TP3 | The next obstacles | Unchanged R3 logic, with the controlling 1H high added as an obstacle |
| Runner protection | R3 hierarchy, plus the TP1-bar low | The trade remains net-positive after TP1. A runner is no longer closed only because the available structure is too deep |

**Why this is coherent, not a set of tweaks**
- Each element is defined by the one it depends on.
- Sizing on R while targeting on u is what S1T0 suggested.
- The thesis exit is what makes sizing on the wider R tolerable: typical losses sit near u, not R.
- The TP1-bar protection is possible because TP1 is a structural price.

**What the coordination does to measured statistics**
- **Expected:** a lower average R-multiple per win, because TP1 ≈ u/R ≤ 1R, and a higher TP1 hit rate.
- **Effect on the objectives:**
  - the win-rate objective becomes more reachable;
  - expectancy in R units is diluted by the larger R;
  - drawdown in R should fall if losses cluster near u.

  All three are mechanisms, to be tested, not results.

### 3.6 Obstacles shape profit potential (corrections 4 and 7)
**The room rule's flaw**
- It treated any significant area inside 1R as a veto.
- The trades it vetoed were of roughly average quality (Focused A2).
- So "an area within 1R" did not identify bad trades. It identified trades whose **first profit would be realised at the area**.

**V4 uses the obstacle as the target**
- **The first obstacle sets TP1** when it is nearer than the thesis target. Price usually reaches the near edge of supply before it resolves through it, so the first third is banked there.
- **Room is required only to make the trade worth taking:** TP1 must be at least 0.5R from the anchor (§4.E). Below that:
  - the first third banks under 0.17R;
  - the R3 net-positive floor sits within 0.25R of the fill;
  - so almost no runner structure can qualify, and the trade is a capped ~0.5R trade against 1R risk.

  The 0.5 value comes from this arithmetic, not from outcomes, and it is **unvalidated**.
- **Context becomes recognition.**
  - Whether the break clears the controlling 1H swing high (external) or sits below it (internal) decides **which obstacle comes first**, and therefore the realistic first target and room.
  - The 1H state is not a label here: it changes the plan.
  - Internal breakouts are not excluded (their record is runner-dependent: +15.40R with runners, −11.88R without; descriptive).

---

## 4. The B1 V4 strategy

**Reading guide**
- **[A0]** marks a rule that is unchanged.
- **[V4]** marks a new or redesigned rule.
- **[–]** marks a removed rule.

**Conventions**
- Bars are completed 15m bars; k is the breakout bar, q is the decision bar.
- ATR15 is the 14-period ATR on 15m bars. EMAs are on closes.
- Areas, trendlines, swing pivots and structure states use the engine's existing causal definitions.

### A. Market context and structural map
**1. Rejection [A0]**
- No opportunity when, at bar k, the 1H structure (`st1h`) is bearish **and** the engine's 1H EMA alignment (`al1h`, lab5 definition) is −1.
- No other context requirement. No 4H requirement.

**2. Controlling 1H high [V4]**
- H1 = the most recent 1H swing high confirmed by bar q (causal confirmation; swings are confirmed late, median about 1,118 minutes after their extreme).

**3. Breakout role [V4]**

| Role | Condition |
|---|---|
| **External** | C[q] > H1, or there is no confirmed 1H swing high: the break has cleared the current 1H leg's ceiling |
| **Internal** | H1 > C[q]: H1 becomes an obstacle above the entry |

**4. Obstacle set at bar q [V4]**
- Every significant area (strength ≥ 2) whose near (lower) edge is above the anchor.
- H1, if internal.
- Each obstacle's level is its near edge.
- Obstacles within 0.25 ATR of each other merge, at the lower edge.

**5. Recorded only:** 1H state, 4H state, area freshness (fresh or previously violated), and descriptors of the position in the 1H move (bars and ATR(1H) since the last confirmed 1H swing low). These go to reporting (§7.4); they are not rules.

### B. Opportunity recognition [A0]
1. **Level:** the upper edge of a significant area (strength ≥ 2, known at k−1), or a 1H trendline projected to bar k.
2. **Breakout bar k:**
   - C[k] − edge ≥ 0.15·ATR15[k], with the previous close not past that threshold;
   - body ≥ 0.3 of the bar's range;
   - close in the upper half.
3. **Duplicates:** a level within 0.25 ATR of one broken in the last 26 bars is not a new opportunity.
4. **Opportunity life:** bars k+1 … k+16. It ends at the first of:
   - a close ≤ edge − 0.15·ATR15[k];
   - a retest touch (low ≤ edge + 0.25·ATR15), after which there is no entry;
   - a decision (§4.C);
   - bar k+16.
5. **Breakout-bar values:** T = H[k] and L_k = L[k].

### C. Entry
**Trigger.** The decision bar q is the **first** bar in the opportunity's life on which all of the following hold:

| # | Condition | Status |
|---|---|---|
| C1 | C[q] > T, and C[q] − T ≤ 0.5·ATR15[q] | [A0] |
| C2 | Trigger-bar close in the upper half of its range | [A0] |
| C3 | 15m EMA warm-up complete; EMA5 > EMA9; C[q] − EMA20 ≥ 0.5·ATR15[q] | [A0] |
| C4 | 09:45–15:30 ET; not the session's last bar; not a reserved session | [A0] |
| – | 15m EMA-classifier consolidation gate | [–] |
| – | Natural-risk clause (close − stop > ATR15) | [–] |

**Behaviour at the trigger**
- If C1–C4 fail on a bar, the opportunity continues to the next bar [A0].
- **One decision per opportunity [V4]:**
  - At the first triggered bar, the plan (§4.D–E) is computed once.
  - If the plan is rejected, the opportunity ends.
  - The structure (T, L_k, edge, obstacles) has not changed, so a later bar would change only the entry price. That is chasing.

### D. Risk: the structural invalidation pair [V4]
**Levels**
- **Anchor** = C[q] + $0.02 [A0].
- **A0 stop level** S0 = edge − 0.25·ATR15[k] − 0.05·ATR15[q].
- **Thesis unit** u = anchor − S0.
- **Protective stop** S = min(L_k − 0.05·ATR15[q], S0). It is never tighter than A0's.
- **Risk** R = anchor − S. Position size is 1R of account risk [A0 sizing convention].

**Exits before TP1**
- **Protective stop:** on any minute low ≤ S. A gap through the stop fills at the open [A0 contract].
- **Thesis exit:** a completed 15m close ≤ edge − 0.15·ATR15[k] closes the whole position at the next minute open as a market exit, with the contract's $0.02 slippage.
  - It applies on every session the position is held before TP1, the first 15m close of a new session included.
  - Overnight gaps are not exits by themselves.
- The thesis exit stops applying once TP1 fills; the runner is governed by §4.F.

### E. Targets and room [V4]
**First obstacle**
- O1 = the lowest obstacle (§4.A.4) at least 0.25·ATR15[q] above the anchor.
- Obstacles nearer than that do not set targets; they are recorded as "congested".

**Targets**

| Target | Price |
|---|---|
| TP1 | min(anchor + u, O1 − $0.01) |
| TP2 | the first obstacle at least 0.25·ATR15 above TP1 |
| TP3 | the next obstacle at least 0.25·ATR15 above TP2 |

**Portions [A0 = R3]**
- Equal thirds.
- Halves if TP3 does not exist.
- A single target at TP1 if TP2 does not exist.

### Plan checks
The plan is rejected (terminal, per §4.C) if any of these fails:

| # | Check | Status |
|---|---|---|
| P1 | R ≤ 2.5·ATR15[q] (swing cap) | [A0] |
| P2 | R ≥ max(0.4·ATR15[q], $0.20) (stop floor) | [A0] |
| P3 | **Room:** TP1 − anchor ≥ 0.5R | [V4] replaces the room rule. Design parameter derived in §3.6; unvalidated; not tuned |

**Order [A0]**
- Marketable limit = C[q] + 0.25R, submitted one minute after the bar.
- Fill = min(limit, arrival open + $0.02). Canceled if the arrival open is above the limit.

**Costs [A0]**
- Round trip: $0.02 base, $0.04 stressed, plus $0.02 market-exit slippage.
- Target fills need a $0.01 trade-through.

### F. Runner management after TP1 [R3 with one added level]
At the TP1 fill, the runner stop moves to the first **valid** reference, in this order:

1. **15m [R3]:** the latest intact 15m two-bar fractal swing low formed at or after bar k, confirmed by a closed 15m bar.
2. **5m [R3]:** the 5m protected higher low of the breakout expansion.
3. **TP1 bar [V4]:** the low of the last completed 15m bar before the TP1 fill.
4. **Closure [R3]:** if no reference is valid, the remaining portions close at the next minute open.

**Validity tests [R3, unchanged]**
- Reference − 0.05·ATR15 is above the current stop.
- It is below the TP1-minute low.
- The whole trade stays net-positive after stressed costs if stopped there.

**After TP2:** the same hierarchy, and the protected net R must increase [R3].

**Hold**
- Three sessions; the entry session is day 1.
- Overnight holding is allowed at every stage.
- Exit 5 minutes before the close of session 3 [A0].
- No EMA exit, break-even move, trailing stop or 4th session.

**Why level 3 keeps R3's protection and addresses premature closures**
- **The protection guarantee is untouched:** the net-positive test still has to pass.
- **It targets the main closure reason.** 27 of the 46 closures happened because the available structure was too deep (references 2.20 / 1.52 ATR below the TP1-minute low).
- **It uses structure, not a financial floor:** the last completed bar's low is the nearest price structure under the advance.
- **Worst case is bounded:** gaps aside, the runner exits at that bar's low instead of the next open, so it gives back at most about one bar's range beyond what R3's closure would.
- **Best case:** the runner stays in the move. 28 of 46 closed portions later reached their target (descriptive; 17 without trading below the floor).

  It does not reinstate the "hold at the floor" rule the restoration review advised against.

### G. Portfolio [A0]
- One position per instrument, two in total.
- 15-minute duplicate-submission window per instrument.

### H. Explicit no-trade conditions
1. 1H structure bearish **and** 1H EMA alignment −1 at the breakout bar.
2. Level not significant and not a 1H trendline; break < 0.15 ATR; breakout candle body < 0.3 or close in the lower half; duplicate level.
3. Opportunity ended:
   - invalidation close;
   - retest touch;
   - 16 bars elapsed;
   - a decision already made (filled, canceled or plan-rejected).
4. No trigger close above T, or the trigger close more than 0.5 ATR above T.
5. Trigger-bar close in its lower half.
6. EMA warm-up incomplete, EMA5 ≤ EMA9, or the close within 0.5 ATR of EMA20.
7. Outside 09:45–15:30 ET, the session's last bar, or a reserved session.
8. R > 2.5 ATR15 or R < max(0.4 ATR15, $0.20).
9. **TP1 less than 0.5R from the anchor:** the thesis unit is small relative to the structural risk, or the first obstacle is too close.
10. Arrival open above the capped limit.
11. Portfolio capacity full, or a duplicate submission within 15 minutes.

**Out of scope:** shorts, retest entries, continuation.

---

## 5. Retained, simplified and redesigned components

| Component | V4 | Independent support | Evidence and risk |
|---|---|---|---|
| 1H combined rejection | Retained | Integrated only | Part of positive A0; never isolated |
| Context → obstacle map, breakout role | **Redesigned**: context changes targets and room | None (new) | Internal/external outcomes are runner-dependent; descriptive |
| Significant areas, trendlines, 0.15 ATR break, candle | Retained | Integrated | Core of every positive arm |
| Trigger above T, 0.5 ATR extension, EMA momentum and displacement | Retained | **Supported** (EMA components) | N0/N1 |
| Consolidation gate | **Removed** | Removal directionally supported | C1; also not reproducible by hand |
| Natural-risk clause, 0.70 acceptance | **Removed / not adopted** | Mixed: N lower quality | Replaced by a structural risk and target pair, §3.3 |
| One decision per opportunity | Retained in effect (A0's "stale" rearm), stated explicitly | Integrated | Prevents chasing |
| Stop at edge − 0.30 ATR | **Redesigned → thesis exit + protective stop at the breakout origin** | Partial: S1 location helped common trades (+4.38R) | S1 overall failed; differences in §3.4 |
| TP1 = 1R | **Redesigned → thesis unit or first obstacle** | Diagnostic only (S1T0) | Lower R-multiple per win |
| Room rule (veto) | **Replaced** by obstacle targets + 0.5R room check | Room veto removed average-quality trades (A2) | 0.5R unvalidated |
| R3 hierarchy, thirds, three sessions, overnight | Retained | **Supported** (R ladder; runners) | – |
| TP1-bar runner protection | **New** | None | Bounded downside; untested |
| $0.40 cost rule | **Withdrawn** | Outcome-selected | Bands reported only |
| Execution contract, portfolio | Unchanged | Contract | – |

**Net complexity**

| Removed | Redesigned in place | Added |
|---|---|---|
| Classifier gate | Stop → thesis exit + protective stop | TP1-bar protection level |
| Natural-risk clause | TP1 → thesis unit or first obstacle | Breakout role |
| Room veto | | 0.5R room check |

Each addition is one line, manually reproducible with a chart and a ruler, except the 5m protected low that R3 already had.

---

## 6. Critical review against the project history

| Component | Problem addressed | Why it should help (mechanism only) | Evidence against | Similar past attempt | Over-restriction or redundancy | Simpler alternative | Manually reproducible |
|---|---|---|---|---|---|---|---|
| Thesis exit + protective stop | Wick stop-outs on retests that held | Exits on acceptance back inside, not on wicks | Close-based exits can lose more than an intrabar stop on fast failures. Overnight gaps hurt more with a wider stop (S1) | S1 (stop only); no close-based exit tested | None | A0 stop: simpler, keeps the 18 wick stops | Yes |
| TP1 = min(thesis unit, obstacle) | S1's far-target failure; unrealistic targets into supply | Holds TP1 near A0's price while risk widens; banks at supply | Lower win size in R. S1T0 is a diagnostic under older management | S1T0 | – | TP1 = 1R of R: repeats S1 | Yes |
| 0.5R room check | Trades with no economic first target | R3 net-positive arithmetic | Unvalidated; may remove trades the room-rule evidence says are average | Room rule (1R veto) | Possibly | No check: admits trades the runner logic cannot protect | Yes |
| Breakout role / H1 obstacle | Context without consequence | Puts the 1H ceiling into the target plan | 1H swings confirm late, so the role may misclassify. Internal results are runner-dependent | Fresh/internal cohorts (descriptive) | No veto | Areas only | Mostly (needs confirmed pivots) |
| Natural-risk clause removed | Hidden distance rule, delayed or terminal entries | Risk now from structure | N: such entries are lower quality under A0's plan | N | – | Keep the clause: retains A0's selection | Yes |
| Gate removed | Redundant, irreproducible confirmation | C1 | Failed C1's drawdown guard by 0.9R | C1 | – | – | Improves |
| TP1-bar protection | Runner closures when structure is deep | Keeps the net-positive guarantee with a nearer structural reference | Tight stops are hit by normal pullbacks; this may convert closures into small exits at little gain | Restoration "hold at floor" (rejected) | – | R3 as is | Yes |

**Honest limits**
1. **No new directional edge.**
   - False breakouts are not prevented. V4 changes how they are exited, which should reduce their cost, not their number.
   - The 44% pre-TP1 failure rate may barely change.
2. **The objectives are probably out of reach, even in-sample.**
   - Win rate 65–75%: the higher TP1 hit rate helps, but no evidence supports reaching 65%.
   - +0.30R stressed: R-unit dilution works against it.
   - Drawdown ≤ 15R: S1T0's 15.5R is the nearest precedent, and it is diagnostic.
3. **2016–2017 and low-volatility regimes are unsolved.** Without a cost threshold, these trades remain. V4 makes their risk larger in dollars where the breakout bar allows, which lowers their friction share, but does not remove them.
4. **Profit concentration is not addressed by design.** TP1-bar protection may extend more runners, which could increase concentration.
5. **Sample:** about 130–190 trades on two correlated instruments. Every prior CI has crossed zero.
6. **Two parameters are design choices, disclosed rather than estimated:** the 0.5R room and the 0.25 ATR obstacle merge and offset (the latter reuses A0's merge distance).

**Rejected during this revision**
- **A minimum-acceptance distance:** §3.3.
- **A failed-breakout filter from location or timing:** no demonstrated discriminator, and a distance filter is not a timing measure.
- **Holding runners at the financial floor:** restoration review.
- **TP1 = 1R of the wider risk:** S1.
- **A bearish-1H or "transition" preference:** a small cohort, and a probable bias in the chart review.
- **Halves instead of thirds:** the floor would fall to fill − 0.79R and protection would weaken; not a coordinated improvement.

---

## 7. Evaluation plan (one run; only after explicit authorization)

### 7.1 Freeze before outcomes
- This specification, an implementation (`b1v4.py`, a plan, exit and management layer over the frozen engine and contract), tests, criteria and the attribution plan.
- All committed and pushed, with hashes, before any outcome is computed.

### 7.2 Pre-run integrity tests
**Unit and equivalence**
- Synthetic unit tests for every rule in §4.C–F and every no-trade condition.
- **A0 reproduction:** with S = S0, the thesis exit off, TP1 = anchor + R, the room rule restored, the gate and natural clause restored and level 3 off, the code must reproduce A0 × R3 exactly.

**Causality**
- Perturbation tests with structure regeneration: no rule may read a bar after q, or after the current minute.

**Audits**
- Reserved sessions, duplicates, latency, fill limits.
- Thesis-exit timing.
- Runner-reference validity (each reference below the TP1-minute low and net-positive).

### 7.3 One run
- SPY/QQQ, 2016–2021 development data.
- Setup and portfolio books, each at base, stressed and 1.5× stressed costs.

### 7.4 Reporting (pre-registered; descriptive unless stated)
**Both books, separately**
- Trades, win rate, TP1 rate, expectancy, PF, net R, drawdown and underwater time.
- MFE/MAE.
- By year and instrument.

**Exit mix**
- Thesis exits vs protective stops vs gaps.
- Overnight exposure before TP1.

**Runner closures and runner protection**
- Closures by reason.
- Use of each hierarchy level.
- Giveback.
- Concentration with and without the top 15 winners.

**Cohorts**
- External vs internal.
- Admitted only because the natural clause was removed (the N-type cohort).
- Congested breakouts.
- Friction bands < 5% / 5–10% / ≥ 10%.
- Trigger delay.
- Position in the 1H move.

**Attribution vs A0 × R3, by matched opportunity**
- Same entry, different plan: separates the stop-and-target effect.
- Entries new to V4, by admitting rule.
- A0 entries lost, by rejecting rule (room check, cap, floor).
- Shadow trades for rejected plans are simulated under the same contract and **never** mixed into results.

**Reserved-session exits:** listed separately.

### 7.5 Frozen decision criteria
V4 advances to a validation request only if **all** of the following hold in both books:
1. Stressed expectancy ≥ A0's + 0.05R (comparable, since both use 1R of account risk).
2. Stressed PF ≥ 1.35.
3. Maximum drawdown not deeper than A0's (22.45R setup / 18.64R portfolio).
4. Positive years not fewer than A0's, and both instruments net-positive.
5. Net R without the 15 largest winners ≥ A0's equivalent.
6. Net R > 0 at 1.5× stressed costs.
7. ≥ 110 setup trades.
8. All integrity checks pass.

**Objectives** (65–75% win rate, +0.30R, PF 1.75–2.0, drawdown ≤ 15R) are reported against, not used as gates.

**If the criteria fail:**
- No promotion.
- No salvage cycle of isolated adjustments.
- The attribution goes to owner review.

### 7.6 Validation
If the criteria pass, a single out-of-sample confirmation of the frozen V4 would require separate authorization and the owner's data rules. Nothing restricted has been accessed.

---

## 8. Governance
- A0 × R3, every benchmark, ledger, checksum and the execution contract are preserved.
- Restricted-data boundaries are unchanged. Continuation remains suspended.
- Nothing here is implemented, configured or run.
- **V4 requires independent review and explicit authorization.**
- §1 is completed when the per-chart answers file is supplied.
