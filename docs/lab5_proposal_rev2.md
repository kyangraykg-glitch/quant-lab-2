# Lab 5 Research Proposal, Revision 2: Market Structure and Price Action Discovery

Dec 7, 2026

## What changed from Revision 1

Revision 2 cuts the first test matrix to 6 hypothesis families and a finite budget of 84 inferential tests, moves the chart review of market structure to the very first stage, and makes every control, horizon and error-control step explicit. Nothing has been run, no holdout data was opened, no data was bought, no account was created and no earlier lab was modified. Revision 1 stays as written.

| # | Your requested revision | Where it is handled |
| --- | --- | --- |
| 1 | Start with H1, H2, H3, H4, H6, H8; record bull and bear separately | Initial test matrix |
| 2 | Chart verification of all seven structure definitions in Stage 1 | Stage 1 chart review; revised stages |
| 3 | You mark truncated charts and compare with the algorithm | Stage 1 chart review, with a worked example |
| 4 | Measure pivot and entry confirmation delays | Event definitions (confirmation lag and move before usable) |
| 5 | Fixed elapsed-time horizons instead of bar counts | Outcomes: primary horizon 60 minutes |
| 6 | Allow instrument-specific, asset-class, cross-asset and regime findings | Validation design: classifications |
| 7 | Separate predictive effect from economic value; no double-counted costs | Outcomes, with a worked example |
| 8 | Pre-register the control for each hypothesis; causal placebo levels | Pre-registered controls |
| 9 | Exact multiple-testing procedure, treatment of earlier tests, finite budget | Exact multiple-testing procedure |
| 10 | Power gate on economic effect size, with realistic dependence | Power gate |
| 11 | Separate the behavior-confirmation holdout from the strategy-validation holdout | Validation design: holdout layers |
| 12 | Keep developing the discretionary journal | Journal in parallel, plus two template files |

**Three points where I qualify the review**

- The 4h pivot lag is about 1.5 sessions, roughly 9 to 10.5 trading hours (4h bars run 4 and 2.5 hours), not 12. Stage 1 measures the real lags instead of relying on the nominal figures.
- Because structure definitions will now be chosen by chart agreement and not by outcomes, nothing is tuned on outcomes. That lets the pre-registered tests use all of 2016 to 2024 as one sample, with walk-forward reduced to a stability check. This raises power. It is my change, and I flag it for your approval below.
- H5 and H7 are deferred as you prioritized, but Lab 1's best lead (key-area sweeps) came from that family. I will keep it in the next batch.

**Decisions I still need from you** (each has a default, so silence means the default):

1. **Primary horizon: 60 minutes.** Secondary: 15, 30 and 180 minutes.
2. **Earlier tests.** Default: Lab 1 to 4 tests are not added to Lab 5's correction, because they tested different hypotheses; overlapping ideas are flagged and need prospective confirmation. Stricter alternative: add Lab 1's 22 Track R tests to the H4 family, which makes H4 harder to confirm.
3. **Error split:** 3.5% for pooled tests and 1.5% for single-instrument tests, within the 5% total.
4. **Walk-forward as stability check**, as described above.
5. **Chart review size:** 24 truncated charts and the pass thresholds in the chart review section.
6. **Prospective analysis date:** the rule in the validation section.

## Aim, success measures and the target framework

The aim is an original, understandable strategy based on price action, market structure and significant levels, built only from behaviors that the evidence supports. Lab 5 does not build that strategy. It tests the parts, so that Lab 6 can assemble only what survived.

Success is measured by six questions, not by profit:

1. Does the algorithm identify the market structure you recognize on a chart?
2. Which key levels actually matter?
3. When is a correction more likely to continue the trend, and when to reverse?
4. When does confirmation help, and when does it arrive too late?
5. Which market conditions should you avoid?
6. Can your chart reading be turned into consistent rules?

**Target framework, to be earned layer by layer.** None of these layers becomes a rule until evidence supports it.

