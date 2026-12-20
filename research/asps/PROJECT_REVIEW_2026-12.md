# Independent review of the trading-strategy project, through December 2026

**Date:** 2026-12-20.

**Scope.** This review covers the whole project: the first repository (Lab 1); Labs 2–6; Strategies V1–V4; the ASPS cycles (capped entry, H1, H2, ASRM, Strategy A, MPO, APv1, revised breakout, SSS); B1 V2–V4, D5, N and T; Protocols R and S; the data expansion; HTC and HTC2; DSC, FBR and HCR; and the consolidated evaluation of the six strongest candidates through 2026-12-18.

**Sources:** existing records only:
- `LESSONS.md`
- `docs/RESEARCH_FINDINGS_AUDIT.md`
- `docs/research_ledger.md`
- `research/asps/STRATEGIC_REASSESSMENT.md`
- `REMAINING_DIRECTIONS_*.md`
- the HTC, HTC2, DSC, FBR, HCR and B1 reports
- `consolidated/CONSOLIDATED_RESULTS.md`

**Boundaries.** No new backtest, sweep, implementation, data access or purchase was made for this review. HTC-A and the corrected execution foundation are untouched.

---

## 0. Bottom line

1. **Progress toward the objective is real but narrow.**
   - We have one strategy family with evidence that survives realistic execution, costs, a matched random-entry control and an out-of-sample period. It is HTC: daily trend, correction, 30m renewed control, structural stop and a runner.
   - It meets the expectancy, profit-factor and drawdown objectives over 2016–2026. It meets the win-rate objective only at the 50% floor. It trades about 6–7 times a year, and it lost slightly in its 9 trades in 2025–2026.
   - Everything else built over roughly 600 counted tests is closed, and the reasons are well understood.
2. **The root cause of most failures was not entries, stops or management.**
   - Most designs had no directional premise at the scale they traded. On SPY/QQQ, intraday price structure, areas, trendlines and EMAs carry less information than one round-trip cost.
   - Our main process error was to build mechanics before establishing a premise, and then to keep refining mechanics. We identified this in Lab 1 (`LESSONS.md` §3, "event study first") and again on 2026-12-19, and repeated it in the three cycles that followed.
3. **The 65–75% win-rate objective is in tension with everything that has worked.**
   - No tested premise tilts the stop-versus-target race. Every high win rate we produced came from the payoff shape (early targets), from drift or from defective fills.
   - The one profitable family wins 50% of the time and earns from letting winners run.
   - A 65–75% win rate needs a different kind of premise: one whose natural outcome is frequent small wins. It cannot be made by management.
4. **Recommended direction:**
   - Keep HTC-A exactly as it is, in its prospective observation, as the core.
   - Run **one** premise-first test of a daily-scale, trend-filtered short-term pullback-reversion premise on SPY/QQQ. This is the one well-documented market behaviour that matches the win-rate objective, works at the scale where costs are negligible, and covers the market conditions where HTC goes quiet.
   - If the premise fails its gate, stop strategy development and let prospective HTC-A observation decide the project.
   - Details and self-challenge are in §§5–8.

---

## 1. What the accumulated work shows

### 1.1 Successfully established (high confidence, consistent across labs and periods)

| Finding | Evidence | Consistent across market conditions? |
|---|---|---|
| **Intraday price structure, areas, trendlines and EMA states on SPY/QQQ have no edge larger than costs.** | Lab 1 (440 tests), Labs 2–5, Lab 6 (ΔIC ≤ 0.009 at 60m, session close and 5 sessions), Strategy A, MPO, APv1, SSS (815 trades, −0.129R), B1 lines, FBR (gross negative in every period), HCR (forward excess within ±0.02 ATR_d vs 59,740 controls) | Yes: 2016–2021 and 2022–2024, both instruments |
| **Shorts on SPY/QQQ lose.** | −0.18 to −0.37R in Labs 2–4, V1 and B1 F1/F2. FBR bear side negative. HCR bear side no advantage. | Yes |
| **Long-side profit is mostly drift and overnight.** | Random long entries earned +0.09 to +0.12R (Lab 4). In the consolidated evaluation, V3 and B1 lose intraday and earn only overnight (B1 R3 overnight +50.2R, intraday −19.2R). HTC V30 overnight +0.20R vs intraday +0.01R per trade. | Yes |
| **Execution realism decides results.** | V2_6/V3_D/B1 historical +89.7R became −20.1R under the corrected contract. V3_D's 2016–2021 edge fell from +0.152R to −0.077R per trade once latency, slippage and capped gap fills were applied. Cancelled IOC orders carried the historical edge. | Yes |
| **High win rates came from payoff shape, not prediction.** | V3_D historical 63% and B1 T 69% came from early targets and gap fills. At symmetric ±1 ATR the race is about 50/50 from every trigger. HTC's prior-high T1 race was 41.9%, against a geometric baseline of 41%. | Yes |
| **Costs scale with stop size.** | Intraday stops of about 1–1.5 ATR15 put costs at 5–10% of R, and cost shares of gross reached 36–170% (B1, V3 corrected). HTC's daily-scale stops put costs at 1.6–2.3% of gross. | Yes |
| **The corrected execution foundation is sound.** | Identity checks reproduce every frozen ledger trade for trade. Causality, prefix-invariance and perturbation tests pass throughout. | n/a (infrastructure) |

