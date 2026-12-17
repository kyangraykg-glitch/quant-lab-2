# B1 V4: single comprehensive historical evaluation and independent critical review

**Verdict: V4 does not improve the strategy. It fails the development criteria in both books and is far from every objective. Do not promote V4. A0 × R3 stays the benchmark.**

**Scope**
- Frozen V4 configuration (`Flags.v4()`, implementation `d6c78ef`), executed once.
- SPY and QQQ, 2016–2021 development data, with the reserved-session masks applied.
- Setup and portfolio books, at base, stressed and 1.5× stressed costs.
- No restricted validation, reference or holdout data was used. No alternative configuration was run.

**Status:** continuation remains suspended. V4 is not promoted. Awaiting owner review.

---

## 1. Execution record

| Step | Result |
|---|---|
| Frozen implementation and dependency checksums (`b1v4_freeze.sha256`, 19 files) | All verified inside the run |
| Frozen commit `d6c78ef` is an ancestor of the run's HEAD | ✓ |
| Evaluation script `b1v4_eval.py` and its checksum (`1ccbb4e3…ec1be`) | Committed and pushed in `60b101b` **before** any V4 result. Inside the run: the script matches the committed checksum and has no uncommitted changes |
| Pre-run verifier (`evidence/v4_verify/checks.json`) | `all_pass` = true |
| Dry run (`dryrun-a0`) | Run once on the uncommitted draft, with A0 as both arms, so no V4 outcome was computed. It reproduced every A0 reference value. Record: `evidence/v4_eval/dryrun_a0_execution_record.jsonl`. The committed script differs from the dry-run draft only by a timestamp API change and a regime label |
| **The run** (`run`) | **1 attempt, completed, no failures.** HEAD `60b101b`, 02:35:47–02:36:08 UTC. Record: `evidence/v4_eval/execution_record.jsonl`; console: `evidence/v4_eval_run.log` |
| In-run integrity | **All pass.** A0 was re-run through the same code and equals the committed A0 × R3 ledgers in both books. Every frozen verifier audit passes on the actual V4 ledgers in both books, among them: fills, caps, reserved sessions, capacity, exit prices, first touch, same-minute conflicts, runner sizing and pending closures |

**Does the script introduce strategy logic?** No.
- It calls only the frozen `b1v4.replay` / `prepare` / `intents` with `Flags.v4()` and `Flags.a0()`. The one other configuration is the contract's pre-registered shadow arm (entry-inside-supply off), which is reported separately and never mixed into results.
- Every criterion threshold is read from `b1v4_contract.json`.
- No trade, period or cohort is excluded from any result.

**The critical-review diagnostics** (`b1v4_review.py`, `review.json`) were written **after** the run.
- They are labelled post-hoc and descriptive.
- They read the committed ledgers and change nothing.

**Convention disclosure: the R denominator.** R is the engine's ledger R: (exit − fill) / planned risk, where planned risk = anchor limit − stop.
- This is the convention behind A0's frozen reference values.
- The contract's conventions line, which says fill − stop, was inaccurate. It changes no result.

## 2. Development criteria (each individually)

### Setup book

| # | Criterion | V4 | Threshold | Result |
|---|---|---|---|---|
| 1 | Stressed expectancy | **+0.063R** | ≥ +0.146R (A0 +0.096R + 0.05) | **FAIL** |
| 2 | Stressed PF | **1.13** | ≥ 1.35 | **FAIL** |
| 3 | Maximum drawdown | **24.82R** | ≤ 22.45R (A0) | **FAIL** |
| 4 | Positive years / both instruments net-positive | 3 years; QQQ +3.84, SPY +9.98 | ≥ 3; both > 0 | pass |
| 5 | Stressed net R without the top 15 winners | **−25.61R** | ≥ −21.01R (A0) | **FAIL** |
| 6 | Net R at 1.5× stressed costs | +6.43R | > 0 | pass |
| 7 | Setup trades | 220 | ≥ 110 | pass |
| 8 | All integrity checks | pass | pass | pass |

### Portfolio book