| Layer | Question | Lab 5 hypotheses that feed it | Priority |
| --- | --- | --- | --- |
| 4H: context | Where is price within the larger structure? Major direction, protected structure, targets | H1, H3; targets later (H12) | 1 now; targets later |
| 1H: direction and key areas | Where is the next meaningful opportunity, and is there room? | H2, H4, H6; levels H5 later; room H12 later | 1 now |
| 15m: setup formation | How is price behaving at the key area? Correction, rejection, sweep, structural change | H8 now; sweeps H7 later; compression H9 later | 1 and 2 |
| 5m: execution | When is there enough evidence to enter? | Confirmation delay measured now (descriptive); entry timing H11 and H12 later | 3 |

Bullish and bearish results are recorded separately from the first run (separate recording starts now; the formal bull-versus-bear asymmetry test in H10 comes later).

## Initial test matrix and finite budget

**Scope.** Hypotheses H1, H2, H3, H4, H6 and H8. Instruments: SPY and QQQ as the primary group, with IWM and DIA as additional evidence only. Period: 2016-01-04 to 2024-12-31. Futures are feasibility work only until data is approved (see the futures section). Bullish and bearish versions are separate tests.

| Hypothesis | Events counted as separate tests | Pooled tests (SPY + QQQ) | Single-instrument tests (SPY, QQQ) |
| --- | --- | --- | --- |
| H1 Major vs internal structure | Upward breaks, downward breaks | 2 | 4 |
| H2 Significant swings | Resistance touches, support touches | 2 | 4 |
| H3 Protected highs and lows | Protected low touches, protected high touches | 2 | 4 |
| H4 Breaks of structure | BOS up, BOS down, change of character up, change of character down | 4 | 8 |
| H6 Broken level retests | Upward-break retests, downward-break retests | 2 | 4 |
| H8 Trend continuation | Corrections in uptrends, in downtrends | 2 | 4 |
| **Total** |  | **14** | **28** |

**Tier 1, confirmatory: 42 tests (14 + 28).** Each uses one pre-registered structure definition, one primary horizon (60 minutes), one primary control and one instrument group. These are the only tests that can reach "supported".

**Tier 2, exploratory: 42 tests.** 28 definition-robustness tests (the two other definitions carried from Stage 1, for each of the 14 pooled tests) and 14 regime-interaction tests (for each pooled test, the difference between the effect when the 200-day trend is up and when it is down). Reported as exploratory whatever the result.

**Total inferential budget: 84 tests.** It is fixed before any outcome. Secondary horizons, delay curves, bucket splits, IWM and DIA evidence and the SPY-versus-QQQ comparison are descriptive: they have intervals, not tests, and cannot create a finding. Any new test needs a new, separately counted plan.

**Structure definitions.** All seven are compared in the Stage 1 chart review. At most three are carried forward: one primary definition per hypothesis (chosen by you from the chart review, so before any outcome) and two for robustness. Definitions are chosen on agreement with your chart reading and on measured lag, never on performance.

## Explicit event definitions

**Conventions that apply to every event**

- **Bars:** regular-session 5m, 15m, 1h and 4h bars anchored at 09:30 ET and never spanning two sessions. A bar can be used only after it closes.
- **Decision time t:** the close of a 15m bar. Every swing, level, trend state and covariate is the value known at t.
- **Scale:** ATR15(t), the Wilder ATR(14) on 15m bars at t. All distances and outcomes are in ATR15 units, whatever the structure timeframe.
- **Swing record:** type (high or low), price, extreme time e and confirmation time c. A swing is known at t only if c is at or before t. The confirmation rule depends on the definition (for S0, 3 closed bars after the extreme).
- **Major and internal:** major swings come from the 1h structure and internal swings from the 15m structure that lie strictly inside the current major leg (between the last major high and last major low).
- **Major trend state:** bullish if the last two major highs and the last two major lows are rising, bearish if both are falling, otherwise neutral. Events in a neutral state are logged and not tested.
- **Break:** the first 15m close beyond a level by at least 0.15 ATR15 (the buffer used in Labs 2 to 4). A level can be broken once.
- **Touch:** a 15m bar whose high (for a resistance) or low (for a support) comes within 0.25 ATR15 of the level, from the side the level acts on.
- **Protected low (bullish state):** the major swing low that started the leg which last broke the previous major high. The protected high is its mirror.
- **One event in flight:** after an event of a type on an instrument, further events of that type are ignored for 60 minutes, so outcome windows never overlap.
- **Session cut-off:** events whose 60-minute window would pass the close (after about 15:00 ET) are excluded from the primary test, so no outcome spans two sessions.

