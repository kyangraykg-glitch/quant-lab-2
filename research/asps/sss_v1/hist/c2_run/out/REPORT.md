# SSS C2 historical evaluation report (historical)

Frozen candidate 3a21ff9b514577790608d3777816246c427ee2c7; protocol sha256 7af2fdec9042743bc86eef7011ecdf6c558d2b1af900efb24384576f8559c69c.

Units: allocated R = P&L / D (worst_risk_D planned at decision); actual R = P&L / A (fill - stop + stress round trip + market-exit slippage). The two are never mixed. Gross / base / stress cost levels. Underlying-price R multiples only, not options-premium returns. Diagnostics are associations, not causal evidence.

## Development-stage credibility criteria (primary result; each separately)

| Criterion | Rule | Value | Pass |
|---|---|---|---|
| C1_min_trades | primary portfolio trades >= 150 | 815 | PASS |
| C2_min_trades_SPY | SPY trades >= 30 | 429 | PASS |
| C3_min_trades_QQQ | QQQ trades >= 30 | 386 | PASS |
| C4_stressed_expectancy_positive | mean R_alloc_stress > 0 | -0.1288 | FAIL |
| C5_bootstrap_lower_bound_positive | 95% week-block CI lower bound of mean R_alloc_stress > 0 | -0.1807 | FAIL |
| C6_profit_factor | profit factor (R_alloc_stress) >= 1.20 | 0.6760 | FAIL |
| C7_max_drawdown | chronological marked drawdown (allocated stressed R) <= 15 | 107.0011 | FAIL |
| C8_profitable_years | >= 4 of 6 calendar years (fill year) with total R_alloc_stress > 0 | 0 | FAIL |
| C9_SPY_positive | SPY mean R_alloc_stress > 0 | -0.1485 | FAIL |
| C10_QQQ_positive | QQQ mean R_alloc_stress > 0 | -0.1069 | FAIL |

Aspirational objectives (not gates): {"win_rate": {"value": 0.32515337423312884, "target": 0.65, "met": false}, "expectancy_R": {"value": -0.12875768541332117, "target": 0.3, "met": false}, "profit_factor": {"value": 0.6759615047627716, "target": 1.75, "met": false}, "max_drawdown_R": {"value": 107.00111134727281, "target_below": 15.0, "met": false}, "consistency": {"profitable_years": {"2016": -26.185671003815838, "2017": -30.612248485277807, "2018": -5.045817323598139, "2019": -20.78208407741632, "2020": -1.9646885364914843, "2021": -20.347004185257173}, "SPY": -0.14846821469473495, "QQQ": -0.10685142359537686}}

## Evaluation-integrity sensitivities (H1; sensitivities never replace the primary criteria)

- Intraminute adverse-exposure drawdown: {"primary_chrono_minute_close_drawdown": 107.00111134727281, "approx_adverse_intraminute_drawdown": 107.05925088215655, "C7_would_pass_on_adverse": false, "note": "sensitivity only; C7 is evaluated on the primary minute-close measure"}
- Unresolved trades: {"n_unresolved": 0, "rows": [], "note": "no unresolved trades: the credibility assessment is unaffected"}
- Reserved-session exposure: {"n_exposed": 3, "exposed_stats": {"n": 3, "excluded_missing": 0, "win_rate": 0.6666666666666666, "expectancy_R": 0.028435160973227475, "total_R": 0.08530548291968243, "profit_factor": 1.1603816145684844, "avg_win_R": 0.3085980717559651, "avg_loss_R": -0.5318906605922478, "realized_drawdown_R": 0.5318906605922478, "max_losing_streak": 1}, "excluding_exposed": {"stats": {"n": 812, "excluded_missing": 0, "win_rate": 0.32389162561576357, "expectancy_R": -0.12933844716105475, "total_R": -105.02281909477645, "profit_factor": 0.6751645672826625, "avg_win_R": 0.8299925039675371, "avg_loss_R": -0.5889086477927845, "realized_drawdown_R": 106.5625939194352, "max_losing_streak": 14}, "equity": {"realized_drawdown": 106.5625939194352, "chrono_minute_close_drawdown": 107.0864168301925, "approx_adverse_intraminute_drawdown": 107.14455636507624, "final": -105.02281909477654}, "criteria": [{"id": "C1_min_trades", "value": 812, "pass": true}, {"id": "C2_min_trades_SPY", "value": 427, "pass": true}, {"id": "C3_min_trades_QQQ", "value": 385, "pass": true}, {"id": "C4_stressed_expectancy_positive", "value": -0.12933844716105475, "pass": false}, {"id": "C5_bootstrap_lower_bound_positive", "value": -0.181273603171888, "pass": false}, {"id": "C6_profit_factor", "value": 0.6751645672826625, "pass": false}, {"id": "C7_max_drawdown", "value": 107.0864168301925, "pass": false}, {"id": "C8_profitable_years", "value": 0, "pass": false}, {"id": "C9_SPY_positive", "value": -0.14882186968554978, "pass": false}, {"id": "C10_QQQ_positive", "value": -0.10772956036116024, "pass": false}], "pass_fail_changes": []}, "note": "reserved sessions are masked for entries only; their prices were visible to the owner (ledger 2026-12-09) and remain structural context, so they are NOT unseen validation data"}

Reserved sessions are masked for entries only. Their prices were visible to the owner and remain structural context; they are not unseen validation data.

Missed-opportunity scope: baseline-only and capacity-displaced opportunity diagnostics only see opportunities that at least one interpretation acted on; opportunities missed by BOTH interpretations (never recognised, or rejected by shared structural/economic rules) are not captured

Execution audit, all runs pass: True

| Run | Trades checked | Violations (all checks) | Masked orders |
|---|---|---|---|
| primary/contextual/setup | 3318 | 0 | 595 |
| primary/contextual/portfolio_M0 | 815 | 0 | 599 |
| primary/contextual/portfolio_M1 | 815 | 0 | 599 |
| primary/contextual/portfolio_M2 | 817 | 0 | 599 |
| primary/structural_baseline/setup | 4014 | 0 | 728 |
| primary/structural_baseline/portfolio_M0 | 994 | 0 | 732 |
| primary/structural_baseline/portfolio_M1 | 994 | 0 | 732 |
| primary/structural_baseline/portfolio_M2 | 997 | 0 | 732 |
| secondary/contextual/setup | 900 | 0 | 242 |
| secondary/contextual/portfolio_M0 | 219 | 0 | 242 |
| secondary/contextual/portfolio_M1 | 219 | 0 | 242 |
| secondary/contextual/portfolio_M2 | 219 | 0 | 242 |
| secondary/structural_baseline/setup | 1113 | 0 | 282 |
| secondary/structural_baseline/portfolio_M0 | 274 | 0 | 282 |
| secondary/structural_baseline/portfolio_M1 | 274 | 0 | 282 |
| secondary/structural_baseline/portfolio_M2 | 274 | 0 | 282 |

Equivalence assertions: {"coverage": {"rejection_then_advance": {"every": 200, "calls": 1100659239, "checked": 5503290}, "warning_episode": {"every": 5, "calls": 1161316, "checked": 232260}, "barriers_swings": {"every": 20, "calls": 4336965, "checked": 216839}, "avail_j": {"every": 500, "calls": 103299027, "checked": 206593}}, "mismatches": 0, "note": "deterministic sampled online assertions against the original 3a21ff9 code paths; any mismatch aborts the run, so completion implies zero mismatches on every checked call. Unchecked calls are covered by the synthetic equivalence evidence only."}

Unresolved trades per run: {'primary/contextual/setup': 0, 'primary/contextual/portfolio_M0': 0, 'primary/contextual/portfolio_M1': 0, 'primary/contextual/portfolio_M2': 0, 'primary/structural_baseline/setup': 0, 'primary/structural_baseline/portfolio_M0': 0, 'primary/structural_baseline/portfolio_M1': 0, 'primary/structural_baseline/portfolio_M2': 0, 'secondary/contextual/setup': 0, 'secondary/contextual/portfolio_M0': 0, 'secondary/contextual/portfolio_M1': 0, 'secondary/contextual/portfolio_M2': 0, 'secondary/structural_baseline/setup': 0, 'secondary/structural_baseline/portfolio_M0': 0, 'secondary/structural_baseline/portfolio_M1': 0, 'secondary/structural_baseline/portfolio_M2': 0}

## primary/contextual/setup

Decision actions {'wait': 223236, 'observe': 23570, 'enter': 2698, 'block': 2358}; order states {'filled': 1106, 'masked_reserved_session': 595, 'not_selected_one_order_per_instrument': 494, 'equivalent_open_position': 361, 'cancelled_opening_price_outside_limit': 142}; duplicates (equivalent open position) 361.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1106 | 0.3463 | -0.0614 | 0.8126 | -67.9583 | 70.9887 | None |
| allocated | R_alloc_base | 1106 | 0.3409 | -0.0980 | 0.7240 | -108.3353 | 111.0883 | None |
| allocated | R_alloc_stress | 1106 | 0.3391 | -0.1345 | 0.6480 | -148.7124 | 151.1878 | [-0.18036137594674573, -0.08726644502762428] |
| actual | R_actual_base | 1096 | 0.3403 | -0.1403 | 0.7505 | -153.7546 | 160.7208 | None |
| actual | R_actual_stress | 1096 | 0.3385 | -0.2060 | 0.6634 | -225.7566 | 227.6313 | [-0.28457807316818456, -0.12410798577453915] |

