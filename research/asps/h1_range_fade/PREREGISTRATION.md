# H1 pre-registration: bullish structural range fade

Registered on 2026-12-10, before any H1 run, feasibility count or outcome.
- `freeze.json` is the machine-readable copy. Its SHA-256 and the SHA-256 of `h1.py` are recorded in the results.
- One configuration. No sweeps.
- The breakout/retest/continuation line is closed. Its implementations and evidence are preserved unchanged.

## Architecture
H1 is the **range pathway** of the existing market-state router `strategy.engine.condition`:

| State | Rule |
|---|---|
| trend | 1H structure bullish/bearish with a matching 1H EMA alignment |
| range | 1H EMA state "consolidation", or 1H structure neutral with alignment 0 |
| transition | otherwise |

H1 is called only when the state is `range`, so later modules can plug into the same router.

Reused unmodified:
- the family-C zone-rejection lifecycle (`engine_v2.fam_cd`), previously observation-only;
- the V2 completed-15m trigger (`engine_v2._trigger`);
- the confirmed S2 1H/4H swings and structure (`hi1h`/`lo1h`, `st4h`/`hi4h`/`lo4h`);
- the significant zones (strength ≥ 2);
- the corrected execution contract.

`h1.replay_generic` is the frozen `model.replay` with three injection points: intents, plan and exit. `verify_h1.py` proves that, with
the frozen functions injected, it reproduces the corrected control exactly (setup and portfolio books, trades and order states).

## Definitions (decision bar q = a completed 15m bar; all values known at its close)

| Item | Definition |
|---|---|
| Neutral/ranging 1H | `condition(cx,q) == "range"`. No entry in trend or transition. |
| Strongly bearish 4H | `st4h == "bearish"` (last two 4H pivots LH+LL) **and** close_q < midpoint of the latest confirmed 4H swing high/low. If that range is unavailable, `st4h == "bearish"` alone. Required: not strongly bearish. |
| Active range | [lo1h, hi1h], the latest confirmed alternated 1H swing low and high at q. Both finite, hi > lo. Midpoint = (lo + hi)/2. |
| Support at the lower boundary | The family-C support zone (frozen at the arm, strength ≥ 2) contains lo1h within 0.25 ATR: zone_lo − 0.25A ≤ lo1h ≤ zone_hi + 0.25A. Any other zone is interior and does not qualify. |
| Rejection arm | Inherited family C (d = +1): see below. |
| Invalidation / expiry | Close < zone_lo − 0.25 ATR, or 12 bars; inherited, through `model.terminal(corrected)`. |
| Trigger | Completed 15m close at q = j + 1 above T with EMA5 > EMA9 and close − T ≤ 0.5 ATR; plus lo1h < close_q < hi1h ("back inside the range"). |
| Identity | instrument \| family-C id. One fill per opportunity; inherited rearm rule (T and I change ≥ 0.1 arm-ATR); inherited 8-bar repeat-touch dedupe. 15-minute duplicate window in the portfolio; none in the setup book (every qualifying setup is evaluated there). |

The inherited family-C arm, in full:
- a bearish 15m alignment within the last 9 bars;
- the prior close above zone_hi + 0.25 ATR, and the bar's low reaching zone_hi + 0.25 ATR;
- arming rows while the close is at or above zone_lo and bearish momentum is weakening or the alignment is lost;
- T = the 15m fractal high formed since the touch (k − 10), else the high since the touch;
- I = the lowest low since the touch.

## Plan (fixed at decision)
- anchor = close + 0.02.
- stop = zone_lo − 0.05 ATR (the existing buffer). It is never widened.
- ρ = anchor − stop.
- Kept checks: close − stop ≥ max(0.4 ATR, $0.20), and ρ ≤ 2.5 ATR. Both reject rather than widen.
- The breakout 1 ATR minimum and the 1R room requirement are replaced for H1 by:
  - stressed cost 0.04/ρ < 10%;
  - target = min(nearest significant opposing zone's lower edge above the support zone, range midpoint);
  - target − anchor ≥ 0.5 ρ.
- The target is never extended.

## Execution and management
- **Contract:** the corrected contract applies (1-minute latency, $0.02 debit, $0.02/$0.04 round trip, stop-first, adverse stop gaps at the open − 0.02, target fill on a +0.01 trade-through, chronological capacity of 1 per ETF and 2 in total).
- **Entry allowance:** cancel if arrival open + 0.02 > close + 0.25·(target − anchor). Otherwise fill at open + 0.02.
- **Sizing:** R and sizing use ρ.
- **Diagnostics only:** fill risk and remaining reward.
- **Decision window:** 09:45–15:30 ET, and the decision time + 1 minute must be ≤ session exit − 60 minutes. The session exit is the calendar-aware flat bar, 5 minutes before that session's close.
- **Exit:** same session only, at the open of the flat bar if neither stop nor target has filled.
- **EMA exit: not applied (frozen).** The inherited 15m EMA exit leaves on any adverse 15m alignment. By construction that alignment is present at a fade entry after a decline into support, so the EMA exit would act as an immediate exit.
- No partials, breakeven, trailing or overnight management.

## Gates (portfolio decides; all must pass; stressed costs)
- ≥ 100 trades and ≥ 25 per ETF.
- **Win rate ≥ 65%**, where a win means stressed net R > 0.
- Positive stressed expectancy on SPY, QQQ and pooled.
- Lower 95% week-block expectancy bound > 0.
- PF ≥ 1.20.
- ≥ 4 of 6 years positive.
- Realized DD ≤ 15R and marked DD ≤ 18R.
- Beats the matched random-entry benchmark.

## Matched random-entry benchmark (frozen: seed 20261210, 2,000 replications)
For each H1 portfolio trade i, the candidates are every completed 15m bar of the same ETF that meets all of the following:
- within ±10 sessions of the trade;
- the same context filter: router range, not strongly bearish 4H, an active range, and the close in the range's lower half;
- the same decision window and final-60-minute rule;
- an eligible session;
- not the trade's own bar.

There is no zone, rejection or trigger requirement. Each candidate is treated as follows:
- **Bracket:** the identical dollar geometry of trade i. anchor′ = close′ + 0.02, stop′ = anchor′ − ρ_i, target′ = anchor′ + D_i.
- **Allowance:** the same rule. Canceled candidates are excluded.
- **Exits, costs and R units:** the same exits and stressed costs, with R measured in ρ_i.

Each replication draws one candidate uniformly per trade and records the mean stressed net R.

**Pass** if H1's stressed expectancy (on trades with a non-empty pool) exceeds the 95th percentile of the replication means.
The random win rate is reported to show whether a high win rate comes from entry quality or from target geometry. The geometric baseline ρ/(ρ + D) is reported too.

## Feasibility (before outcomes)
`feasibility.py` counts distinct opportunities with at least one signal passing context, timing and plan, using decision-time data only.
- If there are < 100 such opportunities, or < 25 for either ETF: stop and report. Nothing is loosened.

## Confirmation (only if every development gate passes)
1. Freeze and hash H1, then run once unchanged on SPY/QQQ 2022–2024. This is a reference, not independent validation.
2. Run once on GLD, TLT, IWM and XLE for 2016–2024.
   - **Data:** downloaded from Alpaca using the environment key (never printed or committed); split-adjusted RTH; same calendar, cache and SHA-256 manifest.
   - **Costs:** stressed round trip = max($0.04, 2 × the median quoted spread), frozen before any outcome and reported in R and bp.

If any development gate fails, neither run happens and nothing is downloaded.

The bearish mirror is logged for recognition counts only. There is no short execution.
