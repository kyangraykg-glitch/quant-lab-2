# SSS C2 historical evaluation report (synthetic)

Frozen candidate 3a21ff9b514577790608d3777816246c427ee2c7; protocol sha256 17c25aee3a2cb127e38780b1ccd1cd2cc483a78228a0cd2d405935feeac5bb67.

Units: allocated R = P&L / D (worst_risk_D planned at decision); actual R = P&L / A (fill - stop + stress round trip + market-exit slippage). The two are never mixed. Gross / base / stress cost levels. Underlying-price R multiples only, not options-premium returns. Diagnostics are associations, not causal evidence.

**SYNTHETIC FIXTURE RUN: verifies mechanics only; these numbers say nothing about trading performance.**

## Development-stage credibility criteria (primary result; each separately)

| Criterion | Rule | Value | Pass |
|---|---|---|---|
| C1_min_trades | primary portfolio trades >= 150 | 22 | FAIL |
| C2_min_trades_SPY | SPY trades >= 30 | 9 | FAIL |
| C3_min_trades_QQQ | QQQ trades >= 30 | 13 | FAIL |
| C4_stressed_expectancy_positive | mean R_alloc_stress > 0 | -0.2726 | FAIL |
| C5_bootstrap_lower_bound_positive | 95% week-block CI lower bound of mean R_alloc_stress > 0 | -0.6065 | FAIL |
| C6_profit_factor | profit factor (R_alloc_stress) >= 1.20 | 0.4725 | FAIL |
| C7_max_drawdown | chronological marked drawdown (allocated stressed R) <= 15 | 6.7970 | PASS |
| C8_profitable_years | >= 4 of 6 calendar years (fill year) with total R_alloc_stress > 0 | 0 | FAIL |
| C9_SPY_positive | SPY mean R_alloc_stress > 0 | -0.1797 | FAIL |
| C10_QQQ_positive | QQQ mean R_alloc_stress > 0 | -0.3369 | FAIL |

Aspirational objectives (not gates): {"win_rate": {"value": 0.2727272727272727, "target": 0.65, "met": false}, "expectancy_R": {"value": -0.27259016977255524, "target": 0.3, "met": false}, "profit_factor": {"value": 0.47246644948178934, "target": 1.75, "met": false}, "max_drawdown_R": {"value": 6.796983734996219, "target_below": 15.0, "met": true}, "consistency": {"profitable_years": {"2016": -5.996983734996216, "2017": 0.0, "2018": 0.0, "2019": 0.0, "2020": 0.0, "2021": 0.0}, "SPY": -0.17972598288993483, "QQQ": -0.3368807606912926}}

## Evaluation-integrity sensitivities (H1; sensitivities never replace the primary criteria)

- Intraminute adverse-exposure drawdown: {"primary_chrono_minute_close_drawdown": 6.796983734996219, "approx_adverse_intraminute_drawdown": 6.796983734996219, "C7_would_pass_on_adverse": true, "note": "sensitivity only; C7 is evaluated on the primary minute-close measure"}
- Unresolved trades: {"n_unresolved": 0, "rows": [], "note": "no unresolved trades: the credibility assessment is unaffected"}
- Reserved-session exposure: {"n_exposed": 2, "exposed_stats": {"n": 2, "excluded_missing": 0, "win_rate": 0.5, "expectancy_R": 0.0999544315333819, "total_R": 0.1999088630667638, "profit_factor": 1.2559808612440284, "avg_win_R": 0.9808612440191398, "avg_loss_R": -0.780952380952376, "realized_drawdown_R": 0.780952380952376, "max_losing_streak": 1}, "excluding_exposed": {"stats": {"n": 20, "excluded_missing": 0, "win_rate": 0.25, "expectancy_R": -0.309844629903149, "total_R": -6.19689259806298, "profit_factor": 0.4146704138914637, "avg_win_R": 0.8780243061225462, "avg_loss_R": -0.7058009419117142, "realized_drawdown_R": 6.19689259806298, "max_losing_streak": 5}, "equity": {"realized_drawdown": 6.19689259806298, "chrono_minute_close_drawdown": 6.996892598062984, "approx_adverse_intraminute_drawdown": 6.996892598062984, "final": -6.19689259806298}, "criteria": [{"id": "C1_min_trades", "value": 20, "pass": false}, {"id": "C2_min_trades_SPY", "value": 8, "pass": false}, {"id": "C3_min_trades_QQQ", "value": 12, "pass": false}, {"id": "C4_stressed_expectancy_positive", "value": -0.309844629903149, "pass": false}, {"id": "C5_bootstrap_lower_bound_positive", "value": -0.7092055846215123, "pass": false}, {"id": "C6_profit_factor", "value": 0.4146704138914637, "pass": false}, {"id": "C7_max_drawdown", "value": 6.996892598062984, "pass": true}, {"id": "C8_profitable_years", "value": 0, "pass": false}, {"id": "C9_SPY_positive", "value": -0.10457268313212968, "pass": false}, {"id": "C10_QQQ_positive", "value": -0.44669259441716186, "pass": false}], "pass_fail_changes": []}, "note": "reserved sessions are masked for entries only; their prices were visible to the owner (ledger 2026-12-09) and remain structural context, so they are NOT unseen validation data"}

Reserved sessions are masked for entries only. Their prices were visible to the owner and remain structural context; they are not unseen validation data.

Missed-opportunity scope: baseline-only and capacity-displaced opportunity diagnostics only see opportunities that at least one interpretation acted on; opportunities missed by BOTH interpretations (never recognised, or rejected by shared structural/economic rules) are not captured

Execution audit, all runs pass: True

