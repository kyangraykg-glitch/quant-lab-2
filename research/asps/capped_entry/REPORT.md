# ASPS: 0.25R capped entry and outcome-blind qualification audit (development 2016–2021)

**Verdict: research-foundation improvement. No credible edge.** The capped entry meets the pre-registered
"improvement" definition: portfolio stressed expectancy per trade rose from −0.1059 R to −0.0534 R, and stressed net R rose from
−21.29 R to −18.07 R. It still fails 5 of 10 promotion gates, and stressed expectancy remains negative on SPY, QQQ and pooled.
The improvement does not come from the newly admitted orders (146 admitted-by-cap fills, −4.65 R). It comes mainly from capacity displacement of 10 losing control trades (+6.71 R).

Pre-registration commit: 946d60f (`freeze.json`, `PREREGISTRATION.md`), made before any run.
`freeze.json` SHA-256 is recorded in `evidence/run/results.json` and `evidence/audit/audit.json`.

## 1. Benchmark reconciliation (asserted in the same run)
The control is `corrected_execution_foundation`:
- 201 portfolio trades, a row-exact match to the release evidence;
- stressed −21.286623 R;
- 405 orders submitted, 201 filled and 204 canceled;
- 820 qualification rejections;
- setup book: 217 trades.

## 2. Comparison (stressed at 0.04 $/sh round trip unless noted)

| | Control setup | Capped setup | Control portfolio | **Capped portfolio** |
|---|---|---|---|---|
| Orders submitted | 439 | 406 | 405 | 356 |
| Filled / canceled | 217 / 222 | 387 / 19 | 201 / 204 | 338 / 18 |
| Capacity-blocked | – | – | 68 | 107 |
| Trades | 217 | 387 | 201 | 338 |
| **Expectancy (R/trade)** | −0.0928 | −0.0631 | −0.1059 | **−0.0534** |
| Week-block 95% CI | [−0.259, 0.073] | [−0.196, 0.072] | [−0.263, 0.061] | [−0.174, 0.070] |
| Net R (stress) | −20.15 | −24.44 | −21.29 | −18.07 |
| Net R (base 0.02) | −12.82 | −11.24 | −14.57 | −6.69 |
| Gross R / friction R | −5.48 / 14.66 | +1.96 / 26.40 | −7.86 / 13.42 | +4.69 / 22.75 |
| Win rate | 47.9% | 52.7% | 47.3% | 53.3% |
| Profit factor | 0.837 | 0.885 | 0.817 | 0.902 |
| Avg win / avg loss (R) | 0.997 / −1.096 | 0.921 / −1.161 | 1.000 / −1.097 | 0.921 / −1.164 |
| Realized DD (R) | 40.19 | 49.46 | 37.82 | 36.84 |
| Marked RTH-close DD (R) | 42.01 | 51.72 | 39.48 | 38.92 |
| Longest underwater (days, unrecovered) | 2132 | 2175 | 2132 | 2175 |
| SPY / QQQ expectancy | −0.163 / −0.008 | −0.038 / −0.094 | −0.191 / −0.005 | −0.053 / −0.054 |
| Positive years | 2/6 | 3/6 | 2/6 | 4/6 |
| Raw overnight gap movement (R)¹ | +44.75 | +64.18 | +39.34 | +56.15 |

¹ Raw open − prior close inside each holding, *not* realized P&L: target-capped exits truncate favorable gaps. The realized overnight component of the capped portfolio is +2.63 R, below a matched long-drift expectation of +19.01 R (see `OVERNIGHT.md`).

The setup book's total stressed net R got *worse* (−20.15 → −24.44 R), even though its per-trade expectancy rose. Drawdown is also larger there.

**Promotion gates, capped portfolio:**

| Gate | Result |
|---|---|
| ≥100 trades | pass (338) |
| ≥25 per ETF | pass (185 SPY / 153 QQQ) |
| Stressed expectancy > 0 on SPY, QQQ and pooled | fail (−0.053, −0.054, −0.053) |
| PF ≥ 1.20 | fail (0.902) |
| ≥4/6 positive years | pass (4) |
| Lower week-block CI > 0 | fail (−0.174) |
| Realized DD ≤ 37.82 R | pass (36.84) |
| Marked DD ≤ 39.48 R | pass (38.92) |

