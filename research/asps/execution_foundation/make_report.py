"""Assemble the consolidated report from the recorded experiment results."""
import json
from pathlib import Path
import sys

d=json.loads(Path(sys.argv[1]).read_text())
dest=Path(sys.argv[2])
out=[]
def add(x):
    out.append(x.strip())

def table(headers, rows):
    add("| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"+
        "\n".join("| "+" | ".join(map(str,r))+" |" for r in rows))

labels={"frozen_B1":"Frozen B1","terminal_only":"Terminal fix only","target_cap_only":"Target cap only",
        "fixed_trade_conservative":"Fixed-trade conservative","causal_execution_legacy_lifecycle":"Causal execution, legacy lifecycle",
        "corrected_execution_foundation":"Corrected execution foundation"}
keys=list(labels)
add("""# Corrective development — execution foundation

**The corrected execution foundation is now the conservative development benchmark.** It filled 201 executable SPY/QQQ trades in 2016–2021 and returned **−21.29R stressed**, or **−0.1059R per trade**, with a **0.817 profit factor**. It also lost −7.86R gross after price slippage and before the fixed friction charge. The original B1 remains frozen and its 411 setup trades reproduced row by row before evaluating any correction. B1's executable stress result was +88.38R. Capping targets and debiting slippage on the fixed B1 trades left +4.64R; the full causal replay changed which orders filled, and its returns were lower still.

The benchmark is a development simulator. Quote, queue, size, partial-fill behavior and broker-specific order semantics were unobservable in the authorized minute data. The negative result establishes that this model did not reproduce historical profitability under the new execution contract. The stress week-block expectancy interval was **[−0.2632R, +0.0605R]**, so the sample does not settle the sign of future expectancy. No thresholds were optimized, no next strategy model was executed, and no data beyond 2021 or prospective records were consulted.""")
add("## Evaluation by correction")
headers=("Case","Trades","Gross R","Net R","Win","Exp. R","PF","Realized DD R","Marked DD R","Underwater days")
def row(n,m):
    return (labels[n],m["n"],f'{m["gross_R"]:+.2f}',f'{m["net_R_exact"]:+.2f}',
            f'{m["win_rate"]:.1%}',f'{m["expectancy_R"]:+.4f}',f'{m["profit_factor"]:.3f}',
            f'{m["realized"]["max_R"]:.2f}',f'{m["marked_RTH_close"]["max_R"]:.2f}',
            f'{m["realized"]["underwater_days"]:.2f}'+("" if m["realized"]["duration_recovered"] else " open"))
