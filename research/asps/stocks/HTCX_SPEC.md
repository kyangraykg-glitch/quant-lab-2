# HTCX: frozen HTC-A on the stock universe. Evaluation protocol (frozen before any 30-minute stock bar is downloaded)

**Date:** 2026-12-22. **Authority:** owner directive of 2026-12-22 (Option 1).

**Universe:** `UNIVERSE_SPEC.md` (40 stocks, fixed). **Data:** amendments 7 and 7a.

**Unchanged:** HTC-A, HTC-B, IM (NOT SUPPORTED) and every earlier result.

## 1. Question

Does frozen HTC-A, unmodified, produce profitable and sufficiently frequent opportunities across a survivorship-free universe of liquid US stocks?

And are those opportunities distinct, rather than one market event seen 40 times?

The sector-ETF expansion diluted HTC. That is the prior; improvement is not assumed.

## 2. Strategy (no modification)

HTC-A as frozen (`htc2_contract.json`, management A):
- HTC v1 V30 recognition, entry, cancellations and initial stop (`htc.scan(I, "30m")`, `htc.simulate`).
- 50% exits at H. The runner uses a structural stop on confirmed 4h higher lows, target T2 = H + (H − L), and time exits at e+15 and e+30.

Execution contract unchanged:
- next 30m open + $0.02;
- stop-first on ambiguous bars;
- gap-through fills at the open;
- stressed round-trip cost $0.04 per share (base $0.02);
- dividends credited.

**Long-only, as frozen.** The bearish mirror is not part of HTC-A and is not added here.

**Stock data adaptations** (data handling, not strategy; `UNIVERSE_SPEC.md` §3):
- Raw 30m bars.
- Splits, spin-offs and special dividends above 5% are recorded discontinuities.
- Unexplained raw/split ratio jumps are also treated as discontinuities and reported.
- Cash dividends come from corporate actions.
- Delisted instruments end at their last bar.
- Lab5 replay-reserved dates are excluded as decision sessions.

## 3. Books

| Book | Definition |
|---|---|
| **Setup** | Every executable signal on all 40 stocks. No caps. |
| **Portfolio** (criteria book) | `htc.portfolio`: at most one position per instrument; total open risk ≤ 3R; priority by entry time, then trigger end, then symbol. |
| **Account overlay** | Owner rules (§7). Reported separately and never used for the verdict. |
| **Benchmark** | SPY/QQQ HTC-A over the same development years, computed by the same code from existing development data. |
| **Combined** (descriptive) | `htc.portfolio` over the 40 stocks plus SPY/QQQ (SPY and QQQ first, as frozen). |

## 4. Periods

| Period | Window | Run |
|---|---|---|
| Development | Signals 2016-02-01..2021-12-31 (January 2016 is warm-up only). Years 2016 (February–December) through 2021. | Always |
| Confirmation | 2022-01-03..2024-12-31 | Single run, only if development is PASS or INCONCLUSIVE. Data downloaded only then (step U3). |

2025–2026 stays restricted for these stocks.

## 5. Criteria (portfolio book, stressed R)

| Criterion | Requirement |
|---|---|
| C1 | Win rate ≥ 50%. The preferred 65–75% is reported. |
| C2 | Expectancy ≥ +0.30R |
| C3 | Profit factor ≥ 1.75 (2.0+ reported as preferred) |
| C4 | Max drawdown ≤ 15R |
| C5 | ≥ 5 of 6 development years positive, and no year below −3R |
| C6 | Net positive without the 5 best trades, **and** month-block bootstrap 90% lower bound of expectancy > 0 (5,000 reps, seed 0) |
| C7 | Setup-book expectancy minus matched random-entry control expectancy ≥ +0.10R. Control: `htc2_eval.control`, 20 draws per trade, seed 0, same instrument and year, same risk, room and T2 geometry. |
| C8 (frequency) | Setup book ≥ 2.0 executable trades per week on average across development |
| C9 (breadth) | Among instruments with ≥ 5 portfolio trades, ≥ 60% have positive net R, **and** no single instrument contributes more than 30% of the portfolio's positive net R |

**Tiers:**

| Tier | Condition |
|---|---|
| PASS | All of C1–C9 |
| INCONCLUSIVE | All except the C6 bootstrap bound and/or C8 |
| PROMISING | Expectancy ≥ 0.15R, PF ≥ 1.35, win ≥ 45%, excess ≥ 0.05R, positive without the top 5, ≥ 4 of 6 years positive, DD ≤ 20R |
| UNSUCCESSFUL | Otherwise |

**Confirmation:** the same criteria, with C5 requiring ≥ 2 of 3 years positive and no year below −3R. The verdict is CONFIRMED (every criterion) or NOT CONFIRMED.

**No modification** of any HTC rule, and no selection of instruments, years or subsets after results.

## 6. Reported measurements (descriptive, frozen definitions)

**Strategy:** setup and portfolio books, with:
- n, win, expectancy, median, PF, payoff, max DD, net;
- per year;
- longest losing streak;
- trades per week;
- base-cost versus stressed R;
- mean cost in R.

**Per instrument:** portfolio and setup n, win, expectancy, net. Also a count of instruments with positive net.