Chronological equity: {'allocated': {'realized_drawdown': 151.1877979141979, 'chrono_minute_close_drawdown': 152.02598396070948, 'approx_adverse_intraminute_drawdown': 152.08412349559322, 'final': -148.71238622529353}, 'actual': {'realized_drawdown': 227.63133519209535, 'chrono_minute_close_drawdown': 228.34916901559208, 'approx_adverse_intraminute_drawdown': 228.43250234892542, 'final': -225.7566489996265}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 198}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1106 | 0.3463 | -0.0614 | 0.8126 | -67.9583 | 70.9887 | None |
| allocated | R_alloc_base | 1106 | 0.3409 | -0.0980 | 0.7240 | -108.3353 | 111.0883 | None |
| allocated | R_alloc_stress | 1106 | 0.3391 | -0.1345 | 0.6480 | -148.7124 | 151.1878 | [-0.18036137594674573, -0.08726644502762428] |
| actual | R_actual_base | 1096 | 0.3403 | -0.1403 | 0.7505 | -153.7546 | 160.7208 | None |
| actual | R_actual_stress | 1096 | 0.3385 | -0.2060 | 0.6634 | -225.7566 | 227.6313 | [-0.28457807316818456, -0.12410798577453915] |

Chronological equity: {'allocated': {'realized_drawdown': 151.1877979141979, 'chrono_minute_close_drawdown': 152.02598396070948, 'approx_adverse_intraminute_drawdown': 152.08412349559322, 'final': -148.71238622529353}, 'actual': {'realized_drawdown': 227.63133519209535, 'chrono_minute_close_drawdown': 228.34916901559208, 'approx_adverse_intraminute_drawdown': 228.43250234892542, 'final': -225.7566489996265}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 198}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1106 | 0.3490 | -0.0597 | 0.8172 | -66.0808 | 69.1112 | None |
| allocated | R_alloc_base | 1106 | 0.3436 | -0.0963 | 0.7280 | -106.4578 | 109.2108 | None |
| allocated | R_alloc_stress | 1106 | 0.3418 | -0.1328 | 0.6515 | -146.8349 | 149.3103 | [-0.17793564566785772, -0.0860917290891251] |
| actual | R_actual_base | 1096 | 0.3431 | -0.1379 | 0.7541 | -151.1618 | 158.1281 | None |
| actual | R_actual_stress | 1096 | 0.3412 | -0.2036 | 0.6665 | -223.1639 | 225.0386 | [-0.282464693528548, -0.1227766195833421] |

Chronological equity: {'allocated': {'realized_drawdown': 149.31029662839083, 'chrono_minute_close_drawdown': 150.14848267490243, 'approx_adverse_intraminute_drawdown': 150.20662220978616, 'final': -146.83488493948647}, 'actual': {'realized_drawdown': 225.0386007281095, 'chrono_minute_close_drawdown': 225.75643455160622, 'approx_adverse_intraminute_drawdown': 225.83976788493956, 'final': -223.16391453564063}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 198}

## primary/contextual/portfolio_M0

Decision actions {'wait': 227425, 'observe': 24074, 'enter': 3340, 'block': 2422}; order states {'capacity_blocked': 1463, 'filled': 815, 'masked_reserved_session': 599, 'not_selected_one_order_per_instrument': 340, 'cancelled_opening_price_outside_limit': 123}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 815 | 0.3325 | -0.0499 | 0.8526 | -40.6357 | 42.7966 | None |
| allocated | R_alloc_base | 815 | 0.3276 | -0.0893 | 0.7571 | -72.7866 | 74.3655 | None |
| allocated | R_alloc_stress | 815 | 0.3252 | -0.1288 | 0.6760 | -104.9375 | 106.4773 | [-0.18074561987197868, -0.07824041465383438] |
| actual | R_actual_base | 807 | 0.3271 | -0.1245 | 0.7882 | -100.4546 | 108.4443 | None |
| actual | R_actual_stress | 807 | 0.3247 | -0.1977 | 0.6928 | -159.5234 | 162.3359 | [-0.2860059346962295, -0.10350944859288433] |

Chronological equity: {'allocated': {'realized_drawdown': 106.47728843651551, 'chrono_minute_close_drawdown': 107.00111134727281, 'approx_adverse_intraminute_drawdown': 107.05925088215655, 'final': -104.93751361185684}, 'actual': {'realized_drawdown': 162.3358817690657, 'chrono_minute_close_drawdown': 163.01673283289549, 'approx_adverse_intraminute_drawdown': 163.05928602438493, 'final': -159.52344491208302}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 105}

## primary/contextual/portfolio_M1

Decision actions {'wait': 227425, 'observe': 24074, 'enter': 3340, 'block': 2422}; order states {'capacity_blocked': 1463, 'filled': 815, 'masked_reserved_session': 599, 'not_selected_one_order_per_instrument': 340, 'cancelled_opening_price_outside_limit': 123}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 815 | 0.3325 | -0.0499 | 0.8526 | -40.6357 | 42.7966 | None |
| allocated | R_alloc_base | 815 | 0.3276 | -0.0893 | 0.7571 | -72.7866 | 74.3655 | None |
| allocated | R_alloc_stress | 815 | 0.3252 | -0.1288 | 0.6760 | -104.9375 | 106.4773 | [-0.18074561987197868, -0.07824041465383438] |
| actual | R_actual_base | 807 | 0.3271 | -0.1245 | 0.7882 | -100.4546 | 108.4443 | None |
| actual | R_actual_stress | 807 | 0.3247 | -0.1977 | 0.6928 | -159.5234 | 162.3359 | [-0.2860059346962295, -0.10350944859288433] |

Chronological equity: {'allocated': {'realized_drawdown': 106.47728843651551, 'chrono_minute_close_drawdown': 107.00111134727281, 'approx_adverse_intraminute_drawdown': 107.05925088215655, 'final': -104.93751361185684}, 'actual': {'realized_drawdown': 162.3358817690657, 'chrono_minute_close_drawdown': 163.01673283289549, 'approx_adverse_intraminute_drawdown': 163.05928602438493, 'final': -159.52344491208302}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 105}

## primary/contextual/portfolio_M2

Decision actions {'wait': 227422, 'observe': 24074, 'enter': 3340, 'block': 2422}; order states {'capacity_blocked': 1461, 'filled': 817, 'masked_reserved_session': 599, 'not_selected_one_order_per_instrument': 340, 'cancelled_opening_price_outside_limit': 123}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 817 | 0.3366 | -0.0462 | 0.8628 | -37.7277 | 39.8886 | None |
| allocated | R_alloc_base | 817 | 0.3317 | -0.0856 | 0.7661 | -69.9376 | 71.5165 | None |
| allocated | R_alloc_stress | 817 | 0.3293 | -0.1250 | 0.6839 | -102.1475 | 103.6873 | [-0.1776104604784007, -0.07501050500850794] |
| actual | R_actual_base | 809 | 0.3313 | -0.1185 | 0.7977 | -95.8273 | 103.8170 | None |
| actual | R_actual_stress | 809 | 0.3288 | -0.1916 | 0.7011 | -155.0244 | 157.8369 | [-0.2779993464961514, -0.09840045847618033] |

Chronological equity: {'allocated': {'realized_drawdown': 103.68726084949037, 'chrono_minute_close_drawdown': 104.21108376024767, 'approx_adverse_intraminute_drawdown': 104.26922329513141, 'final': -102.14748602483171}, 'actual': {'realized_drawdown': 157.83686236613852, 'chrono_minute_close_drawdown': 158.5177134299683, 'approx_adverse_intraminute_drawdown': 158.56026662145774, 'final': -155.02442550915583}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 105}

## primary/structural_baseline/setup

Decision actions {'wait': 219386, 'observe': 23240, 'enter': 3135, 'block': 2350}; order states {'filled': 1338, 'masked_reserved_session': 728, 'not_selected_one_order_per_instrument': 503, 'equivalent_open_position': 382, 'cancelled_opening_price_outside_limit': 184}; duplicates (equivalent open position) 382.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1338 | 0.3311 | -0.0696 | 0.7954 | -93.1438 | 94.8606 | None |
| allocated | R_alloc_base | 1338 | 0.3251 | -0.1079 | 0.7073 | -144.4225 | 146.0014 | None |
| allocated | R_alloc_stress | 1338 | 0.3236 | -0.1463 | 0.6320 | -195.7012 | 197.2410 | [-0.1847422173474876, -0.10717330479049597] |
| actual | R_actual_base | 1322 | 0.3238 | -0.1602 | 0.7280 | -211.8049 | 217.1532 | None |
| actual | R_actual_stress | 1322 | 0.3222 | -0.2306 | 0.6415 | -304.8007 | 306.6754 | [-0.29543863410760873, -0.1642807165490834] |

Chronological equity: {'allocated': {'realized_drawdown': 197.24099559479603, 'chrono_minute_close_drawdown': 197.4851816413076, 'approx_adverse_intraminute_drawdown': 197.54332117619134, 'final': -195.70122077013738}, 'actual': {'realized_drawdown': 306.67539140937834, 'chrono_minute_close_drawdown': 307.0253914093783, 'approx_adverse_intraminute_drawdown': 307.1087247427117, 'final': -304.80070521690953}}; exposure {'max_concurrent_positions': 10, 'overnight_positions': 210}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1338 | 0.3311 | -0.0697 | 0.7952 | -93.2306 | 94.9475 | None |
| allocated | R_alloc_base | 1338 | 0.3251 | -0.1080 | 0.7072 | -144.5094 | 146.0883 | None |
| allocated | R_alloc_stress | 1338 | 0.3236 | -0.1463 | 0.6319 | -195.7881 | 197.3279 | [-0.18484715480604724, -0.10717330479049597] |
| actual | R_actual_base | 1322 | 0.3238 | -0.1603 | 0.7279 | -211.8928 | 217.2411 | None |
| actual | R_actual_stress | 1322 | 0.3222 | -0.2306 | 0.6414 | -304.8886 | 306.7633 | [-0.29543863410760873, -0.1642807165490834] |