**The six event families**

| ID | Event (decided at t) | Signed direction d | Test statistic |
| --- | --- | --- | --- |
| H1 | A break of a major swing level, versus a break of an internal swing level | Break direction | Mean outcome after major breaks minus mean outcome after matched internal breaks |
| H2 | First touch of a significant swing level at least 8 15m bars after its confirmation | Away from the level (reversal) | Mean outcome after real-level touches minus mean after placebo-level touches |
| H3 | First touch of the protected low (bullish state) or protected high (bearish state) | Away from the level (the trend resumes) | Mean outcome after protected touches minus mean after matched non-protected swing touches |
| H4 | Break of structure (BOS): in a bullish state, a break above the last major high; mirror in a bearish state. Change of character (CHoCH): in a bullish state, a break below the protected low; mirror in a bearish state | Break direction | Mean outcome after the break minus mean after matched near-misses (a close within 0.15 ATR15 short of the same level) |
| H6 | First touch of a broken significant level, from the break side, within 24 15m bars (6 hours, capped at the session close) after the break. Failed retests, where price closes back through the level, are included | Break direction (role reversal predicts continuation) | Mean outcome after the retest minus mean after matched level-free pullbacks |
| H8 | In a major trend state with an advancing leg of at least 3 ATR15, the first close at which the correction reaches 25% of the leg while the protected level is intact | Trend direction (continuation) | Mean outcome after the correction event minus mean after matched trend-state times with no correction |

**Confirmation lag and move before usable.** For every swing and level, both are recorded, with no outcome involved:

- **Lag:** time from the swing's extreme (e) to its confirmation (c), in elapsed trading minutes.
- **Move before usable:** the distance from the swing price to the close at c, in ATR15 units.

This answers how much of the move has already happened before a level can be used, and how that differs between definitions and timeframes. A delay curve (the same outcomes measured from the close of 1, 2 and 3 bars after the event) is reported for every family, as description only.

## Outcomes, horizons, predictive value and economic value

**Signed outcome.** For an event at time t with direction d (+1 up, -1 down), the outcome at elapsed trading-minute horizon h is:

```latex
O(h) = d \cdot \frac{P(t+h) - P(t)}{ATR15(t)}
```

P is the 15m close price. Horizons are elapsed trading minutes, not bar counts, so a 5m, 15m and 1h structure are measured over the same holding time.

| Horizon | Role |
| --- | --- |
| 60 minutes | **Primary**, pre-registered for every Tier 1 and Tier 2 test |
| 15, 30, 180 minutes | Secondary: intervals only, no tests |
| Swing holds (days) | Separate research category, not in Lab 5 |

The 60-minute choice is a middle ground: long enough that costs are a small share of the move, short enough that you could realistically hold it. It was fixed before any outcome and cannot change after Stage 2 without your explicit decision.

**Two separate questions, two separate numbers**

| Quantity | Definition | Question it answers | Costs |
| --- | --- | --- | --- |
| Predictive effect Δ | Mean outcome after the event minus mean outcome after its matched control | Does the event predict price behavior better than the control? | Not subtracted. Matched controls face the same costs, so they cancel. |
| Economic value V | Mean outcome after the event, minus one round-trip cost (and again at twice the cost) | Is the move large enough to trade after costs? | Subtracted once |

**Worked example (illustrative numbers, not results).** The event produces +0.20 ATR, its matched control produces +0.15 ATR, and the round-trip cost is 0.07 ATR. Then Δ = 0.20 - 0.15 = +0.05 ATR. The cost is not subtracted again, because it applies to both. The hypothetical value is V = 0.20 - 0.07 = +0.13 ATR.

**What each gate needs**

- **Predictive gate:** Δ is positive with a Holm-adjusted p-value below the family's error budget (next sections).
- **Economic gate:** V stays positive at 2× the cost, and Δ is positive. A positive V with Δ near zero is just drift (for example, long exposure in a bull market) and does not count.
- **Differing costs:** if an event and its control face different costs (for example, different times of day), matching on time of day removes the difference. Any remaining gap is reported separately.