**Distinctness:**
1. Daily close-to-close return correlations of the 40 over development: median pairwise value, and effective number of independent instruments = (Σλ)² / Σλ² of the correlation matrix.
2. Portfolio-entry clustering: `htc.clusters(window = 5 sessions)` across instruments. Reported as clusters per year, trades per cluster, and the share of entries within ±5 sessions of another instrument's entry.
3. Share of stock portfolio entries within ±5 sessions of an SPY/QQQ HTC-A entry.
4. Mean pairwise correlation of per-instrument monthly R.
5. Effective trades = clusters, compared with raw trades.

**Gaps and events** (no earnings calendar is available):
- share of portfolio trades exiting by `stop_gap`, their mean R, and their total share of losses;
- trades with R < −1.10;
- overnight versus intraday R totals;
- discontinuity exits.

**Exit mix:** exit reasons, T1 rate, median hold, MFE and MAE.

## 7. Account-goal overlay (measurement only; no capital restriction, no leverage)

**Candidates:** the setup book, in order of entry time, then symbol.

**Rules:**
1. One position at a time: no entry while a position is open.
2. At most 3 entries per calendar week.
3. No entry once the week's realized net P&L (trades exited before the entry, in that week) is ≥ the weekly goal.
4. No entry after the week's last two realized trades were both losses.
5. No entry once the account month's realized net P&L is ≥ the monthly goal.

**Sizing:** unleveraged; position notional = the designated capital of the account month.
- Schedule: 500, 500, 1,000, 2,000, 4,000, 8,000, 10,000, 20,000, 40,000, then 40,000 for months 10–12.
- P&L = notional × R × risk / fill (stressed, net of costs and dividends).
- Dollar risk per trade = notional × risk / fill, reported.
- P&L is realized in the week and month of exit. A trade exiting after the window end is booked to the last month.

**Goals:** weekly = 60% of designated capital; monthly = 4 × weekly.

**Windows:** rolling 12-month windows, starting each month from 2016-02 to 2021-01.

**Reported** (as in IM_SPEC §6):
- % of weeks and months meeting the goal;
- mean and median weekly and monthly net;
- losing weeks and months;
- shortfalls;
- longest goal run;
- 12-month net distribution;
- return on designated capital;
- max DD in dollars and as % of maximum capital;
- longest recovery;
- max exposure;
- skip counts.

**Also reported:**
- the constant-$10,000 version;
- **capital required** for each goal: the notional at which mean (and median) weekly net equals 60% of designated capital, with its implied drawdown;
- the average dollar risk per trade at that notional.

**Unrestricted versus overlay:** setup and portfolio totals against overlay totals.

## 8. Procedure

1. The universe list is committed (`universe.json`) before step U2.
2. Data integrity report (counts only).
3. Outcome-blind feasibility: setup counts per instrument-year, with no R.
4. **Independent pre-run audit** of code against this spec. Findings fixed and documented before freeze.
5. Freeze (`htcx_freeze.sha256`), commit and push.
6. Single run (`htcx_eval.py evaluate`). It refuses a second run, changed checksums or uncommitted files.
7. Independent post-run audit of the results.
8. Report, then the ledger entry.

## 9. Pre-freeze clarifications (independent audit, 2026-12-22; no outcome seen)

| # | Audit finding | Resolution |
|---|---|---|
| D1 | Spin-offs missing from Alpaca (MRK/Organon 2021-06-03, IBM/Kyndryl 2021-11-04) | Supplementary discontinuity record (amendment 7b) |
| D2 | Dividends missing after the request's process-date cut-off; GE 2021-06-25 duplicated | Re-requested to 2022-02-28; deduplicated on (symbol, ex-date, rate). Dividend-adjusted/split ratio cross-check added: an unrecorded distribution is inferred (≥ 5% becomes a discontinuity). Limitation: a dividend absent from Alpaca's records altogether (e.g. SBUX 2018-11) is also absent from its adjusted series and stays uncredited, at about 0.5% of price. |
| D3 | Confirmation would crash on instruments with no bars (AGN, CELG) | Dropped from the window and recorded as delisted |
| D4 | Correlations used raw closes (GE reverse split) | Split-adjusted closes; returns on discontinuity sessions excluded |
| D5 | No data checksum manifest | `data_manifest.sha256` over the cache, verified in the run |
| R6 | C9 ambiguity | Top instrument's net R divided by the **sum of positive instrument nets** |
| R7 | Uncommitted-file check covered only this folder | The check now covers all of `research/asps`, and the freeze lists every dependency |
| R8 | A crashed run could be repeated | A "started" record is written first; any later attempt is refused |
| R9 | 5-letter tickers not enumerated | Added from the asset lists (amendment 7b). Universe re-issued under the unchanged rule: CMCSA in, CMG out; GOOGL replaces GOOG as the more liquid class. Limitation: 5-letter tickers absent from the asset lists stay unseen. |
| R10 | BABA daily data truncated | Re-requested without `asof` |
| R11 | Reused FB/PCLN tickers | Records under FB after 2022-06-09 and under PCLN after 2018-02-27 are ignored; META and BKNG map to FB and PCLN |
| R12 | Fixed per-share cost is small for high-priced stocks | Descriptive sensitivity added: an extra 10 bp of price per round trip (not a criterion) |
| R13 | GE ATR inflated after the split | Frozen HTC handling kept; noted as conservative |
| R14 | Recovery measure included run-ups | Measured over drawdown episodes only |
| R15 | Overlay partial weeks | Weeks are the window's calendar weeks ending Friday; exits after the last Friday are booked to the last week. Partial first and last weeks are measured against the full weekly goal (conservative; descriptive). |