Chronological equity: {'allocated': {'realized_drawdown': 197.3278681816686, 'chrono_minute_close_drawdown': 197.57205422818018, 'approx_adverse_intraminute_drawdown': 197.63019376306391, 'final': -195.78809335700996}, 'actual': {'realized_drawdown': 306.76328203437834, 'chrono_minute_close_drawdown': 307.1132820343783, 'approx_adverse_intraminute_drawdown': 307.1966153677117, 'final': -304.88859584190953}}; exposure {'max_concurrent_positions': 10, 'overnight_positions': 210}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 1338 | 0.3333 | -0.0682 | 0.7991 | -91.2283 | 93.0428 | None |
| allocated | R_alloc_base | 1338 | 0.3274 | -0.1065 | 0.7105 | -142.5070 | 144.0859 | None |
| allocated | R_alloc_stress | 1338 | 0.3259 | -0.1448 | 0.6347 | -193.7857 | 195.3255 | [-0.18302646001602743, -0.10622286409984794] |
| actual | R_actual_base | 1322 | 0.3260 | -0.1582 | 0.7308 | -209.1934 | 214.9317 | None |
| actual | R_actual_stress | 1322 | 0.3245 | -0.2286 | 0.6438 | -302.1892 | 304.0639 | [-0.29186331096250356, -0.16243680805219876] |

Chronological equity: {'allocated': {'realized_drawdown': 195.3255211533688, 'chrono_minute_close_drawdown': 195.56970719988038, 'approx_adverse_intraminute_drawdown': 195.62784673476412, 'final': -193.78574632871016}, 'actual': {'realized_drawdown': 304.0638515782126, 'chrono_minute_close_drawdown': 304.4138515782126, 'approx_adverse_intraminute_drawdown': 304.49718491154596, 'final': -302.1891653857438}}; exposure {'max_concurrent_positions': 10, 'overnight_positions': 210}

## primary/structural_baseline/portfolio_M0

Decision actions {'wait': 224180, 'observe': 23825, 'enter': 3923, 'block': 2414}; order states {'capacity_blocked': 1687, 'filled': 994, 'masked_reserved_session': 732, 'not_selected_one_order_per_instrument': 349, 'cancelled_opening_price_outside_limit': 161}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 994 | 0.3159 | -0.0623 | 0.8217 | -61.9651 | 63.5831 | None |
| allocated | R_alloc_base | 994 | 0.3109 | -0.1038 | 0.7275 | -103.1382 | 104.7171 | None |
| allocated | R_alloc_stress | 994 | 0.3089 | -0.1452 | 0.6476 | -144.3113 | 145.8510 | [-0.18837022252542251, -0.10161382988512409] |
| actual | R_actual_base | 979 | 0.3095 | -0.1615 | 0.7390 | -158.0861 | 160.0108 | None |
| actual | R_actual_stress | 979 | 0.3075 | -0.2405 | 0.6464 | -235.4512 | 237.3259 | [-0.31751303883638904, -0.15838363381759912] |

Chronological equity: {'allocated': {'realized_drawdown': 145.85102972078474, 'chrono_minute_close_drawdown': 146.0952157672963, 'approx_adverse_intraminute_drawdown': 146.15335530218005, 'final': -144.3112548961261}, 'actual': {'realized_drawdown': 237.3258589230801, 'chrono_minute_close_drawdown': 237.67585892308006, 'approx_adverse_intraminute_drawdown': 237.7591922564134, 'final': -235.45117273061123}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 112}

## primary/structural_baseline/portfolio_M1

Decision actions {'wait': 224180, 'observe': 23825, 'enter': 3923, 'block': 2414}; order states {'capacity_blocked': 1687, 'filled': 994, 'masked_reserved_session': 732, 'not_selected_one_order_per_instrument': 349, 'cancelled_opening_price_outside_limit': 161}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 994 | 0.3159 | -0.0624 | 0.8215 | -62.0519 | 63.6700 | None |
| allocated | R_alloc_base | 994 | 0.3109 | -0.1038 | 0.7273 | -103.2250 | 104.8039 | None |
| allocated | R_alloc_stress | 994 | 0.3089 | -0.1453 | 0.6475 | -144.3981 | 145.9379 | [-0.18837022252542251, -0.10171653285635893] |
| actual | R_actual_base | 979 | 0.3095 | -0.1616 | 0.7389 | -158.1740 | 160.0987 | None |
| actual | R_actual_stress | 979 | 0.3075 | -0.2406 | 0.6464 | -235.5391 | 237.4137 | [-0.3176107541161157, -0.15855965906521963] |

Chronological equity: {'allocated': {'realized_drawdown': 145.93790230765734, 'chrono_minute_close_drawdown': 146.1820883541689, 'approx_adverse_intraminute_drawdown': 146.24022788905265, 'final': -144.3981274829987}, 'actual': {'realized_drawdown': 237.4137495480801, 'chrono_minute_close_drawdown': 237.76374954808006, 'approx_adverse_intraminute_drawdown': 237.8470828814134, 'final': -235.53906335561123}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 112}

## primary/structural_baseline/portfolio_M2

Decision actions {'wait': 224180, 'observe': 23825, 'enter': 3920, 'block': 2414}; order states {'capacity_blocked': 1681, 'filled': 997, 'masked_reserved_session': 732, 'not_selected_one_order_per_instrument': 349, 'cancelled_opening_price_outside_limit': 161}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 997 | 0.3190 | -0.0598 | 0.8284 | -59.5739 | 61.1920 | None |
| allocated | R_alloc_base | 997 | 0.3139 | -0.1011 | 0.7334 | -100.8334 | 102.4123 | None |
| allocated | R_alloc_stress | 997 | 0.3119 | -0.1425 | 0.6528 | -142.0928 | 143.6326 | [-0.18569088389111546, -0.09867076263109335] |
| actual | R_actual_base | 982 | 0.3126 | -0.1572 | 0.7452 | -154.3950 | 156.3198 | None |
| actual | R_actual_stress | 982 | 0.3106 | -0.2362 | 0.6519 | -231.9333 | 233.8080 | [-0.31291753632010766, -0.15497713386747008] |

Chronological equity: {'allocated': {'realized_drawdown': 143.63261801923522, 'chrono_minute_close_drawdown': 143.8768040657468, 'approx_adverse_intraminute_drawdown': 143.93494360063053, 'final': -142.09284319457657}, 'actual': {'realized_drawdown': 233.80803415297322, 'chrono_minute_close_drawdown': 234.1580341529732, 'approx_adverse_intraminute_drawdown': 234.24136748630653, 'final': -231.93334796050436}}; exposure {'max_concurrent_positions': 2, 'overnight_positions': 112}

## secondary/contextual/setup

Decision actions {'wait': 65249, 'observe': 5764, 'enter': 897, 'block': 796}; order states {'filled': 300, 'masked_reserved_session': 242, 'not_selected_one_order_per_instrument': 171, 'equivalent_open_position': 142, 'cancelled_opening_price_outside_limit': 42}; duplicates (equivalent open position) 142.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 300 | 0.3400 | -0.0401 | 0.8761 | -12.0321 | 24.5536 | None |
| allocated | R_alloc_base | 300 | 0.3333 | -0.0780 | 0.7779 | -23.4085 | 32.6818 | None |
| allocated | R_alloc_stress | 300 | 0.3333 | -0.1159 | 0.6941 | -34.7848 | 42.5851 | [-0.19519685308050808, -0.03539434040886904] |
| actual | R_actual_base | 300 | 0.3333 | -0.1240 | 0.7728 | -37.1868 | 48.4270 | None |
| actual | R_actual_stress | 300 | 0.3333 | -0.1864 | 0.6859 | -55.9216 | 64.7500 | [-0.3130620737037098, -0.053512510255312166] |

Chronological equity: {'allocated': {'realized_drawdown': 42.58511249771134, 'chrono_minute_close_drawdown': 43.075532126634556, 'approx_adverse_intraminute_drawdown': 43.13882326587506, 'final': -34.784849558384266}, 'actual': {'realized_drawdown': 64.74999348749816, 'chrono_minute_close_drawdown': 65.66309175039679, 'approx_adverse_intraminute_drawdown': 65.73205726763817, 'final': -55.921647091882136}}; exposure {'max_concurrent_positions': 8, 'overnight_positions': 54}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 300 | 0.3400 | -0.0399 | 0.8766 | -11.9746 | 24.4962 | None |
| allocated | R_alloc_base | 300 | 0.3333 | -0.0778 | 0.7783 | -23.3510 | 32.6244 | None |
| allocated | R_alloc_stress | 300 | 0.3333 | -0.1158 | 0.6944 | -34.7274 | 42.5277 | [-0.19508517363755043, -0.03519787703459217] |
| actual | R_actual_base | 300 | 0.3333 | -0.1235 | 0.7734 | -37.0601 | 48.3003 | None |
| actual | R_actual_stress | 300 | 0.3333 | -0.1860 | 0.6864 | -55.7950 | 64.6233 | [-0.31266007752394426, -0.053163515034971014] |

Chronological equity: {'allocated': {'realized_drawdown': 42.527671912702196, 'chrono_minute_close_drawdown': 43.01809154162541, 'approx_adverse_intraminute_drawdown': 43.081382680865914, 'final': -34.72740897337512}, 'actual': {'realized_drawdown': 64.62329993911106, 'chrono_minute_close_drawdown': 65.53639820200969, 'approx_adverse_intraminute_drawdown': 65.60536371925107, 'final': -55.79495354349504}}; exposure {'max_concurrent_positions': 8, 'overnight_positions': 54}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 300 | 0.3433 | -0.0436 | 0.8654 | -13.0683 | 25.7257 | None |
| allocated | R_alloc_base | 300 | 0.3367 | -0.0815 | 0.7679 | -24.4447 | 33.7485 | None |
| allocated | R_alloc_stress | 300 | 0.3367 | -0.1194 | 0.6848 | -35.8211 | 43.6518 | [-0.19763998350602124, -0.03978999206007294] |
| actual | R_actual_base | 300 | 0.3367 | -0.1295 | 0.7623 | -38.8614 | 50.2662 | None |
| actual | R_actual_stress | 300 | 0.3367 | -0.1920 | 0.6762 | -57.5962 | 66.4246 | [-0.31810329490266337, -0.05863133809488088] |