## Pre-registered controls and causal matching

Each hypothesis has exactly one primary control, fixed now. Other rungs from Revision 1 are reported as secondary descriptions. The rung is never chosen after seeing outcomes.

| Hypothesis | Primary control | Why this control |
| --- | --- | --- |
| H1 | Matched internal breaks: same direction, break size beyond the level, hour, ATR percentile, trend state, and move over the prior 60 minutes | Isolates whether the level's rank matters |
| H2 | Placebo level touches: a level at the real level plus or minus 0.75 ATR15, with no known swing within 0.25 ATR15 of it, same age and same approach direction | Isolates whether a real swing matters more than an arbitrary price |
| H3 | Matched non-protected swing touches inside the same leg, same age and distance | Isolates whether "protected" matters beyond being a swing |
| H4 | Near-misses: same level, close within 0.15 ATR15 short of it, same state, matched on the other covariates | Compares just across the threshold with just short of it |
| H6 | Level-free pullbacks: same depth from the post-break extreme (within 0.25 ATR15), with the pullback low more than 0.5 ATR15 from any known swing level | Isolates whether touching the broken level changes the outcome compared with a pullback to nothing |
| H8 | Matched trend-state times with no correction (retracement under 25% of the leg), same hour, ATR percentile, trend state and distance from the leg extreme | Isolates whether correction depth carries information |

**Causal rules for matching and placebos**

- Every control event gets its own decision time t'. All its covariates, levels and trend state are measured at t', using only closed bars and swings with confirmation time at or before t'.
- Matching never uses anything after the event bar: no outcome, no later swing confirmation, no later bar range.
- Covariates: 30-minute time of day, weekday, year, trailing ATR percentile (rank over the last 20 sessions), major trend state, distance to the nearest known significant level, and gap state at the open.
- Placebo levels are defined from the real level and the known swing set at the time the real level was first touched. They do not look ahead to see whether price later respects them.
- At least 20 controls per event, drawn with replacement. Exact matching on categories, coarsened matching on continuous covariates.
- **Balance check:** every covariate must reach a standardized mean difference below 0.1. If it does not, the test is reported as "not testable: controls not balanced". The tolerance is never loosened.
- A permutation null (shuffling event dates within year and weekday blocks, intraday time kept) is used to check that each test's false-positive rate is near its nominal level on data where no structure exists.

## Exact multiple-testing procedure

**The finite list.** 84 inferential tests, listed by ID before any outcome: 42 in Tier 1 and 42 in Tier 2 (see the test matrix). No test is added, dropped or split after the list is hashed at the end of Stage 2. Tests that fail the power gate are moved to estimation-only before that hash, and the Holm denominators shrink to match. After the hash, a test that fails the balance check is reported as untestable and keeps its slot.

**Statistic and p-value.** For each test, Δ (event minus matched control, as defined earlier) is divided by its standard error, with trading dates as clusters. The p-value is two-sided, from a week-block bootstrap of the studentized statistic with 10,000 resamples. A significantly negative Δ is reported as a reverse-sign finding, and the economic gate then uses the opposite direction.

**Tier 1: family-wise error rate 5%.**

| Family | Tests | Share of the 5% | Per-test level before Holm | Procedure |
| --- | --- | --- | --- | --- |
| P: pooled SPY + QQQ | 14 | 3.5% | 0.25% | Holm within the family |
| I: SPY and QQQ separately | 28 | 1.5% | 0.054% | Holm within the family |

The shares add to 5%. By the Bonferroni inequality, the chance of one or more false Tier 1 findings across both families is at most 5%. Single-instrument tests get the smaller share because they are asked only to find an effect that the pooled test could miss.

**Tier 2: false discovery rate 10%.** The Benjamini-Yekutieli procedure over all 42 Tier 2 tests, which is valid under any dependence between the tests. Its harmonic factor is about 4.3, so it is stricter than the plain Benjamini-Hochberg rule. Results that pass are labeled "exploratory" and stay so. A Tier 2 result becomes a Tier 1 test only in a later, separately counted plan.