| Run | Trades checked | Violations (all checks) | Masked orders |
|---|---|---|---|
| primary/contextual/setup | 99 | 0 | 4 |
| primary/contextual/portfolio_M0 | 22 | 0 | 5 |
| primary/contextual/portfolio_M1 | 22 | 0 | 5 |
| primary/contextual/portfolio_M2 | 22 | 0 | 5 |
| primary/structural_baseline/setup | 105 | 0 | 6 |
| primary/structural_baseline/portfolio_M0 | 24 | 0 | 7 |
| primary/structural_baseline/portfolio_M1 | 24 | 0 | 7 |
| primary/structural_baseline/portfolio_M2 | 24 | 0 | 7 |
| secondary/contextual/setup | 36 | 0 | 2 |
| secondary/contextual/portfolio_M0 | 12 | 0 | 2 |
| secondary/contextual/portfolio_M1 | 12 | 0 | 2 |
| secondary/contextual/portfolio_M2 | 12 | 0 | 2 |
| secondary/structural_baseline/setup | 45 | 0 | 3 |
| secondary/structural_baseline/portfolio_M0 | 15 | 0 | 3 |
| secondary/structural_baseline/portfolio_M1 | 15 | 0 | 3 |
| secondary/structural_baseline/portfolio_M2 | 15 | 0 | 3 |

Equivalence assertions: {"coverage": {"rejection_then_advance": {"every": 200, "calls": 993410, "checked": 4962}, "warning_episode": {"every": 5, "calls": 9514, "checked": 1902}, "barriers_swings": {"every": 20, "calls": 33004, "checked": 1640}, "avail_j": {"every": 500, "calls": 391525, "checked": 777}}, "mismatches": 0, "note": "deterministic sampled online assertions against the original 3a21ff9 code paths; any mismatch aborts the run, so completion implies zero mismatches on every checked call. Unchecked calls are covered by the synthetic equivalence evidence only."}

Unresolved trades per run: {'primary/contextual/setup': 0, 'primary/contextual/portfolio_M0': 0, 'primary/contextual/portfolio_M1': 0, 'primary/contextual/portfolio_M2': 0, 'primary/structural_baseline/setup': 0, 'primary/structural_baseline/portfolio_M0': 0, 'primary/structural_baseline/portfolio_M1': 0, 'primary/structural_baseline/portfolio_M2': 0, 'secondary/contextual/setup': 0, 'secondary/contextual/portfolio_M0': 0, 'secondary/contextual/portfolio_M1': 0, 'secondary/contextual/portfolio_M2': 0, 'secondary/structural_baseline/setup': 0, 'secondary/structural_baseline/portfolio_M0': 0, 'secondary/structural_baseline/portfolio_M1': 0, 'secondary/structural_baseline/portfolio_M2': 0}

## primary/contextual/setup

Decision actions {'wait': 1648, 'observe': 124, 'enter': 46}; order states {'filled': 33, 'not_selected_one_order_per_instrument': 9, 'masked_reserved_session': 4}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 33 | 0.3030 | -0.1299 | 0.6697 | -4.2882 | 5.0421 | None |
| allocated | R_alloc_base | 33 | 0.3030 | -0.1596 | 0.6148 | -5.2666 | 5.7966 | None |
| allocated | R_alloc_stress | 33 | 0.3030 | -0.1892 | 0.5652 | -6.2451 | 6.5675 | [-0.5026369688088801, 0.04835066684571121] |
| actual | R_actual_base | 33 | 0.3030 | -0.3109 | 0.4956 | -10.2583 | 10.8526 | None |
| actual | R_actual_stress | 33 | 0.3030 | -0.3535 | 0.4545 | -11.6647 | 11.9661 | [-0.7065165425723008, -0.07349359638549159] |

Chronological equity: {'allocated': {'realized_drawdown': 6.567483314208809, 'chrono_minute_close_drawdown': 7.0450884536535225, 'approx_adverse_intraminute_drawdown': 7.0450884536535225, 'final': -6.245088453653518}, 'actual': {'realized_drawdown': 11.966127092807339, 'chrono_minute_close_drawdown': 12.708149728691776, 'approx_adverse_intraminute_drawdown': 12.708149728691776, 'final': -11.6646714678222}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 7}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 33 | 0.3030 | -0.1299 | 0.6697 | -4.2882 | 5.0421 | None |
| allocated | R_alloc_base | 33 | 0.3030 | -0.1596 | 0.6148 | -5.2666 | 5.7966 | None |
| allocated | R_alloc_stress | 33 | 0.3030 | -0.1892 | 0.5652 | -6.2451 | 6.5675 | [-0.5026369688088801, 0.04835066684571121] |
| actual | R_actual_base | 33 | 0.3030 | -0.3109 | 0.4956 | -10.2583 | 10.8526 | None |
| actual | R_actual_stress | 33 | 0.3030 | -0.3535 | 0.4545 | -11.6647 | 11.9661 | [-0.7065165425723008, -0.07349359638549159] |

Chronological equity: {'allocated': {'realized_drawdown': 6.567483314208809, 'chrono_minute_close_drawdown': 7.0450884536535225, 'approx_adverse_intraminute_drawdown': 7.0450884536535225, 'final': -6.245088453653518}, 'actual': {'realized_drawdown': 11.966127092807339, 'chrono_minute_close_drawdown': 12.708149728691776, 'approx_adverse_intraminute_drawdown': 12.708149728691776, 'final': -11.6646714678222}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 7}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 33 | 0.3030 | -0.1299 | 0.6697 | -4.2882 | 5.0421 | None |
| allocated | R_alloc_base | 33 | 0.3030 | -0.1596 | 0.6148 | -5.2666 | 5.7966 | None |
| allocated | R_alloc_stress | 33 | 0.3030 | -0.1892 | 0.5652 | -6.2451 | 6.5675 | [-0.5026369688088801, 0.04835066684571121] |
| actual | R_actual_base | 33 | 0.3030 | -0.3109 | 0.4956 | -10.2583 | 10.8526 | None |
| actual | R_actual_stress | 33 | 0.3030 | -0.3535 | 0.4545 | -11.6647 | 11.9661 | [-0.7065165425723008, -0.07349359638549159] |