add("### Executable portfolio at stressed costs")
table(headers,[row(n,d[n]["portfolio"]["stress"]) for n in keys])
add("### Setup book at stressed costs")
table(headers,[row(n,d[n]["setup"]["stress"]) for n in keys])
add("### Executable portfolio at base costs")
table(headers,[row(n,d[n]["portfolio"]["base"]) for n in keys])
add("""The setup book applies opportunity and duplicate handling without portfolio position capacity. Setup marked drawdown can include overlapping positions in the same instrument and is diagnostic. The executable book enforces one active instrument slot and two total. The corrected simulator normalizes by the planned limit-to-stop R. Frozen bridges use their original cost and risk denominator. This is a documented units change at the trade level. Gross for the fixed conservative bridge and causal models is after explicit price slippage and before flat friction. Base and stress subtract $0.02 and $0.04 per share respectively. Full precision and the base setup results are in results.json.

- **Terminal fix alone.** The family B trigger from the prior bar no longer enters on the close that completes a new leg. Nine frozen setup trades were removed. The 402 common trades had the same intents and exits. Portfolio arbitration changed from 366 to 361 trades, with six originals absent and one new. Stress fell from +88.38R to +85.67R.
- **Target cap alone.** Limit favorable target fills to the intended target and leave adverse stop gaps as modeled. Same decisions, exits and portfolio membership. Stress net fell by 64.21R. This isolates the favorable price improvement.
- **Fixed-trade conservative bridge.** Apply the capped output plus a two-cent entry debit and a two-cent debit on stops and market exits. It is a price sensitivity on frozen decisions and times, so the +4.64R cannot be interpreted as a replay of a causal order contract.
- **Causal execution.** Price qualification is now driven by the completed candle and a limit committed before the arrival open. One full minute of latency, order cancellation, the target trade-through rule, slippage, fixed risk and real order reservations are applied jointly. The causal legacy-lifecycle arm keeps the B completion and expiry conventions for comparison. Both causal arms had similar negative P&L. Applying the corrected completion and expiry policy improved stressed executable P&L by +0.22R while removing two net fills. This isolates the combined lifecycle policy's marginal effect conditional on the execution model.
- **Duration correction.** B1's previous 1,190 days were measured through the last underwater exit. The corrected realized portfolio duration is 1,191.94 days through the recovery exit. This reporting-only change does not alter membership or profitability. In the corrected portfolio, the longest realized underwater interval began February 25, 2016 at 14:34 UTC and remained open at the December 27, 2021 16:04 UTC final exit (2,132.06 days). Minute marks showed 39.48R peak-to-trough, versus 37.82R on booked exits. Minute-close marks exclude extended-hours and intraminute risk.""")
add("## Execution contract in use")
add("""At the 15m signal close, check the inherited structure, EMA and breakout rules, the decision window and the applicable terminal state. Then build a fixed buy limit at close + $0.02, a stop 0.05 decision ATR below structural invalidation, and a planned +1R target off the limit. Check the natural >1 ATR minimum at the anchor, the 2.5 ATR maximum at the limit and significant target room through the allowable band. A stop/target bracket is locked before the eventual opening price is known.

Reserve an instrument slot before submitting. At one minute after the confirmation, fill only if the observed RTH minute open plus modeled entry slippage is within the known limit. An absent arrival bar, invalid session or price above tolerance cancels the order. Do not wait and look for a favorable later print. A better-than-planned fill remains a fill, even if it creates less than 1 ATR of actual risk. Record discrepancies and retain the planned denominator. The corrected portfolio had eight actual-risk exceptions, six target-room exceptions at actual fills and zero fills below the stop. A fill at or below the stop would unwind via the next observable open and would appear in the trade ledger.

The target receives only its posted price and requires a $0.01 trade-through after the entry minute. Stops preserve adverse open gaps and add $0.02 of adverse slippage. The stop is active in the entry minute. Subsequent same-minute ambiguity at an open inside the bracket is resolved stop-first. Opposing EMA confirmation gets one-minute modeled latency. The scheduled exit uses the predefined RTH clock and the early-close convention, with modeled market slippage. SEC order-type descriptions corroborate economic limit and stop behavior. They do not substantiate the particular minute proxy or the chosen cost debits. [SEC order types](https://www.investor.gov/introduction-investing/investing-basics/how-stock-markets-work/types-orders)""")
add("## Order funnel and opportunity arbitration")
e=d["corrected_execution_foundation"]
table(("Portfolio order reason or state","Evaluation rows"),[
    ("Rejected at qualification",820),("Significant area inside planned 1R",359),
    ("At/below natural-risk minimum at decision",303),("Above 2.5 ATR risk at limit",158),
    ("Submitted",405),("Filled",201),("Canceled for price above limit",204),
    ("Canceled for missing bar or invalid session",0),("Portfolio capacity blocked",68),
    ("Duplicate submission blocked",23),("No materially changed arm",778),
    ("Outside the decision window",116),("Controlled terminal crossings suppressed before full signal checks",1097)])