**Max-T.** Used for one purpose only: if any report names a "best of the three definitions" for a hypothesis and direction, the quoted p-value is the permutation Max-T p-value, computed from the largest absolute studentized statistic across the three definitions under the date-shuffle null. It never promotes a Tier 2 result to Tier 1.

**Earlier tests.**

- **Default:** the 480 tests in Labs 1 to 4 are not added to Lab 5's correction. They tested other hypotheses, and each lab already corrected within itself. They stay in the running ledger (564 counted tests after Lab 5), and overlapping ideas (H4 overlaps Lab 1's Track R) are flagged as repeats.
- **Protection that does apply:** no Lab 5 result can be called "confirmed" without prospective data, so a false positive from reusing the 2016 to 2024 period cannot reach that label.
- **Stricter alternative:** add Lab 1's 22 Track R tests to the pooled family, so its denominator becomes 36 instead of 14. This needs about 15% more events for the same power. It is your decision, and I will apply it if you choose it.

**Maximum confirmatory variants:** exactly 42, one per cell: one definition, one horizon, one control, one instrument group.

## Power gate, rebuilt on economic effect size

Revision 1 used a flat 0.25 ATR gate. That number was a round figure, not an economic one. The gate now comes from costs.

**Target effect δ.** The smallest predictive effect worth chasing is one that survives a stress case with room to spare:

- Lab 1 measured about 0.07 to 0.08 ATR round-trip at 2 cents per share per side on 15m SPY and QQQ bars. That is the stress case. The base case (1 cent per side) is about half.
- Effects below the stress-case cost do not pay. Effects only slightly above it vanish with modest slippage error.
- So δ is twice the measured stress-case round-trip cost. The planning value is **0.15 ATR**. The measured value, from SPY and QQQ prices and ATR at the Stage 2 counts, is fixed at the freeze.

**The gate.** A Tier 1 test runs as confirmatory only if its event count, after thinning and the design effect below, gives 80% power to detect δ at the test's own per-test level. Otherwise, before the freeze, it moves to **estimation-only**: it is still run, with an interval, but it carries no confirmatory label and is not read as evidence for or against an edge. The Holm denominators shrink to match. This uses only counts and a blind variance estimate, never outcomes.

**Dependence.** Events share dates, instruments and market days, so the count is reduced:

```latex
N_{eff} = \frac{N}{DEFF}, \qquad DEFF = 1 + (\bar m - 1)\rho
```

Here m-bar is the average number of events per trading date and ρ is the correlation between event outcomes on the same date, both measured on the control pool without looking at event labels. SPY and QQQ events on the same date are one cluster. The planning values are DEFF = 1.3 and outcome standard deviation σ = 1.5 ATR at 60 minutes. Both are replaced by measured values at Stage 2.

**What the planning values imply** (80% power, two-sided, DEFF 1.3, σ = 1.5, pooled per-test level 0.25%):

| Events (N) | Smallest detectable effect (ATR) |
| --- | --- |
| 500 | 0.30 |
| 1,000 | 0.21 |
| 2,000 | 0.15 |
| 4,000 | 0.11 |

To detect δ = 0.15 ATR, a pooled test needs about 1,900 events and a single-instrument test about 2,400 (per-test level 0.054%). The 2016 to 2024 sample holds about 2,260 sessions, so a pooled test needs roughly 0.85 independent events per session across both ETFs, and a single-instrument test about 1.1. Frequent events such as breaks and touches may pass. Rare events, such as protected-level touches, probably will not, and will be reported as estimation-only.

**Interpretation rule.** An underpowered or estimation-only result is "no conclusion". It is never described as "no edge" or "no effect".

## Validation design, holdouts and finding classifications

**Development sample and stability.** Because no structure definition or threshold is tuned on outcomes (definitions are chosen from chart review), the Tier 1 tests use all of 2016-01-04 to 2024-12-31 as one pre-registered sample. Walk-forward becomes a stability check: each year's estimate (2018 to 2024, from the seven expanding windows of Revision 1) is computed with the same fixed rules. A finding needs the same sign in at least two thirds of the years that have enough events to estimate it. If any parameter is later tuned on outcomes, strict walk-forward is reinstated for that parameter.