**Annual stressed net R (portfolio):**

| Year | Control | Capped | Trades (control → capped) |
|---|---|---|---|
| 2016 | −8.70 | −25.43 | 38 → 66 |
| 2017 | −12.52 | −9.24 | 20 → 38 |
| 2018 | −6.67 | +3.09 | 27 → 57 |
| 2019 | −1.09 | +5.13 | 33 → 48 |
| 2020 | +7.54 | +2.65 | 44 → 64 |
| 2021 | +0.15 | +5.74 | 39 → 65 |

The capped 2016 result alone is −25.4 R.

**Setup (portfolio):**

| Setup | Control | Capped |
|---|---|---|
| A immediate | 78 trades, −0.122 | 136 trades, +0.033 |
| A retest | 104 trades, −0.064 | 177 trades, −0.117 |
| B (all area notes) | 19 trades, −5.13 R | 25 trades, −1.82 R |

**Exits (capped portfolio):**

| Exit | Trades | Net R |
|---|---|---|
| target | 135 | +124.2 |
| target gap capped | 44 | +41.2 |
| stop | 117 | −129.6 |
| stop gap | 21 | −42.0 |
| EMA open | 21 | −12.0 |

**Entry diagnostics** (in planned R; recorded only, never used for decisions):

| Fills | Entry deterioration (mean) | Fill risk | Target room | Realized reward/risk |
|---|---|---|---|---|
| Control fills (all inside the 0.02 limit) | −0.063 (better than the anchor) | 0.937 | 1.063 | 1.145 |
| Capped fills common with control | identical | identical | identical | identical |
| Newly admitted fills | +0.075 (median 0.065, max 0.209) | 1.075 | 0.925 | 0.863 |

Newly admitted fills sacrificed a cumulative 12.4 R of entry price versus the anchor.

## 3. Matched attribution (portfolio, Δ stressed net R = +3.22 R, exact decomposition)

| Component | n | Δ net R |
|---|---|---|
| Common, same signal (fill identical in all 174) | 174 | 0.00 (entry 0.00, exit 0.00) |
| Common opportunity, filled on a different signal | 17 | +0.33 |
| New: control order on the same signal canceled; admitted by the cap | 146 | −4.65 (85 wins) |
| New via path change | 1 | +0.84 |
| Displaced control trades (capacity or opportunity consumed) | 10 | +6.71 (they were −6.71 R) |
| **Total** | | **+3.22** |

- **Setup book** (no capacity), Δ = −4.29 R:
  - 198 common trades unchanged;
  - 19 earlier entries, −0.09;
  - 169 admitted fills, −5.06 R;
  - 1 other new fill, +0.86;
  - no displacements.
- **Newly filled keys in the portfolio (164 by signal key):**
  - gross +12.65 R, net +1.54 R;
  - SPY +6.83 R (90 trades), QQQ −5.29 R (74 trades);
  - A immediate +12.51 R, A retest −11.05 R;
  - 2016: −17.84 R.
- These splits are descriptive. They were not used to choose anything, and no cap level or setup filter was varied.

Plain reading:
- Cancellations fall from 204 to 18, and 146 fills are admitted on the very signal whose control order was canceled.
- Those fills enter on average 0.075 R worse, and realize ≈0.86:1 to a fixed 1R target. Their gross gain does not cover the stressed friction.
- The headline improvement depends on capacity interactions (displacement), not on better entries.

## 4. Outcome-blind qualification audit (definitions frozen in 946d60f)

**Ledger reconciliation.** 820 rows; 633 distinct opportunity IDs, which form 634 instrument|ID keys because one ID occurs on both ETFs.

| Reason | Rows | Opportunity keys |
|---|---|---|
| Opposing zone inside 1R | 359 | 298 |
| Natural risk ≤ 1 ATR | 303 | 246 |
| Above 2.5 ATR | 158 | 150 (149 by ID) |

- The recomputed checks agree with the engine reason on all 820 rows.
- 200 rows fail two checks: 98 min+zone and 102 cap+zone.
- 59 opportunities were rejected for more than one reason over their attempts.