Chronological equity: {'allocated': {'realized_drawdown': 43.65181053469602, 'chrono_minute_close_drawdown': 44.14223016361923, 'approx_adverse_intraminute_drawdown': 44.20552130285974, 'final': -35.82111281276025}, 'actual': {'realized_drawdown': 66.42458987070853, 'chrono_minute_close_drawdown': 67.33768813360717, 'approx_adverse_intraminute_drawdown': 67.40665365084854, 'final': -57.59624347509252}}; exposure {'max_concurrent_positions': 8, 'overnight_positions': 53}

## secondary/contextual/portfolio_M0

Decision actions {'wait': 66706, 'observe': 5899, 'enter': 1059, 'block': 832}; order states {'capacity_blocked': 460, 'masked_reserved_session': 242, 'filled': 219, 'not_selected_one_order_per_instrument': 101, 'cancelled_opening_price_outside_limit': 37}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 219 | 0.3196 | -0.0451 | 0.8678 | -9.8871 | 19.9575 | None |
| allocated | R_alloc_base | 219 | 0.3151 | -0.0876 | 0.7646 | -19.1759 | 25.3558 | None |
| allocated | R_alloc_stress | 219 | 0.3151 | -0.1300 | 0.6772 | -28.4646 | 33.3334 | [-0.2246087662766683, -0.034683025247806094] |
| actual | R_actual_base | 219 | 0.3151 | -0.1225 | 0.7847 | -26.8224 | 38.7215 | None |
| actual | R_actual_stress | 219 | 0.3151 | -0.1922 | 0.6910 | -42.0966 | 48.6503 | [-0.3422309686224799, -0.03504426954676842] |

Chronological equity: {'allocated': {'realized_drawdown': 33.33337768905837, 'chrono_minute_close_drawdown': 33.82379731798159, 'approx_adverse_intraminute_drawdown': 33.887088457222085, 'final': -28.4646286264909}, 'actual': {'realized_drawdown': 48.65032948343815, 'chrono_minute_close_drawdown': 49.095157069645055, 'approx_adverse_intraminute_drawdown': 49.16412258688643, 'final': -42.0965546994849}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 30}

## secondary/contextual/portfolio_M1

Decision actions {'wait': 66706, 'observe': 5899, 'enter': 1059, 'block': 832}; order states {'capacity_blocked': 460, 'masked_reserved_session': 242, 'filled': 219, 'not_selected_one_order_per_instrument': 101, 'cancelled_opening_price_outside_limit': 37}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 219 | 0.3196 | -0.0449 | 0.8685 | -9.8297 | 19.9001 | None |
| allocated | R_alloc_base | 219 | 0.3151 | -0.0873 | 0.7652 | -19.1184 | 25.2984 | None |
| allocated | R_alloc_stress | 219 | 0.3151 | -0.1297 | 0.6776 | -28.4072 | 33.2759 | [-0.22434539604331166, -0.03437820000636878] |
| actual | R_actual_base | 219 | 0.3151 | -0.1219 | 0.7855 | -26.6957 | 38.5948 | None |
| actual | R_actual_stress | 219 | 0.3151 | -0.1916 | 0.6916 | -41.9699 | 48.5236 | [-0.3413003123983351, -0.03443545326177145] |

Chronological equity: {'allocated': {'realized_drawdown': 33.275937104049234, 'chrono_minute_close_drawdown': 33.76635673297245, 'approx_adverse_intraminute_drawdown': 33.829647872212945, 'final': -28.40718804148176}, 'actual': {'realized_drawdown': 48.523635935051054, 'chrono_minute_close_drawdown': 48.96846352125796, 'approx_adverse_intraminute_drawdown': 49.03742903849933, 'final': -41.9698611510978}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 30}

## secondary/contextual/portfolio_M2

Decision actions {'wait': 66706, 'observe': 5899, 'enter': 1059, 'block': 832}; order states {'capacity_blocked': 460, 'masked_reserved_session': 242, 'filled': 219, 'not_selected_one_order_per_instrument': 101, 'cancelled_opening_price_outside_limit': 37}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 219 | 0.3196 | -0.0448 | 0.8688 | -9.8042 | 19.9050 | None |
| allocated | R_alloc_base | 219 | 0.3151 | -0.0872 | 0.7655 | -19.0929 | 25.3033 | None |
| allocated | R_alloc_stress | 219 | 0.3151 | -0.1296 | 0.6779 | -28.3817 | 33.2809 | [-0.22438315991791855, -0.03403067073500225] |
| actual | R_actual_base | 219 | 0.3151 | -0.1218 | 0.7857 | -26.6738 | 38.6034 | None |
| actual | R_actual_stress | 219 | 0.3151 | -0.1915 | 0.6918 | -41.9479 | 48.5017 | [-0.3410972556103205, -0.034327482005197654] |

Chronological equity: {'allocated': {'realized_drawdown': 33.28086321242361, 'chrono_minute_close_drawdown': 33.771282841346824, 'approx_adverse_intraminute_drawdown': 33.83457398058733, 'final': -28.38167936724745}, 'actual': {'realized_drawdown': 48.50168226349198, 'chrono_minute_close_drawdown': 48.946509849698884, 'approx_adverse_intraminute_drawdown': 49.01547536694026, 'final': -41.94790747953873}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 30}

## secondary/structural_baseline/setup

Decision actions {'wait': 64366, 'observe': 5717, 'enter': 1025, 'block': 772}; order states {'filled': 371, 'masked_reserved_session': 282, 'not_selected_one_order_per_instrument': 166, 'equivalent_open_position': 157, 'cancelled_opening_price_outside_limit': 49}; duplicates (equivalent open position) 157.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 371 | 0.3181 | -0.0481 | 0.8555 | -17.8411 | 32.9001 | None |
| allocated | R_alloc_base | 371 | 0.3127 | -0.0897 | 0.7533 | -33.2935 | 46.5158 | None |
| allocated | R_alloc_stress | 371 | 0.3100 | -0.1314 | 0.6673 | -48.7459 | 60.1980 | [-0.21030304709988556, -0.04970826616232185] |
| actual | R_actual_base | 371 | 0.3127 | -0.1522 | 0.7375 | -56.4486 | 81.2969 | None |
| actual | R_actual_stress | 371 | 0.3100 | -0.2216 | 0.6507 | -82.2002 | 104.1264 | [-0.351256692683619, -0.07803916758784567] |

Chronological equity: {'allocated': {'realized_drawdown': 60.198011315027166, 'chrono_minute_close_drawdown': 60.48600212287, 'approx_adverse_intraminute_drawdown': 60.56417773066586, 'final': -48.74589209209502}, 'actual': {'realized_drawdown': 104.1263839667458, 'chrono_minute_close_drawdown': 104.78648988327305, 'approx_adverse_intraminute_drawdown': 104.8785404124639, 'final': -82.20018101609632}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 54}

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 371 | 0.3181 | -0.0479 | 0.8559 | -17.7837 | 32.8426 | None |
| allocated | R_alloc_base | 371 | 0.3127 | -0.0896 | 0.7536 | -33.2361 | 46.4583 | None |
| allocated | R_alloc_stress | 371 | 0.3100 | -0.1312 | 0.6676 | -48.6885 | 60.1406 | [-0.21013868391295681, -0.04943808662558035] |
| actual | R_actual_base | 371 | 0.3127 | -0.1518 | 0.7379 | -56.3219 | 81.1702 | None |
| actual | R_actual_stress | 371 | 0.3100 | -0.2212 | 0.6510 | -82.0735 | 103.9997 | [-0.351256692683619, -0.07803122939559089] |

Chronological equity: {'allocated': {'realized_drawdown': 60.14057073001802, 'chrono_minute_close_drawdown': 60.42856153786085, 'approx_adverse_intraminute_drawdown': 60.506737145656714, 'final': -48.68845150708587}, 'actual': {'realized_drawdown': 103.99969041835871, 'chrono_minute_close_drawdown': 104.65979633488595, 'approx_adverse_intraminute_drawdown': 104.75184686407681, 'final': -82.07348746770923}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 54}

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 371 | 0.3208 | -0.0509 | 0.8470 | -18.8774 | 33.9882 | None |
| allocated | R_alloc_base | 371 | 0.3154 | -0.0925 | 0.7455 | -34.3298 | 47.5825 | None |
| allocated | R_alloc_stress | 371 | 0.3127 | -0.1342 | 0.6601 | -49.7822 | 61.2343 | [-0.21346548170783816, -0.053732996270394545] |
| actual | R_actual_base | 371 | 0.3154 | -0.1567 | 0.7295 | -58.1232 | 82.9715 | None |
| actual | R_actual_stress | 371 | 0.3127 | -0.2261 | 0.6433 | -83.8748 | 105.8010 | [-0.35701684697659175, -0.0839605622989186] |

Chronological equity: {'allocated': {'realized_drawdown': 61.23427456940316, 'chrono_minute_close_drawdown': 61.52226537724599, 'approx_adverse_intraminute_drawdown': 61.60044098504186, 'final': -49.782155346471015}, 'actual': {'realized_drawdown': 105.8009803499562, 'chrono_minute_close_drawdown': 106.46108626648345, 'approx_adverse_intraminute_drawdown': 106.5531367956743, 'final': -83.87477739930672}}; exposure {'max_concurrent_positions': 9, 'overnight_positions': 53}

## secondary/structural_baseline/portfolio_M0