**Label ladder.** Each step needs the one before it.

1. **Estimation-only:** underpowered, no conclusion.
2. **Supported in the development sample:** Tier 1 pass, stable across years, and the economic gate passed.
3. **Prospectively confirmed:** consistent in the forward period P1.
4. **Strategy-validated:** a Lab 6 result on P2, a separate holdout.

**Data layers**

| Layer | Dates | Use | Status |
| --- | --- | --- | --- |
| Development | 2016-01-04 to 2024-12-31 | Lab 5 tests and stability | Seen by earlier labs; flagged as such |
| Legacy holdout | 2025-01-01 to 2026-12-04 | Not opened in Lab 5 | Locked, and seen once through Lab 2 Setup A |
| Buffer | 2026-12-05 to 2026-12-31 | Unused | Embargo between sealed and forward data |
| P1: behavior confirmation | 2027-01-01 to the analysis date | Confirms Lab 5 behaviors, opened once | Does not exist yet |
| P2: strategy validation | After P1's data cut-off | Lab 6 only, opened once | Does not exist yet |
| Pre-2016 history | Not bought | Optional historical replication, which is not prospective evidence | Deferred |

P1 and P2 are separate so that confirming individual behaviors does not spend the data needed to validate the finished strategy. Once P1 is opened it becomes development data for Lab 6.

**Prospective analysis date.** Pre-registered now: the first month-end on or after 2027-12-31 at which each supported test's forward events reach the count needed for 80% power at half its development-sample effect (halved against the winner's curse). If that count is not reached by 2029-12-31, the test is analyzed then and labeled underpowered. Before that date, the only permitted look is a count of events, never outcomes or prices.

**Sealing and collection.** Alpaca serves history on request, so for ETFs the loader lock is the seal: it refuses any request ending after 2024-12-31 unless an unlock flag and a matching frozen specification are present. A monthly hashed snapshot of the new bars would protect against vendor revisions. It needs a scheduled task and your approval in January 2027; nothing is scheduled now. Free futures sources keep only 1 to 2 years of history, so futures forward data would need snapshot collection. That decision waits for the free-sample review.

**Classifications.** A finding is labeled by where it holds, never assumed universal.

| Class | Meaning | Evidence needed |
| --- | --- | --- |
| Instrument-specific | Holds on one instrument | Family I test passes for that instrument, plus P1 on that instrument |
| Asset-class-specific | Holds across related markets | Family P passes, same sign in IWM and DIA, and in NQ or ES once their data is approved, plus P1 |
| Cross-asset | Holds across distinct asset classes | A passing test in an index product and in gold, added only by a later plan once GC data exists |
| Regime-specific | Holds only under a predefined condition | Tier 2 regime interaction passes, which stays exploratory until a later Tier 1 test of that regime passes |

Every class needs independent temporal validation: yearly stability and P1.

## Stage 1 chart review of market structure

Before any event-testing code exists, the structure detectors are built alone and checked against your own reading of the charts. No outcome is computed at this stage.

**Protocol**

1. **Sample.** 24 decision times, drawn with a fixed seed from 2016 to 2024: 12 in a bullish major state and 12 in a bearish one, at least 2 per year, between 10:30 and 14:30 ET, alternating SPY and QQQ. The drawing rule uses only the trend state at t, never any later price.
2. **Truncated charts.** Each chart stops at the decision time t. It shows 4h and 1h panels for major context, a 15m panel (last three sessions) and a 5m panel (last session). The calendar date is hidden, so you cannot recognize a famous day. No bar after t exists in the file.
3. **You mark first, on blank charts.** On your iPad or Mac, mark the major and internal swing highs and lows you see, the time you would have recognized each, the trend state (bullish, bearish or neutral), the protected low or high, the key levels you would use, and whether a structural break has happened and when. A short form per chart records the same items.
4. **Algorithm overlay second.** Only after all 24 marked charts are returned, the same truncated charts are redrawn with all seven definitions overlaid, using swings confirmed at or before t.
5. **Comparison metrics.** A swing matches if it has the same type, the extreme is within 2 bars of the structure timeframe and within 0.25 ATR15. Recorded per definition and timeframe: recall (your swings found), precision (algorithm swings you would call significant), recognition lag against algorithm lag, move before usable, and agreement on trend state, protected level and breaks.
6. **Disagreement types:** late (the algorithm confirms after you recognized it), missed, extra (noise), wrong rank (major versus internal), wrong trend state, and level off by more than 0.25 ATR15.