**Primary category by row** (opportunity, by first row, in brackets):

| Category | Rows (opportunities) |
|---|---|
| Poor | 420 (343) |
| Close target | 240 (175) |
| Premature | 90 (60) |
| Tight-but-valid stop | 59 (45) |
| Overextended | 11 (11) |
| Unclassified | 0 |

78 opportunities are *mixed*: their rows fall in different categories.

**Primary category by reason:**

| Reason | Poor | Close target | Premature | Tight-but-valid | Overextended |
|---|---|---|---|---|---|
| Natural minimum | 206 | – | 38 | 59 | – |
| Swing cap | 147 | – | – | – | 11 |
| Opposing zone | 67 | 240 | 52 | – | – |

**Flags** (non-exclusive): Close target 559, Poor 420, Tight-but-valid 226, Premature 206, Overextended 27.

**What drives "Poor"** (420 rows):

| Cause | Rows | Note |
|---|---|---|
| Stressed cost ≥ 10% of planned risk | 217 | ρ ≤ $0.40, median $0.27; 145 of them are natural-minimum rejections |
| Two failed checks | 200 | |
| Structure wider than 2.5 ATR even at the trigger level | 131 | 85 of them also have multiple failures |
| Natural risk < 0.5 ATR | 4 | |
| Invalidation at or above the trigger | 0 | |

Swing-cap rejections are therefore mostly wide structure (147), not price extension (11).

**Medians by category:**

| Category | Natural risk (ATR) | Extension (ATR) | Room (R) | Cost (R) | Invalidation depth (ATR) |
|---|---|---|---|---|---|
| Close target | 1.51 | 0.30 | 0.38 | 0.051 | 1.15 |
| Premature | 1.09 | 0.05 | 0.56 | 0.063 | 0.98 |
| Tight-but-valid | 0.90 | 0.20 | 2.69 | 0.070 | 0.62 |
| Overextended | 2.59 | 0.38 | 1.37 | 0.036 | 2.21 |
| Poor | 1.16 | 0.17 | 0.52 | 0.101 | 0.90 |

90 rows have no significant opposing zone at all.

**Cost relative to planned risk** (rows):

| Band | Rows |
|---|---|
| < 0.02 R | 86 |
| 0.02–0.04 | 153 |
| 0.04–0.06 | 131 |
| 0.06–0.10 | 233 |
| ≥ 0.10 | 217 |

**Context** (rows):
- By instrument: SPY 440, QQQ 380. SPY carries most Close-target rows (159 vs 81).
- By family: A 714, B 106. By note: retest 423, immediate 291.
- 1H alignment: bullish in 688 rows. 4H structure: bearish 276, neutral 344, bullish 200.
- Tight-but-valid primary rows appear only from 2018 onward (0 in 2016–2017).

**Lifecycle** (states only, across all attempts of the 634 rejected keys):
- 20 later filled. By first-row category: 8 Poor, 6 Tight-but-valid, 4 Premature, 2 Close target.
- 36 ever canceled; 28 of them canceled after the first rejection. By category: 17 Poor, 5 Premature, 4 Tight-but-valid, 2 Close target.
- 1 opportunity was both canceled and filled later.
- 10 had an order submitted before their first rejection.
- Rejections per key: 478 ×1, 130 ×2, 22 ×3, 4 ×4.
- Final state:

  | Final state | Keys |
  |---|---|
  | Terminal-signal block | 355 |
  | Still rejected | 164 |
  | Stale arm | 91 |
  | Other | 24 |

- No rejected opportunity was simulated and no qualification rule was changed.

## 5. Exact rules and verification
The rules are in `PREREGISTRATION.md` / `freeze.json`, implemented by `capped.py`. The frozen `model.replay` bytecode runs with only `price_plan`
wrapped, and the cap is `close + 0.25·ρ`.