### 1.2 What showed genuine predictive or trading value

Only one thing survives every test we have: **HTC's trend-continuation profile on SPY/QQQ at daily scale.**

- **Development 2016–2021:** +0.65R per trade against a matched random-entry control with the same management (+0.11R), an excess of +0.56R.
- **Reference 2022–2024:** +0.88R, PF 2.72. This period was not used in design.
- **Robustness:** it survives a one-minute entry latency (−0.04R) and costs (2% of gross), and stays positive without its top 5 trades over 2016–2026 (+21.6R).

Two further findings are weaker but real:

- **Daily trend context.** It is a necessary condition for long exposure, not a sufficient one. HTC's daily filter and drift account for part of HTC's result, as the drift-adjusted figure below shows.
- **Letting winners run.** HTC's value is entirely in the runner. A full exit at T1 would have earned about 0.01R; the runner averaged +1.17R when T1 was reached. Every early-target design (V3 M_B, B1 TP1) converted trend into a high win rate and low expectancy.

### 1.3 Promising, then failed under realistic execution

| Candidate | Looked like | Under realistic execution |
|---|---|---|
| V2_6 / V3_D / V3_E | +0.15 to +0.31R, 55–63% win, PF up to 1.79 | Corrected: −0.02R over 2016–2026. The 2016–2021 edge was an execution artifact. |
| B1 breakout line (V2, V3, N, C1, V4, D5) | +89.7R historical setup book | −20.1R on the corrected contract. Capped versions about +0.03 to +0.10R. D5 −21R. |
| Breakout retest | +47.3R historical | +44.0R of it was overnight. Negative under corrected and capped execution. |
| B1 T (transition subset) | 69% win, +0.46R, PF 2.29 (2016–2021) | 2022–2024 +0.24R. 2025–2026 −0.34R with a 27% win rate. The subset was selected after the fact. |

### 1.4 What consistently failed, and why

| Family | Why |
|---|---|
| Level, area and zone touches, rejections and fades (H1, H2, ASRM, MPO, Lab 5) | No directional information at the level. 60% of detected zones are single-price lines. Levels are not barriers: HCR found they are crossed 71% of the time once reached, against 66% for placebo levels. |
| Trendline bounces | −0.15 to 0 against random entries |
| BOS, CHoCH and SSS structure breaks | Structure labels lag price. BOS −0.49 ATR. SSS lost in 0 of 6 years positive. |
| Intraday pullback continuation (V1-A, Family B, Strategy A, B1 Setup B, HCR) | No follow-through. In HCR, 23% of setups reached 1R before the stop, against 19% for controls. |
| Intraday derivatives of a daily premise (DSC, HCR) | Daily-scale targets do not fit inside an intraday session. Feasibility collapsed: DSC had 6 setups; HCR failed on room in 498 of 557 triggers. |
| Failed-breakout reversal (FBR) | No directional advantage vs random entries. Gross negative in every period. |
| Feature mining (Lab 6) | ΔIC ≈ 0 |
| Fitting rules to the owner's replay decisions (Lab 5) | Agreement below the always-wait baseline |
| Parameter tuning (Lab 1) | Overfit even on random-walk data |

### 1.5 Findings that contradicted original assumptions