Decision actions {'wait': 65871, 'observe': 5862, 'enter': 1216, 'block': 820}; order states {'capacity_blocked': 517, 'masked_reserved_session': 282, 'filled': 274, 'not_selected_one_order_per_instrument': 100, 'cancelled_opening_price_outside_limit': 43}; duplicates (equivalent open position) 0.

### M0

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 274 | 0.3029 | -0.0552 | 0.8437 | -15.1329 | 29.0629 | None |
| allocated | R_alloc_base | 274 | 0.2993 | -0.1021 | 0.7368 | -27.9786 | 37.8874 | None |
| allocated | R_alloc_stress | 274 | 0.2956 | -0.1490 | 0.6475 | -40.8242 | 49.1881 | [-0.24804979810682912, -0.050289919785891625] |
| actual | R_actual_base | 274 | 0.2993 | -0.1460 | 0.7572 | -39.9986 | 60.6200 | None |
| actual | R_actual_stress | 274 | 0.2956 | -0.2231 | 0.6627 | -61.1168 | 79.2653 | [-0.3881899473963326, -0.05285848146053472] |

Chronological equity: {'allocated': {'realized_drawdown': 49.18809212196673, 'chrono_minute_close_drawdown': 49.68736474618742, 'approx_adverse_intraminute_drawdown': 49.750655885427925, 'final': -40.82424298000545}, 'actual': {'realized_drawdown': 79.26525628623799, 'chrono_minute_close_drawdown': 79.91341720577822, 'approx_adverse_intraminute_drawdown': 79.9823827230196, 'final': -61.11679031510826}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 29}

## secondary/structural_baseline/portfolio_M1

Decision actions {'wait': 65871, 'observe': 5862, 'enter': 1216, 'block': 820}; order states {'capacity_blocked': 517, 'masked_reserved_session': 282, 'filled': 274, 'not_selected_one_order_per_instrument': 100, 'cancelled_opening_price_outside_limit': 43}; duplicates (equivalent open position) 0.

### M1

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 274 | 0.3029 | -0.0550 | 0.8442 | -15.0754 | 29.0055 | None |
| allocated | R_alloc_base | 274 | 0.2993 | -0.1019 | 0.7372 | -27.9211 | 37.8299 | None |
| allocated | R_alloc_stress | 274 | 0.2956 | -0.1488 | 0.6478 | -40.7668 | 49.1307 | [-0.24768308070139042, -0.050154349363523656] |
| actual | R_actual_base | 274 | 0.2993 | -0.1455 | 0.7578 | -39.8719 | 60.4933 | None |
| actual | R_actual_stress | 274 | 0.2956 | -0.2226 | 0.6631 | -60.9901 | 79.1386 | [-0.3881886176095682, -0.05270025622234179] |

Chronological equity: {'allocated': {'realized_drawdown': 49.130651536957586, 'chrono_minute_close_drawdown': 49.62992416117827, 'approx_adverse_intraminute_drawdown': 49.69321530041878, 'final': -40.766802394996304}, 'actual': {'realized_drawdown': 79.13856273785089, 'chrono_minute_close_drawdown': 79.78672365739112, 'approx_adverse_intraminute_drawdown': 79.8556891746325, 'final': -60.990096766721166}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 29}

## secondary/structural_baseline/portfolio_M2

Decision actions {'wait': 65871, 'observe': 5862, 'enter': 1216, 'block': 820}; order states {'capacity_blocked': 517, 'masked_reserved_session': 282, 'filled': 274, 'not_selected_one_order_per_instrument': 100, 'cancelled_opening_price_outside_limit': 43}; duplicates (equivalent open position) 0.

### M2

| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |
|---|---|---|---|---|---|---|---|---|
| allocated | gross_R_alloc | 274 | 0.3029 | -0.0549 | 0.8445 | -15.0499 | 29.0104 | None |
| allocated | R_alloc_base | 274 | 0.2993 | -0.1018 | 0.7374 | -27.8956 | 37.8348 | None |
| allocated | R_alloc_stress | 274 | 0.2956 | -0.1487 | 0.6480 | -40.7413 | 49.1107 | [-0.2474774748409211, -0.05009733821412823] |
| actual | R_actual_base | 274 | 0.2993 | -0.1454 | 0.7579 | -39.8500 | 60.4714 | None |
| actual | R_actual_stress | 274 | 0.2956 | -0.2225 | 0.6632 | -60.9681 | 79.1166 | [-0.38821816600285064, -0.052729873680152514] |

Chronological equity: {'allocated': {'realized_drawdown': 49.110684628921064, 'chrono_minute_close_drawdown': 49.604415486943964, 'approx_adverse_intraminute_drawdown': 49.66770662618447, 'final': -40.741293720761995}, 'actual': {'realized_drawdown': 79.11660906629182, 'chrono_minute_close_drawdown': 79.76476998583205, 'approx_adverse_intraminute_drawdown': 79.83373550307343, 'final': -60.96814309516209}}; exposure {'max_concurrent_positions': 1, 'overnight_positions': 29}

## Comparisons