| # | Criterion | V4 | Threshold | Result |
|---|---|---|---|---|
| 1 | Stressed expectancy | **+0.073R** | ≥ +0.160R (A0 +0.110R + 0.05) | **FAIL** |
| 2 | Stressed PF | **1.15** | ≥ 1.35 | **FAIL** |
| 3 | Maximum drawdown | **19.05R** | ≤ 18.64R (A0) | **FAIL** |
| 4 | Positive years / both instruments net-positive | **4 years**; QQQ +9.26, SPY +5.30 | ≥ 5; both > 0 | **FAIL** |
| 5 | Stressed net R without the top 15 winners | **−24.56R** | ≥ −19.45R (A0) | **FAIL** |
| 6 | Net R at 1.5× stressed costs | +8.08R | > 0 | pass |
| 8 | All integrity checks | pass | pass | pass |

**Outcome:** the setup book fails 4 of 8 criteria and the portfolio book fails 5 of 7. Under the contract this means no promotion, no salvage cycle, and attribution goes to owner review.

**Weekly-block bootstrap of V4 − A0 (descriptive):**
- setup: −0.83R, 95% CI [−22.5, +23.1];
- portfolio: −1.53R, 95% CI [−22.0, +20.9].

Both are classed "not supported": V4 is statistically indistinguishable from A0 and, if anything, slightly worse.

## 3. Ultimate objectives (separate from the criteria)

| Objective | Target | A0 setup | V4 setup | V4 portfolio | Gap (V4 setup) |
|---|---|---|---|---|---|
| Win rate (stressed net > 0) | 65–75% | 56.9% | 57.7% | 58.0% | −7.3 pts |
| Stressed expectancy | ≥ +0.30R | +0.096R | +0.063R | +0.073R | −0.237R |
| Profit factor | 1.75–2.0 | 1.19 | 1.13 | 1.15 | −0.62 |
| Maximum drawdown | ≤ 15R | 22.45R | 24.82R | 19.05R | +9.8R |

**V4 meets no objective in either book.** It is further from the expectancy, PF and drawdown objectives than A0 in the setup book. Win rate moves +0.9 points, which is immaterial.

## 4. Performance comparison

| | A0 setup | V4 setup | A0 portfolio | V4 portfolio |
|---|---|---|---|---|
| Trades | 153 | 220 | 146 | 200 |
| Gross net R | +24.37 | **+28.60** | +25.15 | +27.55 |
| Base-cost net R | +19.51 | +21.21 | +20.62 | +21.06 |
| **Stressed net R** | **+14.65** | **+13.82** | **+16.10** | **+14.57** |
| 1.5× stressed net R | +9.79 | +6.43 | +11.57 | +8.08 |
| Stressed costs (R) | 9.72 | **14.78** | 9.06 | 12.98 |
| Expectancy, stressed | +0.096 | +0.063 | +0.110 | +0.073 |
| PF, stressed | 1.19 | 1.13 | 1.22 | 1.15 |
| TP1 / TP2 / TP3 rate | 56.2 / 21.6 / 13.2% | 58.2 / 22.1 / 11.3% | 56.8 / 21.9 / 12.8% | 58.5 / 23.2 / 11.9% |
| Average win / average loss (R) | +1.08 / −1.20 | +0.95 / −1.14 | +1.07 / −1.20 | +0.95 / −1.14 |
| Maximum drawdown (R) | 22.45 | 24.82 | 18.64 | 19.05 |
| Longest underwater (days) / share of period underwater | 1,709 / 93% | 1,685 / 93% | 1,709 / 92% | 1,685 / 92% |
| MFE / MAE median, R (trade life) | 0.89 / 0.76 | 0.84 / 0.72 | 0.90 / 0.75 | 0.83 / 0.73 |
| MFE / MAE median, u (swing horizon) | 2.86 / 1.48 | 3.51 / 1.87 | 2.86 / 1.47 | 3.51 / 1.81 |
| Top-15 winners / net R without them | 35.7 / −21.0 | 39.4 / −25.6 | 35.5 / −19.5 | 39.1 / −24.6 |

**Stressed net R by year (setup book)**

| Year | A0 | V4 |
|---|---|---|
| 2016 | −13.45 | −8.95 |
| 2017 | −0.57 | −5.54 |
| 2018 | −0.15 | −3.01 |
| 2019 | +10.66 | +16.27 |
| 2020 | +11.42 | +11.96 |
| 2021 | +6.74 | +3.09 |

The portfolio book has the same shape; its 2017 result (−4.38) costs the fifth positive year.

**By instrument (setup book):** QQQ A0 +5.30 → V4 +3.84; SPY A0 +9.35 → V4 +9.98.

**Reserved-session exits:** 1 trade in each book (SPY, +0.97R, the same trade for A0 and V4).

