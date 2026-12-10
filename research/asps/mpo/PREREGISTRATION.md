# MPO frozen initial strategy test: pre-registration

Registered 2026-12-10, before any MPO fill, exit, R or P&L was computed. `freeze.json` is binding.

## Scope

| Item | Detail |
|---|---|
| Entry hypothesis | One |
| Exit policies | Three, fixed in advance |
| Data | SPY, QQQ, IWM 2016–2021, development only |
| Not used | No new data, sweeps, variants or validation/holdout access |

## Geometry screen (reproduced before the strategy)

The screen is applied to `playbook_review/output/interactions.csv`:

- `T0_dist_above_near_edge_atr > 0`;
- planned risk = (`T0_dist_from_extreme_atr` + 0.05) × ATR > $0.40;
- room to the next opposing area ≥ planned risk.

It must reproduce 1,244 interactions: SPY 476, QQQ 422, IWM 346; long 685, short 559. It must also reproduce the stated medians and the same-session excursion shares of 64.4% and 27.5%. The same counts are checked in `test_mpo.py`. The implementation's geometry pass must be the identical set of interaction ids.

## Entry (`mpo.py`)

| Element | Rule |
|---|---|
| Interaction detector | Existing causal detector; both sides |
| Decision time | Close of the interaction candle k; no structure-shift wait |
| Entry condition | Close beyond the area's near edge |
| Stop | Candle's adverse extreme − 0.05 ATR (no nearer-swing substitution) |
| Planned risk | Must exceed $0.40, so stressed cost < 10% |
| Target T | Next opposing significant area |
| Room | T − close ≥ 1R |
| Readiness | Established decision window 09:45–15:30 ET; not the last bar |

Pressure (close location and approach speed) and context (1H/4H structure, 15m/5m EMA5/9/20 alignment, router) are **recorded only**, not used as filters.

## Plan and execution

| Element | Rule |
|---|---|
| Anchor | close + 0.02 |
| ρ (planned R) | anchor − stop, fixed at decision |
| Cap | min(close + 0.25ρ, close + 0.25 × (T − anchor), (T + stop)/2), so any fill keeps ≥ 1R of realised room |
| Floor | Cancel if fill − stop ≤ $0.40 (keeps realised cost < 10%) |
| Arrival | One minute, 1-minute latency, fill at open + 0.02 |
| Exits | Stop-first, adverse gaps, trade-through target fills capped at the target |
| Liquidation | Same session |
| Portfolio | Existing duplicate window and capacity rules (1 per symbol, 2 total) |
| Shorts | Executable (intraday, liquid ETFs); locate and short-sale-restriction days not modelled; reported separately |

Full order-precedence text is in `freeze.json`.

## Exit policies, on identical fills

| Policy | Rule |
|---|---|
| A | Full position: stop / T |
| B | 50% at +1R; 50% at the nearest significant area strictly beyond +1R, else +2R. Original stop; no breakeven or trailing. |
| C | As A, plus a pressure exit. A completed 15m bar that closes beyond the previous bar's adverse extreme and in the adverse half of its range triggers a market exit at the next minute (open − 0.02). |

## Evaluation

1. **Feasibility, outcome-blind** (`feasibility.py`):
   - screen reproduction and id identity;
   - attrition;
   - counts by symbol, side and year;
   - planned geometry and cap binding;
   - duplicate flags;
   - time-masked charts.

   Proceed only with ≥ 150 qualified, ≥ 30 per symbol, and both identities exact. `check_prefix_mpo.py` confirms prefix invariance.
2. **One run** (`run_mpo.py`):
   - the setup book: every setup, identical fills, giving matched-entry policy differences with week-block CIs;
   - a capacity-aware portfolio per policy;
   - a matched random-entry benchmark per policy;
   - all requested statistics and breakdowns.
3. **Promotion gates (per policy, all required)**, with multiplicity α = 0.05/3:
   - portfolio ≥ 150 trades and ≥ 30 per symbol;
   - portfolio expectancy > 0 pooled and on ≥ 2 of 3 symbols;
   - setup book > 0;
   - adjusted week-block lower bound > 0 for both books;
   - setup book beats matched random above the 98.33rd percentile;
   - DD ≤ 15R realised and ≤ 18R marked;
   - ≥ 4 of 6 years positive.
4. **Selection:** the simplest passing policy (A, then B, then C). A more complex policy replaces it only if its paired difference has an adjusted lower bound > 0. Never select on the highest observed expectancy alone.
5. **Stop after delivering results.** No further design cycle.

## Strategy A evidence carried forward

T3 continuation entries beat matched random by +0.127R (p = 0.006), while failing the CI gate and with a negative setup book. This is evidence that timing may carry information. It is not assumed to transfer to this earlier entry.
