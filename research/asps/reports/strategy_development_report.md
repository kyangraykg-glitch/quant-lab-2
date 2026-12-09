# SPY and QQQ strategy development
**Final selection: B1, long swing.** B1 reproduced from the development minute data and passed all eleven promotion gates against A2. Eight additional configurations ran and none qualified. The cycle used 12 of the 15 authorized executable configurations, including the four completed before this continuation. B3, G2, and H1 were skipped.

B1 improved executable stressed expectancy from **+0.1518R to +0.2415R**, increased portfolio net profit from **+74.51R to +88.38R**, and reduced maximum drawdown from **30.66R to 22.65R** versus V3_D. The previously examined 2022–2024 reference produced **+39.60R** across 204 executable trades at **+0.1941R per trade**. This cycle established a stronger historical long-swing configuration. Independent prospective evidence remains pending.

## Benchmark and final selection

| Sample / cost | Trades | Trades / mo. | Win | Exp. R | PF | Net R | Max DD R | DD days | Loss streak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3_D overall, base | 564 | 7.83 | 55.3% | +0.1927 | 1.405 | +108.69 | 21.83 | 1111 | 8 |
| V3_D portfolio, base | 491 | 6.82 | 55.4% | +0.1903 | 1.399 | +93.44 | 22.38 | 1074 | 8 |
| V3_D overall, stress | 564 | 7.83 | 55.3% | +0.1533 | 1.310 | +86.46 | 30.48 | 1265 | 8 |
| V3_D portfolio, stress | 491 | 6.82 | 55.4% | +0.1518 | 1.306 | +74.51 | 30.66 | 1265 | 8 |
| B1 overall, base | 411 | 5.71 | 56.5% | +0.2553 | 1.550 | +104.91 | 20.37 | 1115 | 7 |
| B1 portfolio, base | 366 | 5.08 | 57.6% | +0.2781 | 1.612 | +101.77 | 19.18 | 1064 | 6 |
| B1 overall, stress | 411 | 5.71 | 56.5% | +0.2181 | 1.453 | +89.65 | 24.67 | 1195 | 7 |
| B1 portfolio, stress | 366 | 5.08 | 57.6% | +0.2415 | 1.513 | +88.38 | 22.65 | 1190 | 6 |

B1 and the final retained strategy are identical. Base costs are $0.02/share round trip and stress costs are $0.04/share round trip. Each trade is normalized by its original filled-price-to-stop distance. Maximum drawdown is measured on the exit-ordered cumulative R curve. Duration is the longest underwater period in calendar days, including a still-open drawdown at the sample end. Frequency uses the span between the first and last trade months. Portfolio exhausts at one position per ETF and two total.

The CSV rerun exactly reproduced the prior ledger's scalar metrics for V3_D, A1, A2, B1, and B2. The four candidate trade files reconciled row by row on instrument, opportunity, path, decision and exit timestamp, entry, stop, target, risk, gross R and exit reason. The original V3_D comparison was to its stored metric ledger. Development input checksums and frozen V2/V3/V4 source checksums passed. The frozen comparison adapter excludes the last three development sessions and uses round-trip float parsing. It requires the twelve specifically authorized SPY/QQQ development minute files.

## Configuration ledger

| Config | Compared with | Trades | Win | Exp. R | PF | Net R | DD R | Port. exp. | Port. net R | Port. DD | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | V3_D | 524 | 55.3% | +0.1684 | 1.346 | +88.22 | 26.41 | +0.1666 | +75.78 | 27.80 | Fail (2) |
| A2 | V3_D | 501 | 55.7% | +0.1817 | 1.376 | +91.05 | 28.98 | +0.1769 | +77.30 | 28.46 | Pass |
| B1 | A2 | 411 | 56.4% | +0.2181 | 1.453 | +89.65 | 24.67 | +0.2415 | +88.38 | 22.65 | Pass |
| B2 | A2 | 485 | 56.1% | +0.1928 | 1.401 | +93.49 | 29.50 | +0.1858 | +79.15 | 29.64 | Fail (4) |
| C1 | B1 | 397 | 57.2% | +0.2296 | 1.485 | +91.16 | 20.02 | +0.2617 | +92.92 | 19.85 | Fail (1) |
| C2 | B1 | 398 | 57.3% | +0.2314 | 1.490 | +92.10 | 20.02 | +0.2637 | +93.86 | 19.85 | Fail (1) |
| D1 | B1 | 411 | 56.4% | +0.0813 | 1.251 | +33.41 | 21.95 | +0.0864 | +32.15 | 21.97 | Fail (7) |
| D2 | B1 | 411 | 54.7% | +0.1932 | 1.440 | +79.41 | 22.94 | +0.2116 | +77.64 | 21.70 | Fail (6) |
| E1 | B1 | 372 | 57.8% | +0.2396 | 1.508 | +89.13 | 25.68 | +0.2483 | +84.92 | 25.38 | Fail (3) |
| F1 | B1 | 286 | 47.9% | -0.1102 | 0.808 | -31.51 | 46.44 | -0.1002 | -27.15 | 43.20 | Fail (6) |
| F2 | B1 | 282 | 48.6% | -0.0958 | 0.831 | -27.02 | 44.98 | -0.0849 | -22.66 | 41.74 | Fail (6) |
| G1 | B1 | 275 | 56.0% | +0.0478 | 1.126 | +13.16 | 15.43 | +0.0663 | +16.96 | 12.89 | Fail (1) |