Chronological equity: {'allocated': {'realized_drawdown': 6.567483314208809, 'chrono_minute_close_drawdown': 7.0450884536535225, 'approx_adverse_intraminute_drawdown': 7.0450884536535225, 'final': -6.245088453653518}, 'actual': {'realized_drawdown': 11.966127092807339, 'chrono_minute_close_drawdown': 12.708149728691776, 'approx_adverse_intraminute_drawdown': 12.708149728691776, 'final': -11.6646714678222}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 7}

## primary/contextual/portfolio_M0

Decision actions {'wait': 1679, 'observe': 133, 'enter': 68}; order states {'capacity_blocked': 34, 'filled': 22, 'not_selected_one_order_per_instrument': 7, 'masked_reserved_session': 5}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 22 | 0.2727 | -0.2039 | 0.5609 | -4.4865 | 4.4865 | None |
| allocated | R_alloc_base | 22 | 0.2727 | -0.2383 | 0.5143 | -5.2418 | 5.2418 | None |
| allocated | R_alloc_stress | 22 | 0.2727 | -0.2726 | 0.4725 | -5.9970 | 5.9970 | [-0.606458582217517, -0.007879880199618147] |
| actual | R_actual_base | 22 | 0.2727 | -0.3777 | 0.4405 | -8.3100 | 8.3100 | None |
| actual | R_actual_stress | 22 | 0.2727 | -0.4237 | 0.4041 | -9.3217 | 9.3217 | [-0.7966144736477039, -0.1091673909017924] |

Chronological equity: {'allocated': {'realized_drawdown': 5.996983734996215, 'chrono_minute_close_drawdown': 6.796983734996219, 'approx_adverse_intraminute_drawdown': 6.796983734996219, 'final': -5.996983734996215}, 'actual': {'realized_drawdown': 9.321724452652703, 'chrono_minute_close_drawdown': 10.36520271352228, 'approx_adverse_intraminute_drawdown': 10.36520271352228, 'final': -9.321724452652703}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 3}

## primary/contextual/portfolio_M1

Decision actions {'wait': 1679, 'observe': 133, 'enter': 68}; order states {'capacity_blocked': 34, 'filled': 22, 'not_selected_one_order_per_instrument': 7, 'masked_reserved_session': 5}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 22 | 0.2727 | -0.2039 | 0.5609 | -4.4865 | 4.4865 | None |
| allocated | R_alloc_base | 22 | 0.2727 | -0.2383 | 0.5143 | -5.2418 | 5.2418 | None |
| allocated | R_alloc_stress | 22 | 0.2727 | -0.2726 | 0.4725 | -5.9970 | 5.9970 | [-0.606458582217517, -0.007879880199618147] |
| actual | R_actual_base | 22 | 0.2727 | -0.3777 | 0.4405 | -8.3100 | 8.3100 | None |
| actual | R_actual_stress | 22 | 0.2727 | -0.4237 | 0.4041 | -9.3217 | 9.3217 | [-0.7966144736477039, -0.1091673909017924] |

Chronological equity: {'allocated': {'realized_drawdown': 5.996983734996215, 'chrono_minute_close_drawdown': 6.796983734996219, 'approx_adverse_intraminute_drawdown': 6.796983734996219, 'final': -5.996983734996215}, 'actual': {'realized_drawdown': 9.321724452652703, 'chrono_minute_close_drawdown': 10.36520271352228, 'approx_adverse_intraminute_drawdown': 10.36520271352228, 'final': -9.321724452652703}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 3}

## primary/contextual/portfolio_M2

Decision actions {'wait': 1679, 'observe': 133, 'enter': 68}; order states {'capacity_blocked': 34, 'filled': 22, 'not_selected_one_order_per_instrument': 7, 'masked_reserved_session': 5}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 22 | 0.2727 | -0.2039 | 0.5609 | -4.4865 | 4.4865 | None |
| allocated | R_alloc_base | 22 | 0.2727 | -0.2383 | 0.5143 | -5.2418 | 5.2418 | None |
| allocated | R_alloc_stress | 22 | 0.2727 | -0.2726 | 0.4725 | -5.9970 | 5.9970 | [-0.606458582217517, -0.007879880199618147] |
| actual | R_actual_base | 22 | 0.2727 | -0.3777 | 0.4405 | -8.3100 | 8.3100 | None |
| actual | R_actual_stress | 22 | 0.2727 | -0.4237 | 0.4041 | -9.3217 | 9.3217 | [-0.7966144736477039, -0.1091673909017924] |

Chronological equity: {'allocated': {'realized_drawdown': 5.996983734996215, 'chrono_minute_close_drawdown': 6.796983734996219, 'approx_adverse_intraminute_drawdown': 6.796983734996219, 'final': -5.996983734996215}, 'actual': {'realized_drawdown': 9.321724452652703, 'chrono_minute_close_drawdown': 10.36520271352228, 'approx_adverse_intraminute_drawdown': 10.36520271352228, 'final': -9.321724452652703}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 3}

## primary/structural_baseline/setup

Decision actions {'wait': 1622, 'observe': 121, 'enter': 50}; order states {'filled': 35, 'not_selected_one_order_per_instrument': 9, 'masked_reserved_session': 6}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 35 | 0.2857 | -0.1010 | 0.7444 | -3.5344 | 5.6755 | None |
| allocated | R_alloc_base | 35 | 0.2857 | -0.1330 | 0.6818 | -4.6533 | 6.3207 | None |
| allocated | R_alloc_stress | 35 | 0.2857 | -0.1649 | 0.6257 | -5.7721 | 7.0594 | [-0.4271863654254808, 0.19200016786798874] |
| actual | R_actual_base | 35 | 0.2857 | -0.2334 | 0.6313 | -8.1674 | 10.9596 | None |
| actual | R_actual_stress | 35 | 0.2857 | -0.2811 | 0.5793 | -9.8384 | 12.0484 | [-0.6352679765683794, 0.2614713183781308] |

