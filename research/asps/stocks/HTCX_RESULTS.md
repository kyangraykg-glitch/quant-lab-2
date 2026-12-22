# HTCX: frozen HTC-A on a 40-stock, survivorship-free universe. Results

**Date:** 2026-12-22. **Spec:** `HTCX_SPEC.md` (§9 lists the pre-freeze audit resolutions). **Universe:** `UNIVERSE_SPEC.md`, `universe.json`.

**Run:** single development run at `914b1f5`; raw evidence committed in `b49f113`.

**Verdict: development UNSUCCESSFUL.** Confirmation (2022–2024) was not run, and that data was never downloaded. HTC-A, HTC-B and IM are unchanged.

The independent post-run audit reproduced every reported figure exactly from the frozen functions and found no discrepancy (§7).

## 1. What was built

**Universe**
- The 40 most liquid US stocks and ADRs by January-2016 median dollar volume, chosen from an exhaustive enumeration of every 1–4-letter ticker as of 2016-01-29, plus the 5-letter tickers in the asset lists.
- **Survivorship:**
  - The probe reached 12 of 12 known non-survivors.
  - Delisted names stay in: AGN ends 2020-05-08, CELG ends 2019-11-20.
  - Reused tickers keep their 2016 identity: FB is Facebook and PCLN is Priceline.
- **Exclusions:** ETFs/ETNs; AAPL, NVDA and TSLA, which were examined earlier.

**Data**
- Alpaca Basic plan, free: about 780 requests in total, with no errors and no charges.
- Integrity rules:
  - discontinuities: splits (GE 1:8, CMCSA 2:1) and spin-offs (GE, PFE, MRK, IBM);
  - dividends complete except where Alpaca has no record at all (e.g. SBUX 2018-11);
  - the BABA 2017 provider gap was repaired;
  - checksum manifest of 267 files.

**Pre-run audit:** an independent audit found 5 defects and 10 risks. All were resolved before the freeze, without any outcome seen.

## 2. Development results (signals 2016-02-01..2021-12-31, stressed costs)

| | Stock portfolio (criteria book) | Stock setup book | SPY/QQQ HTC-A benchmark |
|---|---|---|---|
| Trades | 520 (1.69/week) | 996 (**3.23/week**) | 41 (0.13/week) |
| Win rate | **40.0%** | 39.8% | 51.2% |
| Expectancy | **+0.055R** | +0.074R | +0.652R |
| Profit factor | **1.08** | 1.11 | 2.25 |
| Net | +28.7R | +73.3R | +26.7R |
| Max drawdown | **27.7R** | 48.3R | 6.1R |
| Years positive | 4/6 (2016 −10.4R, 2020 −4.9R) | 5/6 | 4/6 |
| Bootstrap 90% lower bound | −0.060R | −0.032R | +0.229R |

**Criteria:**

| Criterion | Result | Required | Verdict |
|---|---|---|---|
| C1 win rate | 40% | ≥ 50% | fail |
| C2 expectancy | 0.055R | ≥ 0.30R | fail |
| C3 profit factor | 1.08 | ≥ 1.75 | fail |
| C4 max drawdown | 27.7R | ≤ 15R | fail |
| C5 consistency | 4/6 years, worst −10.4R | 5/6, no year below −3R | fail |
| C6 robustness | ex-top-5 +1.2R; bootstrap bound −0.06 | both > 0 | bootstrap fails |
| C7 edge over random entry | +0.061R | ≥ 0.10R | fail |
| C8 frequency | 3.23 setups/week | ≥ 2 | **pass** |
| C9 breadth | 55% of stocks positive | ≥ 60% | fail |

The PROMISING tier also fails, on four conditions. No plausible correction changes the tier.

**Robustness**
- Measured over its 158 independent entry clusters, the edge is +0.18R per cluster, t ≈ 0.7: indistinguishable from zero.
- Adding 10 bp of price per round trip, realistic for high-priced names where $0.04 a share is negligible, turns expectancy to −0.021R (PF 0.97).

## 3. Why it failed

**Earnings and event gaps**
- 12% of portfolio trades exit through a stop by a gap at the open, averaging −1.23R.
- Their loss beyond −1R totals about −31R, more than the entire +28.7R net.
- The five worst trades (−3.3R to −5.2R) are four earnings gaps (CSCO, INTC, PCLN, WMT) and Brexit (DIS).
- SPY/QQQ have no single-company earnings events. Stocks do, and HTC-A has no earnings awareness.

**Overnight versus intraday:** gross R is +43.8R overnight and −7.8R intraday.

**Weak pattern edge:** setup-book expectancy beats matched random entries by only +0.06R. The frozen geometry, calibrated on index ETFs, does not separate good stock entries from random ones.