- **A1** failed the +0.02R improvement and largest-gain-year exclusion gates. **A2** passed all eleven. **B1** passed all eleven against A2. **B2** failed expectancy improvement, setup drawdown, improved years and portfolio drawdown. B3 required both independent B candidates to qualify.
- **C1 and C2** failed only the +0.02R minimum improvement. Their gains were +0.01148R and +0.01328R. The portfolio net R gains were +4.54R and +5.48R. The retest evidence is directionally encouraging and the prespecified gate still controls selection.
- **D1** failed seven gates and **D2** failed six. Results below explain the balance of protected losses and interrupted winners.
- **E1** improved overall setup expectancy by +0.02147R. It increased setup drawdown to 25.68R and portfolio drawdown to 25.38R. The family B subset went from 52 trades at −0.0329R to 11 at −0.3092R. I predeclared a family B improvement check to operationalize the requirement for family-specific support. E1 also failed two original V4 gates independently.
- **F1 and F2** cleared the distinct-trade minimum and failed the other six standalone gates. They used the same opportunity rules and changed bearish momentum only. **G1** passed six of seven, with stressed PF 1.126 versus the 1.20 floor. G2 required a qualifying bearish swing configuration. H1 required at least one qualifying additional pathway.
- Thresholds used unrounded values. Eligibility never depended on win rate alone. The package contains gate-by-gate results and largest incremental gain years.

## Setup, instrument and regime breakdown

| Period | Dimension | Group | Trades | Win | Exp. R | PF | Net R | DD R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 development | path | continuation | 52 | 44.2% | -0.0329 | 0.946 | -1.71 | 9.37 |
| B1 development | path | immediate | 155 | 59.4% | +0.2841 | 1.622 | +44.04 | 15.83 |
| B1 development | path | retest | 204 | 57.4% | +0.2320 | 1.497 | +47.32 | 10.92 |
| B1 development | instrument | QQQ | 191 | 53.9% | +0.1704 | 1.340 | +32.54 | 20.13 |
| B1 development | instrument | SPY | 220 | 58.6% | +0.2596 | 1.559 | +57.11 | 14.49 |
| B1 development | year | 2016 | 72 | 44.4% | -0.1428 | 0.765 | -10.28 | 21.95 |
| B1 development | year | 2017 | 53 | 50.9% | -0.0533 | 0.896 | -2.83 | 8.23 |
| B1 development | year | 2018 | 70 | 54.3% | +0.0884 | 1.181 | +6.19 | 9.72 |
| B1 development | year | 2019 | 64 | 67.2% | +0.5546 | 2.455 | +35.49 | 5.92 |
| B1 development | year | 2020 | 73 | 57.5% | +0.4914 | 2.045 | +35.87 | 4.10 |
| B1 development | year | 2021 | 79 | 63.3% | +0.3191 | 1.745 | +25.21 | 10.20 |
| B1 reference | path | continuation | 41 | 63.4% | +0.4072 | 2.083 | +16.69 | 2.39 |
| B1 reference | path | immediate | 77 | 59.7% | +0.2620 | 1.675 | +20.17 | 4.42 |
| B1 reference | path | retest | 108 | 63.0% | +0.2557 | 1.580 | +27.62 | 15.79 |
| B1 reference | instrument | QQQ | 111 | 64.0% | +0.3566 | 1.917 | +39.58 | 5.00 |
| B1 reference | instrument | SPY | 115 | 60.0% | +0.2166 | 1.501 | +24.91 | 14.71 |
| B1 reference | year | 2022 | 64 | 60.9% | +0.3175 | 1.722 | +20.32 | 6.33 |
| B1 reference | year | 2023 | 94 | 59.6% | +0.1613 | 1.353 | +15.16 | 6.54 |
| B1 reference | year | 2024 | 68 | 66.2% | +0.4265 | 2.327 | +29.00 | 5.45 |

