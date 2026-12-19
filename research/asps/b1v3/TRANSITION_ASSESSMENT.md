# Structural-Transition Breakouts: Is This a Standalone Strategy?

**Basis.** This is a descriptive review of existing evidence only. No new evaluation was run and no rule was changed.
- Script: `transition_review.py`. It reads the committed A0 × R3 ledgers, which are identical to the committed B1 V3 benchmark, together with the existing EA-audit, concentration, N, V4 and D5 evidence.
- It loads development data only to read the 1H EMA alignment at the breakout bar and to count opportunities.
- Output: `evidence/transition_review/`.

**Status**
- D5 is rejected and preserved.
- B1 V3 (A0 × R3) is restored as the development benchmark.
- The earlier-entry line is closed.
- Continuation remains suspended.

---

## Answers

### 1–2. What a "transition" breakout is, and whether it marks a change of control
**Definition** (`engine_v2.fam_a` and the V4 type rule), evaluated at the 15m breakout bar:
- The 1H swing structure is labelled **bearish**, and the 1H EMA alignment is **not bearish**.
- In 40 of the 42 trades the EMAs are fully bullish-aligned.
- Bearish structure **with** bearish EMAs is rejected by B1's 1H rule.

**Comparison types**
- Trend expansion = bullish 1H structure.
- Range expansion = neutral 1H structure.

**It does not mark a demonstrated change in market control.**
- **No structural break is required.** The broken level is a significant zone, usually internal. 35 of 42 broken levels sit below the 30-session 1H high, by a median of 9.9 ATR. The breakout does not break the bearish structure's protected high (no CHoCH).
- **The "bearish" label is late.** 1H swings are confirmed a median 1,118 minutes after their extreme. The label often describes a decline that has already ended, while the EMAs have already turned up.
- **What "transition" actually captures:** a breakout during a recovery from a pullback, while the structure label still lags.
- **The structure × EMA grid has no coherent "control" story** (setup book, net R):

| 1H structure \ 1H EMA alignment | Bearish (−1) | Neutral (0) | Bullish (+1) |
|---|---|---|---|
| Bearish ("transition") | rejected by B1 (63 trades, −12.2R when admitted in the revisions cycle, R1 management) | 2 trades, +0.5 | **40 trades, +15.7** |
| Neutral (range expansion) | 23 trades, **+7.2** | 1 trade, +1.0 | 39 trades, **−9.1** |
| Bullish (trend expansion) | 6 trades, +2.3 | 6 trades, −4.5 | 36 trades, +1.7 |

- If transition meant "buyers taking control", bullish structure with bullish EMAs, where buyers are already in control, should be strong. It is flat (+0.05R per trade).
- The two positive cells are both cases where structure and EMA **disagree**. That fits a lagging-label effect, or noise across nine cells, better than a market-control mechanism.

### 3. Why +16.24R (+0.387R per trade) while the other contexts lost

| Setup book | Transition (42) | Other contexts (111) |
|---|---|---|
| Pre-TP1 failures (categories 1 and 2) | **33%** | 48% |
| Follow-through first (+1 ATR before a structural failure) | **79%** | 63% |
| Intraday trades | 22 trades, −1.5R | 63 trades, −15.0R |
| Overnight trades | 20 trades, **+17.7R** | 48 trades, +13.4R |
| Incremental R from holding overnight | **+14.7R** | +3.3R |
| Favourable overnight gaps captured | **+25.3R** | +14.4R |

The advantage has two parts:
- fewer failed breakouts;
- far larger gains from holding overnight.

**Hypothesis (H), not established:** buying a recovering market after a decline captured 2016–2021's strong upward overnight drift in SPY/QQQ. It is not separated from regime.

### 4. Performance (stressed costs)

| | Setup book | Portfolio book |
|---|---|---|
| Trades | 42 | 38 |
| Net R (gross) | **+16.24** (+19.17) | +16.24 (+18.71) |
| Expectancy [95% bootstrap CI] | +0.387 [+0.01, +0.77] | +0.427 [+0.04, +0.82] |
| Win rate | 66.7% | 68.4% |
| PF | 2.00 | 2.18 |
| Max DD | 6.0R | 3.6R |
| Average win / loss | +1.16 / −1.16 | +1.15 / −1.15 |
| Years | 2016 −0.9, 2017 −0.7, 2018 +0.3, 2019 +7.9, 2020 +5.8, 2021 +3.9 (4 of 6 positive) | 6 of 6 positive (2016–2018: +0.4 / +0.6 / +0.3) |
| SPY / QQQ | +9.1 (PF 2.68) / +7.1 (PF 1.66) | — |
| Costs | 2.9R; median 5.9% of risk. The ≥ 10% band: 9 trades, −4.6R | — |

### 5. Dependence on overnight holding, gaps and large winners
**Profit depends on a few overnight trades.**
- Intraday trades lose −1.5R. Overnight holding adds +14.7R of the +16.2R.
- The top 5 trades carry +12.7R. Without them the cohort is +3.5R; without the top 10, **−2.9R**.
- All of the top 6 were held overnight; each captured gaps of +1.3R to +3.5R.

