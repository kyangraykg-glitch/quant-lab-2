# Strategy V3: V2_6 diagnostic review and bounded plan (executed; results: docs/strategy_v3_results.md)

This review is descriptive only. It reran frozen V2_6 with no rule change, and no V3 experiment has been run. The source is `scripts/strategy_v2_diagnostics.py`, which writes `results/strategy_v2_diagnostics.json`.

- **Design period:** 2016–2021, 720 trades. This is the primary evidence.
- **Reference period:** 2022–2024, 367 trades. It was examined before, so it is a consistency check, not a test.
- **Untouched:** the legacy holdout and the 2025–2026 window.

All figures are net R at 2× costs. PF means profit factor.

## 1. Findings

| Area | Observation | Design | Reference | Consistent? |
|---|---|---|---|---|
| Setup: location vs 15m EMA20 | Trigger close at or below 0.5 ATR above EMA20 | n 103, win 33%, −0.09R, median MFE 0.2–0.4R | n 51, win 35%, −0.12R | **Yes** |
| Setup: 15m state | Classifier state "consolidation" | n 71, win 42%, −0.13R, median MFE 0.38R | n 36, win 50%, −0.02R | **Yes** (weaker in reference) |
| Setup: best state | Classifier state "established" | +0.24R, win 60% | +0.29R, win 66% | Yes (supports the two rows above) |
| Risk | Stop widened artificially to the floor (0.4 ATR or $0.20) | n 53, −0.18R; 18.5% of losing stretches vs 4.9% elsewhere | n 0 | Design only |
| Entry: extension above trigger T | More than 0.25 ATR | +0.08R vs +0.08R when within 0.25 | +0.06R vs +0.36R | No |
| Entry: delay | More than 5 bars from identification to entry | −0.01R | +0.32R | No |
| Entry: time of day | Before 10:00 ET | n 53, −0.28R | n 28, −0.03R | Weak |
| Management: deterioration exit | Exit on loss of momentum | n 136, win 12.5%, −0.41R; 39% later reached +1R before the stop | n 60, −0.31R; 27% later reached +1R | Mixed |
| Losers | Failed almost at once | 39% had MFE below 0.2R; 34% were stopped within 30 minutes | 47%; 48% | Yes |
| Other features | Trend condition, family B, grade A, EMA5–9 spread | Sign flips between the two periods | | No |
| Drawdown | Worst: 44R, from May 2016 to Jan 2019 | 303 trades, win 43%, 77% of them in below-median ATR | Worst: 10R | — |

The main weakness is entries without displacement. About 40% of losers never moved in favour, and these cluster where price sits near EMA20 or inside a consolidation state.

Entry timing, extension and trend context show no consistent edge. Management shows only a marginal one.

## 2. Proposed V3 changes (at most three, in priority order)

### V3-1: Displacement filter (strongly supported)

- **Weakness:** breakouts triggered from inside the mean or from chop. Low MFE means they fail immediately.
- **Evidence:** the EMA20 rows in section 1. The pattern appears in both periods (n 103 + 51), and the consolidation state agrees with it (n 71 + 36).
- **Rule:** at the 15m trigger close, require (close − EMA20₁₅) ≥ 0.5 × ATR15. Short setups use the mirror rule. Also require that the 15m classifier state is not "consolidation"; "na" or "unavailable" does not block a trade.
- **Rationale:** a real break leaves the value area with displacement. A close that hugs the mean means the level is being tested, not broken.
- **Expected effect** (EMA20 part alone; the overlap with the consolidation rule is unknown):
  - Frequency: about −14%.
  - Design: win rate 50% → about 53%, expectancy +0.079 → about +0.107R, PF 1.17 → about 1.22.
  - Reference: win rate 59% → about 62%, expectancy +0.232 → about +0.288R, PF 1.60 → about 1.74.
  - Drawdown: modestly lower. It does not fix the 2016–18 low-volatility stretch.
- **Manual check:** "Is the breakout candle's close at least half a 15m ATR away from the 20 EMA, and is the chart not chopping around the EMAs?" Both are visible on the chart.
- **Automatic implementation:** two boolean checks in `qualify`, using values the engine already computes (`e20`, `A`, `st15`).