Chronological equity: {'allocated': {'realized_drawdown': 6.854450304989222, 'chrono_minute_close_drawdown': 7.510853952025418, 'approx_adverse_intraminute_drawdown': 7.557833817797225, 'final': -5.772119627163251}, 'actual': {'realized_drawdown': 11.85815231481571, 'chrono_minute_close_drawdown': 12.479799330291097, 'approx_adverse_intraminute_drawdown': 12.539121364189397, 'final': -9.838363096372449}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 8}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 35 | 0.2857 | -0.1010 | 0.7444 | -3.5344 | 5.6755 | None |
| allocated | R_alloc_base | 35 | 0.2857 | -0.1330 | 0.6818 | -4.6533 | 6.3207 | None |
| allocated | R_alloc_stress | 35 | 0.2857 | -0.1649 | 0.6257 | -5.7721 | 7.0594 | [-0.4271863654254808, 0.19200016786798874] |
| actual | R_actual_base | 35 | 0.2857 | -0.2334 | 0.6313 | -8.1674 | 10.9596 | None |
| actual | R_actual_stress | 35 | 0.2857 | -0.2811 | 0.5793 | -9.8384 | 12.0484 | [-0.6352679765683794, 0.2614713183781308] |

Chronological equity: {'allocated': {'realized_drawdown': 6.854450304989222, 'chrono_minute_close_drawdown': 7.510853952025418, 'approx_adverse_intraminute_drawdown': 7.557833817797225, 'final': -5.772119627163251}, 'actual': {'realized_drawdown': 11.85815231481571, 'chrono_minute_close_drawdown': 12.479799330291097, 'approx_adverse_intraminute_drawdown': 12.539121364189397, 'final': -9.838363096372449}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 8}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 35 | 0.2857 | -0.1010 | 0.7444 | -3.5344 | 5.6755 | None |
| allocated | R_alloc_base | 35 | 0.2857 | -0.1330 | 0.6818 | -4.6533 | 6.3207 | None |
| allocated | R_alloc_stress | 35 | 0.2857 | -0.1649 | 0.6257 | -5.7721 | 7.0594 | [-0.4271863654254808, 0.19200016786798874] |
| actual | R_actual_base | 35 | 0.2857 | -0.2334 | 0.6313 | -8.1674 | 10.9596 | None |
| actual | R_actual_stress | 35 | 0.2857 | -0.2811 | 0.5793 | -9.8384 | 12.0484 | [-0.6352679765683794, 0.2614713183781308] |

Chronological equity: {'allocated': {'realized_drawdown': 6.854450304989222, 'chrono_minute_close_drawdown': 7.510853952025418, 'approx_adverse_intraminute_drawdown': 7.557833817797225, 'final': -5.772119627163251}, 'actual': {'realized_drawdown': 11.85815231481571, 'chrono_minute_close_drawdown': 12.479799330291097, 'approx_adverse_intraminute_drawdown': 12.539121364189397, 'final': -9.838363096372449}}; exposure {'max_concurrent_positions': 4, 'overnight_positions': 8}

## primary/structural_baseline/portfolio_M0

Decision actions {'wait': 1651, 'observe': 130, 'enter': 75}; order states {'capacity_blocked': 36, 'filled': 24, 'masked_reserved_session': 7, 'not_selected_one_order_per_instrument': 7, 'cancelled_opening_price_outside_limit': 1}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 24 | 0.2917 | -0.1262 | 0.7193 | -3.0297 | 4.4977 | None |
| allocated | R_alloc_base | 24 | 0.2917 | -0.1635 | 0.6572 | -3.9251 | 5.1432 | None |
| allocated | R_alloc_stress | 24 | 0.2917 | -0.2009 | 0.6020 | -4.8205 | 5.7887 | [-0.5246821468650269, 0.21724300159009685] |
| actual | R_actual_base | 24 | 0.2917 | -0.1902 | 0.7100 | -4.5650 | 7.5710 | None |
| actual | R_actual_stress | 24 | 0.2917 | -0.2420 | 0.6510 | -5.8091 | 8.4405 | [-0.669905140623279, 0.47520253921587047] |

Chronological equity: {'allocated': {'realized_drawdown': 5.7887123942298055, 'chrono_minute_close_drawdown': 6.230898482757373, 'approx_adverse_intraminute_drawdown': 6.230898482757373, 'final': -4.820519278044016}, 'actual': {'realized_drawdown': 8.44048280135826, 'chrono_minute_close_drawdown': 9.16548280135828, 'approx_adverse_intraminute_drawdown': 9.16548280135828, 'final': -5.809141571399}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 4}

## primary/structural_baseline/portfolio_M1

Decision actions {'wait': 1651, 'observe': 130, 'enter': 75}; order states {'capacity_blocked': 36, 'filled': 24, 'masked_reserved_session': 7, 'not_selected_one_order_per_instrument': 7, 'cancelled_opening_price_outside_limit': 1}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 24 | 0.2917 | -0.1262 | 0.7193 | -3.0297 | 4.4977 | None |
| allocated | R_alloc_base | 24 | 0.2917 | -0.1635 | 0.6572 | -3.9251 | 5.1432 | None |
| allocated | R_alloc_stress | 24 | 0.2917 | -0.2009 | 0.6020 | -4.8205 | 5.7887 | [-0.5246821468650269, 0.21724300159009685] |
| actual | R_actual_base | 24 | 0.2917 | -0.1902 | 0.7100 | -4.5650 | 7.5710 | None |
| actual | R_actual_stress | 24 | 0.2917 | -0.2420 | 0.6510 | -5.8091 | 8.4405 | [-0.669905140623279, 0.47520253921587047] |