B1 is entirely long swing. The retained immediate breakout and retest paths were profitable in development. The inherited family B component remains in the frozen B1 configuration for reproducibility and warrants separate tracking. The package includes base and stressed breakdowns of each new candidate by path, direction, instrument, year and holding mode.

| Development config | Setup expectancy and 95% interval | Portfolio expectancy and 95% interval |
| --- | --- | --- |
| V3_D | +0.1533 [+0.0347, +0.2815] | +0.1518 [+0.0277, +0.2867] |
| B1 | +0.2181 [+0.0629, +0.3724] | +0.2415 [+0.0869, +0.4027] |
| C1 | +0.2296 [+0.0775, +0.3925] | +0.2617 [+0.1041, +0.4256] |
| C2 | +0.2314 [+0.0764, +0.3950] | +0.2637 [+0.1123, +0.4293] |
| D1 | +0.0813 [-0.0254, +0.1822] | +0.0864 [-0.0152, +0.1864] |
| D2 | +0.1932 [+0.0563, +0.3392] | +0.2116 [+0.0719, +0.3622] |
| E1 | +0.2396 [+0.0818, +0.3996] | +0.2483 [+0.0868, +0.4078] |
| F1 | -0.1102 [-0.2650, +0.0411] | -0.1002 [-0.2554, +0.0475] |
| F2 | -0.0958 [-0.2443, +0.0679] | -0.0849 [-0.2316, +0.0730] |
| G1 | +0.0478 [-0.0605, +0.1705] | +0.0663 [-0.0408, +0.1852] |

These are the inherited weekly block bootstrap intervals. Cross-instrument trades in the same week are resampled together. The intervals describe sampling uncertainty conditional on a rule and do not account for selection across configurations. Drawdowns are in R units under equal per-trade risk. The B1 development portfolio spent up to 1,190 calendar days underwater, a substantial practical limitation despite the smaller peak-to-trough loss.

## Trade replacement and management

| Candidate vs B1 | Excluded non-winners | Excluded winners | Delayed | Earlier | New winners | New non-winners |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | 10 | 6 | 0 | 0 | 1 | 1 |
| C2 | 10 | 6 | 0 | 0 | 2 | 1 |
| D1 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | 0 | 0 | 0 | 0 | 0 | 0 |
| E1 | 26 | 19 | 0 | 0 | 2 | 4 |
| G1 | 66 | 78 | 2 | 0 | 5 | 3 |

Across V3_D → B1, 81 non-winners and 75 winners disappeared, 43 entries shifted later and one shifted earlier. Three new non-winners emerged through the inherited lifecycle and arbitration. These were full reruns on chronological bars. The setup-level and executable-portfolio matched files record opportunities that appeared, disappeared, or changed timing. The portfolio comparisons also capture capacity and duplicate effects.

| Candidate | Cost × | Updates | Changed exits | Losses reduced | Losses to ≥ BE | Winners impaired | Winners to ≤ BE | Loss R saved | Win R lost | Net Δ R | Median min. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | 1 | 272 | 126 | 55 | 52 | 70 | 70 | +62.82 | -114.66 | -51.99 | 79.0 |
| D1 | 2 | 272 | 135 | 55 | 52 | 79 | 79 | +64.88 | -120.96 | -56.24 | 77.0 |
| D2 | 1 | 190 | 55 | 32 | 5 | 21 | 11 | +21.54 | -31.73 | -10.25 | 121.0 |
| D2 | 2 | 190 | 55 | 32 | 5 | 21 | 12 | +21.54 | -31.73 | -10.25 | 121.0 |

B1 median hold was 126 minutes. In the stressed D1 path, 231 regular stops, 15 stop gaps, 129 +1R exits, 23 target gaps and 13 EMA exits closed the trades. D2 recorded 166 regular stops, 22 stop gaps, 167 +1R exits, 43 target gaps and 13 EMA exits. Both walked the minute bars, checking executable exits before recognizing progress from the completed minute. Each candidate's price or exit-time changes occurred on trades with a stop update. D1 used a separate cost-adjusted stop for each cost case. The diagnostic counts classify negligible floating-point residuals around zero as breakeven.

