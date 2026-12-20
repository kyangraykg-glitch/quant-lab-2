# DSC feasibility result and critical review

- **Freeze:** `e8b5b11` (`dsc_freeze.sha256`; every checksum was verified before the run).
- **Data:** SPY/QQQ development data, 2016–2021, 1-minute SIP.
- **Scope:** outcome-blind. No exit, R or P&L was computed, and no reference or holdout data was read. HTC-A is unchanged.

## Verification (before the freeze)

- **Synthetic tests:** 12, covering:
  - bar construction and fractal lag;
  - trigger levels and the structural stop;
  - opportunity consumption and re-arming only on a new session high;
  - opening-range loss and the trigger window;
  - session momentum, and the exclusion of conflicting daily context;
  - room failure never tightening the stop;
  - the reachability and risk-band checks;
  - stop adjustment only after a confirmed swing low followed by a new closing high (ordinary correction ignored);
  - stop-first handling, gaps, the target trade-through and the time exit;
  - the bearish mirror matching the reflected bullish case;
  - the portfolio rule.
- **Real-data checks:**
  - independent re-derivation of the daily context on 120 SPY sessions;
  - prefix invariance on all 77 triggers, with 0 mismatches;
  - 0 stop-identity violations;
  - 0 sessions scanned in both directions.

## Feasibility: INFEASIBLE

| | Required | Result |
|---|---|---|
| Executable setups | ≥ 150 | **6** |
| Per year (minimum) | ≥ 15 | 0 (2016: 3, 2017: 0, 2018: 1, 2019: 0, 2020: 2, 2021: 0) |
| Per direction (reported) | 60 | bull 6, bear 0 |

Per the contract, the development evaluation was **not run** and nothing was loosened. Bullish and bearish performance, the criteria and the layer-off diagnostics therefore do not exist for DSC.

### Funnel

The rows show the sessions remaining after each condition is added.

| | SPY bull | SPY bear | QQQ bull | QQQ bear |
|---|---|---|---|---|
| Eligible sessions | 1,200 | 1,200 | 1,200 | 1,200 |
| Daily context | 551 | 184 | 574 | 189 |
| + opening momentum (conflicts excluded) | 195 | 45 | 217 | 50 |
| Opening range held all day (descriptive) | 81 | 25 | 117 | 20 |

- **Triggers:** 77 in six years across both instruments (bull 62, bear 15), or about 6.4 per instrument per year.
- **Trigger outcomes (fill checks):**

| Status | Count |
|---|---|
| No unreached daily reference above the session high | 33 (31 bull) |
| Room < 1.5R | 22 |
| Day range at the target > 1 ATR_d | 15 |
| Risk band failed | 1 |
| Executable | **6** |

- **Distributions among triggers with a target:**
  - median room 1.49R;
  - median required move 0.44 ATR_d;
  - median day range at the target 0.88 ATR_d.
- **Median risk** is 0.30 ATR_d.

## Critical review

1. **Recognition alone is infeasible.** Even if every one of the 77 triggers were executable, the total would be about half the 150 minimum. The joint requirement is too rare in 2016–2021 SPY/QQQ data. Each trigger needs all of:
   - a daily structure;
   - opening momentum in the same direction;
   - a 15m pullback of at least 0.20 ATR_d that holds the opening range;
   - a confirmed internal swing;
   - a recovery between 10:15 and 14:30.

   Loosening any single constant would not plausibly close a factor of 25 (6 against 150) without changing the strategy's identity.
2. **The target layer conflicts with continuation.**
   - On bullish continuation days, price is usually at or near recent highs. 31 of 62 bullish triggers had no unreached daily reference above the session high at all.
   - Where a reference existed, it was usually either too close (under 1.5R) or too far to be reachable within the day.
   - Requiring a daily-scale target that is at least 1.5R away and also intraday-reachable leaves a narrow band that continuation setups rarely occupy. This is a structural property of the design, not a defect.
3. **The bearish side barely occurs.** Bearish daily context appears in about 15% of sessions in this mostly rising period, and gave 15 triggers and no executable setups.
4. **What this does not show.** Nothing was measured about profitability. The daily-structure and opening-momentum hypotheses are untested, not refuted. The result closes this specification as feasible-by-construction, not the concept.
5. **Process.** The trigger and status counts were first seen during verification, before the freeze, and are disclosed in spec §13. No rule was adjusted in response. The feasibility gate ran unchanged.

## Recommendation

- **Accept INFEASIBLE.** DSC as specified is closed without evaluation, and its code and evidence are preserved.
- **No variant without your approval.** Adjusting the target layer or the trigger frequency would create a different strategy, needing new specification and approval, so none is proposed automatically.
- **Main lesson for any future intraday design.** Continuation setups need targets that exist on continuation days, for example measured from intraday structure rather than from unreached daily references, and recognition frequent enough to support at least about 25 setups a year before any filters. Whether to pursue that is your decision.
- **HTC-A paper observation** is unaffected and starts after 2027-01-04 as approved.