**Suggested pass thresholds** (you approve or change them before the charts are drawn): recall and precision at least 70% for major swings, trend-state agreement at least 75%, protected-level agreement at least 60%. Lag has no pass mark, but a definition whose median lag is more than twice your recognition lag is flagged "late" and reported.

**Outcome of the gate.** You pick one primary definition per hypothesis (they may differ) and two for robustness. Definitions that fail are dropped. Each definition may be revised once (v2) with a new set of 12 charts, and every revision is logged. Expect about two to three hours of marking for the first 24 charts, which can be split over two sittings.

**Worked example.** The numbers below are invented to show the format. They are illustrative examples, not actual detector outputs. Chart 7: decision time 12:15 ET, date hidden, 15m ATR = 0.60.

| Item | You marked | S0 (3-bar fractal) | S2 (ATR zigzag, k = 2) | S5 (nested 1h / 15m) |
| --- | --- | --- | --- | --- |
| Major swing high 100.80 (1h bar at 10:00) | Recognized at 11:15 | Not yet confirmed at t (needs 3 closed 1h bars) | Confirmed 11:00 (price fell 1.2, which is 2 ATR) | Confirmed 13:00, so not yet known at t |
| Move before usable | n/a | n/a | 2.0 ATR (set by k = 2) | n/a |
| Internal swing low 99.70 (15m at 11:30) | Marked | Confirmed 12:15, 45 minutes late | Confirmed 12:00 | Confirmed 12:15 |
| Trend state | Bullish | Neutral (needs two rising lows) | Bullish | Bullish |
| Protected low 99.10 | Marked | Not available | Marked | 99.10, matches |
| Prior day high 100.50 | Marked as a key level | Not a swing, ignored | Ignored | Ignored (a later H5 item) |
| Verdict |  | Late and neutral; recall 1 of 4 on this chart | Matches your calls on 3 of 4 | Matches on 3 of 4, one late |

A row like this, repeated over 24 charts, is what lets you see whether a definition sees what you see, how late it sees it, and how much of the move is gone before it can be used.

## Futures free samples and costs

**Approved scope:** free samples only. No purchase, no account, no sign-up. Priority order: NQ and MNQ, then ES and MES, then GC and MGC. Nasdaq comes first because it matches your QQQ experience and your interest in MNQ, which is a practical choice and not a claim that it carries a larger edge.

**What the free-sample step can and cannot do**

- Candidates, from the earlier feasibility search: the free sample files that FirstRate Data lists for its futures data, and the one-week intraday sample pack (30 symbols, no account) that Market Parquet offers. I have not confirmed which contracts each sample holds.
- This workspace may not be allowed to download from those sites. If it is blocked, I will say so and you can download the sample in your browser and attach it.
- If any download needs an email address, an account or a payment, I stop and ask.
- A sample of a week or less cannot support any test. It only shows whether a purchase would be worth considering. **No futures test is in Tier 1 or Tier 2.** Futures enter Lab 5 only after you approve a specific source and price.

**Audit checks on a sample** (counts and integrity, no outcomes): timestamp convention and time zone; regular-hours and overnight coverage; gaps, duplicate bars and zero-volume bars; price jumps at contract rolls and whether prices are adjusted; tick-size consistency (0.25 for NQ and ES, 0.10 for GC); contract naming; and whether NQ minute returns track QQQ on any overlapping day.

**Costs.**

- ETFs: base case 1 cent per share per side, stress case 2 cents, charged per real share. The 2-cent stress case is the one that sets the economic effect size.
- Futures: cost per side is commission plus slippage in ticks, with slippage 1 tick in the base case and 2 in the stress case. **Commission stays blank until you choose a broker and supply its fee schedule.** I will not invent a number.
- Contract specifications (tick size, tick value, point value) are from memory and must be checked against the exchange contract sheets before use. MNQ is the first contract to verify.
- Options are not modelled, so an effect in the underlying does not prove an options trade would pay.

