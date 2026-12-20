# Complementary intraday strategy for SPY/QQQ: recommendation, revision 2

This revision follows the owner's review of 2026-12-20, which rejected revision 1 (momentum into the close as a standalone strategy). It recommends a direction only: nothing was evaluated, no data was accessed and no rules are frozen.

## What the existing evidence supports

1. **Daily structure is the only component that has produced objective-level results on SPY/QQQ.** The daily higher-high/higher-low context with an intact correction gave, under HTC-A:
   - 2016–2021: +0.65R, PF 2.25, DD 6.1R;
   - 2022–2024 reference: +0.88R, PF 2.72.

   No failed intraday implementation used daily structure as its context. All of them took context from intraday EMA or 1H structure (Labs 2–4, V1, B1).
2. **That context carries some value intraday, though not much.** HTC-A's SPY/QQQ trades earned +0.14R per trade intraday (+0.53R overnight). The context is not a pure overnight effect, but HTC entries were not designed to capture intraday moves.
3. **The failed implementations shared a payoff shape, not only an entry pattern.**
   - Their stops and targets were intraday-scale.
   - Costs were 0.07–0.13R per trade.
   - Selection effects of −0.08 to +0.10R were swamped by costs.

   A design that needs a large win rate on small targets is the failure mode to avoid. A design whose targets are daily-scale levels reached within the session gives profit factor a realistic path.
4. **Time of day carries documented information.** The first half-hour (prior close to 10:00) is informative for the rest of the session, according to the literature and the revision 1 rationale. It fits as a session filter, not as the strategy itself.
5. **Both directions.** Shorts lost when they fought the drift in pattern setups. A bearish trade is justified only when the daily structure is bearish and the session agrees. On that basis it is included, and reported separately.

## Recommended direction: Daily-Structure Session Continuation (DSC)

**Premise.** Trade intraday only on days when three things agree:
- the daily structure;
- the opening session move;
- an intraday structural pullback.

The target is a daily-scale reference level, not an intraday R multiple. One trade per instrument per day at most, and flat by the close.

| Layer | Rule (to be specified exactly and frozen only on approval) |
|---|---|
| 1. Daily context (as of the prior close) | **Bullish:** HTC's daily definitions, i.e. D1 (higher low, higher high) and C2 (no close below the latest swing low). **Bearish:** the exact mirror (lower high, lower low, no close above the latest swing high). Otherwise no trade. |
| 2. Session context (time of day) | The prior close → 10:00 return agrees with the daily direction. The 10:00 price is above (below) the opening 30m midpoint. |
| 3. Trigger (price action and market structure) | Between 10:00 and 14:30, the first pullback that holds above the opening-range low (below its high, bearish). Entry when a 15m bar closes beyond the pullback's internal swing level (back in the daily direction). |
| 4. Stop | Beyond the pullback extreme, plus a small ATR buffer. Risk band between fixed ATR_d fractions. |
| 5. Target and room | The nearest daily reference in the trade direction: prior-day high/low, then the daily swing high/low. Taken only if room ≥ 1.5R at the fill, rechecked at the fill as in HTC. |
| 6. Management | Full position. The stop moves only to a confirmed 15m structural higher low (lower high); no breakeven rule. Time exit at 15:55. |
| 7. Interaction with HTC | Independent book. Combined open risk is capped (HTC plus DSC ≤ 3R). Same execution contract and stressed costs. |

## Why it is materially different from the failed implementations

- **Context.** The context is daily structure plus time of day, not intraday EMA or 1H structure as in B1, V1 and Labs 2–4.
- **Payoff.** Targets are daily-scale levels, which requires at least 1.5R of room, against intraday multiples elsewhere. The design aims at the objectives through profit factor, not win rate.
- **Selectivity.** It trades one directional, structure-aligned opportunity per day, not every pattern occurrence.
- **No ingredients from failed work.** There is no EMA gate, no breakout of the day's range (unlike ORB or B1), and no level-touch or trend-line entry.

## Objectives and honest expectations

- **Objectives are unchanged:** stressed expectancy ≥ +0.30R, PF ≥ 1.75, DD ≤ 15R, consistent years. The win rate may sit below 65% if those are met.
- **What is unproven:**
  - Whether intraday pullbacks inside daily-structure days reach daily reference levels often enough to give PF ≥ 1.75 is unknown.
  - The 15m structural trigger resembles elements that failed without this context, so the daily and session layers must carry the edge.
  - The bearish side has no positive evidence yet.
- **Frequency.** Unknown until an outcome-blind feasibility count. The daily-context filter and one trade per day bound it well above HTC's 7 a year.

## If approved, the path is

1. Exact specification and freeze.
2. Outcome-blind feasibility on existing 2016–2021 SPY/QQQ 1-minute data (no new data).
3. A single development evaluation with matched controls, including daily-context-only and session-context-only controls, so that each layer's contribution is measured.
4. Only then, the 2022–2024 reference period.

The holdout and the sealed data stay untouched.
