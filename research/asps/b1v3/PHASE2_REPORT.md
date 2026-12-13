# B1 V3 Phase 2: breakout-only management, profit capture and holding period

## Basis of this report

**Rules and criteria.** Frozen before any outcome in `PHASE2_SPEC.md`, `phase2_spec.json` and `phase2_spec.sha256`. Committed and pushed at `7a0868e`.

**Code**
- `phase2.py`: TP2, the 1H signal, the leg wrapper and the ex-post labels.
- `phase2_run.py`: the runner.
- `phase2_structure.py`: the outcome-blind pre-freeze review.
- `test_phase2.py`: 3 synthetic tests; 17/17 pass together with the Phase 1 and Stage 1 tests.

**Evidence**
- `evidence/phase2/`: trade and order ledgers per arm and book, with leg columns, `results.json` and `charts/`.
- `evidence/phase2_review/structure.txt`.

**Data:** SPY/QQQ 2016–2021 development data, reserved-session entry masks, long only. One credential-free run. No restricted data was accessed.

**Active strategy.** Breakout only.
- Continuation is disabled: `ACTIVE_SETUPS = ("A",)`, and only setup-A intents are replayed. Its code and evidence are preserved, and no continuation work was done.
- Entries are A0, the original 15m breakout. A2 is a secondary comparison only.
- Unchanged: structural stop, capped plan and corrected execution contract.

## 1. Bottom line

| Question | Result (stressed, setup book, paired on identical A0 entries) | Frozen class |
|---|---|---|
| **M**: 1H protected-structure management instead of the 15m EMA exit | −0.25 R; CI [−4.1, +4.3] | not supported |
| **T**: 50% at +1R, 50% runner to the next significant area (TP2) | **+4.61 R**; CI [−9.8, +18.9]; expectancy +0.038 vs +0.008 | **directionally supported** |
| **H**: 4 sessions instead of 3 | 0.00 R (no trade changes under the original management, §3.3) | not supported |
| **C\* = T**, portfolio vs A0 | **+4.80 R** (+8.02 vs +3.22); CI [−9.6, +18.5]; expectancy +0.055 vs +0.022 | **directionally supported** |
| MTH (the full planned thesis set), descriptive | setup +8.19 R; portfolio +8.38 R (+11.60 R total) | descriptive only |

**Profit capture is the only factor with support.** The runner adds +4.6 R on identical entries.

**C\* portfolio flags**
- Realized drawdown is 16.6 R, against A0's 17.5 R.
- Both instruments are positive.
- 5 of 6 years are positive, against A0's 4.

**What the design left open**
- 1H management and the fourth session have no effect alone, for structural reasons (§3.1 and §3.3).
- They do add value together with the runner, because they stop the 15m EMA exit from cutting runners. That is an interaction the frozen one-factor rule does not admit (§3.4).
- None of this is statistically significant: every CI includes zero.

## 2. Exact rules (frozen)

**Fixed for every arm.** Fill, stop, ρ and TP1 = anchor + ρ.

**Exits.** The frozen `model.evaluate_exit` throughout:
- stop, with stop priority inside a minute; adverse stop gaps;
- target fills need a +$0.01 trade-through, and gaps are capped at the target;
- the signal exit is at the next open after 1 minute, less $0.02;
- the scheduled exit is 5 minutes before the close of the last permitted session; the entry session is day 1.

| Factor | Original | Tested |
|---|---|---|
| Management | 15m `al15` opposing-alignment exit | Exit only at a 1H close that invalidates the bullish 1H protected structure: `sss.structure.track`, close strictly through, protection assigned during the hold included (Stage 1 M2 primitive). No 15m exit. |
| Profit capture | 100% at TP1 | 50% at TP1; 50% runner to TP2, with the same stop, signal and deadline. No break-even, trailing or stop change. If there is no TP2, a single target. |
| Holding | 3 sessions | 4 sessions |

**TP2.** The near edge of the nearest significant area (strength ≥ 2) above TP1.
- Taken from the decision-time area inventory `zones[jd]`, the same inventory the room rule uses: 1H/4H swings and PDH/PDL/PWH/PWL, merged, live only.
- No R multiple and no cap.
- A TP2 exists for 111 of the 153 A0 fills, at a median 1.90 R from the fill.