```
{
 "primary": {
  "contextual_vs_baseline_setup": {
   "M0": {
    "n_pairs": 1035,
    "contextual_mean": -0.12911811545916346,
    "baseline_mean": -0.12911811545916346,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 71,
     "excluded_missing": 0,
     "win_rate": 0.352112676056338,
     "expectancy_R": -0.21232586936703285,
     "total_R": -15.075136725059332,
     "profit_factor": 0.5296215949889942,
     "avg_win_R": 0.6789527641530464,
     "avg_loss_R": -0.6967164310627282,
     "realized_drawdown_R": 15.075136725059336,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 303,
     "excluded_missing": 0,
     "win_rate": 0.2739273927392739,
     "expectancy_R": -0.20483158834951565,
     "total_R": -62.06397126990324,
     "profit_factor": 0.5608515129647796,
     "avg_win_R": 0.9549881304379239,
     "avg_loss_R": -0.6423999368011406,
     "realized_drawdown_R": 62.06397126990323,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 1035,
    "contextual_mean": -0.12911811545916346,
    "baseline_mean": -0.12911811545916346,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 71,
     "excluded_missing": 0,
     "win_rate": 0.352112676056338,
     "expectancy_R": -0.21232586936703285,
     "total_R": -15.075136725059332,
     "profit_factor": 0.5296215949889942,
     "avg_win_R": 0.6789527641530464,
     "avg_loss_R": -0.6967164310627282,
     "realized_drawdown_R": 15.075136725059336,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 303,
     "excluded_missing": 0,
     "win_rate": 0.2739273927392739,
     "expectancy_R": -0.20511829655701594,
     "total_R": -62.15084385677583,
     "profit_factor": 0.5605069761725616,
     "avg_win_R": 0.9549881304379239,
     "avg_loss_R": -0.6427948121960159,
     "realized_drawdown_R": 62.150843856775786,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 1035,
    "contextual_mean": -0.12730410455500213,
    "baseline_mean": -0.12730410455500213,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 71,
     "excluded_missing": 0,
     "win_rate": 0.352112676056338,
     "expectancy_R": -0.21232586936703285,
     "total_R": -15.075136725059332,
     "profit_factor": 0.5296215949889942,
     "avg_win_R": 0.6789527641530464,
     "avg_loss_R": -0.6967164310627282,
     "realized_drawdown_R": 15.075136725059336,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 303,
     "excluded_missing": 0,
     "win_rate": 0.2739273927392739,
     "expectancy_R": -0.20470626440357434,
     "total_R": -62.02599811428303,
     "profit_factor": 0.5605973549127324,
     "avg_win_R": 0.9534195360273736,
     "avg_loss_R": -0.6416355436570683,
     "realized_drawdown_R": 62.025998114282984,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "contextual_vs_baseline_portfolio": {
   "M0": {
    "n_pairs": 755,
    "contextual_mean": -0.12680730040255211,
    "baseline_mean": -0.12680730040255211,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 60,
     "excluded_missing": 0,
     "win_rate": 0.3333333333333333,
     "expectancy_R": -0.15330003013216542,
     "total_R": -9.198001807929925,
     "profit_factor": 0.6798117288353831,
     "avg_win_R": 0.9764426236064473,
     "avg_loss_R": -0.7181713570014718,
     "realized_drawdown_R": 10.453225161127689,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 239,
     "excluded_missing": 0,
     "win_rate": 0.2594142259414226,
     "expectancy_R": -0.20322905059497542,
     "total_R": -48.57174309219913,
     "profit_factor": 0.5756014630818139,
     "avg_win_R": 1.0625270883857096,
     "avg_loss_R": -0.6466012574695656,
     "realized_drawdown_R": 48.57174309219914,
     "max_losing_streak": 13
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 755,
    "contextual_mean": -0.12680730040255211,
    "baseline_mean": -0.12680730040255211,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 60,
     "excluded_missing": 0,
     "win_rate": 0.3333333333333333,
     "expectancy_R": -0.15330003013216542,
     "total_R": -9.198001807929925,
     "profit_factor": 0.6798117288353831,
     "avg_win_R": 0.9764426236064473,
     "avg_loss_R": -0.7181713570014718,
     "realized_drawdown_R": 10.453225161127689,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 239,
     "excluded_missing": 0,
     "win_rate": 0.2594142259414226,
     "expectancy_R": -0.20359253422205736,
     "total_R": -48.65861567907171,
     "profit_factor": 0.575164881606766,
     "avg_win_R": 1.0625270883857096,
     "avg_loss_R": -0.6470920630451169,
     "realized_drawdown_R": 48.65861567907173,
     "max_losing_streak": 13
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 757,
    "contextual_mean": -0.12278663701043818,
    "baseline_mean": -0.12278663701043818,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 60,
     "excluded_missing": 0,
     "win_rate": 0.3333333333333333,
     "expectancy_R": -0.15330003013216542,
     "total_R": -9.198001807929925,
     "profit_factor": 0.6798117288353831,
     "avg_win_R": 0.9764426236064473,
     "avg_loss_R": -0.7181713570014718,
     "realized_drawdown_R": 10.453225161127689,
     "max_losing_streak": 8
    },
    "only_baseline": {
     "n": 240,
     "excluded_missing": 0,
     "win_rate": 0.25833333333333336,
     "expectancy_R": -0.20476399574031134,
     "total_R": -49.14335897767472,
     "profit_factor": 0.5722567218565023,
     "avg_win_R": 1.06042719586836,
     "avg_loss_R": -0.6454485680983879,
     "realized_drawdown_R": 49.14335897767474,
     "max_losing_streak": 13
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "management_identical_entries_contextual": {
   "M1-M0": {
    "n_pairs": 1106,
    "M1_mean": -0.13445966204818582,
    "M0_mean": -0.13445966204818582,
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
    "n_pairs": 1106,
    "M2_mean": -0.1327621021152681,
    "M0_mean": -0.13445966204818582,
    "diff_mean": 0.0016975599329177359,
    "diff_ci95_week_block": [
     -0.0001482390854451677,
     0.004392648566011397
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
    "n_pairs": 1106,
    "M2_mean": -0.1327621021152681,
    "M1_mean": -0.13445966204818582,
    "diff_mean": 0.0016975599329177359,
    "diff_ci95_week_block": [
     -0.0001482390854451677,
     0.004392648566011397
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
    "n": 815,
    "excluded_missing": 0,
    "win_rate": 0.32515337423312884,
    "expectancy_R": -0.1287576854133212,
    "total_R": -104.93751361185677,
    "profit_factor": 0.6759615047627716,
    "avg_win_R": 0.8260574516489592,
    "avg_loss_R": -0.5888049787251471,
    "realized_drawdown_R": 106.47728843651551,
    "max_losing_streak": 13,
    "week_block_ci95": [
     -0.18074561987197868,
     -0.07824041465383438
    ]
   },
   "M1": {
    "n": 815,
    "excluded_missing": 0,
    "win_rate": 0.32515337423312884,
    "expectancy_R": -0.1287576854133212,
    "total_R": -104.93751361185677,
    "profit_factor": 0.6759615047627716,
    "avg_win_R": 0.8260574516489592,
    "avg_loss_R": -0.5888049787251471,
    "realized_drawdown_R": 106.47728843651551,
    "max_losing_streak": 13,
    "week_block_ci95": [
     -0.18074561987197868,
     -0.07824041465383438
    ]
   },
   "M2": {
    "n": 817,
    "excluded_missing": 0,
    "win_rate": 0.3292533659730722,
    "expectancy_R": -0.12502752267421252,
    "total_R": -102.14748602483164,
    "profit_factor": 0.683871213952963,
    "avg_win_R": 0.82145860327449,
    "avg_loss_R": -0.5896347633315135,
    "realized_drawdown_R": 103.68726084949037,
    "max_losing_streak": 14,
    "week_block_ci95": [
     -0.1776104604784007,
     -0.07501050500850794
    ]
   }
  },
  "displaced_opportunities_contextual": {
   "M0": {
    "capacity_blocked": {
     "n": 1463,
     "matched_setup_trades": 310,
     "setup_n": 310,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.38387096774193546,
     "setup_expectancy_R": -0.1438972601975687,
     "setup_total_R": -44.6081506612463,
     "setup_profit_factor": 0.5733373442111934,
     "setup_avg_win_R": 0.5037242460954532,
     "setup_avg_loss_R": -0.5473891934377237,
     "setup_realized_drawdown_R": 45.85815066124626,
     "setup_max_losing_streak": 12
    },
    "not_selected_one_order_per_instrument": {
     "n": 340,
     "matched_setup_trades": 2,
     "setup_n": 2,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.5,
     "setup_expectancy_R": 0.08887733887732535,
     "setup_total_R": 0.1777546777546507,
     "setup_profit_factor": 5.6216216216197585,
     "setup_avg_win_R": 0.21621621621619883,
     "setup_avg_loss_R": -0.038461538461548116,
     "setup_realized_drawdown_R": 0.038461538461548116,
     "setup_max_losing_streak": 1
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 1463,
     "matched_setup_trades": 310,
     "setup_n": 310,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.38387096774193546,
     "setup_expectancy_R": -0.1438972601975687,
     "setup_total_R": -44.6081506612463,
     "setup_profit_factor": 0.5733373442111934,
     "setup_avg_win_R": 0.5037242460954532,
     "setup_avg_loss_R": -0.5473891934377237,
     "setup_realized_drawdown_R": 45.85815066124626,
     "setup_max_losing_streak": 12
    },
    "not_selected_one_order_per_instrument": {
     "n": 340,
     "matched_setup_trades": 2,
     "setup_n": 2,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.5,
     "setup_expectancy_R": 0.08887733887732535,
     "setup_total_R": 0.1777546777546507,
     "setup_profit_factor": 5.6216216216197585,
     "setup_avg_win_R": 0.21621621621619883,
     "setup_avg_loss_R": -0.038461538461548116,
     "setup_realized_drawdown_R": 0.038461538461548116,
     "setup_max_losing_streak": 1
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 1461,
     "matched_setup_trades": 308,
     "setup_n": 308,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.38311688311688313,
     "setup_expectancy_R": -0.14779440572228708,
     "setup_total_R": -45.52067696246442,
     "setup_profit_factor": 0.5628590895852481,
     "setup_avg_win_R": 0.4967123248557459,
     "setup_avg_loss_R": -0.5480670068181182,
     "setup_realized_drawdown_R": 46.7706769624644,
     "setup_max_losing_streak": 12
    },
    "not_selected_one_order_per_instrument": {
     "n": 340,
     "matched_setup_trades": 2,
     "setup_n": 2,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.5,
     "setup_expectancy_R": 0.08887733887732535,
     "setup_total_R": 0.1777546777546507,
     "setup_profit_factor": 5.6216216216197585,
     "setup_avg_win_R": 0.21621621621619883,
     "setup_avg_loss_R": -0.038461538461548116,
     "setup_realized_drawdown_R": 0.038461538461548116,
     "setup_max_losing_streak": 1
    }
   }
  },
  "management_identical_entries_structural_baseline": {
   "M1-M0": {
    "n_pairs": 1338,
    "M1_mean": -0.1463289188019507,
    "M0_mean": -0.14626399160697864,
    "diff_mean": -6.492719497203633e-05,
    "diff_ci95_week_block": [
     -0.00020816115065315805,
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
    "n_pairs": 1338,
    "M2_mean": -0.1448323963592752,
    "M0_mean": -0.14626399160697864,
    "diff_mean": 0.0014315952477034625,
    "diff_ci95_week_block": [
     -0.0003226383771550541,
     0.0037850302149257135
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
    "n_pairs": 1338,
    "M2_mean": -0.1448323963592752,
    "M1_mean": -0.1463289188019507,
    "diff_mean": 0.0014965224426754986,
    "diff_ci95_week_block": [
     -0.0002606861617164017,
     0.0038315258442480817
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
    "n": 994,
    "excluded_missing": 0,
    "win_rate": 0.30885311871227367,
    "expectancy_R": -0.14518234899006635,
    "total_R": -144.31125489612594,
    "profit_factor": 0.6476468955575301,
    "avg_win_R": 0.864016455031789,
    "avg_loss_R": -0.5961634739314194,
    "realized_drawdown_R": 145.85102972078474,
    "max_losing_streak": 16,
    "week_block_ci95": [
     -0.18837022252542251,
     -0.10161382988512409
    ]
   },
   "M1": {
    "n": 994,
    "excluded_missing": 0,
    "win_rate": 0.30885311871227367,
    "expectancy_R": -0.14526974595875103,
    "total_R": -144.39812748299852,
    "profit_factor": 0.6475095524616062,
    "avg_win_R": 0.864016455031789,
    "avg_loss_R": -0.5962899260229371,
    "realized_drawdown_R": 145.93790230765734,
    "max_losing_streak": 16,
    "week_block_ci95": [
     -0.18837022252542251,
     -0.10171653285635893
    ]
   },
   "M2": {
    "n": 997,
    "excluded_missing": 0,
    "win_rate": 0.3119358074222668,
    "expectancy_R": -0.1425204044077998,
    "total_R": -142.0928431945764,
    "profit_factor": 0.6528248220806825,
    "avg_win_R": 0.8591318262139782,
    "avg_loss_R": -0.5966222174156322,
    "realized_drawdown_R": 143.63261801923522,
    "max_losing_streak": 15,
    "week_block_ci95": [
     -0.18569088389111546,
     -0.09867076263109335
    ]
   }
  },
  "displaced_opportunities_structural_baseline": {
   "M0": {
    "capacity_blocked": {
     "n": 1687,
     "matched_setup_trades": 374,
     "setup_n": 374,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3689839572192513,
     "setup_expectancy_R": -0.13945634095487,
     "setup_total_R": -52.15667151712138,
     "setup_profit_factor": 0.6057731189132349,
     "setup_avg_win_R": 0.5807571233291772,
     "setup_avg_loss_R": -0.5605981124429992,
     "setup_realized_drawdown_R": 54.53799435438231,
     "setup_max_losing_streak": 13
    },
    "not_selected_one_order_per_instrument": {
     "n": 349,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.29988914574734604,
     "setup_total_R": -1.7993348744840763,
     "setup_profit_factor": 0.22243329934302025,
     "setup_avg_win_R": 0.25736183945138674,
     "setup_avg_loss_R": -0.5785146383467124,
     "setup_realized_drawdown_R": 2.2755970149253018,
     "setup_max_losing_streak": 3
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 1687,
     "matched_setup_trades": 374,
     "setup_n": 374,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3689839572192513,
     "setup_expectancy_R": -0.13945634095487,
     "setup_total_R": -52.15667151712138,
     "setup_profit_factor": 0.6057731189132349,
     "setup_avg_win_R": 0.5807571233291772,
     "setup_avg_loss_R": -0.5605981124429992,
     "setup_realized_drawdown_R": 54.53799435438231,
     "setup_max_losing_streak": 13
    },
    "not_selected_one_order_per_instrument": {
     "n": 349,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.29988914574734604,
     "setup_total_R": -1.7993348744840763,
     "setup_profit_factor": 0.22243329934302025,
     "setup_avg_win_R": 0.25736183945138674,
     "setup_avg_loss_R": -0.5785146383467124,
     "setup_realized_drawdown_R": 2.2755970149253018,
     "setup_max_losing_streak": 3
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 1681,
     "matched_setup_trades": 371,
     "setup_n": 371,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3692722371967655,
     "setup_expectancy_R": -0.14140056274189672,
     "setup_total_R": -52.45960877724369,
     "setup_profit_factor": 0.600377652489539,
     "setup_avg_win_R": 0.5752799420952229,
     "setup_avg_loss_R": -0.5609955591636292,
     "setup_realized_drawdown_R": 54.84093161450462,
     "setup_max_losing_streak": 13
    },
    "not_selected_one_order_per_instrument": {
     "n": 349,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.29988914574734604,
     "setup_total_R": -1.7993348744840763,
     "setup_profit_factor": 0.22243329934302025,
     "setup_avg_win_R": 0.25736183945138674,
     "setup_avg_loss_R": -0.5785146383467124,
     "setup_realized_drawdown_R": 2.2755970149253018,
     "setup_max_losing_streak": 3
    }
   }
  }
 },
 "secondary": {
  "contextual_vs_baseline_setup": {
   "M0": {
    "n_pairs": 284,
    "contextual_mean": -0.1226147592154241,
    "baseline_mean": -0.1226147592154241,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 16,
     "excluded_missing": 0,
     "win_rate": 0.375,
     "expectancy_R": 0.002358878674762921,
     "total_R": 0.037742058796206734,
     "profit_factor": 1.0051185630780355,
     "avg_win_R": 1.2352178833038714,
     "avg_loss_R": -0.7373565241027021,
     "realized_drawdown_R": 4.8976321534163,
     "max_losing_streak": 7
    },
    "only_baseline": {
     "n": 87,
     "excluded_missing": 0,
     "win_rate": 0.2413793103448276,
     "expectancy_R": -0.16003793649327075,
     "total_R": -13.923300474914555,
     "profit_factor": 0.6536377724546094,
     "avg_win_R": 1.2512080161659107,
     "avg_loss_R": -0.6090707396121011,
     "realized_drawdown_R": 19.601178009001217,
     "max_losing_streak": 16
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 284,
    "contextual_mean": -0.12241250363440599,
    "baseline_mean": -0.12241250363440599,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 16,
     "excluded_missing": 0,
     "win_rate": 0.375,
     "expectancy_R": 0.002358878674762921,
     "total_R": 0.037742058796206734,
     "profit_factor": 1.0051185630780355,
     "avg_win_R": 1.2352178833038714,
     "avg_loss_R": -0.7373565241027021,
     "realized_drawdown_R": 4.8976321534163,
     "max_losing_streak": 7
    },
    "only_baseline": {
     "n": 87,
     "excluded_missing": 0,
     "win_rate": 0.2413793103448276,
     "expectancy_R": -0.16003793649327075,
     "total_R": -13.923300474914555,
     "profit_factor": 0.6536377724546094,
     "avg_win_R": 1.2512080161659107,
     "avg_loss_R": -0.6090707396121011,
     "realized_drawdown_R": 19.601178009001217,
     "max_losing_streak": 16
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 284,
    "contextual_mean": -0.12626357349139591,
    "baseline_mean": -0.12626357349139591,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 16,
     "excluded_missing": 0,
     "win_rate": 0.375,
     "expectancy_R": 0.002358878674762921,
     "total_R": 0.037742058796206734,
     "profit_factor": 1.0051185630780355,
     "avg_win_R": 1.2352178833038714,
     "avg_loss_R": -0.7373565241027021,
     "realized_drawdown_R": 4.8976321534163,
     "max_losing_streak": 7
    },
    "only_baseline": {
     "n": 87,
     "excluded_missing": 0,
     "win_rate": 0.2413793103448276,
     "expectancy_R": -0.16003793649327075,
     "total_R": -13.923300474914555,
     "profit_factor": 0.6536377724546094,
     "avg_win_R": 1.2512080161659107,
     "avg_loss_R": -0.6090707396121011,
     "realized_drawdown_R": 19.601178009001217,
     "max_losing_streak": 16
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "contextual_vs_baseline_portfolio": {
   "M0": {
    "n_pairs": 204,
    "contextual_mean": -0.1579438694868238,
    "baseline_mean": -0.1579438694868238,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 15,
     "excluded_missing": 0,
     "win_rate": 0.4666666666666667,
     "expectancy_R": 0.25039471658807666,
     "total_R": 3.7559207488211497,
     "profit_factor": 1.7629599154973885,
     "avg_win_R": 1.2398213086126197,
     "avg_loss_R": -0.6153535514333986,
     "realized_drawdown_R": 1.6701868243340483,
     "max_losing_streak": 2
    },
    "only_baseline": {
     "n": 70,
     "excluded_missing": 0,
     "win_rate": 0.2714285714285714,
     "expectancy_R": -0.12290990863847688,
     "total_R": -8.603693604693381,
     "profit_factor": 0.7357243302987493,
     "avg_win_R": 1.2606347404635496,
     "avg_loss_R": -0.6383481112451141,
     "realized_drawdown_R": 16.598966608155706,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M1": {
    "n_pairs": 204,
    "contextual_mean": -0.15766229799168094,
    "baseline_mean": -0.15766229799168094,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 15,
     "excluded_missing": 0,
     "win_rate": 0.4666666666666667,
     "expectancy_R": 0.25039471658807666,
     "total_R": 3.7559207488211497,
     "profit_factor": 1.7629599154973885,
     "avg_win_R": 1.2398213086126197,
     "avg_loss_R": -0.6153535514333986,
     "realized_drawdown_R": 1.6701868243340483,
     "max_losing_streak": 2
    },
    "only_baseline": {
     "n": 70,
     "excluded_missing": 0,
     "win_rate": 0.2714285714285714,
     "expectancy_R": -0.12290990863847688,
     "total_R": -8.603693604693381,
     "profit_factor": 0.7357243302987493,
     "avg_win_R": 1.2606347404635496,
     "avg_loss_R": -0.6383481112451141,
     "realized_drawdown_R": 16.598966608155706,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   },
   "M2": {
    "n_pairs": 204,
    "contextual_mean": -0.1575372554709245,
    "baseline_mean": -0.1575372554709245,
    "diff_mean": 0.0,
    "diff_ci95_week_block": [
     0.0,
     0.0
    ],
    "only_contextual": {
     "n": 15,
     "excluded_missing": 0,
     "win_rate": 0.4666666666666667,
     "expectancy_R": 0.25039471658807666,
     "total_R": 3.7559207488211497,
     "profit_factor": 1.7629599154973885,
     "avg_win_R": 1.2398213086126197,
     "avg_loss_R": -0.6153535514333986,
     "realized_drawdown_R": 1.6701868243340483,
     "max_losing_streak": 2
    },
    "only_baseline": {
     "n": 70,
     "excluded_missing": 0,
     "win_rate": 0.2714285714285714,
     "expectancy_R": -0.12290990863847688,
     "total_R": -8.603693604693381,
     "profit_factor": 0.7357243302987493,
     "avg_win_R": 1.2606347404635496,
     "avg_loss_R": -0.6383481112451141,
     "realized_drawdown_R": 16.598966608155706,
     "max_losing_streak": 15
    },
    "note": "association on identical fills; bundled rule differences imply no individual-rule causality"
   }
  },
  "management_identical_entries_contextual": {
   "M1-M0": {
    "n_pairs": 300,
    "M1_mean": -0.11575802991125032,
    "M0_mean": -0.11594949852794746,
    "diff_mean": 0.00019146861669713577,
    "diff_ci95_week_block": [
     0.0,
     0.0006025764719260335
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
    "n_pairs": 300,
    "M2_mean": -0.11940370937586745,
    "M0_mean": -0.11594949852794746,
    "diff_mean": -0.0034542108479199782,
    "diff_ci95_week_block": [
     -0.013287100003664638,
     0.0012982165541111242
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
    "n_pairs": 300,
    "M2_mean": -0.11940370937586745,
    "M1_mean": -0.11575802991125032,
    "diff_mean": -0.0036456794646171145,
    "diff_ci95_week_block": [
     -0.01345924040431924,
     0.0010455676682498982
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
    "n": 219,
    "excluded_missing": 0,
    "win_rate": 0.3150684931506849,
    "expectancy_R": -0.12997547318032376,
    "total_R": -28.464628626490903,
    "profit_factor": 0.6771801695219927,
    "avg_win_R": 0.8653672554491988,
    "avg_loss_R": -0.5878331283499043,
    "realized_drawdown_R": 33.33337768905837,
    "max_losing_streak": 15,
    "week_block_ci95": [
     -0.2246087662766683,
     -0.034683025247806094
    ]
   },
   "M1": {
    "n": 219,
    "excluded_missing": 0,
    "win_rate": 0.3150684931506849,
    "expectancy_R": -0.1297131874040263,
    "total_R": -28.40718804148176,
    "profit_factor": 0.6776215984372398,
    "avg_win_R": 0.8653672554491988,
    "avg_loss_R": -0.58745019111651,
    "realized_drawdown_R": 33.275937104049234,
    "max_losing_streak": 15,
    "week_block_ci95": [
     -0.22434539604331166,
     -0.03437820000636878
    ]
   },
   "M2": {
    "n": 219,
    "excluded_missing": 0,
    "win_rate": 0.3150684931506849,
    "expectancy_R": -0.12959670943948606,
    "total_R": -28.38167936724745,
    "profit_factor": 0.677911083113218,
    "avg_win_R": 0.8657369463801309,
    "avg_loss_R": -0.58745019111651,
    "realized_drawdown_R": 33.28086321242361,
    "max_losing_streak": 15,
    "week_block_ci95": [
     -0.22438315991791855,
     -0.03403067073500225
    ]
   }
  },
  "displaced_opportunities_contextual": {
   "M0": {
    "capacity_blocked": {
     "n": 460,
     "matched_setup_trades": 88,
     "setup_n": 88,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3977272727272727,
     "setup_expectancy_R": -0.05225145232060502,
     "setup_total_R": -4.598127804213242,
     "setup_profit_factor": 0.825573947786761,
     "setup_avg_win_R": 0.6218098853902209,
     "setup_avg_loss_R": -0.49738629797869766,
     "setup_realized_drawdown_R": 8.71632285358352,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 101,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.030174522752587862,
     "setup_total_R": -0.18104713651552717,
     "setup_profit_factor": 0.8609548390239321,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.32551858555273405,
     "setup_realized_drawdown_R": 1.3020743422109362,
     "setup_max_losing_streak": 4
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 460,
     "matched_setup_trades": 88,
     "setup_n": 88,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3977272727272727,
     "setup_expectancy_R": -0.05225145232060502,
     "setup_total_R": -4.598127804213242,
     "setup_profit_factor": 0.825573947786761,
     "setup_avg_win_R": 0.6218098853902209,
     "setup_avg_loss_R": -0.49738629797869766,
     "setup_realized_drawdown_R": 8.71632285358352,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 101,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.030174522752587862,
     "setup_total_R": -0.18104713651552717,
     "setup_profit_factor": 0.8609548390239321,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.32551858555273405,
     "setup_realized_drawdown_R": 1.3020743422109362,
     "setup_max_losing_streak": 4
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 460,
     "matched_setup_trades": 88,
     "setup_n": 88,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.4090909090909091,
     "setup_expectancy_R": -0.0646239265366363,
     "setup_total_R": -5.686905535223994,
     "setup_profit_factor": 0.7840802738114011,
     "setup_avg_win_R": 0.573643029274997,
     "setup_avg_loss_R": -0.5065010497908442,
     "setup_realized_drawdown_R": 9.887800823060534,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 101,
     "matched_setup_trades": 6,
     "setup_n": 6,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3333333333333333,
     "setup_expectancy_R": -0.030174522752587862,
     "setup_total_R": -0.18104713651552717,
     "setup_profit_factor": 0.8609548390239321,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.32551858555273405,
     "setup_realized_drawdown_R": 1.3020743422109362,
     "setup_max_losing_streak": 4
    }
   }
  },
  "management_identical_entries_structural_baseline": {
   "M1-M0": {
    "n_pairs": 371,
    "M1_mean": -0.13123571834794032,
    "M0_mean": -0.13139054472262804,
    "diff_mean": 0.00015482637468771087,
    "diff_ci95_week_block": [
     0.0,
     0.0004760930624433956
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
    "n_pairs": 371,
    "M2_mean": -0.13418370713334501,
    "M0_mean": -0.13139054472262804,
    "diff_mean": -0.0027931624107169636,
    "diff_ci95_week_block": [
     -0.01078836680572088,
     0.001042095760854958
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
    "n_pairs": 371,
    "M2_mean": -0.13418370713334501,
    "M1_mean": -0.13123571834794032,
    "diff_mean": -0.002947988785404675,
    "diff_ci95_week_block": [
     -0.010905158256846143,
     0.0008702850197261008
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
    "n": 274,
    "excluded_missing": 0,
    "win_rate": 0.2956204379562044,
    "expectancy_R": -0.14899358751826802,
    "total_R": -40.82424298000544,
    "profit_factor": 0.6474830740067797,
    "avg_win_R": 0.9257240930186892,
    "avg_loss_R": -0.6000409042203071,
    "realized_drawdown_R": 49.18809212196673,
    "max_losing_streak": 17,
    "week_block_ci95": [
     -0.24804979810682912,
     -0.050289919785891625
    ]
   },
   "M1": {
    "n": 274,
    "excluded_missing": 0,
    "win_rate": 0.2956204379562044,
    "expectancy_R": -0.14878395034670178,
    "total_R": -40.76680239499629,
    "profit_factor": 0.6478043842504277,
    "avg_win_R": 0.9257240930186892,
    "avg_loss_R": -0.5997432846088608,
    "realized_drawdown_R": 49.130651536957586,
    "max_losing_streak": 17,
    "week_block_ci95": [
     -0.24768308070139042,
     -0.050154349363523656
    ]
   },
   "M2": {
    "n": 274,
    "excluded_missing": 0,
    "win_rate": 0.2956204379562044,
    "expectancy_R": -0.14869085299548168,
    "total_R": -40.74129372076198,
    "profit_factor": 0.6480247607013906,
    "avg_win_R": 0.9260390149228166,
    "avg_loss_R": -0.5997432846088608,
    "realized_drawdown_R": 49.110684628921064,
    "max_losing_streak": 17,
    "week_block_ci95": [
     -0.2474774748409211,
     -0.05009733821412823
    ]
   }
  },
  "displaced_opportunities_structural_baseline": {
   "M0": {
    "capacity_blocked": {
     "n": 517,
     "matched_setup_trades": 108,
     "setup_n": 108,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.35185185185185186,
     "setup_expectancy_R": -0.0830684632838378,
     "setup_total_R": -8.971394034654482,
     "setup_profit_factor": 0.7386375549399005,
     "setup_avg_win_R": 0.6672130557841981,
     "setup_avg_loss_R": -0.4903641450636286,
     "setup_realized_drawdown_R": 12.54254479395017,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 100,
     "matched_setup_trades": 7,
     "setup_n": 7,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.2857142857142857,
     "setup_expectancy_R": -0.1175767753968096,
     "setup_total_R": -0.8230374277776672,
     "setup_profit_factor": 0.576640913266701,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.38881292669461526,
     "setup_realized_drawdown_R": 1.9440646334730762,
     "setup_max_losing_streak": 5
    }
   },
   "M1": {
    "capacity_blocked": {
     "n": 517,
     "matched_setup_trades": 108,
     "setup_n": 108,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.35185185185185186,
     "setup_expectancy_R": -0.0830684632838378,
     "setup_total_R": -8.971394034654482,
     "setup_profit_factor": 0.7386375549399005,
     "setup_avg_win_R": 0.6672130557841981,
     "setup_avg_loss_R": -0.4903641450636286,
     "setup_realized_drawdown_R": 12.54254479395017,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 100,
     "matched_setup_trades": 7,
     "setup_n": 7,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.2857142857142857,
     "setup_expectancy_R": -0.1175767753968096,
     "setup_total_R": -0.8230374277776672,
     "setup_profit_factor": 0.576640913266701,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.38881292669461526,
     "setup_realized_drawdown_R": 1.9440646334730762,
     "setup_max_losing_streak": 5
    }
   },
   "M2": {
    "capacity_blocked": {
     "n": 517,
     "matched_setup_trades": 108,
     "setup_n": 108,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.3611111111111111,
     "setup_expectancy_R": -0.09314973857097442,
     "setup_total_R": -10.060171765665237,
     "setup_profit_factor": 0.706718239253776,
     "setup_avg_win_R": 0.6215871585908127,
     "setup_avg_loss_R": -0.4971314630537236,
     "setup_realized_drawdown_R": 13.66175730756962,
     "setup_max_losing_streak": 11
    },
    "not_selected_one_order_per_instrument": {
     "n": 100,
     "matched_setup_trades": 7,
     "setup_n": 7,
     "setup_excluded_missing": 0,
     "setup_win_rate": 0.2857142857142857,
     "setup_expectancy_R": -0.1175767753968096,
     "setup_total_R": -0.8230374277776672,
     "setup_profit_factor": 0.576640913266701,
     "setup_avg_win_R": 0.5605136028477045,
     "setup_avg_loss_R": -0.38881292669461526,
     "setup_realized_drawdown_R": 1.9440646334730762,
     "setup_max_losing_streak": 5
    }
   }
  }
 }
}
```