F1/F2 simulate short balances in the underlying ETFs with mirrored direction, common friction and no borrow fee, short availability or dividend debit model. Combining their already-simulated trades with B1 under the inherited capacity limits produced +61.23R and +65.72R, versus B1's +88.38R. These are combination diagnostics for F1/F2. Both increased drawdown to 26.97R. No short path qualified for final integration. The results establish no put-option or futures P&L.

G1 respected the inherited 1.5 ATR stop cap and flat-at-15:55 ET convention, with the equivalent five-minute adjustment on early closes. Its portfolio returned +16.96R with 12.89R drawdown, compared with +88.38R and 22.65R for B1 swing. Short hold duration cut risk exposure and also cut expectancy and total R.

## Frozen B1 chart rules

1. **Mark location.** Use only confirmed 1H and 4H structures, prior day/week highs and lows, and eligible 1H swing trendlines. Build the existing ATR-based zones and significance score. A zone needs at least two significance points for a family A breakout. The 4H state contributes to the inherited grade.
2. **A immediate breakout.** A completed 15m close crosses a significant zone edge or eligible trendline by at least 0.15 ATR15. Reject when the 1H structure and loose EMA alignment both oppose the trade. The break bar must show directional body ≥30% of its range and close in its favorable half. The initial trigger is the break bar high. A later 15m trigger must close strictly above it and in its own favorable half. Set invalidation 0.25 ATR15 below the broken edge using the break bar ATR.
3. **A retest.** Within the inherited 16-bar window, price trades to within 0.25 ATR15 of the broken edge and closes back above it. Use the retest bar high as the next trigger and the lower of its low and the edge as invalidation. A completed close at least 0.15 ATR15 through the broken edge ends the opportunity. B1 retains the original retest without the C1/C2 filter.
4. **B continuation.** In favorable 1H structure with alignment that does not oppose it, start from a confirmed 15m fractal high setting the inherited 26-bar extreme. Look for the existing loss of momentum or weakening during the correction. The correction must be 0.75–6.0 ATR15 deep and reach within 0.35 ATR15 of a zone at least 0.5 ATR15 below the leg extreme. The trigger is the highest high since the correction low and invalidation is the correction low. The inherited 30-bar window, 1H swing invalidation and new leg ending rules apply.
5. **Entry readiness.** On a completed 15m trigger close require EMA5 > EMA9, completion of warm-up, close at least 0.5 ATR15 above EMA20, and a state other than consolidation. The close must be no more than 0.5 ATR15 beyond the trigger. Take the next executable minute open inside that session after a 09:45–15:30 ET decision. The qualification uses the sampled next-open fill.
6. **Risk and management.** Stop at invalidation minus 0.05 decision ATR15. B1 requires natural stop distance strictly greater than 1.0 ATR15, at least the frozen floor of max(0.4 ATR15, $0.20), and at most 2.5 ATR15. Reject insufficient room if a significant opposing zone starts inside 1R. Take full profit at +1R, close on the next executable open after opposing 15m EMA alignment, or flatten five minutes before the third session close. A gap can execute beyond a stop or target. Preserve original R.
7. **Opportunity and portfolio.** Allow one fill per opportunity. Rearm according to the frozen 0.1 ATR change rule. Apply existing time and family duplicate priorities before taking up to one position per instrument and two total. The historical run grades chart alignment with the inherited grade only.

Read the setup as *forming* when the structural opportunity exists, *incomplete* while a required trigger or confirmation is missing, *qualified* when executable checks pass, and *executed* after a modeled fill. A trigger can become *stale* when it no longer qualifies within its execution window. *Invalidated* and *expired* are terminal outcomes. The exports retain structural location, acceptance, momentum, freshness, stop distance, target room and post-entry behavior as separate evidence. Their state records follow the inherited lifecycle and do not exhaustively tag every suppressed row as stale. Natural stop distance and area extension are correlated and receive no separate additive grade. The inherited grade has no demonstrated A+/A/B/C calibration.

## Once-only reference evaluation

| Sample / cost | Trades | Trades / mo. | Win | Exp. R | PF | Net R | Max DD R | DD days | Loss streak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 overall, base | 226 | 6.28 | 62.0% | +0.3014 | 1.745 | +68.11 | 6.48 | 136 | 4 |
| B1 portfolio, base | 204 | 5.67 | 59.3% | +0.2098 | 1.487 | +42.80 | 6.65 | 136 | 4 |
| B1 overall, stress | 226 | 6.28 | 62.0% | +0.2853 | 1.694 | +64.49 | 6.54 | 161 | 4 |
| B1 portfolio, stress | 204 | 5.67 | 59.3% | +0.1941 | 1.444 | +39.60 | 6.88 | 161 | 4 |