**Accounting**
- Trade R = 0.5·R(TP1 half) + 0.5·R(runner half).
- Same shares and stop, so the same initial risk.
- Per-share costs are unchanged.
- In the portfolio, a position occupies capacity until its last half exits.

**Combination rule.** C\* takes each factor at level 1 whose one-factor test is at least directionally supported: only T qualified. The factorial cells MT, MH, TH and MTH are descriptive only.

## 3. Results

### 3.1 Factor arms (setup book, 153 identical entries, stressed)

| Arm | Win | TP1 hit | TP2 hit (of runners) | Avg win / loss | Exp | PF | Net R | Runner contrib. | Realized DD | Pos. years | Median hold |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **G0** (A0) | 55.6% | 55.6% | — | +0.93 / −1.14 | +0.008 | 1.02 | +1.26 | — | 21.4 R | 3 | 157 min |
| M | 56.9% | 56.2% | — | +0.92 / −1.20 | +0.007 | 1.01 | +1.01 | — | 23.2 R | 3 | 157 |
| **T** | 49.7% | 55.6% | 36.0% (111) | **+1.15** / −1.06 | +0.038 | 1.07 | **+5.86** | **+4.61** | 20.9 R | 4 | 330 |
| H | identical to G0 | | | | | | +1.26 | | | | |
| MT | 48.4% | 56.2% | 37.8% | +1.24 / −1.06 | +0.054 | 1.10 | +8.22 | +7.21 | 21.8 R | 4 | 1,109 |
| MH | 56.9% | 56.2% | — | +0.93 / −1.20 | +0.010 | 1.02 | +1.55 | — | 23.2 R | 3 | 157 |
| TH | 49.7% | 55.6% | 36.0% | +1.14 / −1.06 | +0.034 | 1.07 | +5.27 | +4.01 | 21.5 R | 4 | 330 |
| MTH | 47.1% | 56.2% | 41.4% | **+1.30** / −1.04 | +0.062 | 1.11 | **+9.45** | +7.90 | 23.1 R | 4 | 1,109 |

**Reading win rate and the median hold**
- The trade-level win rate falls with a runner, because a TP1 half at +1 R plus a runner stopped at −1 R nets just below zero after costs.
- TP1 attainment, the owner's target-attainment measure, is unchanged.
- The median hold is bimodal, intraday vs overnight, so it jumps between modes.

**M: 1H management**
- The outcome-blind review found bullish 1H protection above the stop at entry in **0 of 153** fills; the median protected low sits 10 ATR below the stop.
- No 1H invalidation exit fired in any h1 arm. The stop always binds first.
- M therefore equals "remove the 15m EMA exit". On the 6 EMA-exited trades, that produced 4 stops (−2.17 R), 1 target (+1.68 R) and 1 scheduled exit (+0.24 R).
- Genuine 1H invalidation, as defined by the audited 1H swings (k = 2.0 ATR zigzag), is too far away to manage a +1 R breakout trade. This repeats the Stage 1 continuation finding.

**T: profit capture**
- The whole gain comes from the 63 TP1-hit trades that had a TP2: transition target → target, +4.61 R. Every other trade is unchanged by construction.
- **Runner exits under T (111):**

| Exit | Count |
|---|---|
| TP2 (including gap-capped fills) | 40 |
| Stop (including gaps) | 52 |
| 15m EMA exit | 18 |
| Scheduled exit | 1 |

- Premature runner exits (ex-post: price reached TP2 later, before the stop): 6, all EMA exits.
- **TP2 attainment by distance from the fill (MTH):**

| Distance | Attainment |
|---|---|
| ≤ 1.5 R | 41% |
| 1.5–2 R | 71% |
| 2–3 R | 41% |
| > 3 R | 25% |

**Profit giveback**
- Measured on trades with MFE ≥ 1 R: median 0.48 R under T, against 0 under G0, where the full position takes TP1.
- This is the cost of holding a runner. It is outweighed by the runner's TP2 wins.

### 3.2 Portfolio book (chronological; 1 per instrument, 2 in total)