Verified:
- **Benchmark reproduction:** row-exact, plus the counts above.
- **Decision-time limit:** the cap is set inside the plan at the decision event. Arrival uses only the arrival-minute open.
- **Fills:** fill ≤ cap for every trade.
- **Latency:** exactly 1 minute.
- **Unchanged anchors:** stop = I − 0.05·ATR; ρ = close + 0.02 − stop; target = close + 0.02 + ρ; R = (exit − fill)/ρ, asserted on every trade. The cap equals close + 0.25·ρ.
- **Common fills:** all 174 common same-signal portfolio fills are price-identical to the control.
- **Integrity:** no reserved-session trades; unique opportunities; target exits at the target; no same-ETF overlap; ≤2 concurrent positions.
- **Prefix invariance** (`check_prefix_capped.py`): 526 order-state rows and 54 fills/exits are identical after truncation.
- **Tests:** unit tests 3/3; ASPS regression suites 26 + 26 offline; repository suite 259.

Environment: Python 3.13, pandas 2.2.3, numpy 2.3.5 (pinned per `reproduction-constraints.txt`).

## 6. Pre-registered follow-up proposals (not run)

**Owner decision (2026-12-09): neither P1 nor P2 will be run.** P1 is confounded with calendar regime: planned risk < $0.80 covers 93.9% of 2016 and 100% of 2017 capped trades, the two worst years.

### P1. Cost-share floor on planned risk
- **Limitation and evidence:**
  - Gross R of the capped portfolio is +4.69 R, against 22.75 R of stressed friction. Costs, not direction, dominate the sign.
  - The audit's largest Poor driver is cost ≥ 10% of ρ (217 rows).
  - 195 of the 338 capped portfolio trades have ρ < $0.80 (a count only; their outcomes were not examined).
- **Exact causal rule:** at decision, additionally reject if `0.04/ρ > 0.05`, i.e. ρ < $0.80, where ρ = close + 0.02 − stop. This is a new qualification reason, "cost share above 5% of planned risk", applied after the existing checks. Everything else equals `capped_entry_025R`.
- **Isolated variable:** a single minimum planned risk in dollars.
- **Rationale:** fixed per-share friction is a larger fraction of small-ρ trades. A 5% cost budget is a round value, not fitted.
- **Control:** `capped_entry_025R` portfolio, with matched attribution of removed trades versus freed capacity.
- **Gates:** the same frozen promotion gates. "Improvement" requires both higher stressed expectancy per trade and a lower-CI improvement.
- **Sample adequacy:** about 143 portfolio trades remain if nothing re-fills the freed capacity (SPY ≈ 82, QQQ ≈ 61), so ≥100 and ≥25 per ETF are feasible.
- This changes the min-risk threshold, which is excluded this cycle. It needs explicit authorization.

### P2. Tight-but-valid stop admission
- **Limitation and evidence:** the outcome-blind audit finds 45–48 opportunities with:
  - natural risk of 0.75–1.0 ATR;
  - a coherent invalidation (I < T);
  - acceptance at least 0.10 ATR beyond T;
  - room ≥ 1R (no zone failure);
  - cost < 10% of ρ.

  They are rejected only by the 1 ATR natural minimum. Such rows are absent before 2018.
- **Exact causal rule:** when the *only* failed check is the natural minimum, accept the row if all of the following hold:
  - nat ≥ 0.75 ATR;
  - C − s ≥ max(0.4A, $0.20);
  - ext ≥ 0.10 ATR;
  - cost < 0.10 R;
  - I < T.

  Stop, ρ, target and the capped entry are unchanged.
- **Isolated variable:** the natural-minimum floor, lowered to 0.75 ATR for structurally valid rows only.
- **Control:** `capped_entry_025R`, with matched attribution.
- **Gates:** the frozen promotion gates on the integrated portfolio, plus as increment diagnostics the admitted subset's stressed expectancy and lower CI.
- **Sample adequacy:** inadequate as a standalone book (about 51 rows / 48 opportunities, fewer fills, below ≥100). It can only be judged as an increment. A null result is the likely outcome at this power, and it must not be promoted on an increment alone.
- This is also a min-risk change, excluded this cycle; it needs authorization.

## 7. Deliverables
- `capped_entry/`: source, freeze, pre-registration, tests and prefix check.
- `evidence/run`: orders, trades, diagnostics and matched files for both books and both configurations, plus `results.json`.
- `evidence/audit`: row features, lifecycle and `audit.json`.
- Logs.
- A compressed package with the source, ledgers, trades and evidence.