1. *"Structure, significant areas and EMAs identify where price will go."* They describe where price has been. At tradable horizons their incremental information is about zero.
2. *"Better entry timing will fix the results."* Earlier entries (E5, A1, D5) and later confirmations both failed. Late entries were descriptively late but not harmful: the nearest-fill tercile was worst.
3. *"A higher win rate can be engineered with partial targets and breakeven stops."* It can, but expectancy falls by more. Breakeven and trailing variants cost −10 to −56R.
4. *"More confirmation means better trades."* Conjunctive confirmations shrank samples until seven designs were untestable (H1 1 setup, ASRM 8, H2 16, Protocol S 31, DSC 6, HCR 26/20, HTC 1h 104) without improving quality where they were testable.
5. *"Sector ETFs add independent opportunities."* They added correlated exposure (mean ρ 0.75, effective number of instruments 1.3–1.6) and lost value in HTC V30. Five of eight sector ETFs were at or below +0.11R, and XLF's costs alone were 0.15R a trade.
6. *"Owner-scale swing trading can be codified from replay decisions."* Not demonstrated.

### 1.6 Strengths overlooked or discarded too early

- **The matched-control discipline.** Lab 1 already used it ("event study first", random-entry benchmarks). It was dropped during the V2–V4 and B1 build-out, when management variants were compared only with each other. It returned with HTC, and HTC is the one result we trust.
- **HTC management B (full position, runner only).** It was set aside by the win-rate selection rule even though it had higher expectancy in every period where HTC was positive. It shares HTC-A's entries, so it can be observed prospectively at no cost.
- **The intraday-momentum premise** (return from the prior close to 10:00 predicting the last half-hour). This is a documented flow anomaly. It was recommended and then superseded by DSC, which turned out infeasible, so it was never tested. It is the only untested intraday premise with external support.
- **The daily scale itself.** The 2026-12-19 reassessment concluded that every failure mechanism found was intraday-scale. The next three cycles (DSC, FBR, HCR) were nevertheless intraday.

### 1.7 Mistakes repeated after we had identified them