## Saved benchmarks (verbatim, checksum verified; different strategies and normalizations)

- capped_entry: capped_entry/evidence/run/results.json sha256 ee0b24bf446372ec4d5388c8dbfbd2ca0f5b47a5130f427ecd7d6d951ba883e3 (verified). Differences: different strategy (immediate 15m breakout of the adaptive playbook family, corrected execution contract); planned-R normalization of its own plan (0.25R capped entry variant), 3-session horizon with al15 EMA exit; not paired with SSS trades
- revised_breakout_rev4: revised_breakout/evidence/hist_rev4/summary.json sha256 51a29fd32e3c846afca7a58cf4b024149df6ba5461561396b3620beb998f36da (verified). Differences: different strategy (revised breakout rev. 4, verdict NOT CREDIBLE); net R per planned risk with $0.04 round trip; its own setup/portfolio books; not paired with SSS trades

## Chart review sample: {'winners': 10, 'losers': 10, 'stop_outs': 10, 'late_entries': 10, 'premature_entries': 10, 'missed_opportunities': 10}; excluded (reserved window) {'winners': 0, 'losers': 0, 'stop_outs': 1, 'late_entries': 0, 'premature_entries': 0, 'missed_opportunities': 0, 'management_decisions': 0}

Schema check: {'ok': True, 'missing': {}}
