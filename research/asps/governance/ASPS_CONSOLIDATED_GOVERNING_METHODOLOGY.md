# ASPS Consolidated Governing Methodology

> **Revision 5, 2026-12-27. APPROVED by the owner (A-1a). This is the authoritative ASPS document.** Frozen specifications stay in force exactly as written. Changes follow §21. Checksum: `GOVERNING_FREEZE.sha256`.

**The position in brief**
- **Goal:** a practical, profitable, adaptable trading methodology that the owner can understand, trade by hand and later automate.
- **Where we stand:** no validated strategy exists. One frozen candidate family (HTC) is worth observing. It trades about once every eight weeks, against a goal of two to three trades a week.
- **What went wrong:** ASPS kept building detailed trading mechanics on chart observations before showing that those observations made money.
- **What this document changes:** chart tools are judged by the job they do and must earn their place. A new idea must pass nine questions before it can even be proposed.
- **What approval means:** this is now the governing document. It starts no development. HTC-A observation begins 2027-01-04 under its own approval.
- **What stays open:** whether a worthwhile development question remains. That belongs to Priority 3, authorized as an assessment only. HTC observation is not a substitute for completing ASPS, and ASPS does not have to wait for it to finish.

**Companion files:** [`EVIDENCE_REGISTRY.md`](EVIDENCE_REGISTRY.md) (E-numbers), [`RECONCILIATION_RECORD.md`](RECONCILIATION_RECORD.md) (D-numbers), [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md) (A-numbers), [`OUTLINE_RECONCILIATION.md`](OUTLINE_RECONCILIATION.md). **Audits:** [first](INDEPENDENT_AUDIT.md), [second and corrections](SECOND_AUDIT_AND_CORRECTIONS.md), [final re-audit](FINAL_REAUDIT.md).

**Contents:** 0 Control · 1 Objectives · 2 First principles · 3 Trader-first philosophy · 4 Market reading · 5 Decision architecture · 6 Pathways · 7 Evidence · 8 Contradictions · 9 Limitations · 10 Entry · 11 Risk · 12 Payoff · 13 Manual use · 14 Frozen candidates · 15 Restrictions · 16 Reserved data · 17 Open questions · 18 Decision framework · 19 Audits · 20 Standing · 21 Approvals

**Terms**

| Term | Meaning |
|---|---|
| **R** | The planned loss on a trade if the stop is hit. +0.30R is a gain of 30% of that risk |
| **Expectancy** | Average result per trade, in R |
| **PF** | Profit factor: total gains divided by total losses |
| **Stressed** | After conservative costs and slippage |
| **ATR / ATR_d / ATR15** | Average true range (typical bar size) / on daily bars / on 15-minute bars |
| **Setup book / portfolio book** | Every qualifying trade / only the trades an account could hold under its limits |
| **Matched control** | Comparable entries without the signal, used to separate skill from market drift |
| **Frozen** | Fixed and checksummed before results were seen |
| **V1–V4** | The older Strategy line (`docs/strategy_v*`). V3_D and V3_E are its last versions |
| **B1, B1 V2–V4, D5** | The later breakout line built from V3_D. "B1 V3" is not V3 |
| **HTC v1 / HTC-A, HTC-B** | The first ten-ETF version / the two frozen SPY and QQQ candidates |

---

## 0. Document control and authority

**Status:** approved, revision 5. **Owner:** the project owner, who alone approves changes. **Basis:** records in this repository to commit `ad73ec3`; no market prices were read and no evaluation was run.

**Order of authority**
1. The owner's explicit, most recent instruction.
2. Frozen contracts and specifications, for the candidate or evaluation they govern.
3. This document.
4. Result reports and committed ledgers, as evidence.
5. Older summaries, reviews and proposals, as history.

**Rules of use**
- If this document and a frozen contract differ, the contract governs and the difference is logged as a discrepancy.
- Approval changes governance going forward. It does not edit, reclassify or reinterpret any frozen result.
- A frozen contract changes only through a dated, logged amendment that names it. A general remark or a new directive does not change one by implication.
- `GOVERNING_OBJECTIVES.md` (2026-12-23) is kept as the historical source of the objectives.
- An older file, `reports/adaptive_strategy_implementation_spec.md`, calls itself the "governing architecture". It is now historical, and §5 replaces its role (D-23).