**Robustness to the 15 runners.** 4 of B1's 15 dominant runners are in this cohort. Without them: 38 trades, +7.1R, +0.19R per trade, CI [−0.18, +0.54], so zero is not excluded.

### 6. What separates winning from losing transition breakouts before entry
**Nothing robust.** These are medians for 28 winners against 14 losers:

| Feature | Winners | Losers |
|---|---|---|
| Breakout close above the edge | 0.60 ATR | 0.43 ATR |
| Age of the last 1H swing confirmation | 1,138 min | 300 min |

- Fill distance, risk, EMA20 distance, room, area strength, time of day, polarity, freshness, 4H/15m state and volatility are essentially equal.
- Splitting 14 losers further has no statistical power.

### 7. Prior experiments on reversal, structural-break and transition ideas

| Experiment | What it established |
|---|---|
| **SSS** (protected-structure break and replacement on 15m/1H/4H) | **815 trades, −0.129R, PF 0.68, 0 of 6 years positive**, negative at every cost level. Directly contradicts "structural breaks carry an edge" |
| ASRM (structural recovery at support) | 8 qualified opportunities; stopped at feasibility |
| H1 (range fade) | 1 qualified opportunity; stopped at feasibility |
| H2 (structure-first ranges) | 16 qualified opportunities; stopped at feasibility. Its classifier's "transition" label was a residual category, not a positive detection |
| B1 revisions cycle (bearish structure with bearish EMAs admitted) | 63 trades, −12.2R |
| Chart review | Reviewers rated bearish-1H charts higher, but the ratings did not discriminate outcomes |

**No prior experiment confirms a transition edge.** The one that tested structural breaks directly (SSS) failed decisively.

### 8. Does the 15m breakout + 15m confirmation capture transitions?
**It captures the cohort's profit, but not a transition.**
- **Supported:** the 15m confirmation is essential. With A0's 15m confirmation the cohort earns +16.2R (N: 49 trades, +13.4R; V4: 59 trades, +13.9R; these arms overlap A0, so they are not independent). With the direct 5m entry (D5) the same context loses −3.1R over 64 trades.
- **Demonstrated weakness:** the rules never test whether the controlling structure changed. The label comes from a lagging 1H classifier, and the broken level is usually internal.

### 9. Can it be a simple, objective, manually reproducible strategy?
**Yes, mechanically.**
- Rules: B1 V3 unchanged, taken only when the 1H structure is bearish and the 1H EMA alignment is not bearish at the breakout bar.
- No new indicator or threshold is needed.

**But it is not practical on its own.**
- 811 eligible transition opportunities produced 42 trades in six years: **about 7 trades a year** on SPY + QQQ.
- At +0.39R per trade that is about 2.7R a year, before any out-of-sample shrinkage.

### 10. Is there enough evidence to build a standalone strategy?
**No.**
- **Post-hoc selection.** The cohort is the best of roughly 30 subgroups examined after the fact. Its CI lower bound (+0.01R) would not survive correction for multiple comparisons.
- **Small and concentrated.**
  - 42 trades.
  - Profit depends on about 5 overnight trades.
  - Without B1's dominant runners, zero is inside the CI.
- **Contradicted.** The structure × EMA grid gives no market-control mechanism. The direct structural-break strategy (SSS) failed.
- **Confounded.** The overnight bull drift of 2016–2021 is not separated from the context.
- **Already used.** All development data has been used, and the label was found on it.

---

## Independent critical review
- **For the premise:**
  - consistent sign across three overlapping entry variants (A0, N, V4);
  - lower failure rate and higher follow-through, not just luck in the tail;
  - SPY and QQQ both positive;
  - low cost exposure;
  - in-sample metrics that happen to meet every objective.
- **Against the premise:**
  - selection from many cohorts;
  - n = 42;
  - top-5 dependence (ex-top-10 is negative);
  - dependence on overnight gaps;
  - first two setup-book years negative;
  - the interpretation is contradicted (no structure change, no coherent grid, SSS failure);
  - frequency too low to matter on its own.
- **Overfitting risk: high.** Its in-sample numbers meet every objective (66.7% win rate, +0.39R, PF 2.0, DD 6R). That is what one should expect from the best of many post-hoc cohorts, and it is not evidence of an edge.
- **Further development-data work cannot settle it.** Another rule design, sweep or redefinition on 2016–2021 would only fit the same 42 trades more closely.

---

## Recommendation (one decision)
**Do not develop a standalone structural-transition strategy.**

The only test that could change this conclusion: one pre-registered out-of-sample confirmation of the cohort exactly as it stands.
- Rules: B1 V3 A0 × R3, unchanged, restricted to the existing transition label. No other change of any kind.
- Data: the reserved 2022–2024 reference period, used once. This requires your explicit authorization to access reserved data.
- Pass/fail criteria frozen beforehand.

**If it does not confirm a positive, non-concentrated result, close the B1 breakout programme.** In that case, state plainly that no sufficiently profitable strategy has been established.

Nothing is implemented or run pending your decision.