## 5. Attribution vs A0 × R3 (matched opportunity)

| Class (setup book) | n | V4 net R | A0 net R |
|---|---|---|---|
| Same entry, V4 plan | 131 | +16.90 | +18.57 |
| Moved entry | 1 | +1.04 | +1.07 |
| **New (V4 only)** | **88** | **−4.12** | — |
| **Lost (A0 only)** | **21** | — | **−4.98** |
| **Total** | | **+13.82** | **+14.65** |

**New entries, by the rule that had excluded them in A0**

| Excluded by | n | V4 net R |
|---|---|---|
| Natural-minimum clause (removed) | 40 | +2.51 |
| 1R room rule (removed) | 17 | +1.01 |
| Consolidation gate (removed; no A0 decision row) | 8 | **−7.37** |
| A0 stale rearm | 14 | −3.94 |
| A0 terminal-signal block | 7 | +5.71 |
| Duplicate | 2 | −2.04 |

As a group the new entries are +2.40R gross but −4.12R stressed: their costs are 6.53R.

**Lost entries, by the V4 rule that rejected them**

| Rejected by | n | A0 net R |
|---|---|---|
| Swing cap at the capped limit | 6 | −3.25 |
| Stale rearm | 12 | −0.03 |
| Room below u | 1 | −1.29 |
| Entry inside supply | 1 | +0.73 |
| Decision window | 1 | −1.14 |

In the portfolio book there are also 3 capacity-blocked trades (−3.52R).

**Shadow: entry inside supply (setup book, not mixed into results)**
- 88 decisions were rejected by this rule. 11 became shadow trades: −1.66R stressed, PF 0.59, win rate 55%.
- The rule removed losers, but n is tiny.

## 6. Required distinctions (contract)

Setup book unless stated. The portfolio book is qualitatively identical.

### 6.1 Entry quality vs nearer targets
**Entry quality is unchanged.**

| Measure | A0 | V4 |
|---|---|---|
| +1u before −1u | 58.2% | 59.1% |
| Median MFE in fixed A0 units u: 60 min | 0.41 | 0.52 |
| Median MFE in u: session | 0.79 | 0.99 |
| Median MFE in u: swing | 2.86 | 3.51 |
| Median MAE in u: swing | 1.48 | 1.87 |

The swing-horizon MFE and MAE both widen with V4's differently sized trades. MFE grows no faster than MAE, so the favourable/adverse balance is flat.

**The TP1-rate gain comes from nearer targets.**
- Obstacle-capped TP1 (37 trades): hit rate 62.2%, expectancy +0.062R.
- Uncapped TP1 (183 trades): hit rate 57.4%, expectancy +0.063R.
- The capped targets are hit more often but earn nothing extra.
- On the 131 matched same-entry trades, V4's TP1 rate equals A0's (58.0% vs 58.0%). V4 changed TP1 on only one of them.

### 6.2 Unnecessary stop-outs vs genuine failures
- **Zero A0 stop-outs were avoided.** V4's protective stop was wider than A0's on **5 of 220 trades**. The breakout-bar low or area base minus the buffer almost always sits above S0, so the min() returns S0.
- Of the 55 matched trades stopped out pre-TP1 under both, the extra loss is **0.00 u**: the same stop, the same loss.
- V4 has more pre-TP1 stop-outs (92 vs 66; −105.7u vs −79.0u) because it takes more trades, not because its stops differ.
- Genuine structural failures (a 15m close below the area base before the exit): 9 of V4's 92 stop-outs, 6 of A0's 66.

### 6.3 Runner retention vs overnight exposure

| | A0 | V4 |
|---|---|---|
| Runners (trades with a runner after TP1) | 64 | 105 |
| Decisions after TP1: kept whole / closed / sized | 35 / 29 / — | 43 / 31 / 31 (median kept fraction 0.80, IQR 0.66–0.92) |
| Median runner hold | 13.5 min | 83 min |
| Runners held overnight | 15 | 34 |
| Runner R: intraday / overnight | +28.4 / +24.3 | +30.7 / +38.6 |
| Runner gap R | +7.0 | +7.6 |

Runner sizing increased overnight runner exposure, and overnight runner R rose with it. But on the **13 matched same-entry trades where V4 sized the runner, V4 earned −1.58R relative to A0** (+12.91 vs +14.49). A0 had closed 11 of those runners at the next open, and closing captured more than the kept, wider-stopped fraction.

