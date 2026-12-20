# $500 account-growth simulation. Specification (frozen before any simulated outcome)

**Date:** 2026-12-20.

**Authority:** owner directive of 2026-12-20, which gives the schedule and rules. Data: allocation amendment 4.

**Status:** a measurement of what the owner's schedule would have produced with the existing candidates. It changes no strategy rule. It is not a validation and not a promotion; there is no live trading.

## 1. Inputs (trade lists; no rule changes)

**HTC-A**
- The consolidated evaluation's frozen trades, portfolio book, periods P1–P3 (2016-01-04..2026-12-18): 72 trades.
- Fields used: entry/exit time, `stress_R`, `risk`, `fill`, `instrument`.
- Net underlying return: r = stress_R × risk / fill. The consolidated harness already includes dividends and the stressed costs in R.

**Candidate B**
- `pmr/evidence2/trades_B.csv` (PMR2_SPEC §5), if it exists.

**Combined A+B**
- Both lists merged in time order.
- If two signals enter at the same time, the earlier signal wins; if still tied, HTC-A wins.

## 2. Schedule (owner)

| Account month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10–12 |
|---|---|---|---|---|---|---|---|---|---|---|
| Capital per trade ($) | 500 | 500 | 1,000 | 2,000 | 4,000 | 8,000 | 10,000 | 20,000 | 40,000 | 40,000 (assumed: the schedule ends at month 9) |
| Weekly goal ($) | 300 | 300 | 600 | 1,200 | 2,400 | 4,800 | 6,000 | 12,000 | 24,000 | 24,000 |
| Monthly goal ($) | 1,200 | 1,200 | 2,400 | 4,800 | 9,600 | 19,200 | 24,000 | 48,000 | 96,000 | 96,000 |

- Starting equity: $500. The 12-month aspirational target is $250,000.
- The weekly goal is 60% of the capital per trade.
- Funds not designated for a trade stay in reserve.

## 3. Account rules (owner, made explicit)

Rules are applied in this order to each signal, chronologically.

1. **One position at a time.** A signal whose entry is before the current position's exit is skipped (`skip_open`).
2. **Trade count.** At most 3 entries per calendar week (Mon–Fri, by entry date); otherwise `skip_week_cap`.
3. **Weekly stop.** No entries for the rest of the week once either holds:
   - the week's realized net P&L (trades exiting that week) is ≥ the weekly goal; or
   - two consecutive closed trades lost (net < 0), counted within the week.

   Otherwise `skip_week_stop`.
4. **Monthly stop.** No entries for the rest of the account month once realized net P&L for the month is ≥ the monthly goal (`skip_month_goal`).
5. **Capital per trade** = min(scheduled capital, L(equity)).
   - L(e) is the largest ladder value {500, 1,000, 2,000, 4,000, 8,000, 10,000, 20,000, 40,000} that is ≤ e.
   - If equity < 500, capital = equity. The account stops if equity ≤ 0.
   - This is "advance only when equity supports it".
6. Goals use the month in which the trade's entry falls. Realized P&L counts when the trade exits.
7. **No forcing:** missed goals change nothing.

**Account months** are calendar months counted from the window start.

**Windows:** rolling 12-month windows starting on the first session of each calendar month for which 12 full months of trade data exist.
- HTC-A: 2016-01 … 2025-12 (120 windows).
- B and A+B: limited to B's trade coverage.

## 4. Versions

| Version | P&L per trade | Label |
|---|---|---|
| **U: underlying** | capital × r (fractional shares; costs stressed) | Actual strategy result on SPY/QQQ |
| **H: options benchmark, hypothetical** | +30% × capital if the underlying trade wins (r > 0), else −20% × capital | **HYPOTHETICAL.** Ignores timing, theta, spreads and whole-contract sizing. It maps only the sign of the underlying result onto the owner's +30%/−20% premium rule. |
| **O: actual options** | Contracts per the amendment-4 rule (call; HTC-A expiration ≥ entry + 45 days, B ≥ entry + 14 days; strike nearest the entry fill). See the O rules below. | Actual historical option prints, trades with entry from 2024-01 only |

**O rules**
- **Contracts:** floor(capital / (100 × E)). With 0 contracts the trade is `unaffordable` and is not taken.
- **Entry premium:** E = open of the first 1-minute option bar at or after the underlying entry minute, within 30 minutes (otherwise `no_option_fill`), × 1.01.
- **Exit:** 1-minute bars, first event wins:
  - **Stop:** low ≤ 0.80E → min(open, 0.80E). The stop is checked first within a bar.
  - **Target:** high ≥ 1.30E → max(open, 1.30E).
  - **Otherwise:** at the strategy's exit, the first option bar at or after the underlying exit minute (else the last bar of the exit session); its open × 0.99.
- No commission. A 1% adverse adjustment each side stands in for spread and fees.

## 5. Outputs

**Per version and candidate, over the windows:**
- end equity: median, quartiles, min, max;
- the count of windows reaching $250,000;
- max drawdown ($ and %);
- trades taken per week (mean);
- weeks traded;
- the share of weeks meeting the weekly goal;
- the share of account months meeting the monthly goal;
- skip counts by reason.

**Trade-level summaries (independent of the account):**
- win rate and mean net return;
- for O: the mean premium return, and target/stop/time-exit counts.

**Required-performance arithmetic:** the per-trade return on capital needed to meet the weekly goal with 2 or 3 trades a week (30% or 20% of capital per trade, every trade).

## 6. Run

- `acct_eval.py` runs once after the candidate B evaluation and the option-bar download.
- It refuses:
  - a second run;
  - changed checksums;
  - uncommitted files.