| Mistake | First identified | Repeated in |
|---|---|---|
| Building entries, stops and management before establishing a premise | Lab 1 (`LESSONS.md` §3); reassessment §6 (2026-12-19) | B1 V4 revisions 1–4, D5, DSC, FBR, HCR (HCR's premise diagnostic came after the full build) |
| Stacking conjunctive conditions until the sample vanishes | H1/ASRM (2026-12-10) | Protocol S, HTC 1h, DSC, HCR |
| Returning to intraday scale after concluding that intraday costs and noise dominate | Lab 1; reassessment (2026-12-19) | DSC, FBR, HCR (2026-12-20) |
| Treating payoff-shape win rates as evidence | Reassessment §1 | V3/B1 objectives tables, the B1 T case |
| Post-hoc subsetting | Transition cohort flagged as after-the-fact | HTC2's restriction to SPY/QQQ was chosen after V30's per-instrument results showed QQQ +1.02R and SPY +0.36R. The 2022–2024 confirmation mitigates this, but does not remove it. |
| Long specification and audit loops on a weak base | — | B1 V4 (4 revisions, then +0.063R per trade); SSS (H0–H3 infrastructure, 8-hour runs, then −0.129R) |
| Spending holdouts one candidate at a time | — | The 2020–2026 TEST period of Lab 1 and the 2025–2026 holdout are now spent on SPY/QQQ. Unseen data left: prospective sessions after 2026-12-18; sealed TLT and XLE; the sector ETFs 2022–2024. |

**My own share.** I wrote or recommended:
- DSC (intraday premise recommendation R2);
- the FBR and HCR specifications;
- the B1 V4 revisions.

Each time I documented that intraday mechanisms were the failure mode, and each time I supplied a further intraday design when asked, instead of arguing firmly against it. The governance I built (freezes, checksums, identity checks) was valuable, but its cost was out of proportion to the strength of the hypotheses it protected. The V3 execution defects should have been audited before B1 was built on top of V3, not months later.

---

## 2. Root causes and symptoms

| Candidate cause | Verdict | Root cause or symptom |
|---|---|---|
| **Weak underlying premises** | **Yes. The primary cause.** Intraday structure, area and EMA premises have no measurable directional content on SPY/QQQ (Lab 6, Lab 5, HCR, FBR). | Root |
| **An ineffective development process** | **Yes. The second root cause.** Mechanics came before the premise, there was no matched control during the V2–B1 build-out, revision loops ran long, and intraday work kept returning. | Root |
| Incorrect interpretation of market behaviour | Yes: levels treated as barriers, structure labels treated as forecasts, retest and overnight profit read as setup skill | Root (feeds the weak premises) |
| Execution or implementation defects | Yes, for V2/V3/B1 historical results. These defects created false leads that consumed months. | Root of the false leads; now fixed |
| Overreliance on particular technical concepts | Yes. Every design required structure, areas and EMAs because they were preferred components, not because evidence supported them. | Root |
| Missing information or sources of advantage | Likely. Price-only information on SPY/QQQ is close to exhausted at intraday horizons. No volatility, breadth, calendar or positioning information was ever tested. | Gap, see §8 |
| Excessive restrictions and redundant parameters | Yes. They caused the infeasibility outcomes and the B1 EMA stack. | Symptom of no premise (filters were added to find an edge) |
| Poor entry timing or confirmation | No. Earlier and later entries both failed. | Symptom |
| Inappropriate stops or targets | Partly. Intraday stops sat inside noise, and early targets manufactured win rates. Fixing them never created an edge. | Symptom |
| Ineffective trade management | No. Management redistributes an edge; it cannot create one. FBR winners captured about 95% of MFE. | Symptom |
| Insufficient adaptation to market conditions | Partly. Results flip between regimes (V3 2016–2017 vs 2022–2024; everything negative in 2025–2026). But adaptation layers (APv1, SSS pathways) failed, because there was nothing to adapt. | Symptom |

### How to apply the lessons

1. **No rule before a premise.**
   - Every new idea first passes a forward-return test against matched controls, net of drift, at the intended scale, with criteria fixed in advance.
   - Only then is an entry, stop or target written.
2. **Scale first.** Choose the horizon where expected moves are at least 20 times round-trip costs. On SPY/QQQ that means daily decisions and multi-session holds.
3. **Use a matched control in every evaluation**, with the same management, instrument-year and time of day. Report excess over control and over drift, not only absolute R.
4. **Keep definitions to three conditions or fewer.** Count opportunities before anything else; a definition that cannot produce at least 15 events a year per instrument is rejected without loosening.
5. **The win rate must come from the premise, not from the exits.** Never add an early target or breakeven rule to reach a win-rate target.
6. **One premise, one test, one decision.** No revision loops: a failed premise is closed, not refined.
7. **Protect the remaining unseen data.** New premises are confirmed prospectively, or on the sector 2022–2024 reserve, not on SPY/QQQ periods that have already been viewed.

---

## 3. Reassessing the strongest findings

### 3.1 Why HTC was stronger than everything else

| Property | Effect |
|---|---|
| **Daily-scale decisions with structural stops** (correction low − 0.1 ATR_d) | Costs are about 2% of gross, against 16–170% elsewhere. The stop sits outside intraday noise. |
| **Trend persistence captured by a runner** | All the value comes from the runner beyond the prior high. The T1 race itself is geometry (42% vs 41% baseline). |
| **The daily-uptrend filter** | It concentrates exposure in rising markets. Part of this is beta: drift-adjusted expectancy is +0.09R (A) and +0.35R (B) over 2016–2026, against +0.56R (A) excess over the matched control in development. The two measures disagree, because hold length is endogenous. The honest reading is that HTC's edge over simply being long lies between those figures. |
| **Instrument choice** | QQQ carries most of the profit (+33.7R of +45.4R for HTC-A over 2016–2026). The SPY+QQQ focus was chosen after V30 showed QQQ strongest. |
| **Few rules** | Daily structure, correction, a 30m close above the lower high, a stop, a partial exit and a runner. It is reproducible by hand. |

### 3.2 Why HTC underperformed in 2025–2026

- **Sample size.** 9 trades: −0.55R (A), −1.47R (B). This is about 1.2–1.4 standard errors from the 2016–2024 mean. It does not establish a breakdown.
- **Regime.** 2025 had a sharp spring sell-off followed by a smooth, shallow-pullback rally, and 2026 was calmer. HTC needs a ≥ 1 ATR_d correction and room to the prior high:
  - 39 recognised signals failed the room rule;
  - frequency fell to 4.6 a year;
  - two of the losses were entries ahead of the spring sell-off (stopped next day);
  - one was a stop gap (−1.82R).
- **Losers failed immediately** (low MFE). This is consistent with HTC having no entry-precision edge: its edge is the runner when the trend resumes.

**Conclusion.** HTC is a trend-persistence harvester that is idle in smooth low-pullback trends and exposed at regime turns. Its 2025–2026 result is what that profile predicts in such a market, not evidence that the profile is broken.

### 3.3 Can HTC's strengths inform new work without recreating it on lower timeframes?

Yes, as **principles**, not components:
- daily decisions;
- stops at structural invalidation that keep costs under 5% of R;
- a payoff shape matched to the premise;
- matched-control evaluation;
- few rules.

The **component** route has been tested and failed. DSC and HCR moved HTC's daily context onto intraday entries, and the room and stop geometry collapsed.

The complementary gap HTC leaves is **shallow pullbacks inside strong uptrends**: the regime of 2025–2026 and of much of 2017, 2019, 2021 and 2023–2024. A premise that trades exactly those conditions would add frequency and coverage without duplicating HTC.

### 3.4 Retain, improve, combine or abandon

| Component | Decision | Why |
|---|---|---|
| Corrected execution foundation, replay engine, causality and reserved-session safeguards, setup and portfolio books | **Retain** | Proven correct; prevents false leads |
| Matched-control and drift-excess evaluation | **Retain, make mandatory** | It separated HTC from everything else |
| HTC-A rules and prospective observation | **Retain unchanged** | Strongest evidence |
| HTC-B management | **Observe alongside A**, no development | Higher expectancy, same entries, zero cost |
| Daily trend context (HTC D1 or an equivalent simple filter) | **Retain as a context filter** | The only context with consistent value; long exposure only in uptrends |
| Daily structural stops | **Retain** | Cost and noise robustness |
| Runner or let-winners-run management | **Retain for trend premises only** | HTC's value source; harmful for mean-reversion premises |
| Significant areas, trendlines, intraday structure labels, EMA gate stacks | **Abandon as signals**; at most descriptive | No incremental information (Lab 6, playbook review AUC 0.49–0.55) |
| Early partial targets, breakeven and trailing stops | **Abandon** | They manufacture win rate at the cost of expectancy |
| Short side on SPY/QQQ | **Abandon.** Bearish handling = stand aside. | Negative everywhere |
| Intraday price-action entries | **Abandon** | Edge < cost, tested exhaustively |
| Sector ETFs for HTC | **Abandon for now** | Correlated, cost-heavy, negative in V30 |
| Combining components into one setup | **Do not** | Every multi-component build (APv1, SSS, B1 V4) underperformed its simplest parent. Combine only independently validated books at portfolio level. |

---

## 4. Assessment against the objectives

| Objective | Status | Comment |
|---|---|---|
| Win rate 65–75% (preferred) | **Not met by any surviving candidate** | Unreachable through management (§1.5). It needs a premise with frequent small wins. |
| Win rate ≥ 50% (conditional) | HTC-A at the floor (50.0%) | HTC-B 44% |
| Stressed expectancy ≥ +0.30R | **Met by HTC** (+0.63R A, +0.88R B, 2016–2026) | Negative in 2025–2026 on 9 trades |
| PF ≥ 1.75 (pref. 2.0) | **Met by HTC** (2.18 / 2.52) | |
| Max DD ≤ 15R | **Met by HTC** (7.7R / 8.2R) | Still underwater since July 2024 |
| Consistency across conditions | Partly | HTC was positive in 8 of 11 years, but idle and slightly negative in smooth or low-pullback regimes |
| Practical frequency | **Not met** | 6.6 trades a year |
| Bullish and bearish | **Bearish not supported by evidence** on SPY/QQQ | Recommend standing aside as the bearish response |
| Intraday and swing | **Swing only** | Intraday has no supported premise except the untested intraday momentum (§5, D4) |
| Realistic execution and costs | **Met by HTC** | |
| Manually reproducible, automatable | **HTC yes** | |

**Overall.** One objective profile (expectancy, PF, DD, execution) is met by one candidate in historical data, at low frequency and with a 50% win rate. The win-rate preference, frequency, bearish capability and intraday capability are not met. The evidence suggests they will not all be met by one SPY/QQQ price-based strategy.

**A decision is needed on which objectives govern** (§7, step 0). My recommendation:
- Treat expectancy, PF, drawdown, consistency and realistic execution as **binding**.
- Treat the 65–75% win rate as **preferred, satisfiable only by premise**.
- Achieve frequency and condition coverage by adding **independent, separately validated books**, not by loosening one strategy.
- Treat bearish trading and intraday trading as **optional, where supported**. Currently they are not supported.

---

## 5. Candidate development directions, ranked

Ranking criteria: supporting evidence, practicality, and likelihood of advancing the binding objectives.

### D1. Keep HTC-A (and HTC-B as a paired observation) in prospective observation, unchanged. **(Continue; not development.)**

- **Evidence:** the strongest in the project (§1.2).
- **Contradictory evidence:**
  - 2025–2026 slightly negative (9 trades);
  - QQQ concentration;
  - post-hoc instrument selection;
  - drift share uncertain.
- **Previous attempts:** HTC v1 (1h, infeasible); V30 on 10 instruments (+0.136R, unsuccessful); HTC2 (PROMISING, confirmed 2022–2024).
- **Risks:** about 6 trades a year means about 3–4 years to accumulate 20–30 prospective trades. The observation decides slowly.
- **Advances objectives:** it is the only candidate meeting expectancy, PF and DD. It costs nothing to continue.

### D2. Premise-first test of a daily trend-filtered short-term pullback-reversion premise (P-MR) on SPY/QQQ. **(Recommended new work.)**

**Premise in one sentence:** in a daily uptrend, after a short, shallow pullback measured in closing prices over 2–5 sessions, SPY/QQQ returns over the next 1–5 sessions exceed matched uptrend days by more than costs, with a majority of positive outcomes.

**Supporting evidence:**
- *External:* short-term reversal in broad US equity indexes within established uptrends is one of the most widely documented price behaviours. Examples are practitioner rules on daily oscillator extremes above a long moving average, and the academic literature on short-term return reversal. Its characteristic outcome is a high frequency of small gains, which is the shape the win-rate objective needs.
- *Internal:*
  - multi-session long holding in SPY/QQQ is where all of our long profit accrued (overnight and drift);
  - HTC's 2025–2026 idleness shows the shallow-pullback regime is under-served by our only working strategy;
  - at daily scale our cost problem disappears (cost share about 2%, as in HTC).

**Contradictory evidence:**
- HTC's T1 race showed no tilt from trend structure and correction depth to the prior high. That race was large-scale, though, and P-MR targets a small bounce.
- Lab 5 Ledger B (5-session outcomes at areas): −0.10 to −0.37R. Those were area and structure events, not return extremes.
- HCR found no intraday correction-recovery advantage (intraday scale).
- Lab 6's 5-session trailing-return baseline had an IC of 0.049, but its direction (momentum or reversal) is not recorded in an accessible form. This is a gap (§8).
- Published effects may have decayed since publication.

**Previous related attempts:**
- Protocol S tested a deep, structured daily pullback (≥ 1.5 ATR_d to a significant area plus an intraday trigger plus EMA and structure conditions). It was INFEASIBLE at 31 events because of conjunctive conditions, and no return was ever measured.
- No return-extreme (statistical) pullback premise has been tested at daily scale. This is not "untried for its own sake": it is the daily-scale counterpart of the premise class the evidence says we tested only at the wrong scale.

**Risks:**
1. **It may be beta in disguise.** Buying dips in a rising market earns drift; the gate must require excess over matched uptrend days, not absolute return.
2. **Negative skew.** Mean-reversion losses cluster in regime breaks (February–March 2020, 2022, spring 2025). The R definition and stop must be fixed before any outcome, and the expectancy objective (+0.30R) may then be hard to reach. A 70% win rate with an average win/loss ratio around 0.8 gives PF about 1.9 but expectancy that depends entirely on where the stop sits.
3. **Small history.** 2016–2026 contains only a few regime breaks. There is no pre-2016 SPY/QQQ data from our provider.

**Advances objectives:**
- It is the only direction with a plausible route to a 65–75% win rate through the premise itself.
- It raises frequency (expected several events per instrument a year, to be counted first).
- It covers HTC's blind regime.
- It is manual (one decision at the daily close).
- It is low-correlation with HTC by construction: shallow vs deep pullbacks.

### D3. Portfolio of HTC-A plus D2, if D2 passes.

- **Evidence:** this is portfolio construction from independently validated books, not rule stacking. Risk at entry is defined per book.
- **Contradictory evidence:** none yet; it depends on D2.
- **Risks:**
  - both books are long-only SPY/QQQ, so they can lose together in sharp declines;
  - the combined drawdown must be measured, not assumed.
- **Advances objectives:** frequency, consistency across conditions, smoother equity.

### D4. Intraday momentum into the close (first half-hour → last half-hour). **(Only if intraday capability is non-negotiable.)**

- **Evidence:** documented in the literature for SPY. Mechanical, with one decision a day. It is the only intraday premise with external support, and it was never tested here.
- **Contradictory evidence:**
  - every intraday price-based premise failed after costs;
  - the expected effect is a few basis points with a win rate around 52–55%, so it cannot meet the win-rate preference;
  - the effect is reported to be concentrated in high-volatility days.
- **Risks:** the cost share is likely high relative to the edge (SPY's last half-hour move is small).
- **Advances objectives:** intraday capability and frequency only, not the win-rate objective.

### D5. New information sources: volatility regime, breadth, macro calendar.

- **Evidence:** price-only information on SPY/QQQ is close to exhausted (Lab 6). Regime information plausibly conditions both HTC and P-MR.
- **Contradictory evidence:** none tested. Regime filters added after the fact are the overfitting route we must avoid.
- **Practicality:**
  - volatility-index data is not available from our free provider (gap);
  - ETF proxies may be;
  - an FOMC and CPI calendar was missing in Lab 1.
- **Recommendation:** not a first step. Use only as a single, pre-declared regime condition once a premise has passed.

### Not recommended

| Direction | Why not |
|---|---|
| More intraday structure, area, EMA or trendline variants; lower-timeframe HTC | Tested exhaustively; failure mechanism understood |
| Shorts on SPY/QQQ | Negative everywhere |
| Further B1, V3 or HTC rule refinement | Optimisation on viewed data; breaks the frozen evidence |
| HTC on sector ETFs or more equity ETFs | Correlated exposure; lost value in V30 |
| Options strategies for win rate | Different instrument, no data, and a different risk profile (premium selling hides tail risk). A legitimate later topic, not a fix. |
| Machine-learning feature mining | Lab 6 found nothing; high overfitting risk |
| Codifying the owner's discretionary replay | Agreement below the always-wait baseline |

---

## 6. Preferred next direction: D1 + D2

**Run HTC-A observation unchanged (D1), and one premise-first gate for P-MR (D2).**

Why this is better than the alternatives:

1. **It works at the only scale where our cost and noise problems disappear.** That is the single most robust lesson of the project.
2. **It is the only route to the preferred win rate that does not rely on payoff engineering.** If the premise is real, the win rate comes with it. If it is not, we learn that in one event study, before writing any rule.
3. **It complements, rather than recreates, HTC.** It covers the regime HTC missed in 2025–2026, adds frequency, and keeps HTC frozen.
4. **It is cheap and decisive.** One event study on data we already hold, with frozen pass/fail criteria and a kill rule. It is not a lab or a cycle.
5. **It respects the remaining unseen data.** Development on 2016–2021, confirmation once on 2022–2026 (viewed before, but never for this premise), and true validation prospectively, alongside HTC-A.

### Challenging this recommendation

- *"Recommended because it is untried?"* No. The behaviour is externally documented. It is the daily-scale counterpart of a premise class we tested only at the scale our own evidence rejects. Its outcome shape is the one the objectives ask for, and it addresses a measured blind spot of the one working strategy.
- *"Isn't buying dips in a bull market just drift?"* It may be. The gate is excess over matched uptrend days, and it fails if the excess is not at least twice costs with a confidence interval above zero.
- *"Will it meet +0.30R?"* Unknown. It depends on stop placement relative to the typical bounce. This is why the gate measures the return distribution (bounce size, adverse excursion before the bounce) before any stop is chosen. If the bounce cannot carry a stop wide enough to survive noise, the premise fails the +0.30R objective and we stop there.
- *"Doesn't 2016–2026 overstate it?"* Possibly: it is a strong bull period with few crashes. The gate must report 2018-Q4, 2020-Q1, 2022 and spring 2025 separately, and a premise that loses badly in all four fails.
- *"Could the same effort go to D4?"* D4 cannot meet the win-rate objective and carries the intraday cost problem. It ranks lower.

---

## 7. Focused implementation plan

### Step 0. Owner decisions, before any work (no computation)

1. Objective hierarchy, as proposed in §4: binding vs preferred vs optional.
2. Bearish response = stand aside (no shorts on SPY/QQQ), unless new evidence appears.
3. Swing (daily decisions) as the primary horizon; intraday optional (D4 only if required).
4. **Stopping rule.** If P-MR fails its gate, strategy development stops. The project then rests on HTC-A's prospective observation, and its results decide whether to proceed to live paper or small-size trading.
5. Data governance for P-MR: development 2016–2021 SPY/QQQ; one confirmation on 2022–2026 SPY/QQQ; the sector-ETF 2022–2024 reserve only if the owner wants a cross-instrument check; prospective validation from 2027 alongside HTC-A.

### Step 1. Premise specification (one page, frozen before any count)

- **Event:** at most three conditions:
  - daily uptrend (one definition, e.g. HTC's D1 or close above a long moving average, chosen in advance);
  - a short pullback measured on closes (one definition, at most two pre-declared alternatives, counted as tests);
  - decision at the daily close.
- **Outcomes:**
  - forward returns at 1, 2, 3 and 5 sessions in daily ATR;
  - share positive;
  - maximum adverse excursion before the first positive close;
  - overnight vs intraday components.
- **Controls:** matched uptrend days (same instrument-year, same trend state), plus unconditional drift. Excess reported with a month-block bootstrap.
- **Gate (frozen):**
  - excess at the primary horizon ≥ 2× round-trip cost with q05 > 0;
  - positive in at least 4 of 6 development years and both instruments;
  - share positive ≥ 60% (the win-rate premise);
  - at least 15 events a year per instrument;
  - stress-episode report.
- **Feasibility count first.** If fewer than 15 events a year, stop without loosening.

### Step 2. Single event-study run on 2016–2021

Use the existing data, the existing drift and control machinery (`b1t_eval.drift`, the HCR diagnostic control generator) and causality tests. No rules, stops or targets.

**Decision:** PASS → step 3. FAIL → close P-MR; stopping rule applies.

### Step 3. Simplest executable rule set (only after PASS)

- Entry at the next open, or a market-on-close order at the decision close (pick one in advance).
- One stop, from the measured adverse-excursion distribution (fixed once, not tuned).
- One exit: the first close above a short reference, or the horizon, whichever comes first.
- No partial targets, breakeven or trail.
- Evaluate once on 2016–2021 under the corrected execution foundation with a matched control.
- Confirm once on 2022–2026.
- Then build the HTC-A + P-MR portfolio book.

### Step 4. Prospective observation from 2027

Run P-MR alongside HTC-A, with the same observation protocol and no rule changes. A decision follows after a pre-declared number of trades.

### Budget and guard-rails

- **Size:** one premise, at most three pre-declared definitions, one rule set, two evaluations (development and confirmation).
- **No:** revision loops, extra filters after a result, or intraday variants.
- **Required reporting:** excess over control, drift, costs and stress episodes, with setup-level and portfolio-level books reported separately (owner requirement).

---

## 8. Evidence gaps (explicit)

1. **No SPY/QQQ history before 2016 from our provider.** Tail behaviour (2008, 2011, 2015) is unobserved, which matters most for P-MR's negative-skew risk.
2. **The direction of the Lab 6 trailing-return effect at 5 sessions** (IC 0.049) is not recorded in an accessible form. It is the closest existing evidence for or against P-MR and could be extracted from existing Lab 6 outputs without a new test.
3. **HTC's true excess over drift.** The control-based (+0.56R) and drift-adjusted (+0.09R) measures disagree. Only prospective data, or a matched control in the reference and recent periods, can resolve it.
4. **HTC's prospective sample.** About 6–7 trades a year, so 20–30 trades will take 3–4 years.
5. **Non-price information** (volatility index, breadth, macro calendar, options positioning) is untested and partly unavailable from the free provider.
6. **The owner's ability to execute daily-close decisions by hand** (market-on-close or next-open orders) has not been confirmed.
7. **Unseen data for new premises on SPY/QQQ is limited to prospective sessions.** Every historical SPY/QQQ period has now been viewed by at least one candidate.

---

## 9. Summary lists

**Stop doing:**
- building rules before a premise passes a matched-control gate;
- intraday price-action variants;
- shorts on SPY/QQQ;
- early-target win-rate engineering;
- revision loops on weak bases;
- conjunctive condition stacks;
- refining frozen candidates on viewed data;
- adding instruments for frequency.

**Continue doing:**
- the corrected execution foundation;
- freezing before outcomes;
- matched controls;
- setup and portfolio books;
- drift and overnight attribution;
- single-run evaluations;
- HTC-A prospective observation.

**Do differently:**
- premise first, at daily scale;
- at most three conditions;
- the win rate must come from the premise;
- combine only validated books, at portfolio level;
- a hard stopping rule;
- treat the remaining unseen data, mostly prospective, as the scarcest resource.