### 6.4 Sizing and the R denominator
- Median R/u = 1.00: V4's stop is A0's stop on nearly every trade, so the denominator is unchanged.
- V4 − A0 decomposed:
  - price outcome: −0.95u;
  - denominator effect: +0.12R;
  - total: −0.83R.
- At constant $1,000 risk per trade: $13,818 for V4 vs $14,650 for A0.
- The result is not a sizing artifact: no profitability came from sizing or from the R definition.

### 6.5 Whole-position profitability vs target-hit rates

| Pattern | A0 n / net R | V4 n / net R |
|---|---|---|
| No target hit | 67 / −79.0 | 92 / −105.5 |
| TP1 only | 40 / +30.6 (+0.77 per trade) | 65 / +36.9 (+0.57 per trade) |
| TP1 + TP2 | 9 / +14.4 | 21 / +28.4 |
| All targets | 37 / +48.6 | 42 / +54.0 |

- TP1 then net loss: A0 0 trades; V4 1 trade, −0.71R.
- A higher target-hit count did not translate into whole-position profit. The TP1-only group earns less per trade in V4, because more trades have nearer TP1s and the extra trades cost more.

### 6.6 Practical runner quantities vs fractional positions

| Budget | V4 integer | V4 fractional | A0 integer | A0 fractional |
|---|---|---|---|---|
| $100 per R | +13.64R ($1,364) | +13.82R | +14.53R | +14.65R |
| $1,000 per R | +13.80R | +13.82R | +14.63R | +14.65R |

No trade had a zero-share portion and every trade was takeable at both budgets. Fractional accounting is not flattering V4.

## 7. Exits, geometry and cohorts (pre-registered; setup book)

**Thesis exit**
- **0 executions in either book.** No reclaimed tests occurred while a trade was open.
- As disclosed at freeze, the test level sits too close to the stop: every acceptance signal arrived after the trade had already exited.

**Pre-TP1 stops:** 92, realized median −1.10R; 14 were gaps.

**Protected exits with a net loss:** 1 (SPY A+1:10696, −0.71R). Cause: a gap through the protected stop.

**Geometry**
- Median W/u at the anchor: 1.81 for V4 vs 1.64 for A0.
- Median θ/u at the anchor: 0.89.
- Median fill − cap: −0.23u. Fills are well inside the cap.

**Stressed net R by whole-position reward band (W/u)**

| W/u band | V4 n / net R | A0 n / net R |
|---|---|---|
| [1, 1.5) | 74 / −4.61 | 68 / −3.95 |
| [1.5, 2) | 49 / +0.52 | 31 / +4.64 |
| [2, 3) | 53 / +5.04 | 31 / +12.15 |
| ≥ 3 | 44 / +12.88 | 23 / +1.82 |

**Cohorts (V4 n / stressed net R / expectancy; A0 alongside)**

| Cohort | V4 | A0 |
|---|---|---|
| Breakout type: transition | 59 / **+13.91** / +0.236 | 42 / +16.24 / +0.387 |
| Breakout type: trend expansion | 64 / +7.29 / +0.114 | 48 / −0.58 / −0.012 |
| Breakout type: range expansion | **97 / −7.38 / −0.076** | 63 / −1.01 / −0.016 |
| Controlling high from the bearish no-protected fallback (active) | 88 / +15.35 | 66 / +14.95 |
| Controlling high from the bearish no-protected fallback (inactive) | 132 / −1.53 | 87 / −0.30 |
| TP1 source: A0 unit (uncapped) | 183 / +11.54 | 153 / +14.65 |
| TP1 source: significant area | 27 / +2.59 | — |
| TP1 source: 1H high | 9 / +0.76 | — |
| TP1 source: 4H high | 1 / −1.06 | — |
| N-type (natural-minimum) entries | 49 / −2.90 | — |
| Friction < 5% | 88 / +19.82 | 72 / +20.20 |
| Friction 5–10% | 94 / +15.12 | 58 / +11.80 |
| **Friction ≥ 10%** | **38 / −21.13** | 23 / −17.35 |
| Trigger delay: 1 bar | 167 / +9.96 | 101 / +9.23 |
| Trigger delay: 2 bars | 29 / −3.98 | 26 / +2.84 |
| Trigger delay: 3+ bars | 24 / +7.83 | 26 / +2.58 |
| **Held overnight** | **85 / +45.46** | 68 / +31.10 |
| **Intraday only** | **135 / −31.65** | 85 / −16.45 |
| Market regime (labelled, owner-requested): above 200-session SMA | 172 / +17.08 | 114 / +29.38 |
| Market regime: below 200-session SMA | 19 / +4.19 | 12 / −1.67 |
| Market regime: first 200 sessions (no SMA) | 29 / −7.44 | 27 / −13.06 |
| Volatility tercile (15m ATR as % of price): low | 44 / −0.36 | 37 / −3.39 |
| Volatility tercile: mid | 88 / −0.83 | 62 / +10.17 |
| Volatility tercile: high | 88 / +15.01 | 54 / +7.86 |