### V3-2: Do not widen the stop to the floor (weakly supported, design only)

- **Weakness:** when the structural stop is narrower than the floor, V2 widens it. The stop then sits at no structure, and these trades lose more often in quiet markets.
- **Evidence:** n 53, −0.18R, over-represented in the 2016–17 drawdown. There are no such trades in 2022–24, so the evidence is unconfirmed.
- **Rule:** skip the setup if I − 0.05 ATR lies closer to entry than max(0.4 ATR15, $0.20). The stop is never widened.
- **Rationale:** a stop must sit where the idea is wrong. If that point is too close to survive normal noise and costs, there is no trade.
- **Expected effect:**
  - Frequency: about −7% in design and 0 in reference.
  - Design expectancy: +0.079 → about +0.099R.
  - Win rate: about +0.2pp.
  - Drawdown: reduces the low-volatility drawdown somewhat.
- **Manual check:** "If the stop beyond the level is tiny, pass; never move it to an arbitrary distance."
- **Automatic implementation:** one rejection reason (`floor_stop`) in place of widening.

### V3-3: Deterioration exit on opposing alignment only (conditional)

- **Weakness:** the momentum-loss trigger cuts trades that 27–39% of the time would have reached +1R.
- **Evidence:** n 136 + 60. The earlier V2 counterfactual gave A_long +0.121 vs +0.105R. The gain is marginal, so this is the least certain of the three changes.
- **Rule:** exit early only when loose EMA alignment turns opposing. Remove the "momentum lost plus close below a post-entry fractal" trigger. The stop and the +1R exit are unchanged.
- **Rationale:** a pullback inside an intact trend is normal. Only a reversal of trend alignment invalidates the trade before the stop does.
- **Expected effect:**
  - Win rate: up by roughly 2–5pp, because some small losses become +1R wins.
  - Losses: each loss is larger.
  - Expectancy: flat to about +0.02R.
  - Drawdown: possibly slightly deeper.
- **Rejection test:** drop this change if it does not improve expectancy in design.
- **Manual check:** "Hold unless the fast EMAs flip against you or the stop is hit."
- **Automatic implementation:** a flag in the management block.

### Not proposed (evidence does not justify them)

- **Rejected for inconsistency between periods:** extension limit, delayed-entry filter, trend or family filters, grade A, EMA5–9 spread.
- **Weak; noted only:** the before-10:00 filter.
- **Target room:** target_R ≥ 2 is better in both periods, but it mostly duplicates the existing target logic.

**Honest outlook:** none of these changes is likely to lift the win rate to 65–75%. The realistic combined effect is:

- Design: about 53–56% win rate and about +0.10–0.13R.
- Reference: about 62–65% win rate and about +0.28–0.32R.
- Trade count: about 15–25% fewer trades.

## 3. Bounded V3 plan (awaiting owner approval; nothing run)

1. Pre-declare the rules in a new `strategy/rules_v3.yaml` and `strategy/engine_v3.py`, which subclasses or wraps V2. V2 files and hashes stay untouched. Add unit tests for each new rule before any outcome is seen.
2. Run a budget of 4 configurations on design 2016–2021 only:
   - V3a = V3-1
   - V3b = V3-1 + V3-2
   - V3c = V3-1 + V3-2 + V3-3
   - V2_6 baseline (rerun to check reproducibility)
3. Freeze one configuration with these acceptance rules:
   - the frozen configuration must beat V2_6 on 2× net expectancy, with the bootstrap 90% CI lower bound no worse than V2_6's;
   - it must also beat the matched random benchmark;
   - otherwise V2_6 stays.
4. Report the 2022–2024 reference once, labelled "previously examined, not out-of-sample".
5. V2_6 remains the prospective benchmark. V3 enters prospective logging only under its own new frozen protocol, which runs in parallel and does not replace V2_6.
6. Out of scope: no holdout, no 2025–26 data, no new families, no parameter sweeps beyond the 4 configurations.
