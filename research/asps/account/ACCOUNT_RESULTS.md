# $500 account-growth simulation: results

**Date:** 2026-12-20. Spec: `ACCOUNT_SIM_SPEC.md`.

**Run:** single run of `acct_eval.py`. Integrity checks true. Outputs: `evidence/results.json` and the per-candidate trade CSVs.

**Data**
- Allocation amendments 4 and 4a.
- **Amendment 4a** corrected a demonstrated defect in the option-expiration rule before any option price was read: non-Friday daily expirations have no provider bars.

**Status:** measurement only. No rule changed, nothing promoted, no live trading.

## Answer first

**The schedule is not reachable with any available candidate. It is not reachable even under the hypothetical options mapping.**

| | Result |
|---|---|
| Windows reaching $250,000 | **0** of 120 (HTC-A); 0 of 61 (B; A+B) |
| Highest 12-month end equity | $631 (underlying); $5,350 (hypothetical options) |
| Weeks meeting the weekly goal | 0.0% (underlying); ≤ 0.2% (hypothetical) |
| Months meeting the monthly goal | 0 of 12 (median) in every version |

## Why: the arithmetic

| Requirement | Needed | HTC-A | B (closed) |
|---|---|---|---|
| Trades per week | 2–3 | **0.10** | 0.49 |
| Return on capital, every trade, to meet the weekly goal | **+20% (3 a week) to +30% (2 a week)** | +0.57% mean (underlying) | +0.40% mean |
| Win rate | Near 100% at the +30%/−20% rule (2 trades must both hit +30%) | 50% | 59% (drift, not edge) |

**Other points:**
- $500 → $250,000 is ×500 in 12 months.
- ~~Capital never advanced past $500 in any window.~~ **Corrected 2026-12-20 (see "Correction" below):** this held only for the **actual underlying (U)** simulations. There, equity never reached $1,000, so capital stayed at $500. In the **hypothetical fixed-premium (H)** simulations capital did advance: to $1,000 in 10 of 120 HTC-A windows, and up to $4,000 in the B and A+B windows.

## Correction (2026-12-20): which statement applies to which simulation

The original text said that capital never advanced past $500 while also reporting a best-case $5,350. Those statements describe **different simulations**. Source: `evidence/reconciliation.json`, from `reconcile.py`, which re-runs the frozen simulator with capital logging and no new data.

| Simulation | Windows where capital > $500 | Highest capital | Best window: end equity (start month), capital levels used |
|---|---|---|---|
| HTC-A · U (actual underlying) | 0 of 120 | $500 | $572 (2022-06); $500 |
| HTC-A · H (hypothetical fixed premium) | 10 of 120 | $1,000 | $1,400 (2019-02); $500 → $1,000 |
| B · U | 0 of 61 | $500 | $632 (2019-06); ≤ $500 |
| **B · H (hypothetical): the $5,350 figure** | 59 of 61 | **$4,000** | **$5,350 (2019-01); $500 → $1,000 → $2,000 → $4,000** |
| A+B · U | 0 of 61 | $500 | $632 (2019-06) |
| A+B · H (hypothetical) | 61 of 61 | $4,000 | $5,350 (2019-01) |

- **The $5,350 is hypothetical.** It assumes every winning underlying trade pays exactly +30% of capital and every loser −20%.
- **No actual options trade was taken.** The O simulation took no trade, because the selected contracts were unaffordable.
- **The $5,350 also uses Candidate B,** whose premise failed (NOT SUPPORTED). Its 59% win rate is market drift.

## Results by version (rolling 12-month windows, start $500)

| Candidate · version | Windows | End equity: min / q25 / median / q75 / max | Below $500 | Max DD (median / worst) | Trades/week |
|---|---|---|---|---|---|
| **HTC-A · U (actual, underlying)** | 120 (2016-01…2025-12) | 484 / 500 / **514** / 532 / 572 | 29 | 1.9% / 5.4% | 0.10 |
| HTC-A · H (**hypothetical** options +30%/−20%) | 120 | 213 / 420 / **620** / 750 / 1,400 | 39 | 25% / 67% | 0.10 |
| HTC-A · O (actual options, 2024+) | 24 | 500 throughout: **no trade possible** | — | — | 0 |
| B · U (stage-1 trades only, 2016–2021) | 61 | 483 / 506 / 527 / 571 / 631 | 7 | 5.3% / 8.3% | 0.49 |
| B · H (hypothetical) | 61 | 600 / 1,450 / 2,000 / 2,800 / 5,350 | 0 | 36% / 66% | 0.49 |
| A+B · U (2016–2021 windows) | 61 | 474 / 514 / 528 / 562 / 632 | 7 | 4.9% / 9.3% | 0.50 |
| A+B · H (hypothetical) | 61 | 741 / 1,450 / 1,808 / 2,400 / 5,350 | 0 | 38% / 50% | 0.50 |

**Version U** is what the strategy actually earned on SPY/QQQ, with stressed costs and fractional shares.

**Version H is not a backtest.** It maps the sign of each underlying trade onto +30%/−20% of capital. That ignores:
- theta;
- spreads;
- timing, because the premium may hit −20% before the underlying wins;
- whole-contract sizing.

B's H row rests on a premise that failed its test (`pmr/PMR2_RESULTS.md`). Its 59% win rate is market drift.

## Actual options (HTC-A trades from 2024)

The provider has options history from early 2024, but it is **incomplete**.

| Of 15 HTC-A trades | Count | Reason |
|---|---|---|
| Bars for the selected contract | 9 | |
| No provider bars | 6 | Includes SPY Friday weeklies that certainly traded |
| Bars but no print within 30 min of entry | 5 | `no_option_fill` |
| Usable | 4 | 2 hit +30%; 2 time exits; mean premium return +7% |

- **Affordability:** the usable contracts cost **$1,071–$1,661 per contract** (ATM, about 45 days to expiry). **$500 cannot buy one contract**, so the actual-options account took no trade.
- **Cheaper contracts would need a different, untested instrument rule:** shorter expiry or out of the money, both with worse theta and odds.
- Four trades are far too few to estimate anything.

## Critical review

1. **The binding constraint is the goal, not the code.**
   - The weekly goal requires every trade to return 20–30% of capital.
   - No evaluated candidate (HTC-A, V3, B1, HCR, FBR, P-MR, B) shows a per-trade edge within an order of magnitude of that on the underlying.
   - Options leverage multiplies variance as much as expectancy: the hypothetical worst drawdowns were 50–67%.
2. **Frequency and quality conflict.** The only candidate with demonstrated value (HTC-A) trades about once every 10 weeks. Raising frequency so far added trades without edge: B is drift, and the earlier intraday families were below costs.
3. **The stop-after-goal rules rarely bind.** The weekly, monthly and two-loss stops almost never triggered. The only skips were for an already-open position. Those rules matter only once a strategy earns at goal scale.
4. **Starting capital and instrument.** With $500, ATM SPY/QQQ calls are unaffordable. Underlying shares then earn dollars, not hundreds of dollars, per trade.
5. **HTC-A remains what it was:** a low-frequency daily-scale edge (+0.63R stressed, PF 2.18, 72 trades). It still needs prospective confirmation from 2027-01-04.
6. **An honest target:** at HTC-A's measured rates, a realistic 12-month expectation on a $500 account is single-digit-percent growth in shares, with wide variance if traded through options.

## Candidate C (owner's Pine V2)

**Deferred.** No Pine script or Pine V2 specification exists on any branch of this repository. The repository's own Strategy V2 baseline is, per the owner, not that strategy, and was not substituted. Evaluation needs the Pine source or its exact entry and exit rules.