**Dilution again:** as with the sector ETFs, adding instruments added frequency but not edge.

## 4. Distinctness: are the extra opportunities genuinely different?

| Measure | Result | Reading |
|---|---|---|
| Effective number of independent instruments | **5.2 of 40** | Daily returns of the 40 stocks behave like about 5 independent bets; median pairwise correlation 0.38 |
| Entry clustering | 158 clusters for 520 trades (3.3 per cluster) | Random timing gives about 178 (5–95%: 171–184), so entries are significantly more clustered than chance |
| Shared sessions | 42% of entries share their exact session with another stock's entry | |
| Co-timing with SPY/QQQ | 31% of entries within 5 sessions of an SPY/QQQ HTC-A entry | 23% under random timing |

Some measures are not informative:
- The share of entries within ±5 sessions of another stock's entry (97.7%) carries no information: random timing gives 97.6%.
- The mean pairwise monthly-R correlation (−0.09) is too sparse to read as diversification.

**Conclusion:** the universe does create more opportunities, about 25 clusters a year, roughly four times SPY/QQQ's. Many are partial duplicates of the same market moves. They are distinct enough to count as frequency, but not profitable.

## 5. Per instrument (portfolio net R)

22 of 40 stocks are positive. Best: V +17.1, FB +12.5, KO +8.1, GOOGL +7.9, XOM +7.2. Worst: JNJ −10.9, INTC −9.7, PCLN −9.3, MSFT −8.7, BA −6.8.

No sector or name pattern was selected. Choosing names after the fact would be exactly the selection bias the protocol forbids.

## 6. Account-goal measurements (overlay; measurement only)

The overlay takes one position at a time, at most 3 entries a week, with goal and loss stops; unleveraged; 60 rolling 12-month windows.

| Measure | Designated-capital schedule | Constant $10,000 |
|---|---|---|
| Weeks meeting the goal | 0% | 0% |
| Months meeting the goal | 0% | 0% |
| Mean / median weekly net | $18 / $0 | $12 / $0 |
| Mean / median monthly net | $79 / $1 | $53 / $59 |
| Losing weeks / months | 20% / 42% | 20% / 38% |
| 12-month net (min / median / max) | −$11,988 / +$1,649 / +$7,766 | −$2,362 / +$792 / +$3,311 |
| Max drawdown (median / worst) | $2,126 / $12,379 (31% of $40k max capital) | $1,027 / $3,850 |
| Longest recovery (median / worst) | 119 / 292 days | — |
| Trades taken | about 27 per year (0.52/week) | same |

**Position limit:** "one position at a time" skipped 8,259 candidate entries. The weekly 3-trade cap and the goal stops never bound.

**Capital required for the goals:** mean weekly net is 0.12% of notional, so the 60%-per-week goal would need about **491× the designated capital** in unleveraged notional ($19.7M per $40k designated), with an implied worst drawdown of 38.5% of that notional. On the median week the goal is unattainable, because the median is zero.

These goals cannot be reached without leverage, which the rules forbid.

## 7. Independent audits

**Pre-run:** see `HTCX_SPEC.md` §9.

**Post-run:** an independent agent rebuilt instruments, trades, portfolio, control, bootstrap, overlay, benchmark and distinctness from the frozen code. Every figure reproduced. It also confirmed:
- portfolio constraints: maximum open risk before any entry 2.0R, cap 3R;
- no trade outside the window or spanning a discontinuity;
- every dividend credited;
- the benchmark identical to the earlier HTC2 management-A record.

Its only correction was the reading of the 97.7% co-entry share, now reported as uninformative (§4).

## 8. Limitations

- **No point-in-time earnings calendar** (SEC not reachable). Earnings gaps are priced realistically by the gap-through rule but cannot be avoided or tagged precisely.
- **5-letter tickers missing from the asset lists** remain unseen.
- **Dividends** absent from Alpaca's records are uncredited (small).
- **Historical option liquidity** before 2024 cannot be checked.
- **Lab5 replay-reserved dates** were excluded as decision sessions for every stock (486 signals), as for the sector ETFs.

## 9. What this does and does not establish

**Established:**
- Frozen HTC-A, an index-ETF continuation pattern, does not carry its edge to liquid single stocks under realistic execution.
- Earnings and event gap risk alone outweighs the thin pattern edge.

**Not established:**
- It does not show that stock-universe strategies cannot work.
- A stock-specific strategy (earnings-aware, gap-aware, possibly short as well as long) would be a new design, not an HTC modification.
- Any such design would need its own frozen spec and the untouched 2022–2024 stock data, which remains unused.
