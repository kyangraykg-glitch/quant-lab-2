# Strategy V4: results (V3_D retained)

| What | Where |
|---|---|
| Rules | `strategy/rules_v4.yaml` (frozen with code before any V4 outcome, commit 1f35e61) |
| Engine | `strategy/engine_v4.py` |
| Workflow | `scripts/strategy_v4.py` |
| Results | `results/strategy_v4.json` |
| Ledger | `results/strategy_v4_ledger.json` |
| Hashes | `results/strategy_v4_rules.sha256` |
| Evidence | `results/v4_export/` (see its README) |

The design period is 2016–2021. Neither candidate was promotable, so V4_C was not run and no 2022–2024 reference run was made.

All figures are at 2× costs.

| | V3_D (benchmark) | V4_A early break | V4_B 1h re-check |
|---|---|---|---|
| Trades | 564 | 651 | 558 |
| Win rate | 55.3% | 55.5% | 55.2% |
| Expectancy (base / 2×) | +0.193 / +0.153 | +0.159 / +0.115 | +0.192 / +0.153 |
| 95% CI (2×) | [+0.03, +0.28] | [+0.02, +0.22] | [+0.03, +0.28] |
| Profit factor (base / 2×) | 1.41 / 1.310 | 1.34 / 1.234 | 1.40 / 1.309 |
| Total R | 86.46 | 74.97 | 85.29 |
| Max DD (duration) | 30.48R (1265 d) | 33.16R (1262 d) | 31.44R (1265 d) |
| Portfolio expectancy / total / DD | +0.152 / 74.5 / 30.7 | +0.099 / 58.1 / 29.8 | +0.151 / 73.3 / 31.3 |
| Years positive / improved vs V3_D | 4 of 6 / — | 4 / 2 | 4 / 1 |
| SPY / QQQ | +0.19 / +0.11 | +0.14 / +0.08 | +0.19 / +0.11 |
| Promotable | — | no: fails 8 of 11 | no: fails 7 of 11 |

## What each candidate did

**V4_A (early break):**
- 163 trades entered at the close of the breakout bar: 57% won, at +0.03R per trade.
- It added 98 opportunities that V3_D never traded. They won 39% of the time, for −32.9R.
- It took 11 V3_D trades away (7 of them winners). Strong break-bar candles did not make earlier entries better than the existing confirmation.

**V4_B (1h re-check at entry):**
- It blocked only 21 attempts and removed 6 trades (4 of them winners).
- At the entry decision, 1h structure and EMA rarely turn against a long breakout that was not already rejected when it was identified, so the re-check has almost no effect.

## Remaining weaknesses (unchanged from V3_D)

- The win rate is 55% in the design period, below the 65–75% goal.
- 2016–17 is negative, and the drawdown lasts 1265 days.
- Family B is flat in the design period (59 trades).
- The 27 delayed V3_D entries were worse than entering at once.
- The average loss is −1.1R.
- Every result is selection-biased. V2_6 remains under prospective tracking; V3_D has no prospective protocol yet.