add("""Counts are evaluation rows. A single opportunity can generate several. The terminal count covers continuation-completion bars and bars after nominal expiry, and is a raw price-crossing count before momentum and order filters. It is not an estimate of removed trades. The corrected portfolio filled 49.6% of submitted orders. The $0.02 tolerance is fully consumed by the $0.02 entry debit, so a raw arrival open above the decision close cancels the order. This strict result follows from the fixed contract and is not an estimate of real fill rates. Arrival cancels do not free the simultaneous duplicate candidate to use a print the first intent already inspected. A later independently rearmed signal can become eligible. Dormant C/D families are excluded from reservation, so the corrected engine does not carry frozen shadow duplicate candidates into order arbitration.

Against the 366 frozen executed opportunities, 178 were absent (113 prior winners and 65 prior non-winners), and 13 new opportunities appeared. Of the common opportunities, 17 used a later confirmation, two an earlier confirmation, and the remaining 169 matched the original 15m decision timestamp. Actual execution of every corrected entry was separately delayed by the modeled minute. The package includes opportunity and order ledgers supporting these counts and identifies qualification rejections, fills, cancels, capacity blocks, stale pairs and structural terminal exclusions. The corrected portfolio closed 81 regular stops, 16 adverse stop gaps, 68 targets, 26 capped opening target fills and 10 EMA exits.""")
add("## Verification and limitations")
add("""Eleven new regression tests passed, covering terminal and expiry boundaries, structural stop and room over the price band, exact arrival and session cutoff, missing minutes, marketable-limit cancellation, target touch/through behavior, cap and stop gap treatment, intrabar ambiguity, delayed EMA exits, below-stop fill handling, peak-to-recovery duration, and duplicate behavior after a canceled order. The existing 26 frozen development tests passed separately. The chronological prefix replay agreed on 526 order-state rows and 30 fills/exits after data truncation. Runtime assertions checked no reserved entries, unique filled opportunities, booked execution delay, limit compliance, target caps and same-instrument portfolio non-overlap. The frozen source and selection checksums were verified and the original tracked tree has no changes.

The adapter keeps the prior session-specific qualification dates. It assumes a complete daily RTH session list as observed and no route to trade on omitted data. Without timestamped quotes and broker-eligible prints, the arrival price and target trade-through proxy remain assumptions. The retest, EMA and structure features are mechanical and leave discretionary intent only partly specified. The accounting is equal-risk R, not an account-dollar risk estimate.""")
add("## Next strategy-development specification")
add("""1. **Bearish structure first.** Define a protected swing break and a subsequent confirmed lower high/lower low. Record 4H/1H agreement separately from EMA momentum. Explicitly separate a pullback within an intact bullish structure, a transition after a protected-level break, and a confirmed bearish continuation. Compare false breakdowns without relabeling them after observing the target.
2. **Acceptance at the actual structural edge.** Specify a causal reclaim invalidation and fresh retest confirmation. Keep failed acceptance measured after entry in an outcome column. Use time-masked chart examples and matched order funnels to test whether the refined pre-entry state avoids losses without discarding too many winners.
3. **Dedicated same-session hypotheses.** Design a setup whose confirmation clock, structural stop and opposing target fit the remaining RTH session. Predeclare any faster confirmation as a single distinct test, and compare it with the same same-session horizon and realistic limit/stop contract. Log time-to-threshold with unresolved cases censored at liquidation. Treat variation in exits, target size and confirmation timing as separate changes.
4. **Market conditions and duration.** Track 1H/4H agreement, volatility relative to price, cost in R and concurrent positions. Check whether the proposed edge survives weak periods and both ETFs under capped target execution. Measure marked and realized drawdown, recovery, and frequency. Predefine comparisons and preserve week-level dependence. Require meaningful positive stressed executable economics before a prospective candidate freeze.

The detailed development spec is included with the source. The next authorized research cycle should specify one bearish structural hypothesis and one intraday hypothesis before testing, with separate execution verification and retained price-action, structural and EMA features. This work completed the foundation and the specification only.""")
dest.write_text("\n\n".join(out)+"\n")