## 8. Independent critical review

Does V4 genuinely improve the strategy, or only selected statistics? **It improves only selected statistics, and only marginally:**
- gross R (+4.2R);
- TP1 rate (+2 points);
- win rate (+0.9 points);
- trade count (+44%);
- MFE measured in fixed units.

Every one of these is explained by taking more and nearer-target trades. Net of the costs those trades bring, V4 is slightly worse than A0 on every risk-adjusted measure and on concentration. The core V4 mechanisms meant to change trade quality were almost entirely **inert** at the frozen levels.

### Item by item
1. **Entry quality and directional follow-through.**
   - Unchanged. +1u before −1u is 59.1% vs 58.2%.
   - On matched entries V4 is identical by construction: the same fill.
   - The new entries follow through no better, and are cost-negative.
2. **Premature, delayed and overextended entries.**
   - Measured by fill above the trigger high, in ATR, using fixed A0 terciles.
   - V4 enters slightly less extended (median 0.29 vs 0.34 ATR) and its "extended" tercile improved (−0.26R vs −3.71R).
   - But its "mid" tercile fell from +12.41R to +3.62R.
   - Delays: 2-bar delays turned negative (−3.98R) and 3+-bar delays positive (+7.83R). These are small, noisy cohorts, and the swing is cohort reshuffling, not an entry improvement.
3. **False breakouts and pre-TP1 failures.**
   - Worse. A 15m close back at or below the broken edge occurred in 21 V4 trades (−19.87R) vs 14 A0 trades (−10.93R).
   - Same-session failures without TP1 rose from 45 to 70 (−74.8R vs −49.1R).
   - V4's thesis exit was meant to address exactly these cases and never acted.
4. **Unnecessary stop-outs vs losses on genuine failures.**
   - Neither occurred. The protective stop equals S0 on 215 of 220 trades.
   - Zero avoided stop-outs and zero extra loss on matched stop-outs.
   - The design question is untested rather than answered.
5. **Thesis exit.** Ineffective: zero executions. It is structurally pre-empted by the stop at the frozen levels.
6. **Profit-taking and whole-position reward.**
   - TP1 placement changed on 37 trades; their hit rate is higher (62% vs 57%) with the same expectancy.
   - Whole-position reward: the extra TP2/TP3 obstacle targets added for 2→3-target trades cost −0.94R on matched entries.
   - W/u describes the outcome only loosely: V4's profit sits in W/u ≥ 3, A0's in 2–3. This is unstable, so no claim is made.
7. **Runner sizing, profit protection and giveback.**
   - Sizing kept a median 80% of the runner on 31 trades.
   - On the 13 comparable matched trades it underperformed R3's close-at-next-open by 1.58R.
   - Median giveback on TP1 trades is 0R in both arms. One protected trade lost money through a gap.
   - Profit protection worked mechanically, but sizing did not add value.
8. **Overnight dependence and profit concentration. Both increased.**
   - Intraday-only trades: −31.65R (A0 −16.45R).
   - Held-overnight trades: +45.46R (A0 +31.10R).
   - The top 15 winners: +39.4R of the +13.8R total. Without them: −25.6R (A0 −21.0R).
9. **Years, instruments and market conditions.**
   - Profits come from 2019–2020 in both arms. V4 deepened 2017–2018 and weakened 2021.
   - QQQ worsened in the setup book.
   - In the dominant regime (above the 200-session SMA, 172 of 220 trades), V4 earned +17.1R vs A0's +29.4R. In the small below-SMA cohort it was better.
   - High-volatility entries carry V4; mid-volatility entries collapsed (+10.2R → −0.8R).
   - The market-condition cohorts are owner-requested and descriptive, and 2016's first 200 sessions have no regime value.