Chronological equity: {'allocated': {'realized_drawdown': 5.7887123942298055, 'chrono_minute_close_drawdown': 6.230898482757373, 'approx_adverse_intraminute_drawdown': 6.230898482757373, 'final': -4.820519278044016}, 'actual': {'realized_drawdown': 8.44048280135826, 'chrono_minute_close_drawdown': 9.16548280135828, 'approx_adverse_intraminute_drawdown': 9.16548280135828, 'final': -5.809141571399}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 4}

## primary/structural_baseline/portfolio_M2

Decision actions {'wait': 1651, 'observe': 130, 'enter': 75}; order states {'capacity_blocked': 36, 'filled': 24, 'masked_reserved_session': 7, 'not_selected_one_order_per_instrument': 7, 'cancelled_opening_price_outside_limit': 1}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 24 | 0.2917 | -0.1262 | 0.7193 | -3.0297 | 4.4977 | None |
| allocated | R_alloc_base | 24 | 0.2917 | -0.1635 | 0.6572 | -3.9251 | 5.1432 | None |
| allocated | R_alloc_stress | 24 | 0.2917 | -0.2009 | 0.6020 | -4.8205 | 5.7887 | [-0.5246821468650269, 0.21724300159009685] |
| actual | R_actual_base | 24 | 0.2917 | -0.1902 | 0.7100 | -4.5650 | 7.5710 | None |
| actual | R_actual_stress | 24 | 0.2917 | -0.2420 | 0.6510 | -5.8091 | 8.4405 | [-0.669905140623279, 0.47520253921587047] |

Chronological equity: {'allocated': {'realized_drawdown': 5.7887123942298055, 'chrono_minute_close_drawdown': 6.230898482757373, 'approx_adverse_intraminute_drawdown': 6.230898482757373, 'final': -4.820519278044016}, 'actual': {'realized_drawdown': 8.44048280135826, 'chrono_minute_close_drawdown': 9.16548280135828, 'approx_adverse_intraminute_drawdown': 9.16548280135828, 'final': -5.809141571399}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 4}

## secondary/contextual/setup

Decision actions {'wait': 780, 'observe': 87, 'enter': 14}; order states {'filled': 12, 'masked_reserved_session': 2}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/contextual/portfolio_M0

Decision actions {'wait': 780, 'observe': 87, 'enter': 14}; order states {'filled': 12, 'masked_reserved_session': 2}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/contextual/portfolio_M1

Decision actions {'wait': 780, 'observe': 87, 'enter': 14}; order states {'filled': 12, 'masked_reserved_session': 2}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/contextual/portfolio_M2

Decision actions {'wait': 780, 'observe': 87, 'enter': 14}; order states {'filled': 12, 'masked_reserved_session': 2}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 12 | 0.4167 | 0.0664 | 1.2200 | 0.7966 | 3.4388 | None |
| allocated | R_alloc_base | 12 | 0.4167 | 0.0043 | 1.0126 | 0.0522 | 3.9810 | None |
| allocated | R_alloc_stress | 12 | 0.4167 | -0.0577 | 0.8509 | -0.6922 | 4.5233 | [-0.5544918294917939, 0.2659354773866662] |
| actual | R_actual_base | 12 | 0.4167 | 0.1365 | 1.3073 | 1.6375 | 5.1397 | None |
| actual | R_actual_stress | 12 | 0.4167 | 0.0482 | 1.0952 | 0.5784 | 5.9091 | [-0.7348484848484604, 0.5660913647755884] |

