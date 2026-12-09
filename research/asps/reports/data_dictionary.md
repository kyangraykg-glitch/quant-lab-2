# Evidence data dictionary

| File or field | Definition |
|---|---|
| ledger.json | Candidate configuration, direction and holding mode, parent benchmark, exact stressed metrics and promotion criteria. Reconciliation records carry the four prior candidate decisions. |
| breakdowns.json | Base and stress summary at setup and executable portfolio levels and by path, direction, instrument, year, mode and family. |
| final_selection.json and final_freeze.sha256 | Retained pipeline and hashes recorded before the reference evaluation. Hash paths are relative to source/. |
| *_trades_[12]x.csv.gz | Distinct setup trades by candidate and cost case. Execution capacity applies to the portfolio subset and its matched export. The 1x and 2x gross paths can differ for D1. |
| *_attempts.csv.gz and *_states.csv.gz | Observed entry states and opening-bar opportunity outcomes under the inherited lifecycle. Qualification attempts can include duplicates and trades later discarded by the portfolio gate. |
| *_matched.csv.gz | Opportunity-aligned attribution using instrument and opportunity identifiers, with baseline and candidate entry times, net stressed R and categories. |
| *_portfolio_matched.csv.gz | Equivalent matched view after inherited portfolio capacity. |
| *_management_[12]x.csv.gz | Stop advancement times, prior and revised stops, favorable threshold observation and preserved original R. |
| *_management_comparison_[12]x.csv.gz | Matched same-opportunity exit, time and P&L impacts under each friction case. |
| opp, id, key, j0 | Frozen opportunity identifiers. Key adds the instrument. j0 is the initial completed context-bar index. |
| j, jd, q, e, xi | Trigger-source bar, decision bar, attempt decision bar, entry minute index and exit minute index. |
| t, exit_t, known_ns, active_ns | UTC Unix nanoseconds. t is the completed decision close. Activation timestamps are executable minute opens. |
| fam, d, setup_note, mode, grade | Setup family, directional sign, inherited path annotation, holding mode and inherited grade. |
| T, I, fill, stop, target, risk, atr | Trigger, structural invalidation, modeled next-minute open, initial buffered stop, area-based target reference, initial per-share risk and decision ATR15. The M_B execution exit uses the nearer full +1R threshold. |
| R, extra_cost | Gross exit R and extra per-share charge. Net R subtracts round-trip costs divided by original risk. |
| retest_depth_atr | Historical signed V4 metric from the original breakout candle through decision close. Negative means adverse penetration. |
| active_retest_atr | Adverse penetration divided by decision ATR15, floored at zero. Starts from the qualifying post-break retest and tracks completed extremes through decision. Null on other paths. |
| mfe_R, mae_R | Excursion measures while the position remained open. They do not determine intrabar order. |
| path_* and p*_before_stop | Inherited counterfactual path diagnostics. Excluded from simulated qualification and promotion. |
| duplicate | Inherited instrument/direction/time arbitration flag. Setup export retains unique trades after filtering this flag. |
| why and reason | Simulator exit reason and attempt outcome. An attempt marked executed is still subject to duplicate and capacity arbitration. |
| state | Forming, incomplete, qualified, stale, invalidated, expired or executed lifecycle state. Some intermediates are transient and terminally recorded under their final outcome. |