10. **Transaction costs and practical execution.**
    - Costs decide the result. V4 is better gross (+28.6R vs +24.4R) and worse net, because stressed costs rose by 5.1R.
    - The ≥ 10% friction band (38 trades, −21.1R) is the single largest loss cohort.
    - Execution is otherwise practical: fills sit a median 0.23u inside the cap; integer shares cost under 0.2R; no capacity or reserved-session issues.
11. **Previously resolved problems that returned.**
    - **Cost-dominated small-risk exposure**, which the N cycle had identified. V4 removed the natural-minimum clause: 49 N-type trades, −2.90R. The ≥ 10% friction cohort is larger than A0's (38 vs 23 trades).
    - **Consolidation-gate entries**: 8 new trades, −7.37R. A0's gate had excluded them.
12. **New weaknesses introduced by V4.**
    - Range-expansion breakouts grew to the largest cohort (97 trades, −7.38R).
    - Complexity without effect. On real data, two of V4's nine switches barely engaged and a third changed few trades:
      - protective stop: wider than A0's on 5 of 220 trades, with 0 avoided stop-outs;
      - thesis exit: 0 executions;
      - obstacle TP1: 37 trades, with no gain in expectancy.
    - Runner sizing is a small drag.
    - Deeper drawdown, and worse concentration.

### Supported findings (evidence consistent across books and measures)
- V4 does not improve stressed expectancy, PF, drawdown or concentration vs A0 × R3. Both books fail criteria 1, 2, 3 and 5.
- V4's gross gain is consumed by the costs of its additional, smaller-risk entries.
- At the frozen levels, the protective-stop and thesis-exit redesign has essentially no effect: the stop equals S0 on 98% of trades, and no thesis exit executed.
- The TP1-rate increase comes from nearer targets, not from entry quality.
- Profitability depends on overnight holding and a few large winners, even more so than in A0.

### Contradicted hypotheses
- That removing A0's natural-minimum, 1R-room and consolidation-gate restrictions admits trades of comparable quality. The new entries are −4.12R net (setup) and −8.34R (portfolio).
- That partial runner retention (sizing) improves on R3's close when R3 has no fully protected stop. Matched trades: −1.58R.
- That obstacle-aware TP1 placement improves whole-position reward. Capped and uncapped TP1 trades have equal expectancy.

### Unresolved questions (not testable from this run)
- Whether a protective stop that actually differs from S0, or a thesis exit that can act before the stop, would help. V4 never exercised either, so this evaluation says nothing about them. Testing them would need a new design and owner authorization; none is proposed here.
- Whether the "transition" breakout type and the fallback cohort, the most profitable cohorts in both arms, represent real structure or in-sample noise. They are descriptive, in-sample and small.
- Whether the shadow result (entry-inside-supply trades −1.66R) generalises. n = 11.

## 9. Recommendation
1. **Do not promote V4.** It fails the development criteria (setup 1, 2, 3, 5; portfolio 1, 2, 3, 4, 5) and misses every objective by a wide margin. A0 × R3 remains the benchmark.
2. **No salvage cycle**, as the contract requires.
3. **The owner's decision is about the research line, not V4's parameters.**
   - Neither A0 (+0.096R, PF 1.19, 22.5R drawdown) nor V4 is close to the objectives on development data.
   - V4's structural changes did not engage the mechanisms they targeted.
   - The evidence does not support continuing to refine this breakout family toward the stated objectives on this data.
   - Whether to close, pause or re-scope the B1 line is for owner review.
4. Continuation remains suspended. Nothing proceeds to validation or live trading.

## 10. Evidence files (`research/asps/b1v3/evidence/v4_eval/`)
- `V4_{setup,portfolio}_trades.csv.gz` and `_orders.csv.gz`: the evaluation's trade and order ledgers, enriched.
- `V4_*_portions.csv.gz`: per-portion exits, including sized closures.
- `A0_*` files: the same, for the A0 × R3 re-run, equal to the committed ledgers.
- `attribution_{setup,portfolio}.csv.gz`: matched-opportunity attribution.
- `shadow_V4_setup_trades.csv.gz`: entry-inside-supply shadow trades.
- `results.json`: every contract quantity, the criteria and the objectives.
- `review.json`: post-hoc review diagnostics.
- `execution_record.jsonl`, `dryrun_a0_execution_record.jsonl`, and `../v4_eval_run.log`.
- `SHA256SUMS`.
- Scripts: `b1v4_eval.py` (committed before the run; checksum in `b1v4_eval.sha256`) and `b1v4_review.py` (post hoc).