Reference results use the same frozen strategy for both friction levels and the same split-adjusted minute source. A run receipt was written before reading the minute files, after the selection and executable code hashes were recorded. We used 2016–2021 context for warm-up, the authorized reserved-session lists, and no data after 2024. The 2022–2024 period was previously examined and provides a reference check. The development portfolio and the reference portfolio returned positive results under stress. Reference portfolio expectancy was lower than development expectancy, even though the reference setup-level return was stronger. Capacity and trade overlap matter.

The preferred win rate, stressed PF and +0.30R expectancy targets were missed on both executable portfolio samples. Reference setup-level results came closest at 61.9%, 1.694 PF, and +0.2853R. The long-swing portfolio has two supported breakout paths in these historical samples. Bearish, intraday, standalone continuation, options and futures profitability remain unestablished. Daily/session gaps, long development drawdown duration, selection uncertainty, correlated ETFs and friction sensitivity remain material weaknesses. The next-open risk and target check is reproducible in the simulator. A future execution design needs an executable order and fill-time decision rule for cases where the real opening print differs from the estimate.

## Verification and limitations

The development-only strategy test run passed **26 tests**. A prefix audit checked 12,261 completed feature bars and 374 pre-cut trade decisions and outcomes across C1, C2, D1, D2, E1, F2 and G1. The tests covered mirrored retest and protection signs, exact .50 ATR retest equality, confirmation timing, stale recovery crosses, same-minute ambiguity, next-executable-minute stop changes and gaps. Production assertions checked one entry per opportunity, next available minute, natural original risk, reserved decision exclusion and G1 same-session liquidation. Matching checks verified the final B1 trades against the archived development rerun.

The approved reserved-session convention was applied to decision and opportunity eligibility. The frozen structural detector still computes historical candidate events on reserved-session bars while building context. These events remain outside the executable opportunity ledger and can affect later historical context, including inherited level deduplication. Prior trades can be managed and exit there. The archive's sealed replay metadata and legacy holdout were not used. Replay is not independent evidence.

C2 used a conservative interpretation of the specified recovery sequence. The adverse-side pivot had to occur after confirmation of the favorable pivot, and the most recent eligible favorable pivot supplied the trigger. This can omit a recovery in which the adverse pivot forms while the favorable pivot is still confirming. The recorded C2 result belongs to that implementation. No alternative C2 interpretation was run. H's two-mode execution algorithm was not exercised on market data because neither extension qualified. The causality check is a finite prefix comparison. The wider unrelated lab and replay suites were outside the run.

A local test-gated source commit was created at `1f5dbee18d5bed11f981f021649779d4130400a9`. The supplied archive had no repository history or remote, so there was no upstream commit or push. Selected frozen source hashes and the isolated continuation code are included.

## Proposed independent prospective protocol

1. Register the final B1 source hashes, data vendor and adjustment policy, event schema, start timestamp and evaluation horizon before the first eligible observation. Start on the first full session after explicit protocol activation. Keep the two ETFs, 15m decisions, three-session limit, setup eligibility and cost multipliers fixed. Preserve previously recorded prospective protocols.
2. Run in observation and paper mode. Log every decision with closed-bar inputs and the active qualification state, including rejected, duplicate and capacity-blocked decisions. Log first executable quotes, modeled and observed shadow fills, commissions, slippage, rejected orders, stop/target/EMA/time exits and outages. Keep locked append-only timestamps. Handle missing data under a predeclared gap policy and retain outages in the denominator.
3. Predeclare one review after at least 12 months and 100 distinct portfolio trades, extending without parameter changes to at most 24 months if sample size is short. A shorter or smaller usable sample receives an inconclusive label. Measure stressed expectancy, PF, total R, drawdown magnitude and duration, longest losing streak, both ETF slices and breakout-path performance. Use synchronized weekly blocks for intervals and compare with the predeclared cost cases.
4. Proposed minimum review gates are positive stressed executable expectancy with its 95% block interval above zero, PF ≥1.20, positive expectancy for both ETFs, and max drawdown no larger than the historical B1 portfolio's 22.65R. Report the aspirational 65–75% win rate, PF ≥1.75 and +0.30R expectancy separately. Any rule change ends this frozen protocol and would need a new untouched observation window. This proposal is inactive. No prospective trades have been backfilled and no live orders were placed.