| Arm | Trades | Win | TP1 hit | Avg win | Exp | PF | Net R | Realized DD | Underwater | Pos. years | QQQ / SPY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **A0 (G0)** | 146 | 56.2% | 56.2% | +0.93 | +0.022 | 1.04 | +3.22 | 17.5 R | 2,128 d | 4 | +3.34 / −0.12 |
| **C\* (T)** | 145 | 50.3% | 56.6% | +1.15 | +0.055 | 1.11 | **+8.02** | **16.6 R** | 1,798 d | **5** | +5.06 / +2.96 |
| MTH (desc.) | 145 | 47.6% | 57.2% | +1.30 | +0.080 | 1.15 | +11.60 | 19.3 R | 1,749 d | 4 | +7.14 / +4.46 |
| A2 (G0) | 234 | 56.8% | 56.4% | +0.92 | +0.029 | 1.06 | +6.67 | 25.4 R | 2,089 d | 4 | +1.63 / +5.04 |
| A2 + C\* | 229 | 51.1% | 57.2% | +1.12 | +0.037 | 1.07 | +8.41 | 29.7 R | 2,057 d | 5 | +2.61 / +5.79 |

**C\* net R by year (portfolio)**

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| −13.08 | +0.27 | +2.17 | +4.00 | +5.32 | +9.35 |

A0 by year was −11.43, +1.22, +1.07, −0.66, +5.75, +7.27. Every arm still loses 12–15 R in 2016, and gains come mostly from 2019–2021.

**A2 entries with C\***
- Directionally supported against A2 (+1.74 R, CI [−21, +23]), but **not** against C\* on A0 entries (+0.39 R, lower expectancy).
- Its drawdown is 29.7 R.
- On A2 entries the runner contributes −2.05 R in the setup book: runners on trades admitted despite an area inside 1R do worse.
- The A0 room rule stays.

### 3.3 Holding period
- Under the original management, H is identical to G0 trade for trade.
- No A0 trade ever reaches the 3-session deadline: 0 scheduled exits. Each closes earlier by stop, target or the 15m EMA exit, so a 4th session cannot change anything.
- Holding length only matters once the EMA exit is removed:
  - MH − M: +0.54 R;
  - MTH − MT: +1.22 R;
  - in MTH, 2 runner legs and 1 TP1 leg end at the 4-session deadline.
- Overnight exposure rises with a runner: 76 overnight trades under T vs 54 under G0. Those overnight trades net +29.1 R under T vs +4.4 R under G0. Gap exposure is 35.8 R vs 28.4 R.

### 3.4 Interaction: why MTH beats C\* and is still not adopted
- **The EMA exit cuts runners.** Under T, 18 runners exit on the 15m EMA, and 6 of those later reached TP2. Removing the EMA exit (MT) lifts the runner contribution from +4.61 to +7.21 R. MT − T is +2.36 R, while M − G0 is −0.25 R.
- **So the factors are not separable.** The EMA exit is harmful to a runner but neutral-to-helpful to a +1 R single target.
- **Why MTH is not adopted.** The frozen one-factor rule selected T alone. MTH is a post-hoc favourite:
  - its CI includes zero (+8.19 R, [−9.8, +27.4]);
  - its drawdown is deeper than A0's (portfolio 19.3 R vs 17.5 R).
- **Proposed next step.** If the reviewer agrees that this interaction is the principled reading of the owner's thesis, test the runner without the 15m EMA exit as a single pre-registered combination in a later cycle, without a further search.

### 3.5 Should significant areas inform targets rather than reject? (ex-post, descriptive)

| A2-only trades (100) | |
|---|---|
| Room-rule area edge, median distance | 0.33 R above the fill |
| Price reached the area edge | 71 |
| Price reached TP1 | 59 |
| Reached the area, not TP1 | 13 trades, **−17.05 R** |

**The evidence**
- Areas inside 1R act as partial resistance. A tighter structural TP1 at those areas would have rescued at most part of the 13 stalled trades.
- Runners on A2 trades lost: −2.05 R in the setup book.
- Areas beyond TP1 serve better as runner destinations (TP2, used here) than as reasons to admit trades with an area inside 1R.

**Recommendation:** keep the room rule for entry, and use areas as TP2.