## Discretionary journal in parallel

Your own trades are the one dataset that can test discretion, which no event study captures. The journal keeps running whatever Lab 5 finds, and it should record the reasoning, not just the result. Two blank templates accompany this proposal. They are not committed to the repo, and I will add them only if you ask.

**Trade log, new fields:** structure state on the 4H, 1H and 15m (bullish, bearish or range); the key levels marked, with prices and types; expected direction; invalidation price; target or targets and room to the target; reason for entry in your own words; confidence 1 to 5; stop and take-profit orders set before entry (yes or no); a pre-entry screenshot file name; exit reason; and a post-trade screenshot.

**Skipped-opportunity log:** the same fields for setups you considered and did not take, plus the reason code (consolidation, no key level touched or broken, below half the rules, no room, not confident, news, other). A column for what happened afterwards is filled in only at the end of the next session, never at decision time.

**How it feeds Lab 5.** Your marked levels and structure calls become a hand-labeled comparison set: where your reading and the algorithm agree, and where your skipped setups lost less or more than your taken ones. At about 30 logged decisions, including skips, we can compare your taken trades with what the rules would have done.

## Revised stages and gates

Each stage ends with a stop. Nothing runs until you approve Revision 2, and no stage starts without your go-ahead.

1. **Stage 0: approval and pre-registration.** Revision 2, the event definitions, the control table, the 84-test list shell and the data layers are committed and hashed. **Gate:** your approval and the decisions listed at the top.
2. **Stage 1A: structure detectors and chart review (no outcomes, no event tests).** Build only the swing detectors for the seven definitions, protected levels and break markers, plus the truncated-chart generator, with unit tests and cut-and-recompute causality tests. Run the 24-chart review with you. Record lags and moves before usable. **Gate G1:** you pick the primary and robustness definitions. Failing definitions are dropped, and each may be revised once.
3. **Stage 1B: event infrastructure and null calibration (no outcomes).** Event detectors for H1, H2, H3, H4, H6 and H8; the placebo and control generators; causality tests; a run of the whole pipeline on synthetic random walks and date-shuffled real data to confirm false-positive rates near nominal; the futures free-sample audit if a sample is available. **Gate G2:** all checks pass.
4. **Stage 2: counts, power and balance (no outcomes).** Event counts by hypothesis, definition, instrument and year; blind estimates of σ and DEFF; the measured stress-case cost and the resulting δ; covariate balance feasibility; the power gate, which sends underpowered tests to estimation-only; 12 truncated event charts per hypothesis for you to check. The final 84-test list is hashed. **Gate G3:** your approval, after which nothing changes.
5. **Stage 3: the single analysis run on 2016 to 2024.** Tier 1 and Tier 2 results, gross and net, predictive effect and economic value reported separately, with intervals, yearly stability, delay curves and confirmation lags. The verdict comes first in the write-up. **Gate G4:** findings and an independent review.
6. **Stage 4: prospective plan.** For tests labeled "supported in the development sample" only: the P1 analysis date rule is applied, snapshot collection is set up if you approve it, and nothing in P1 is opened before the date. **Gate G5:** your approval.
7. **Stage 5: synthesis.** If at least one behavior is prospectively confirmed, a separate Lab 6 proposal for combining behaviors into a rule set you can chart and execute yourself, with its own budget and the P2 holdout. If none is, Lab 5 closes with what it learned about structure, lag, levels and conditions to avoid, which answers your six questions even without a profitable result.

**What does not change:** earlier labs are untouched; the 2025 to 2026 holdout stays locked; no purchase or account without your approval; no futures test until a data source is approved; options are not modelled.

**What Lab 5 cannot do.** It cannot prove that no edge exists, only bound the size it could have detected. It cannot capture your discretion, which the journal tests. It cannot make 2016 to 2024 unseen; P1 exists for that.

**Practical limits.** Stage 1A and Stage 1B are the largest builds. I suggest one stage per Claude Code session, with a fresh session between stages, since earlier labs showed context filling up.