Chronological equity: {'allocated': {'realized_drawdown': 4.523272246956214, 'chrono_minute_close_drawdown': 5.655415104099087, 'approx_adverse_intraminute_drawdown': 5.655415104099087, 'final': -0.6921957234884271}, 'actual': {'realized_drawdown': 5.909090909090768, 'chrono_minute_close_drawdown': 7.438181818181686, 'approx_adverse_intraminute_drawdown': 7.438181818181686, 'final': 0.5783663704718498}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/structural_baseline/setup

Decision actions {'wait': 761, 'observe': 84, 'enter': 18}; order states {'filled': 15, 'masked_reserved_session': 3}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/structural_baseline/portfolio_M0

Decision actions {'wait': 761, 'observe': 84, 'enter': 18}; order states {'filled': 15, 'masked_reserved_session': 3}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/structural_baseline/portfolio_M1

Decision actions {'wait': 761, 'observe': 84, 'enter': 18}; order states {'filled': 15, 'masked_reserved_session': 3}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## secondary/structural_baseline/portfolio_M2

Decision actions {'wait': 761, 'observe': 84, 'enter': 18}; order states {'filled': 15, 'masked_reserved_session': 3}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 15 | 0.4667 | 0.1794 | 1.6251 | 2.6907 | 2.2639 | None |
| allocated | R_alloc_base | 15 | 0.4667 | 0.1163 | 1.3545 | 1.7440 | 2.8089 | None |
| allocated | R_alloc_stress | 15 | 0.4667 | 0.0532 | 1.1440 | 0.7973 | 3.3540 | [-0.38332845182954606, 0.5577692563063744] |
| actual | R_actual_base | 15 | 0.4667 | 0.2492 | 1.6017 | 3.7374 | 3.7560 | None |
| actual | R_actual_stress | 15 | 0.4667 | 0.1629 | 1.3455 | 2.4441 | 4.5405 | [-0.5036151208025891, 0.8816212224577215] |

Chronological equity: {'allocated': {'realized_drawdown': 3.3539740013421193, 'chrono_minute_close_drawdown': 4.165941419888412, 'approx_adverse_intraminute_drawdown': 4.165941419888412, 'final': 0.7972779607222481}, 'actual': {'realized_drawdown': 4.540540540540315, 'chrono_minute_close_drawdown': 5.572472358722053, 'approx_adverse_intraminute_drawdown': 5.572472358722053, 'final': 2.444075829931482}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 0}

## Comparisons

```
{
 "primary": {
  "contextual_vs_baseline_setup": {
   "M0": {
    "n_pairs": 30,
    "contextual_mean": -0.2305363721226876,
    "baseline_mean": -0.2305363721226876,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.22366757000903634,
     "total_R": 0.671002710027109,
     "profit_factor": 1.8752209261223283,
     "avg_win_R": 0.7188346883468824,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 5,
     "excluded_missing": 0,
     "win_rate": 0.4,
     "expectancy_R": 0.22879430730347544,
     "total_R": 1.1439715365173773,
     "profit_factor": 1.626880725478254,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.6082877172764826,
     "realized_drawdown_R": 1.8248631518294476,
     "max_losing_streak": 3
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 30,
    "contextual_mean": -0.2305363721226876,
    "baseline_mean": -0.2305363721226876,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.22366757000903634,
     "total_R": 0.671002710027109,
     "profit_factor": 1.8752209261223283,
     "avg_win_R": 0.7188346883468824,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 5,
     "excluded_missing": 0,
     "win_rate": 0.4,
     "expectancy_R": 0.22879430730347544,
     "total_R": 1.1439715365173773,
     "profit_factor": 1.626880725478254,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.6082877172764826,
     "realized_drawdown_R": 1.8248631518294476,
     "max_losing_streak": 3
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 30,
    "contextual_mean": -0.2305363721226876,
    "baseline_mean": -0.2305363721226876,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.22366757000903634,
     "total_R": 0.671002710027109,
     "profit_factor": 1.8752209261223283,
     "avg_win_R": 0.7188346883468824,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 5,
     "excluded_missing": 0,
     "win_rate": 0.4,
     "expectancy_R": 0.22879430730347544,
     "total_R": 1.1439715365173773,
     "profit_factor": 1.626880725478254,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.6082877172764826,
     "realized_drawdown_R": 1.8248631518294476,
     "max_losing_streak": 3
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "contextual_vs_baseline_portfolio": {
   "M0": {
    "n_pairs": 20,
    "contextual_mean": -0.31395487780672104,
    "baseline_mean": -0.31395487780672104,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 2,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.14105691056910258,
     "total_R": 0.28211382113820516,
     "profit_factor": 1.3679745493107076,
     "avg_win_R": 1.048780487804861,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 4,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.36464456952260144,
     "total_R": 1.4585782780904057,
     "profit_factor": 1.9657818819274278,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.7551282051282096,
     "realized_drawdown_R": 1.510256410256419,
     "max_losing_streak": 2
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 20,
    "contextual_mean": -0.31395487780672104,
    "baseline_mean": -0.31395487780672104,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 2,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.14105691056910258,
     "total_R": 0.28211382113820516,
     "profit_factor": 1.3679745493107076,
     "avg_win_R": 1.048780487804861,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 4,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.36464456952260144,
     "total_R": 1.4585782780904057,
     "profit_factor": 1.9657818819274278,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.7551282051282096,
     "realized_drawdown_R": 1.510256410256419,
     "max_losing_streak": 2
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 20,
    "contextual_mean": -0.31395487780672104,
    "baseline_mean": -0.31395487780672104,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 2,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.14105691056910258,
     "total_R": 0.28211382113820516,
     "profit_factor": 1.3679745493107076,
     "avg_win_R": 1.048780487804861,
     "avg_loss_R": -0.7666666666666558,
     "realized_drawdown_R": 0.7666666666666558,
     "max_losing_streak": 1
    },
    "only_baseline": {
     "n": 4,
     "excluded_missing": 0,
     "win_rate": 0.5,
     "expectancy_R": 0.36464456952260144,
     "total_R": 1.4585782780904057,
     "profit_factor": 1.9657818819274278,
     "avg_win_R": 1.4844173441734125,
     "avg_loss_R": -0.7551282051282096,
     "realized_drawdown_R": 1.510256410256419,
     "max_losing_streak": 2
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "management_identical_entries_contextual": {
   "M1-M0": {
    "n_pairs": 33,
    "M1_mean": -0.18924510465616726,
    "M0_mean": -0.18924510465616726,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M1": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M0": {
    "n_pairs": 33,
    "M2_mean": -0.18924510465616726,
    "M0_mean": -0.18924510465616726,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M1": {
    "n_pairs": 33,
    "M2_mean": -0.18924510465616726,
    "M1_mean": -0.18924510465616726,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M1": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "portfolio_by_management_contextual": {
   "M0": {
    "n": 22,
    "excluded_missing": 0,
    "win_rate": 0.2727272727272727,
    "expectancy_R": -0.27259016977255524,
    "total_R": -5.996983734996215,
    "profit_factor": 0.47246644948178934,
    "avg_win_R": 0.8951637957719786,
    "avg_loss_R": -0.7104979068517554,
    "realized_drawdown_R": 5.996983734996215,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.606458582217517,
     -0.007879880199618147
    ]
   },
   "M1": {
    "n": 22,
    "excluded_missing": 0,
    "win_rate": 0.2727272727272727,
    "expectancy_R": -0.27259016977255524,
    "total_R": -5.996983734996215,
    "profit_factor": 0.47246644948178934,
    "avg_win_R": 0.8951637957719786,
    "avg_loss_R": -0.7104979068517554,
    "realized_drawdown_R": 5.996983734996215,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.606458582217517,
     -0.007879880199618147
    ]
   },
   "M2": {
    "n": 22,
    "excluded_missing": 0,
    "win_rate": 0.2727272727272727,
    "expectancy_R": -0.27259016977255524,
    "total_R": -5.996983734996215,
    "profit_factor": 0.47246644948178934,
    "avg_win_R": 0.8951637957719786,
    "avg_loss_R": -0.7104979068517554,
    "realized_drawdown_R": 5.996983734996215,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.606458582217517,
     -0.007879880199618147
    ]
   }
  },
  "displaced_opportunities_contextual": {
   "M0": {
    "capacity_blocked": {
     "n": 34,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.0644253932214417,
     "setup_total_R": -0.7731047186573003,
     "setup_profit_factor": 0.7803972492719358,
     "setup_avg_win_R": 0.6868411186096862,
     "setup_avg_loss_R": -0.44005864913700565,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 34,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.0644253932214417,
     "setup_total_R": -0.7731047186573003,
     "setup_profit_factor": 0.7803972492719358,
     "setup_avg_win_R": 0.6868411186096862,
     "setup_avg_loss_R": -0.44005864913700565,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 34,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.0644253932214417,
     "setup_total_R": -0.7731047186573003,
     "setup_profit_factor": 0.7803972492719358,
     "setup_avg_win_R": 0.6868411186096862,
     "setup_avg_loss_R": -0.44005864913700565,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   }
  },
  "management_identical_entries_structural_baseline": {
   "M1-M0": {
    "n_pairs": 35,
    "M1_mean": -0.1649177036332357,
    "M0_mean": -0.1649177036332357,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M1": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M0": {
    "n_pairs": 35,
    "M2_mean": -0.1649177036332357,
    "M0_mean": -0.1649177036332357,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M1": {
    "n_pairs": 35,
    "M2_mean": -0.1649177036332357,
    "M1_mean": -0.1649177036332357,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M1": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "portfolio_by_management_structural_baseline": {
   "M0": {
    "n": 24,
    "excluded_missing": 0,
    "win_rate": 0.2916666666666667,
    "expectancy_R": -0.20085496991850063,
    "total_R": -4.820519278044015,
    "profit_factor": 0.6019901012503427,
    "avg_win_R": 1.0415767107391194,
    "avg_loss_R": -0.712444485483403,
    "realized_drawdown_R": 5.7887123942298055,
    "max_losing_streak": 6,
    "week_block_ci95": [
     -0.5246821468650269,
     0.21724300159009685
    ]
   },
   "M1": {
    "n": 24,
    "excluded_missing": 0,
    "win_rate": 0.2916666666666667,
    "expectancy_R": -0.20085496991850063,
    "total_R": -4.820519278044015,
    "profit_factor": 0.6019901012503427,
    "avg_win_R": 1.0415767107391194,
    "avg_loss_R": -0.712444485483403,
    "realized_drawdown_R": 5.7887123942298055,
    "max_losing_streak": 6,
    "week_block_ci95": [
     -0.5246821468650269,
     0.21724300159009685
    ]
   },
   "M2": {
    "n": 24,
    "excluded_missing": 0,
    "win_rate": 0.2916666666666667,
    "expectancy_R": -0.20085496991850063,
    "total_R": -4.820519278044015,
    "profit_factor": 0.6019901012503427,
    "avg_win_R": 1.0415767107391194,
    "avg_loss_R": -0.712444485483403,
    "realized_drawdown_R": 5.7887123942298055,
    "max_losing_streak": 6,
    "week_block_ci95": [
     -0.5246821468650269,
     0.21724300159009685
    ]
   }
  },
  "displaced_opportunities_structural_baseline": {
   "M0": {
    "capacity_blocked": {
     "n": 36,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.25,
     "setup_expectancy_R": -0.1230500290932694,
     "setup_total_R": -1.4766003491192328,
     "setup_profit_factor": 0.6149749381046747,
     "setup_avg_win_R": 0.7861585285166136,
     "setup_avg_loss_R": -0.42611954829656373,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 36,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.25,
     "setup_expectancy_R": -0.1230500290932694,
     "setup_total_R": -1.4766003491192328,
     "setup_profit_factor": 0.6149749381046747,
     "setup_avg_win_R": 0.7861585285166136,
     "setup_avg_loss_R": -0.42611954829656373,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 36,
     "matched_setup_trades": 12,
     "setup_n": 12,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.25,
     "setup_expectancy_R": -0.1230500290932694,
     "setup_total_R": -1.4766003491192328,
     "setup_profit_factor": 0.6149749381046747,
     "setup_avg_win_R": 0.7861585285166136,
     "setup_avg_loss_R": -0.42611954829656373,
     "setup_realized_drawdown_R": 2.003722781612778,
     "setup_max_losing_streak": 5
    },
    "not_selected_one_order_per_instrument": {
     "n": 7,
     "matched_setup_trades": 1,
     "setup_n": 1,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.0,
     "setup_expectancy_R": -0.5100671140939567,
     "setup_total_R": -0.5100671140939567,
     "setup_profit_factor": 0.0,
     "setup_avg_win_R": null,
     "setup_avg_loss_R": -0.5100671140939567,
     "setup_realized_drawdown_R": 0.5100671140939567,
     "setup_max_losing_streak": 1
    }
   }
  }
 },
 "secondary": {
  "contextual_vs_baseline_setup": {
   "M0": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "contextual_vs_baseline_portfolio": {
   "M0": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 12,
    "contextual_mean": -0.057682976957368924,
    "baseline_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 0
    },
    "only_baseline": {
     "n": 3,
     "excluded_missing": 0,
     "win_rate": 0.6666666666666666,
     "expectancy_R": 0.4964912280702249,
     "total_R": 1.4894736842106746,
     "profit_factor": 2.664705882353251,
     "avg_win_R": 1.1921052631579303,
     "avg_loss_R": -0.8947368421051859,
     "realized_drawdown_R": 0.894736842105186,
     "max_losing_streak": 1
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "management_identical_entries_contextual": {
   "M1-M0": {
    "n_pairs": 12,
    "M1_mean": -0.057682976957368924,
    "M0_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M1": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M0": {
    "n_pairs": 12,
    "M2_mean": -0.057682976957368924,
    "M0_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M1": {
    "n_pairs": 12,
    "M2_mean": -0.057682976957368924,
    "M1_mean": -0.057682976957368924,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M1": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "portfolio_by_management_contextual": {
   "M0": {
    "n": 12,
    "excluded_missing": 0,
    "win_rate": 0.4166666666666667,
    "expectancy_R": -0.057682976957368924,
    "total_R": -0.6921957234884271,
    "profit_factor": 0.8508548700344369,
    "avg_win_R": 0.7897785230843619,
    "avg_loss_R": -0.6630126198443194,
    "realized_drawdown_R": 4.523272246956214,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.5544918294917939,
     0.2659354773866662
    ]
   },
   "M1": {
    "n": 12,
    "excluded_missing": 0,
    "win_rate": 0.4166666666666667,
    "expectancy_R": -0.057682976957368924,
    "total_R": -0.6921957234884271,
    "profit_factor": 0.8508548700344369,
    "avg_win_R": 0.7897785230843619,
    "avg_loss_R": -0.6630126198443194,
    "realized_drawdown_R": 4.523272246956214,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.5544918294917939,
     0.2659354773866662
    ]
   },
   "M2": {
    "n": 12,
    "excluded_missing": 0,
    "win_rate": 0.4166666666666667,
    "expectancy_R": -0.057682976957368924,
    "total_R": -0.6921957234884271,
    "profit_factor": 0.8508548700344369,
    "avg_win_R": 0.7897785230843619,
    "avg_loss_R": -0.6630126198443194,
    "realized_drawdown_R": 4.523272246956214,
    "max_losing_streak": 5,
    "week_block_ci95": [
     -0.5544918294917939,
     0.2659354773866662
    ]
   }
  },
  "displaced_opportunities_contextual": {
   "M0": {},
   "M1": {},
   "M2": {}
  },
  "management_identical_entries_structural_baseline": {
   "M1-M0": {
    "n_pairs": 15,
    "M1_mean": 0.05315186404814987,
    "M0_mean": 0.05315186404814987,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M1": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M0": {
    "n_pairs": 15,
    "M2_mean": 0.05315186404814987,
    "M0_mean": 0.05315186404814987,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M0": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2-M1": {
    "n_pairs": 15,
    "M2_mean": 0.05315186404814987,
    "M1_mean": 0.05315186404814987,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_M2": {
     "n": 0
    },
    "only_M1": {
     "n": 0
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "portfolio_by_management_structural_baseline": {
   "M0": {
    "n": 15,
    "excluded_missing": 0,
    "win_rate": 0.4666666666666667,
    "expectancy_R": 0.05315186404814987,
    "total_R": 0.7972779607222481,
    "profit_factor": 1.1440215206680362,
    "avg_win_R": 0.9047290202482385,
    "avg_loss_R": -0.6919781476269278,
    "realized_drawdown_R": 3.3539740013421193,
    "max_losing_streak": 3,
    "week_block_ci95": [
     -0.38332845182954606,
     0.5577692563063744
    ]
   },
   "M1": {
    "n": 15,
    "excluded_missing": 0,
    "win_rate": 0.4666666666666667,
    "expectancy_R": 0.05315186404814987,
    "total_R": 0.7972779607222481,
    "profit_factor": 1.1440215206680362,
    "avg_win_R": 0.9047290202482385,
    "avg_loss_R": -0.6919781476269278,
    "realized_drawdown_R": 3.3539740013421193,
    "max_losing_streak": 3,
    "week_block_ci95": [
     -0.38332845182954606,
     0.5577692563063744
    ]
   },
   "M2": {
    "n": 15,
    "excluded_missing": 0,
    "win_rate": 0.4666666666666667,
    "expectancy_R": 0.05315186404814987,
    "total_R": 0.7972779607222481,
    "profit_factor": 1.1440215206680362,
    "avg_win_R": 0.9047290202482385,
    "avg_loss_R": -0.6919781476269278,
    "realized_drawdown_R": 3.3539740013421193,
    "max_losing_streak": 3,
    "week_block_ci95": [
     -0.38332845182954606,
     0.5577692563063744
    ]
   }
  },
  "displaced_opportunities_structural_baseline": {
   "M0": {},
   "M1": {},
   "M2": {}
  }
 }
}
```

## Saved benchmarks (verbatim, checksum verified; different strategies and normalizations)

- capped_entry: capped_entry/evidence/run/results.json sha256 ee0b24bf446372ec4d5388c8dbfbd2ca0f5b47a5130f427ecd7d6d951ba883e3 (verified). Differences: different strategy (immediate 15m breakout of the adaptive playbook family, corrected execution contract); planned-R normalization of its own plan (0.25R capped entry variant), 3-session horizon with al15 EMA exit; not paired with SSS trades
- revised_breakout_rev4: revised_breakout/evidence/hist_rev4/summary.json sha256 51a29fd32e3c846afca7a58cf4b024149df6ba5461561396b3620beb998f36da (verified). Differences: different strategy (revised breakout rev. 4, verdict NOT CREDIBLE); net R per planned risk with $0.04 round trip; its own setup/portfolio books; not paired with SSS trades

## Chart review sample: {'losers': 10, 'stop_outs': 10, 'winners': 5, 'late_entries': 4, 'missed_opportunities': 4, 'premature_entries': 2}; excluded (reserved window) {'winners': 1, 'losers': 3, 'stop_outs': 1, 'late_entries': 2, 'premature_entries': 0, 'missed_opportunities': 2, 'management_decisions': 0}

Schema check: {'ok': True, 'missing': {}}
