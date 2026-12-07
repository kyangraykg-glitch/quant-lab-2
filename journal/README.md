# Trade journal

Copy `trades_template.csv` to `trades.csv` and add one row per real trade (commit it only if
you want your trades in the repo). Then run:

```bash
python journal/report.py journal/trades.csv
```

A row missing a stop, an exit, a confidence score or any yes/no answer is left out of every
number and listed at the end of the report with what is missing. R needs a stop, so a trade
with no stop cannot be scored.

The report is descriptive only: counts, win rate and average R. It runs no significance tests
and proves nothing; with few trades, every split is noise-prone, and the report says how many
trades each number rests on.

## Columns
| Column | Meaning | Format |
| --- | --- | --- |
| date | Entry date | YYYY-MM-DD |
| symbol | Ticker | e.g. SPY |
| direction | long or short | long / short |
| entry | Entry price | number |
| stop | Stop price set at entry | number |
| target | Target price | number |
| planned_exit | The exit plan in words (e.g. "target", "runner", "half at target") | text |
| actual_exit | Price actually exited at (average if scaled out) | number |
| reason | Why the trade ended (stop, target, trail, time, discretion...) | text |
| rule_followed | Were the entry rules followed? | yes / no |
| exit_rule_followed | Was the exit plan followed? | yes / no |
| confidence_1to5 | Confidence recorded BEFORE entry | 1 to 5 |
| chk_1h_uptrend | 1h higher highs and higher lows (shorts: lower highs and lower lows) | yes / no |
| chk_4h_uptrend | 4h higher highs and higher lows (shorts: mirror) | yes / no |
| chk_key_level | Key support (resistance) level identified before entry | yes / no |
| chk_dip_above_hl | The dip held above the HL (shorts: below the LH) | yes / no |
| chk_reclaim_close | A 15m candle closed back above the level (shorts: below) | yes / no |
| chk_1r_room | At least 1R of room to the target | yes / no |
| chk_stop_before_entry | Stop set before the entry | yes / no |
| chk_exit_plan_written | Exit plan written before the entry | yes / no |

R is computed as (actual exit - entry) / (entry - stop) for longs, mirrored for shorts, before
fees. A win is R > 0. Checklist score = number of `yes` among the eight checklist columns (0-8).
