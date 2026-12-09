# Local development prototype

Seven synthetic unit tests pass (`python -m unittest -v`). These are isolated policies, not an integrated strategy engine or historical backtest. V3_D remains frozen.

V5 risk qualification uses actual fill and buffered structural stop. In a full engine, apply after V3_D qualification, retain existing lifecycle/rearm and portfolio rules, and do not widen stops. Actual fill is not known at decision close; live execution requires a pre-order estimate and explicit fill-time risk handling.

V6_A diagnostic uses the exact V4 export convention: extreme from original breakout bar through decision bar, including breakout bar, divided by decision ATR. This differs from the earlier proposed active-retest-only definition. Keep those hypotheses separate. V6_B recovery state machine is not implemented.

V7 scanner is a prototype only: stop-first on ambiguous bars, stop changes effective next minute, gaps filled at open, fixed original risk, cost-adjusted breakeven or supplied confirmed structural stops. It does not derive swing confirmations or integrate EMA/time exits, costs, arbitration or portfolio logic. The caller must supply causal confirmations. Historical minute data is required to evaluate it.

Retrospective 2016–2021 double-cost screens, not new simulations:

| policy | n | win | expectancy | total R | PF |
|---|---:|---:|---:|---:|---:|
| V3_D |564|55.32%|.153294|86.4581|1.3103|
| V5_A |429|57.34%|.221456|95.0047|1.4681|
| V5_B |254|60.63%|.317039|80.5279|1.7051|
| V6_A export convention |483|57.14%|.193194|93.3125|1.4042|

These screens omit replacement entries and portfolio changes. No candidate promoted. No restricted data read. No repository changes. Full historical SPY/QQQ minute data is absent from the supplied archive; V5/V6/V7 historical evaluations remain blocked. Continuation and bearish/intraday changes deferred until core evaluation.
