# Project status (updated 2026-12-09)

**Objective.** An original, profitable, high-win-rate strategy that the owner can trade by hand and later automate. It is built from price action, market structure, significant areas and 5/9/20 EMAs. Research only: no live orders.

## Established findings

Full detail: `docs/RESEARCH_FINDINGS_AUDIT.md`.
- **Labs 1–6:** no edge survived costs. Long-side gains were mostly drift, and shorts lost every time.
- **Strategy V1:** breakout-retest long, 2× cost +0.13R on 2022–2024. Not recommended: the bootstrap lower bound was below 0.

## Strategy V2_6 (primary candidate)

Frozen in `results/strategy_v2_rules.sha256`. Rules: `strategy/rules_v2.yaml`. Manual version: `docs/strategy_v2_playbook.md`. Results: `docs/strategy_v2_results.md`.

**Configuration:**
- long only, SPY and QQQ;
- setup A (breakout through a significant area or 1h trendline) and setup B (continuation pullback to an area in a 1h uptrend);
- entry on a 15m close above the trigger with EMA5 above EMA9;
- structural stop (cap 2.5 ATR15);
- target is the nearest zone at least 1R away, but the whole position exits at +1R, at the stop, on deterioration, or at 15:55 on the third session;
- one entry per opportunity.

| Period | Trades | Win rate | 2× net | 95% CI | PF |
|---|---|---|---|---|---|
| 2016–2021 (design, selection-biased) | 720 | 50% | +0.08R | [−0.03, +0.20] | 1.27 |
| 2022–2024 (one evaluation; seen before by V1) | 367 | 58.6% | +0.23R | [+0.09, +0.41] | 1.66 |

## Implementation review (`results/strategy_v2_verification.json`): no material defect

- **Exit accounting:**
  - every +1R exit books exactly +1R;
  - every gap exit fills at the open (54 and 21 trades book more than +1R);
  - every stop books −1R, and stop gaps book worse;
  - every fill is at the next minute's open;
  - every stop lies beyond its invalidation point.
- **Causality.** Continuation triggers and correction extremes use completed 15m bars only. This is covered by the truncation tests. In the 2023-06-15 rerun, the population was all V2_6 trades (all families and directions, duplicates included, no session exclusion) decided after 2022-01-01 and exiting more than a day before the cut. 488 of 489 matched. The one miss is a trade whose 3-session holding period ran past the cut.
- **EMA states.** "Unavailable" occurs only in 2016 (the classifier's 250-session window); "na" (1h warm-up or invalid-bar exclusion) occurs in 6 design trades. While 1h alignment is "na" the breakout rejection rule cannot fire: 2 design trades, 0 evaluation trades. Immaterial.
- **Longs under a bearish 1h trend.** 11 design trades and 3 evaluation trades are breakouts entered after a retest, where the 1h trend turned bearish after the break. That follows the frozen rule, which checks the trend only at the break. It is a rule property, not a bug.
- **Drawdowns.** The 44R figure is the 2× cost drawdown of the retained cells (31.3R at base cost). The portfolio level is 25.5R at base and 37.3R at 2×.
- **Post-exit percentages.** The denominator is all trades in the cell set (720 or 367).
- **Chart defects:** cosmetic only ("area none" on setup B titles, crowded labels).

## Validation status

- **Protocol frozen** before any new outcome: `docs/strategy_v2_prospective_protocol.md`, hashed in `results/strategy_v2_prospective_protocol.sha256`.
  - Data from 2026-12-07 only (the logger refuses earlier dates); the first 20 sessions are warm-up.
  - Formal review at 200 trades or 2028-12-31; operational checkpoints at 25 and 50 trades.
- **Logger:** `scripts/strategy_v2_prospective.py`, using the frozen engine unchanged.
  - Append-only records in `results/prospective/`.
  - Tested on cached 2024 data in a scratch folder: open entries are later closed with identical entry and stop.
- **Runner:** `.github/workflows/strategy_v2_prospective.yml`, daily after the close, free GitHub Actions.

## Limitations

- 2022–2024 is not clean, and the V2_6 refinement was chosen after the design runs.
- The win rate (59%) is below the 65–75% goal.
- The classifier-based conditions stay inactive for the first 250 prospective sessions.
- +1R is not the 30% options rule; options and futures validation are later tasks.

## Next required action (owner)

1. Add the repository secrets `ALPACA_API_KEY` and `ALPACA_API_SECRET` in GitHub (Settings, Secrets and variables, Actions).
2. Put `.github/workflows/strategy_v2_prospective.yml` on `main`, because scheduled workflows run only from the default branch.
3. Run it once with "Run workflow" and check `results/prospective/v2_runs.jsonl`.

Until then, running `python scripts/strategy_v2_prospective.py` by hand after any close records the same events. Missed days are recovered on the next run and flagged `late_record`.

## Strategy V3_D (current development benchmark, frozen)

Frozen in `results/strategy_v3_rules.sha256`. Summary and manual rules are in `docs/strategy_v3_results.md`. V3_D is V2_6 plus three rules:
- a displacement entry rule (trigger close at least 0.5 ATR above the 15m EMA20, and no 15m consolidation);
- the structural stop only (never widened to the floor);
- an early exit only when the 15m EMAs turn against the trade.

| Period | Trades | Win rate | 2× net | 95% CI | PF 2× | Max DD |
|---|---|---|---|---|---|---|
| 2016–2021 (design) | 564 | 55% | +0.15R | [+0.03, +0.28] | 1.31 | 30.5R |
| 2022–2024 (reference, previously examined) | 301 | 63% | +0.31R | [+0.15, +0.50] | 1.79 | 9.5R |

V3_D beats V2_6 on every headline measure in both periods, and is at the 100th percentile of matched random entries.

The authorised cycles are complete:
- cycle 1 ran 4 configurations;
- cycle 2 ran 1 of 3, because the evidence supported only one entry rule and no management rule;
- V3_E (adding breakout acceptance) was rejected under the declared rule.

V2_6 remains the prospective benchmark: the logger and its protocol are unchanged. Adding V3_D to prospective logging needs its own frozen protocol (owner decision).

## Strategy V4 (complete; V3_D retained)

`docs/strategy_v4_results.md` covers V4_A (an early entry at the breakout bar) and V4_B (a 1h context re-check at entry). Both failed the promotion criteria frozen beforehand on 2016–2021, so V4_C and the 2022–24 reference run did not happen.

The opportunity, attempt and trade records for V2_6, V3_D, V3_E, V4_A and V4_B, with a data dictionary and reconciliation, are in `results/v4_export/`. V3_D remains the development benchmark.

## 2026-12-27: status note
V2_6 prospective protocol **inactive** (owner, A-9). It was set to start 2026-12-07. No observation was ever recorded, and V2_6 is closed. The only active observation is HTC, from 2027-01-04. V3_D is no longer a development benchmark: its corrected 2016–2026 result was slightly negative (−0.023R a trade, 921 trades).

**2026-12-27, maintenance.** Active ASPS development is concluded by owner decision and Priority 3 is complete. Only passive HTC observation continues. See `research/asps/PROJECT_STATUS.md`.