### 3.6 S1T0 review (no wider stops adopted)
- S1T0 (+5.80 R in Phase 1) gained because its target was nearer in R, not because its stop was better.
- Phase 2 keeps the original stop and the explicit TP1 price.
- The same lesson shows here. The runner adds value only where TP2 is a real nearby area: 71% attainment at 1.5–2 R, against 25% beyond 3 R.

## 4. Verification

| Check | Result |
|---|---|
| G0 reproduces the Phase 1 A0 setup and portfolio ledgers; A2 G0 reproduces the focused A2 ledgers | pass |
| All 8 setup-book arms have identical entries (instrument, opp, e, fill, stop, target, risk) | pass |
| TP2 equals `tp2_for(zones[jd])`, lies above TP1, uses jd closed at or before the decision; partial arms with an available TP2 always have a runner | pass |
| Every h1 exit lies at a 1H invalidation close after the fill (none fired) | pass |
| 1H tracker prefix invariance: 3 cuts per instrument | 6/6 |
| No leg exits after its permitted deadline; 4-session windows lie inside the 2021 data (entry mask excludes the final 3 sessions) | pass |
| Leg accounting: R = 0.5·R₁ + 0.5·R₂ for every partial trade | pass |
| Execution asserts per book: 1-minute latency, fill ≤ limit, no reserved-session entries, one fill per opportunity | pass |
| Tests | 17/17 |

## 5. Independent critical audit

**Before testing (in the spec)**
- The earlier partial-profit failures (ASPS Strategy A, MPO B) were on losing entries. Here, entries are fixed and paired.
- The Stage 1 lesson (1H protection below the stop) was checked outcome-blind first. It held: 0 of 153 fills.
- TP2 reuses the audited, causal area inventory, with no new parameter.

**After testing**
1. **Is "1H management" really tested?** No 1H exit fired, so M tests "no 15m exit" only. A genuine 1H thesis exit would need a nearer structural reference, which would be a redesign. This was not done.
2. **Is the holding test informative?** Not alone: under the original management it is mechanically null. This was not anticipated in the spec. The design should have checked deadline reach before freezing, as it checked 1H protection.
3. **Is the runner gain robust?**
   - It comes from 63 trades, 40 TP2 hits.
   - The CI is wide: [−9.8, +18.9].
   - By year it is uneven: 2016 is worse under T (−15.4 vs −12.7 R); 2019 is much better (+6.9 vs +1.4 R).
   - It is not established beyond this sample.
4. **Risk of overfitting.** None of the 8 cells was tuned: TP2 has no parameter. But the factorial was inspected, and MTH looks best ex post. Adopting it now would be selection on outcomes, so it is not adopted.
5. **Hidden costs**
   - Longer holds raise overnight and gap exposure: 76 vs 54 overnight trades; gap exposure 35.8 R vs 28.4 R.
   - They also occupy portfolio capacity longer.
   - The portfolio book already reflects both: C\* trades 145 of A0's 146 opportunities, losing one to capacity and adding none.
6. **Retrospective labels.** "Premature exit", "stop then TP1" and the area-stall counts are ex-post path labels. They are not decision rules.
7. **Unchanged weaknesses**
   - Breakout expectancy is still thin: C\* +0.055 R per trade.
   - Underwater about 5 years.
   - 2016 is −13 R in every arm.
   - Win rate is about 50–57%, against the 65–75% aim.

## 6. Recommendations

1. **Breakout-only strategy**
   - Keep A0 entries, the original structural stop and the room rule.
   - Adopt for review the **50% +1R / 50% runner to the next significant area** (C\* = T). It was directionally supported on identical entries and in the portfolio, with a slightly smaller drawdown and 5 of 6 years positive. It is not validated.
2. **Keep the original 3-session, 15m-EMA management for now.**
   - 1H protected-structure management never binds before the stop.
   - The 4th session only matters without the EMA exit.
3. **For the independent reviewer's decision:** whether to pre-register one combined cycle of "runner without the 15m EMA exit, 4 sessions" (the MTH cell; a single arm, no search), given the interaction in §3.4. Do not adopt it on this evidence.
4. **A2 remains a comparison only.** Its drawdown is 29.7 R with C\*, and runners on A2 entries lose.

Stopped for independent ChatGPT review. Nothing is promoted, and nothing proceeds to live trading.