**Outline reconciled.** The owner supplied a consolidated restatement of the original Sections 0–13 on 2026-12-27. Every requirement is traced in [`OUTLINE_RECONCILIATION.md`](OUTLINE_RECONCILIATION.md). The original wording, the six questions as first written and some other sources are still unavailable ([part 4 of the reconciliation record](RECONCILIATION_RECORD.md#4-missing-source-materials)).

**Strength and method are separate labels.** How strong a finding is (established, directional, inconclusive, unverified) says nothing about how it was checked (reviewed, partially verified, independently reproduced, inaccessible). §7 gives both.

## 1. Original governing objectives

> **The objective (owner, 2026-12-23):** "an original, consistently profitable, adaptable trading strategy that the owner can reproduce manually and eventually automate."

The numbers come from `GOVERNING_OBJECTIVES.md` (2026-12-23). The items marked † were stated or restated in the owner's directive of 2026-12-27. None is changed here. The "Type" column was approved by the owner on 2026-12-27 (A-6a).

| Objective | Requirement | Type |
|---|---|---|
| Stressed expectancy | ≥ +0.30R a trade | Required |
| Stressed profit factor | ≥ 1.75; 2.00+ preferred † | Required / preferred |
| Win rate | 65–75% preferred; conditional minimum 50% | Preferred / minimum |
| Maximum drawdown | ≤ 15R | Preferred. Anything above needs the owner's explicit acceptance (A-6b) |
| Availability | About 2–3 qualified trades a week | Goal, never a quota † |
| Direction and style | Bullish and bearish; intraday and swing | Scope |
| Usability | Manually reproducible, later automatable | Required |
| Durability † | Holds after realistic costs, across conditions | Required |

**The 50% minimum.** On 2026-12-20 the owner accepted HTC's win rate of about 50% "for continued observation, given its expectancy, profit factor and drawdown". **That decision was about HTC and is not a general rule (A-6c).** The preferred win rate stays 65–75%. Frozen contracts keep their own minimums. Any future exception needs the owner's explicit approval. Win rate must not outweigh net results.

**Priority when objectives conflict †:** net profitability, capital preservation, expectancy, PF and robustness come before raising win rate or frequency.

**Short of the objectives is not the same as unprofitable.** A strategy that makes money after costs but misses the figures above is recorded as *profitable, below the ASPS objectives*. What was decided, what the statistics support, and whether a strategy is validated are three separate statements.

**Dollar goals.** The $500 → $250,000 plan stays retired. Dollar figures may be reported as measurements. They never shape the strategy.

**What the numbers imply.** This is arithmetic, not evidence. It assumes the average loss of 1.07R seen in HTC-A.

| Win rate | Average win needed for +0.30R | Average win needed for PF 1.75 | Which one binds |
|---|---|---|---|
| 45% | 1.97R | 2.29R | PF |
| 50% | 1.67R | 1.87R | PF |
| 65% | 1.04R | 1.01R | Both, about equal |
| 70% | 0.89R | 0.80R | Expectancy |
| 75% | 0.76R | 0.62R | Expectancy |

A 50% strategy must win about 1.75 times what it loses. A 70% strategy can win slightly less than it loses. Both can meet the objectives, but they are different kinds of trading and need different management (§12).

## 2. First principles of market interpretation and trading edge

**Governing principle.** *Market structure, significant areas, trendlines, price action and momentum indicators are tools for interpreting market behavior. Their individual or combined contribution to profitable trading decisions must be demonstrated rather than assumed.*

**Recognition is not anticipation.** Accurate market recognition does not automatically establish profitable anticipation. Our tools often described correctly what price had done, and said little about what it would do next (E-01, E-04).

**The central historical error.** ASPS constructed increasingly sophisticated trading mechanics around technical observations before sufficiently establishing an economically meaningful trading advantage.

**Where an advantage can come from**

| Source | Plain meaning | Evidence it needs |
|---|---|---|
| Directional advantage | Price is more likely to go our way | Better than matched entries without the signal |
| Payoff asymmetry | Wins are larger than losses by more than chance gives | Net expectancy above the same payoff on matched entries |
| Entry timing | This moment is better than nearby moments | Better than other entries in the same opportunity |
| Risk geometry | The invalidation point is close, meaningful and survivable | Lower loss for the same capture, after costs and gaps |
| Selectivity | We skip the worse trades | Kept trades beat rejected trades |
| Position management | We keep more of a good move | Better on identical entries |
| A supported combination | Several of these together | The combination itself is tested, not inferred |

**Three rules that follow**
1. **Judge each tool by its job.** A tool that predicts direction needs predictive evidence. A tool that places a stop, chooses a target or manages a trade needs evidence for that job. A contextual tool does not have to predict direction alone.
2. **Weak tools do not add up to an edge by themselves.** The combination must be shown to work.
3. **Convention is not a reason.** No technical condition becomes mandatory merely because it is conventional, visually appealing or easy to implement.

**Geometry is not profit.** With no real advantage, a closer target buys a higher win rate at the price of smaller wins, and the average result stays near zero before costs. Stops, targets and management may *express* an advantage. They must not be used to hide that none exists.

**What this replaces.** The original outline put directional advantage first and mechanics second. The owner has replaced that with the wider list above: direction, payoff, timing, risk geometry, selectivity and management can each be a source of advantage. The order still holds: show the advantage before building the mechanics.

## 3. Trader-first development philosophy and roles

The purpose is a trading methodology. Research serves it. Every significant decision is examined from five perspectives. These are ways of thinking, not claims of personal trading experience.

| Perspective | Asks first | Can stop a proposal when |
|---|---|---|
| **Profitable trader** (leads) | What is the market doing, who is likely to be wrong, and is this worth my capital? | The trade makes no practical sense or the reward does not justify the risk |
| **Trading mentor** | Could I explain this in two minutes and have someone else do it tomorrow? | It cannot be followed by hand |
| **Strategy architect** | Is each decision clear, and does each rule earn its place? | Rules conflict, or stack until valid trades vanish |
| **Quantitative researcher** | Is the benefit real, big enough and repeatable? | The result is explained by drift, cost, luck or a few trades |
| **Independent auditor** | What would prove this wrong? Have we tried it before? | Contradictory evidence is unanswered, or it repeats a closed cycle |

**How this changes the way we work**

| Before | Now |
|---|---|
| Start from a pattern or indicator | Start from a market situation a trader would want to trade, and why it should pay |
| Add confirmations to improve quality | Each condition must improve the decision; otherwise remove it |
| A failed test leads to a variant | A failed test closes the implementation; a new idea starts at §18 |
| A good backtest is a reason to build more | A good backtest is a reason to look for what is wrong with it |
| Judge a tool by its reputation | Judge a tool by its job (§2) |

The trader perspective decides *what is worth asking*. It does not decide *what is true*. An appealing idea still needs evidence.

## 4. Market-reading principles

This section says how to read a market and what each reading has earned so far. The findings belong to the implementations tested; they are not universal rules. "Current use" is what the evidence supports today. It is not a new rule.

| Tool | Its job | What the evidence says | Current use |
|---|---|---|---|
| **Structure and control** (swing highs and lows, who holds the key level) | Context; invalidation; destination | Labels lag price: a 1-hour swing is typically confirmed about 2.75 trading hours after it forms (E-42). Alignment did not separate outcomes at intraday areas (E-01). HTC, the best-supported family, needs a daily uptrend, but that filter was never tested on its own (E-05) | Describe context; place the invalidation. Not a standalone signal |
| **Trend, range, correction, transition** | Choose the pathway | Sorting by state did not separate intraday outcomes (E-01). Performance of all long strategies varied strongly by year | Describe; do not assume a state predicts |
| **Horizontal areas** | Location, target, invalidation | Touching a level had negligible effect (E-02). Price crossed levels about as often as arbitrary prices (E-03) | Reference points for planning. A level is not a wall |
| **Trendlines** | Show a correction's slope and its end | Bounce entries failed (E-07). Drawing them needs choices two people make differently | Visual aid; the "last lower high" is the reproducible substitute HTC uses |
| **Price action and candles** | Timing and confirmation | A strong close shows what just happened. It did not change the next ±1 ATR move (E-01). Small historical benefit in one family, not confirmed under realistic execution (E-08) | Optional timing aid; never mandatory by habit |
| **EMA 5/9/20** | Momentum and timing | They turn before structure confirms (E-06). Waiting for full alignment made recovery entries worse in all six years, in sample (E-06). But removing every EMA condition from B1 made it worse too (E-44) | Alert that conditions are changing. Not a gate |
| **Higher timeframe** | Scale and context | Daily-scale stops cut costs from about 5–10% of risk to about 1.5% (E-12). That is the clearest practical benefit found. Mandatory agreement between timeframes is not supported: long breakouts with a *bearish* 1-hour label were B1's best group in 2016–21, though this later faded (E-45) | Prefer the scale where costs are small relative to the move. Not a mandatory filter |

**Reading order for a trader**
1. **Who is in control?** Is price making higher highs and lows, lower ones, or neither? What price would prove that wrong?
2. **What phase is this?** Trend, correction, range or transition. "Unclear" is a valid answer.
3. **Where are we?** Near the invalidation, in the middle, or already extended?
4. **What is price doing now?** Is momentum building or fading?
5. **What is the destination, and is there room?** If the room does not pay for the risk, there is no trade.

**Drift warning.** Random long entries often made money without any skill, and the amount varies (E-09): +0.09 to +0.12R on five symbols in 2016–2024; +0.11R and +0.05R under HTC-A and HTC-B management on SPY and QQQ in 2016–2021; −0.03R on SR's stocks. Every long result must be compared with matched entries before it is called skill.

## 5. Practical trading decision architecture

This is what ASPS is ultimately meant to do. It builds on the three layers in the earlier architecture file (market, opportunity and position intelligence) and adds entry and risk. *These are intended capabilities, not newly validated trading rules or authorization to develop another strategy.*

| Layer | The trader's question | Intended capability | Status today |
|---|---|---|---|
| **Market intelligence** | What is happening, and who is in control? | Read structure and control; tell trends, ranges, corrections and transitions apart; map areas and trendlines; read price action and EMA 5/9/20; keep higher-timeframe context | Can be described consistently by code. Trading value mostly not shown |
| **Opportunity intelligence** | Is something worthwhile developing, and why? | Recognize opportunities early; state the economic reason; label them favorable, unfavorable, incomplete or invalidated; adapt to conditions | One situation has support: the end of a correction in a daily uptrend (HTC) |
| **Entry intelligence** | Is it ready now, at this price? | Judge readiness; confirm in a way that suits the setup; avoid premature and extended entries; compare remaining reward with risk; grade where supported; allow *wait* and *no trade* | Works as a yes/no decision in HTC. Grading has failed (E-26, E-34) |
| **Risk intelligence** | Where am I wrong, and what can this really cost? | Structural invalidation; realistic fills; limits on single and correlated exposure; capital preservation | The strongest layer. The corrected execution model is sound for research |
| **Position intelligence** | Is it working, and what do I do now? | Tell follow-through from deterioration and a pullback from invalidation; take profit where it suits the setup; manage each pathway on its own terms | Runner management helped HTC. Judging deterioration remains unsolved |

**The decision path, for any pathway**

```
READ context → NAME the opportunity → WHY should it pay?
   → invalidation, destination, room
        → NO TRADE  (no reason, no room, or invalid)
        → WAIT      (reason and room exist; not ready)
        → ENTER     (ready, executable, risk accepted)
             → HOLD (ordinary pullback) / TAKE PROFIT (pathway rule) / EXIT (thesis invalid)
```

**No trade** and **wait** are decisions. They are recorded like any other.

**Example of the path ending in no trade.** This shows the reasoning only. It is not a rule or a setup.
- *Context:* the daily chart is making lower highs and lower lows. Sellers are in control.
- *Opportunity:* price has bounced into the last lower high and is stalling. A trader considers a short.
- *Why it should pay:* late buyers may be trapped if the bounce fails.
- *Invalidation and room:* the idea is wrong above the lower high, 1.0R away. The recent low is only 0.8R away.
- *Decision:* **no trade.** The reading may be right, but the room does not pay for the risk. Selling later, after a breakdown, would make the room worse, not better.

## 6. Opportunity pathways and lifecycle classifications

### 6.1 Status of an opportunity on the chart

| State | Meaning | Action |
|---|---|---|
| Developing | The situation is forming | Watch |
| Incomplete | The reason exists; the trigger, room or location does not | Wait; note what is missing |
| Ready | Everything the pathway needs is present at an executable price | Enter |
| Extended | It triggered, but the remaining reward no longer pays for the risk | No trade |
| Invalidated | The price that disproves the idea has traded, as the pathway defines it | Discard |
| Active / Closed | In the trade / finished | Manage / record |

### 6.2 Status of a development pathway

| Class | Meaning |
|---|---|
| **Infeasible** | Too few opportunities to judge. Says nothing about whether it works |
| **Unsuccessful / Not supported** | Tested as built and failed its frozen criteria |
| **Promising** | Met a lower frozen bar. Not a strategy |
| **Unproven** | Not adequately tested |
| **Confirms** | Held up on a later period already partly familiar to the project. Not independent validation |
| **Remain closed** | Not eligible to be finalized; frozen term from the consolidated evaluation |
| **Validated** | Met its criteria on data that played no part in its design. **Nothing in ASPS has this status** |

*A rejected implementation does not establish that every possible application of its underlying trading concept is invalid.*

### 6.3 Where each pathway stands

| Pathway | What was built | Frozen class | What stays unproven |
|---|---|---|---|
| **Trend continuation after a correction, swing, long** | HTC-A, HTC-B on SPY/QQQ | Promising (2016–21); A confirms (2022–24); both **Remain closed** (2016–2026) | Whether it holds on new data. Under observation |
| Same rules, 40 stocks | HTCX | Unsuccessful | Other designs on stocks |
| **Recovery inside a decline, swing** | Structural Recovery (SR) | Long **Promising**; bearish **Unsuccessful**. Closed as standalone; confirmed by the owner 2026-12-27 (A-2) | Recovery as context |
| **Breakout, intraday to three sessions** | V2, V3, B1 family, revised breakout | Remain closed / unsuccessful | Breakouts at daily scale (a partial ledger read was negative) |
| **Breakout retest** | Inside V3 and B1 | Negative under realistic execution | Retests at daily scale |
| **Area rejection or fade** | MPO, H1, H2, ASRM | MPO not promoted; others infeasible | Daily-scale areas |
| **Pullback to a daily area in an uptrend (Protocol S)** | Opportunity count only | **Infeasible:** 31 events against 90 needed. Never evaluated | Whether it works |
| **Failed-breakout reversal** | FBR | Unsuccessful | — |
| **Structural shift** | SSS, Lab 5 breaks of structure | Failed | Use as context |
| **Intraday continuation** | Strategy A, Family B, DSC, HCR | Failed or infeasible; HCR showed no advantage | — |
| **Multi-setup playbook** | APv1 | Failed | The adaptive idea itself (§5) |
| **Short pullback, daily** | P-MR, Candidate B, P-MR3 | Infeasible / not supported / closed | P-MR3 beat matched days but failed its reliability gate (E-30) |
| **Late-session momentum** | IM | Not supported | — |
| **Earnings reaction** | ERC, 27 of 40 stocks | **Preliminary, no verdict**; stopped by the owner | Not to be developed |
| **Bearish trading** | Shorts inside most families | Negative in every substantial test | A stand-aside rule is not a bearish strategy. The objective is unmet |

## 7. Established evidence registry

The full registry, with sources, is in [`EVIDENCE_REGISTRY.md`](EVIDENCE_REGISTRY.md). Each entry has two labels:
- **Strength:** Established · Directional or suggestive · Inconclusive · Unverified.
- **Method:** Reviewed from committed records · Partially verified · Independently reproduced · Inaccessible.

"Partially verified" here means the headline trade count, expectancy, PF and drawdown were added up again from the committed trade ledger (`check_ledgers.py`). It does not re-derive the signals. "Established" describes confidence in the *finding*. An established finding is not a validated strategy.

**What we can rely on**

| Finding | Strength | Ref |
|---|---|---|
| Unrealistic fills created the historical breakout edge. B1 fell from +89.65R to −20.15R; V3_D's 2016–21 average fell from +0.152R to −0.077R | Established | E-10, E-11 |
| Small intraday stops make costs a large share of risk | Established | E-12 |
| Much long-side profit was market drift | Established | E-09 |
| The tested intraday structure, area and EMA entries did not beat their costs | Established, for those implementations | E-02 to E-08 |
| Short implementations lost | Established, for those implementations | E-13 |
| Stacking conditions made designs untestable | Established | E-27 |
| High win rates mostly came from early targets, drift or defective fills | Established, for V3 and B1 | E-14 |

**Findings about B1 that must not be lost** (the first three recalculated from committed ledgers by [`check_outline_findings.py`](check_outline_findings.py); the last from its report)

| Finding | Strength | Ref |
|---|---|---|
| Removing the consolidation gate gained 2.59R from very few trades and was rejected by its frozen drawdown rule | Inconclusive | E-43 |
| EMA-free entries (N1) doubled the trades and lost money | Established for that build | E-44 |
| B1 V4 traded 44% more often, but earned less per trade (+0.063R against +0.096R) | Established for that build | E-46 |
| Paying up to 0.25R more to enter helped immediate breakouts and hurt retests | Directional | E-47 |

**What is encouraging but not proven**

| Finding | Strength | Ref |
|---|---|---|
| HTC-A and HTC-B were profitable over 72 trades, 2016–2026 (figures in §12) | Directional | E-19 to E-22 |
| Letting part of a winner run beat taking everything early on identical entries | Directional | E-16 |
| Short daily pullbacks outside uptrends recovered more than matched days (P-MR3). The difference from pullbacks inside uptrends did not repeat | Directional | E-30 |
| SR long: +0.139R over 941 setups | Directional; fails when entry days are weighted equally | E-33 |

**Fewer than 100 trades:** every HTC figure. Treat them as wide estimates.

## 8. Contradictory evidence

Kept in view so that no future summary quotes one side only.

| Topic | One side | The other side | Position |
|---|---|---|---|
| **HTC is real** | +0.56R / +0.79R over matched entries in 2016–21; positive in 2022–24 | 9 trades in 2025–26 lost (−0.061R / −0.163R). Below its July 2024 high at the end of the data. Best five trades are 52% of profit. SPY/QQQ focus was chosen after seeing results by instrument. A strict drift adjustment leaves HTC-A at +0.092R. On the ten-ETF build, price reached the prior high before the stop 41.9% of the time, against about 41% from geometry alone | Unproven; observe |
| **HTC's rules generalize** | Works on SPY/QQQ | On 40 stocks, +0.055R (portfolio). In the setup book, +0.074R, only +0.061R over random entries | Do not generalize |
| **SR long works** | +0.174R over its main control | Equal weight per entry day gives −0.03R. Best 5 of 443 days carry it. Matched on leg size the excess is +0.08R, with a range that includes zero | Closed as standalone; class stays Promising |
| **Strong candles matter** | Removing weak candles avoided −8.40R and −5.39R in historical B1 work | No separation of winners from losers later; 5-minute version lost 6.09R over 140 trades | Inconclusive |
| **Confirmation improves entries** | 15-minute confirmation screened out D5 breaks that lost heavily | Full EMA alignment and a formed higher low were *worse* in SR | Depends on the setup |
| **Runners beat early exits** | HTC, adaptive cycle, Strategy A | The move after the prior high broke was no larger than approximate drift on 326 stock breaks (−0.03 ATR) and on SPY/QQQ in 2016–21 (−0.07 ATR, 22 breaks). V2: a full exit at +1R gave a similar average with less drawdown. B1 T: a 69% win rate with partial exits, later reversed | Depends on the setup |
| **Pullback buying has an edge** | P-MR3: +0.211 ATR over matched days, positive in five of five years | Profitable only 57.5% of the time against a 60% gate; about 88% of the gain came overnight. The claimed difference between pullbacks outside and inside uptrends did not repeat | Closed; kept as evidence |
| **EMA conditions help** | B1 without them went from +8.22R to −7.79R (E-44) | In SR, trades with the EMAs already aligned did worse (E-06) | Depends on the setup |
| **Trade only with the higher timeframe** | HTC, the best family, needs a daily uptrend | In B1, long breakouts with a bearish 1-hour label made +15.61R in 44 trades, more than the whole book. In 2022–24 this group was inconclusive (16 trades), and in 2025–26 it lost (11 trades) (E-45) | No mandatory alignment, and no strategy from this subgroup |
| **Intraday is hopeless** | Every tested intraday strategy failed | They shared small stops, similar triggers and two or three correlated instruments. The objective still includes intraday | Closed as built; open as a concept |

## 9. Implementation limitations

Limits on what the evidence can tell us. They do not excuse the failures.

| # | Limitation | Consequence |
|---|---|---|
| L-1 | **The manual-to-system translation problem is unresolved.** Rules fitted to the owner's replay decisions agreed with them less often than always waiting (0.30 and 0.39 against 0.45) | We have never tested the owner's method. We have tested machine approximations of common setups |
| L-2 | The replay sample was thin: 14 of 120 checkpoints answered; one protocol deviation; an order-ticket defect | The replay shows neither that the owner's reading works nor that it fails |
| L-3 | Automated areas were crude: 60% were single price lines | Failed area tests are weaker evidence against areas as a trader draws them |
| L-4 | Early engines had unrealistic fills | Any figure from the original V1–V4 or B1 engine is historical only |
| L-5 | SPY and QQQ move together; 40 stocks behaved like about 5 independent bets | Trade counts overstate the evidence |
| L-6 | About 600 counted tests on the same history | Some good-looking results are luck |
| L-7 | 2016–2021 was mostly rising | Bearish and range behavior is under-represented |
| L-8 | The owner's Pine V2 strategy is not in the repository | It has never been evaluated here |
| L-9 | Four journaled real trades, logged afterwards | No usable record of the owner's real trading |
| L-10 | Fills are simulated from bars; no quote or order-book evidence | Actual execution may differ |
| L-11 | **Late recognition.** A swing is known only after later bars confirm it. Ranges were recognized after about 75% of their observed life had passed (E-42) | Entries, stops and "structure" labels often described a move that was nearly over |
| L-12 | **"Transition" was a leftover label,** given when nothing else fitted, not a condition that was positively detected (E-42) | Results for "transition" say little about real transitions |
| L-13 | **Ordinary swings stood in for the controlling level.** APv1 treated the latest 1-hour low as the level that defines the trend (E-42) | Ordinary pullbacks were read as structural failure |
| L-14 | **Overlapping indicators and stacked rules.** In B1 almost every case that failed the momentum check also failed the displacement check. Several designs left too few trades to judge (E-27) | Confirmations were counted as separate evidence when they were one fact |
| L-15 | **Too much weight on win rate.** It was often raised by early targets, not by better decisions (E-14) | A high win rate hid weak net results |

## 10. Entry intelligence and setup quality

**What a good entry decision answers**
1. **Ready?** Has the event that defines this pathway happened on a *completed* bar?
2. **Too early?** Is the idea still only a hope that a level will hold?
3. **Too late?** From the real entry price, is enough reward left? Recheck at the fill, not at the signal.
4. **Wrong where?** Is the invalidation price known before entry?
5. **Better to wait?** Would waiting add information, or only a worse price?

**Confirmation has a cost.** It usually means a worse price, a wider stop and less room. The amount of confirmation belongs to the pathway. There is no universal number of confirmations.

**Remaining reward and risk** are always calculated from the executable price, including costs, to the pathway's own destination.

**A+/B/C grading.** Intended, not currently supported:
- APv1's grades did not order results; the link between score and outcome was about zero (E-26).
- In a blind review of 35 executed trades, quality ratings did not separate winners from losers (E-34).

Until a grade is shown to order net results on trades it was not built from:
- decisions are **Ready, Wait or No trade**;
- a grade may be written down for learning;
- a grade may not change size, admission or management.

**Do not** add filters to raise win rate, count one fact twice through several indicators, or treat a skipped winner as proof that a rule is wrong.

## 11. Risk requirements and frozen execution contracts

### 11.1 Universal principles (every pathway)
1. The invalidation price is set before entry and comes from the market, not from a preferred loss size.
2. **No artificial stop widening.**
3. Risk is measured from the executable price, including slippage and gaps.
4. If the structure gives an unworkable risk, **skip the trade**.
5. A stop never moves further away after entry.
6. Correlated positions count as shared risk. More correlated trades are not more opportunity.
7. Results are reported after stressed costs. An ambiguous bar counts as a stop.
8. No martingale, averaging down, or leverage to reach a goal.
9. Paper only. No live capital or live orders.
10. The rules above are **mandatory**. Setup-quality features (strong candle, extra confluence, a good-looking level) are **optional** and are never a substitute.
11. A grade never overrides a rule. An "A+" setup with an invalid stop, too little room or too much shared risk is **no trade**.

**What "artificial widening" means.** Moving a stop beyond the point that disproves the idea in order to reach a minimum size, survive noise, or avoid a loss. The following are *not* artificial widening:
- a small buffer beyond the structural point, fixed in advance;
- choosing the correct structural point when the rules are written;
- a minimum-risk rule that **rejects** the trade.

Early engines (V1, V2) did widen narrow stops to a floor. Later frozen work replaced this with rejection (D-05).

### 11.2 Frozen, implementation-specific values
These bind only the named implementation. They are not universal rules.

| Setting | HTC-A / HTC-B | SR (closed) | B1, corrected (closed) | V3, corrected (closed) |
|---|---|---|---|---|
| Stop | Correction low − 0.10 daily ATR | Decline low − 0.10 daily ATR | Structure − 0.05 ATR15 | Same as B1 |
| Risk size | Reject outside 0.4–2.5 daily ATR | No HTC-style band | Reject at 1 ATR15 or less, below $0.20, or above 2.5 ATR15 | Reject below max(0.4 ATR15, $0.20) or above 2.5 ATR15 |
| Entry | Next 30-minute open + $0.02 | Next 30-minute open + costs | One minute later, limit price; cancelled if missed | One minute later, market order; never cancelled |
| Round-trip cost, stressed | $0.04 a share | $0.04 a share + 0.10% | $0.04 a share | $0.04 a share |
| Room at entry | ≥ 1R to the prior high | ≥ 1R to the first target | No significant area inside 1R | Same as B1 |
| Shared risk | ≤ 3R open; one position per instrument | ≤ 3R open | One per instrument, two in total | Same as B1 |

An execution assumption that suits SPY and QQQ must not be carried to stocks, options, futures or other ETFs without its own evidence.

### 11.3 Capital preservation
- Drawdown is judged by depth **and** time to recover. HTC-A's 7.7R drawdown is shallow, but it had been below its high for about 890 days at the end of the data.
- Account rules (one position, three trades a week, stop after two losses) are measurements only. They do not define a strategy (D-10).

## 12. Payoff structure and position management

**Governing rule.** Different pathways may have different payoffs. They must not automatically share targets, stop rules or expected win rates.

**The HTC lesson: same entries, different management** (72 trades, 2016–2026-12-18)

| | HTC-A | HTC-B |
|---|---|---|
| Management | Half off at the prior high; rest runs | Whole position runs |
| Win rate | 50.0% | 44.4% |
| Expectancy | +0.631R | +0.880R |
| PF | 2.18 | 2.52 |
| Average win / loss | +2.33R / −1.07R | +3.28R / −1.04R |
| Maximum drawdown | 7.7R | 8.2R |

B earns more on average and is harder to sit through. Neither is "correct". The choice changes the experience and the risk of quitting. The two are not independent evidence, because their entries are identical.

**Payoff families, as a design aid**

| Behavior traded | Natural shape | Management that usually fits | Danger |
|---|---|---|---|
| Trend continuation | Fewer wins, some large | Keep a runner; allow normal pullbacks | Cutting winners |
| Reversion to a mean or area | Many small wins | Take profit at the destination | One large loss; gaps |
| Breakout | Quick follow-through or failure | Judge early progress | Late fills; giving back |

The table is a starting question, not evidence.

**Rules for managing a position**
1. Management is defined before entry, for that pathway.
2. An ordinary pullback leaves the invalidation point intact. Invalidation trades through it. Discomfort is not a signal.
3. HTC's runner rules are not universal. The old "+1R full profit" rule is not restored as universal either.
4. Breakeven at 0.5R (−56.2R) and structural trailing (−10.3R) hurt B1 on its historical engine. That is a warning for similar setups, not a universal ban (E-15).
5. A higher win rate achieved by taking profit earlier is not an improvement unless net results improve.

**Judge every management choice by:** net expectancy, PF, average win and loss, drawdown, time to recover, concentration in a few trades, and robustness across years.

## 13. Manual reproducibility requirements

A pathway is not finished until a person can trade it from a chart. Formal education material waits for a validated strategy; reproducibility does not.

**Seven questions every pathway must answer in plain language.** HTC-A is the worked example, because it is the only pathway that has answers to all seven.

| Question | HTC-A answer (frozen rules, summarized) |
|---|---|
| What does the trader observe? | SPY or QQQ in a daily uptrend (the prior high is above the swing high before the last higher low, and that low is above the one before it), pulled back at least one daily ATR from the high, 1 to 20 sessions old |
| Why might it be worthwhile? | Sellers in a correction may be running out while the larger trend is intact. The prior high is a visible destination. *This is a hypothesis with limited support* |
| What makes it ready? | The first completed 30-minute bar closing above the correction's latest confirmed lower high. Buy at the next 30-minute open. Only the first trigger in each correction counts |
| Where is it invalid? | Before entry: a daily close below the trend's last higher low. In the trade: 0.10 daily ATR below the correction low |
| What means wait or reject? | No 30-minute close yet; risk outside 0.4–2.5 daily ATR; less than 1R of room to the prior high at the actual fill. Cancel if the entry open is already at or above the prior high, or at or below the stop |
| How does the trader respond? | Keep the structural stop until half is sold at the prior high. *After that*, raise the stop only when a 4-hour low formed after entry is confirmed as a higher low, to 0.10 daily ATR below it. One already confirmed by then applies at once. Sell the rest at the measured move. Time limits: 15 sessions before the first target, 30 in total |
| Would two people agree? | Likely for most steps, because each is objective. **Never tested with people** |

This table is a summary. The frozen specification and code govern. **Caution:** the step-by-step checklist in the HTC specification (its section 9) still describes the original 1-hour trigger and "stop to entry" after the first target. The owner's later corrections removed the breakeven stop, and the frozen candidate uses 30-minute bars. Anyone trading from that checklist would not be trading HTC-A (D-04). The [full comparison and a corrected card](proposed/HTC_OBSERVATION_RECONCILIATION.md) were approved on 2026-12-27 (A-13): use the [observation card](../htc/HTC_A_OBSERVATION_CARD.md).

**Standards**
- Every condition can be checked on a normal chart in under a minute.
- "I don't know" leads to *wait* or *no trade*.
- A pathway needs an agreement test before it is called manually reproducible. Two people, or one person twice, read the same charts without outcomes. The standard for agreement is set before the test.
- Discretion is allowed only where its limits are written down.
- **Not assumed:** that discretionary trading is inherently profitable, or that the owner's chart reading is a validated edge. Equally not assumed: that it has none.

**Tracked problem:** the manual-to-system translation problem is **open** (L-1, Q-1).

## 14. Frozen candidates and prospective observation

| | HTC-A | HTC-B |
|---|---|---|
| Current description (A-5) | **Frozen candidate under prospective observation; latest classification REMAIN_CLOSED** | Comparison record only; latest classification REMAIN_CLOSED |
| Specification | Frozen at `aad73ba`; unchanged | Frozen at `aad73ba`; unchanged |
| Earlier class | Promising; Confirms on 2022–24 | Promising |
| Latest frozen class | **Remain closed**: fails only the 2025–26 clause (9 trades, net negative) | **Remain closed**: fails that clause and the 50% win-rate minimum |
| Selected by its frozen rule? | Yes | No: below the 50% win-rate floor |
| Observation protocol | **Approved.** First session on or after 2027-01-04 | **Approved 2026-12-27 as a comparison only** ([protocol](../htc/HTC_B_OBSERVATION_PROTOCOL.md), A-11). Same entries as A, so a pair is one observation, not two |

**HTC-A observation (approved 2026-12-20, unchanged)**
- SPY and QQQ, paper only, frozen rules, run after each session close.
- Review by the owner at **30 closed trades**.
- Run with the integrity checks in [addendum 1](../htc/PAPER_OBSERVATION_ADDENDUM_1.md). They were tested on invented bars, not against the real service.
- Interim reports show counts and closed-trade R only. No early stop for performance and no rule change in response to interim profits or losses.

**What to expect, honestly**
- **Time.** At the historical 6.8 setups a year, 30 trades take about 4.4 years, to mid-2031. (The account book, one position per instrument, averaged 6.6.) At the 2025–26 pace (9 in about two years) they would take over six years. The data permission expires 2031-12-31, so it could run out first (D-07).
- **Power.** With HTC-A's historical spread of about 2R a trade, the average of 30 trades is uncertain by roughly ±0.6R (90% range). The review can detect a breakdown or strong support. It cannot settle whether the true average is +0.30R. A worthless strategy would average +0.30R or more about one time in five. In an illustrative simulation of five of the review's criteria, under stated assumptions, it passed about one time in twelve. That is not a calibrated error rate for the whole review.
- **Decision rule.** The [review framework](../htc/HTC_30_TRADE_REVIEW_FRAMEWORK.md) was approved on 2026-12-27 (A-12). It ends in discontinue, inconclusive or consider further validation. It never validates HTC and never authorizes live trading.

**Win rate.** HTC-A's 50% was accepted by the owner on 2026-12-20 for continued observation, given its other results. The 65–75% preference stands.

**HTC does not meet the availability, intraday or bearish objectives.** Observing it does not complete ASPS, and its timetable does not set the timetable for ASPS.

## 15. Research restrictions and closed pathways

**Closed. Not to be reopened, varied or optimized:**
- V3 and B1, in all forms.
- Structural Recovery as a standalone strategy (confirmed 2026-12-27).
- The existing retest, FBR, SSS, MPO and APv1 implementations, unless genuinely new supporting evidence appears.
- HTC expansion or optimization, including HTCX.
- IM and the P-MR family.
- Earnings-based development.
- A pivot to cross-sectional relative strength.
- Every other implementation listed in §6.3 as failed, infeasible, closed or not supported. Also Protocol S, capped entry and V2_6. (Reopening route: §18.)

**Never permitted as a shortcut:**
- trade quotas;
- more correlated exposure to raise frequency;
- raising the win rate through targets or exits without a net benefit;
- choosing a subgroup after seeing results and calling it a strategy;
- unauthorized access to reserved data.

**What closure does and does not mean**
- It closes the *implementation* (approved, A-1e): those rules, at that scale, on those instruments.
- It does not prove the trading concept worthless. Structure, areas, trendlines, price action and momentum remain legitimate tools.
- "Genuinely new evidence" means information that did not exist when the pathway closed. Examples: new data, or a documented error in the old test. A new parameter, extra filter, different subset or renewed enthusiasm is not new evidence.

## 16. Reserved data governance

No reserved price data was read for this document. The inventory comes from allocation records. The registry file was out of date (D-02); dated corrections were added on 2026-12-27 (A-8), with every earlier row kept.

### 16.1 Inventory

| Data | Status | Fit for independent confirmation? |
|---|---|---|
| SPY, QQQ 2016–2021 | Development, used in nearly every cycle | No |
| SPY, QQQ 2022–2024 | Examined many times | No |
| SPY, QQQ 2025-01-02 to 2026-12-18 | First touched by one Lab 2 test; released 2026-12-20 and examined by several candidates | No, for anything designed since. Treat as spent |
| SPY, QQQ after 2026-12-18 | Prospective. HTC-A may read bars to 2026-12-31 only to warm up; HTC-B only on HTC-A's trades | **Yes**, as it arrives |
| IWM 2016–2021 | Development | No |
| IWM 2022–2024; GLD 2016–2024 | Examined earlier; restricted | No |
| DIA, AAPL, NVDA, TSLA, PLTR to 2024 | Examined in Lab 2 or Lab 4 | No |
| IWM, DIA 2025 to 2026-12-04 | Partly exposed by one Lab 2 test | No |
| 7 sector ETFs 2016–2021, 30-minute | Development (HTC v1) | No |
| **7 sector ETFs 2022–2024** (XLF XLV XLI XLY XLP XLU XLB) | **Never requested** | **Yes, with caution:** they move closely with SPY, whose path is known |
| **TLT, XLE 2016–2024** | **Sealed; no exposure found** | **Yes.** TLT is a bond fund, so it answers a different question from equities |
| 40 stocks 2016–2021, 30-minute | Development (HTCX, ERC, SR) | No |
| **40 stocks 2022–2024** (38 at most; AGN and CELG had delisted) | **Never downloaded** | **Yes, with caution:** the market's path is known and the list dates from 2016 |
| SPY, QQQ option bars, 2023–2026 samples | Sampled for the retired account plan | No |
| All other instruments, 2025–2026 | Restricted; not requested | Case by case |
| Replay-reserved sessions (260 in 2016–21, 125 in 2022–24, 5 in 2025–26) | Excluded as decision days. Sealed manifest never opened by a person | No. The owner has seen the replay episodes |

**"Untouched" is relative to a purpose.** Prices never downloaded are still not fully independent if the same market period has shaped our ideas through SPY and QQQ. The limits of this audit: it covers this repository, and cannot know what the owner has seen on charts.

### 16.2 Access conditions (approved, A-1d). All seven are required
1. The idea has passed the decision framework (§18).
2. Implementation and parameters are frozen.
3. Protocol, costs, metrics and criteria are registered before access.
4. The data is confirmed genuinely untouched for that evaluation.
5. An independent reviewer approves the protocol.
6. The owner explicitly authorizes access.
7. The results cannot later tune the candidate and still be called independent confirmation.

Any access is logged first, by amendment to the allocation record. Once read, the data is spent for that question.

## 17. Open questions and resolution requirements

| # | Question | What would resolve it | Permitted now? |
|---|---|---|---|
| Q-1 | Can the owner's chart reading be written as decisions another person can repeat? | The owner's own real or replayed decisions, recorded *before* outcomes, with reasons, then an agreement test | Recording is up to the owner. Testing needs approval |
| Q-2 | Does HTC hold on new data? | Observation from 2027-01-04 | Yes: HTC-A, with HTC-B as a comparison |
| Q-3 | Where could intraday trading get an advantage larger than its costs? | A new situation that passes §18 | No |
| Q-4 | What is a workable bearish opportunity? | As Q-3. Short results must beat matched shorts | No |
| Q-5 | Can the availability goal be met without correlated duplicates? | Several *different* supported pathways, not more instruments | No |
| Q-6 | Can setup quality be graded? | A grade that orders net results on trades it was not built from | No |
| Q-7 | How should a trader tell deterioration from an ordinary pullback? | A management rule that improves net results on identical entries | No |
| Q-8 | Does the daily trend filter itself add value to long trades? | It has never been tested alone | No |
| Q-9 | What are the rules of the owner's Pine V2 strategy? | The owner supplies the script or rules | Receiving and reading it is documentation. Testing is not authorized |
| Q-10 | Does price action add value in the right context, rather than as a stand-alone candle rule? | A named situation and decision, with results better than the same trades without it | No |
| Q-11 | Does any finding carry over to options or futures? | Its own instrument-specific costs, data and protocol, after an advantage exists on the underlying (E-48) | No |
| Q-12 | Can the system adapt between pathways, not just grade one? | At least two supported pathways first | No |

## 18. Future development decision framework

**Who may enter**
- **Retest, FBR, SSS, MPO and APv1 implementations** need genuinely new evidence (§15) *and* the nine questions.
- **V3, B1, standalone Structural Recovery, HTC expansion or optimization (including HTCX), IM, P-MR, earnings and cross-sectional relative strength** have no such route. The owner must first lift the closure explicitly.
- **Other closed implementations in §15** have no explicit reopening policy, so **the owner must approve before they are reconsidered** (A-1c).
- **A concept never adequately tested** (for example, areas at daily scale, or a bearish idea materially different from SR's) needs the nine questions only. It must not be a closed item under a new name.
- Anyone may point out a limitation or new evidence at any time. Turning it into a proposal needs the owner's request (§20).

**Start with the trader's case.** Answer questions 1, 2 and 6 first, in plain words, as if explaining the trade to another trader at the chart: what is happening, why it should pay (who may be wrong, or why this choice keeps more or loses less), what you would do, and when you would leave it alone. If that does not make sense as a trade, stop. No statistic can rescue it. **Good trading reasoning is necessary, but it does not show that a trade is profitable.**

**The nine questions.** A proposal must answer all nine, in writing. Two pages is the default length, not an absolute limit.

| # | Question | Passes when | A weak answer looks like |
|---|---|---|---|
| 1 | What meaningful market behavior or trading problem remains inadequately represented? | It names a situation, and what we cannot do today | "We haven't tried this indicator" |
| 2 | Why would a competent trader consider this opportunity worthwhile? | For a claim about direction: it says who may be wrong or forced to act, and why price should move. For a claim about payoff: it says why gains should be larger than losses, beyond what the chosen stop and target create. For a claim about timing, risk, selectivity or management: it says why this choice should keep more, or lose less, on trades already worth considering | A pattern name without a reason anyone would be on the wrong side |
| 3 | What is the hypothesized source of economic advantage? (§2) | It names the main source, or a stated combination, and what would disprove it | "The confluence of signals" |
| 4 | How is this materially different from previously unsuccessful implementations? | The situation or decision differs, and the old cause of failure is addressed | A new parameter, filter, subset or timeframe |
| 5 | What existing evidence supports it, and what contradictory evidence exists? | Both sides are stated, with a reason the contrary evidence may not decide it. **Contrary evidence alone is not a fail** | Only the supporting half |
| 6 | Can the proposed decisions be practically and manually reproduced? | A person could recognize the situation and make the *claimed* decision by hand, explained in plain words. Parts the claim does not need are marked "not yet designed". All seven answers of §13 are required only before the full specification is frozen | "The code handles it" |
| 7 | How would the advantage be measured and independently verified? | It names the matched comparison and what size would matter | A profit target without a matched comparison |
| 8 | What are the bounded scope, success criteria and termination conditions? | One version, fixed limits, and what ends it. Includes expected opportunities a year, and typical move against cost | "Refine if promising" |
| 9 | How would resolving this problem materially advance the original ASPS objective? | It serves a named objective in §1 | It would be interesting to know |

**How it is judged**
- Each answer is marked **pass**, **fail** or **unclear** by the author, then by a reviewer who did not write it. A fail stops the proposal. An *unclear* goes back once for a better answer. If author and reviewer still disagree, the owner decides, with both views in front of them. If it is still unclear to both, it does not proceed unless the owner decides otherwise.
- **Check cost and room first.** If the typical move cannot plausibly pay for the stop, the costs and the target inside the holding time, stop there. DSC and HCR would have been caught here. The December review suggested at least 15 opportunities a year per instrument, a move at least 20 times cost, and no more than three conditions. These are guidance, not gates.
- **Evaluation should be in proportion to the question.** A small question does not need the full apparatus, and a large claim does.
- Not every edge must come from directional prediction. But favorable stop placement, payoff assumptions or management must not be used to disguise the absence of an economic advantage.
- **Three separate verdicts, never blended:** Is there an advantage over matched trades? Is it profitable after realistic costs? Can it be executed and lived with?

**Thresholds**
- **+0.10R above matched controls** stays wherever a frozen evaluation uses it: HTC, HTC2, HTCX, SR. Other frozen work used other gates. It is not assumed to apply universally.
- **+0.30R stressed expectancy** is the profitability objective. It is a different measure. Passing one says nothing about the other.
- New criteria are set for each proposal and need the owner's approval.

**What passing means.** Only that a bounded proposal may be *presented*. It does not authorize implementation, data or testing. If the owner approves a proposal, the sequence is:

```
owner approves scope
   → write the minimum definitions (below); count opportunities, no outcomes
   → freeze the measurement: matched comparison, data, pass mark → independent review
   → MEASURE THE CLAIMED ADVANTAGE once, before building mechanics
        (the comparison depends on the claim: see below)
   → only if it passes, and the owner agrees: freeze the full specification → independent review
   → one evaluation → independent audit → owner decision → (maybe) reserved data, §16.2
```

- **Approving the scope** authorizes only the count and the one measurement, on named development data. The full evaluation needs a separate owner decision.
- If the evaluation reuses the measurement data, it is not independent confirmation.
- Each arrow is a stop. Too few opportunities means stop, not loosen.

**Minimum definitions, not a strategy.** Measuring an advantage needs some fixed definitions. That is not permission to build. The minimum is only what the claimed advantage needs:

| Claimed advantage | Define only this | Compare with |
|---|---|---|
| Direction | The situation; the decision time; one holding period | The same market at similar times without the situation |
| Entry timing | The opportunity; the proposed moment | Other moments in the same opportunity |
| Payoff asymmetry | The situation; one invalidation point; one destination or time limit | The same payoff on matched entries |
| Risk geometry | The entry; the proposed invalidation point; one alternative | The same entries with the alternative |
| Selectivity | The rule for skipping | Trades kept against trades skipped |
| Position management | Entries that are already fixed; one management rule; one simple alternative | Identical entries |
| A combination | The minimum for each part | The combination against matched entries, and against its strongest part alone |

- **Every row also needs** one fixed way to measure the outcome (an exit or a holding period) and stated costs. Selectivity also needs a fixed set of trades to select from.
- **A payoff, timing, risk, selectivity or management claim does not have to show directional prediction first.** It has to beat the right comparison after costs.
- **Losing less is not an advantage.** For timing, risk, selectivity and management claims, beating the alternative is not enough. The resulting trades must also be positive after costs *and* be compared with matched entries before any full specification. Otherwise good management could disguise a losing idea. Both checks are part of the same single, frozen measurement.
- A stop or target may be used as a measuring device. It is fixed once, not tuned.
- **Not allowed at this stage:** extra filters, setup grades, multiple targets or trailing rules beyond the one being measured, several versions, portfolio rules, or parameter searches. These belong to the full specification, which needs its own approval.
- **Test for "too much":** if removing a definition would still leave the claim measurable, remove it.

The measurement step exists because skipping it is the project's most repeated mistake: it was identified in Lab 1 and repeated in at least five later cycles.

## 19. Independent critical audit requirements

**When:** before any new evaluation is run, after any result that could change a decision, and before this document changes materially.

**Who:** a reviewer who did not write the work, starts from the records and is told to find faults. An AI reviewer separate from the author is acceptable for research. It shares the author's blind spots, so the owner's judgement remains the final check.

**What it must examine**
1. Is this faithful to the original objectives (§1)?
2. Does the trader's perspective actually lead, or is it decoration?
3. Does it repeat a cause of past failure?
4. Are findings stated accurately, with sample size and limits?
5. Is contradictory evidence shown?
6. Has any frozen contract, class or owner decision been changed by accident?
7. Is it practical and reproducible by hand?
8. Do the restrictions block waste without dismissing sound ideas?
9. Can the decision framework actually be used to say yes and no?
10. Which assumptions are unsupported, and what could be removed?

**Standards**
- "Independently reproduced" is used only when someone other than the author re-derived the result with separate code.
- The audit code is committed with the result.
- Material weaknesses are published with the result, including the author's own errors.

**Checks for future evaluations** (approved, A-7; no past result changes):
- a concentration test: results without the best days and with entry days weighted equally;
- controls matched on what the claim needs, including trade size and shape where relevant, not only timing;
- a confidence bound **where the design justifies one.** Each protocol states why it is or is not used, given the sample size and how far trades depend on each other. It is not a universal gate. (Random data produced up to +0.07R in SR's calibration, so a +0.10R result alone can be luck.)

## 20. Project standing, roadmap and maintenance

**Standing on 2026-12-27:** no validated strategy; one family to observe; no active development; no proposal pending. **Not decided:** whether a material opportunity remains. This document does not claim that none does. That question belongs to Priority 3.

| Area | Standing |
|---|---|
| Research foundation | Established |
| Execution model | Substantially verified, for research. Not against real fills |
| Market interpretation | Partly established: describes well, predicts little |
| Profitable foundation | Promising (HTC), **not validated** |
| Adaptive system | Not established |
| Live trading | **Not ready** |

**Objective scorecard for HTC-A, the closest candidate** (2016–2026-12-18, 72 trades, under 100)

| Objective | HTC-A | Met? |
|---|---|---|
| Expectancy ≥ +0.30R | +0.631R | Yes, historically |
| PF ≥ 1.75 | 2.18 | Yes, historically |
| Win rate ≥ 50% / 65–75% | 50.0% | Minimum only |
| Drawdown ≤ 15R | 7.7R | Yes, historically |
| 2–3 trades a week | About 0.13 | No |
| Bullish and bearish | Long only | No |
| Intraday and swing | Swing only | No |
| Consistent by year | 8 of 11 years positive | Mostly |
| Held on recent data | 9 trades, slightly negative | No |
| Manually reproducible | Objective rules; never tested with people | Unproven |

**Maintenance (approved, A-1b).** If no future proposal satisfies §18, ASPS is in maintenance. This is a legitimate state, not a failure to be filled with activity. It is not a waiting period tied to HTC: a meaningful development question may be reconsidered whenever the owner chooses.

| Permitted | Not authorized |
|---|---|
| HTC-A observation and the HTC-B comparison, as approved | New strategy development or premise studies |
| Evidence preservation | Parameter optimization |
| Documentation upkeep | Historical evaluations or backtests |
| Reviewing existing findings | Reserved-data access |
| Recording material implementation limits | Live capital or automated execution |

**Four different activities, kept apart**

| Activity | Example | Authorization |
|---|---|---|
| 1. Maintenance and preserving evidence | Records, HTC-A observation as approved | Standing |
| 2. Identifying material limitations | "The owner's reading has never been tested as written" (L-1) | Standing. Records only; no testing |
| 3. Considering genuinely new evidence | A documented error; new recorded decisions; a missing source supplied | Reading and assessing it: standing. A written proposal: when the owner asks |
| 4. Strategy development | Counting, measuring, specifying, testing | **Separate owner authorization at each step** (§18) |

Activities 1 to 3 never turn into 4 by themselves.

**A warning from our own record.** On 2026-12-20 the project review advised: if the pullback premise fails its gate, stop strategy development. It proved infeasible, and six more evaluations followed under later owner directives (Candidate B, P-MR3, IM, HTCX, ERC, SR). None met the objectives. The lesson is to be selective about which question comes next, not that no question is left.

### Priority 3: the owner's definition

**Authorized on 2026-12-27 as an assessment only,** once this document is frozen and committed. Any direction it proposes needs separate approval. Defined by the owner on 2026-12-27, word for word:

> After the consolidated governing methodology has been approved, determine whether any material unresolved trading opportunity or implementation problem remains that could meaningfully advance the original ASPS objective.
>
> This assessment must incorporate all five perspectives: profitable trader, trading mentor, strategy architect, quantitative researcher and independent critical auditor.
>
> Any potential direction must satisfy the governing development decision framework, including:
>
> * The specific market behavior or trading problem inadequately represented.
> * Why a competent trader would consider it meaningful.
> * Its hypothesized source of economic advantage.
> * How it differs materially from previous unsuccessful implementations.
> * Supporting and contradictory evidence.
> * Practical and manual reproducibility.
> * How the advantage would be measured.
> * Bounded scope and termination conditions.
> * Its contribution to the original ASPS objective.
>
> Priority 3 is a decision-making assessment, not authorization for strategy development, premise studies, historical testing or optimization.
>
> If no credible direction satisfies the governing requirements, maintenance is an acceptable outcome. However, this conclusion must follow the assessment rather than be predetermined.

These nine points match the nine questions in §18.

**Roadmap**

| When | What |
|---|---|
| Now | Priority 3 assessment, as defined above |
| Before 2027-01-04 | Owner decides where the HTC observation runs |
| From 2027-01-04 | HTC-A observation with the HTC-B comparison, after 17:00 New York time (14:00 on early closes) |
| At 30 closed trades | Owner review, under the approved framework |
| Any time | A proposal under §18's entry rules, if the owner asks |

**Upkeep:** changes go through §21. Evidence entries are added, not rewritten. A corrected figure keeps the old one beside it, with the reason.

## 21. Owner approvals and change log

**Approval status: approved, 2026-12-27.** Full detail is in [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).

| Owner decision, 2026-12-27 | Result |
|---|---|
| A-1a Governing document | **Approved** |
| A-1b to A-1e Maintenance, decision framework, reserved data, implementations against concepts | **Approved** (framework with qualifications, §18) |
| A-2 Structural Recovery closed as standalone | **Approved.** Frozen classes and evidence kept |
| A-5 HTC-A's label | **Approved** |
| A-6a, b, c Objective hierarchy, drawdown, win rate | **Approved,** with HTC's win-rate decision *not* made universal (§1) |
| A-7 Checks for future evaluations | **Approved,** without a universal confidence-bound gate (§19) |
| A-8 Registry corrections | **Approved and applied** |
| A-9 Old records | **Approved and applied** |
| A-10 Outline | **Reconciled** |
| A-11, A-12, A-13 HTC observation | **Approved** with clarifications (§14) |
| Priority 3 | **Authorized as a bounded assessment only.** No testing, data or implementation |

**With this approval, this document:**
- is the governing methodology, under the authority order in §0;
- carries forward the objectives in `GOVERNING_OBJECTIVES.md` unchanged; that file stays as the historical record;
- sets the reading of older documents: phrases such as "abandon" or "retire permanently" in the December reviews apply to implementations, not concepts;
- brings the [A-9 notes](A9_NOTES_PENDING_FINAL_APPROVAL.md) into effect.

**It does not** change any frozen contract, classification, result, checksum or observation protocol.

**Rule for changes.** Every material change records its date, the owner's decision, what changed and why. No silent revisions.

| Rev. | Date | Change | Reason | Owner decision |
|---|---|---|---|---|
| 1 | 2026-12-27 | First complete draft | Owner's consolidation directive | None. Superseded |
| 2 | 2026-12-27 | 9 material and 16 minor findings corrected, then 1 and 7 more | Independent audit | None. Superseded |
| 3 | 2026-12-27 | Minimum definitions separated from strategy building; trader's case first; maintenance not tied to HTC's timetable; Lab 1 records found | Owner's second directive and the [final re-audit](FINAL_REAUDIT.md) | A-2 approved; A-1 deferred. Superseded |
| 3a | 2026-12-27 | Priority 3 definition added; recording time called an unverified precaution | Owner's review | Not separately approved. Superseded |
| 4 | 2026-12-27 | Owner's decisions A-1 to A-13 entered. Outline requirements added: seven evidence entries (E-42 to E-48), five limitations (L-11 to L-15), three open questions (Q-10 to Q-12), risk rules 10 and 11, the project-standing table and Protocol S | Owner's final review and conditional approval directive | **A-1a conditional.** Not reviewed by the earlier audits; the changed sections were checked by the author |
| 5 | 2026-12-27 | Final approval entered. "Falling short of objectives" separated from "unprofitable" (§1). No other rule changed | Owner's final governance approval | **A-1a approved.** Frozen by checksum |
