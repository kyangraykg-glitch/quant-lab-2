# Revised breakout run report (synthetic)

Definitions: net R = (exit − fill − $0.04)/planned risk. Realized drawdown: closed-trade equity in exit order. Chronological drawdown: all simultaneously open positions marked at minute closes (not an exact intraminute maximum). Approximate adverse intraminute exposure applies every marked position's own minute low at once; it is not a guaranteed worst case (exit-minute excursions are not covered). `approx_exit_order_mae_drawdown_R` is a per-trade approximation that does not combine simultaneous positions. Excursions are bounds (lo/hi). Every position carries 1 planned R; max-entry-risk units divide by cap − stop. The swing quantity 2 is descriptive. Comparisons in which several rules differ imply no causality.

Opportunities: {'active': 70, 'vetoed': 6}; lifecycle ends {'retest_transition': 59, 'invalidated': 6, 'vetoed': 6, 'masked_boundary': 3, 'expired': 2}; re-breaks 21; C retest observations 205 (60 closing beyond H[k]); A/D observations 1.

## setup_intraday

| Measure | Value |
|---|---|
| n | 9 |
| win_rate | 0.3333333333333333 |
| gross_expectancy_R | -0.35969373059534365 |
| net_expectancy_R | -0.37901032479055846 |
| profit_factor | 0.14270660582369502 |
| avg_win_R | 0.18927222835409008 |
| avg_loss_R | -0.6631516013628828 |
| total_R | -3.411092923115026 |
| realized_drawdown_R | 3.4110929231150267 |
| approx_exit_order_mae_drawdown_R | 3.6390658641909788 |
| max_losing_streak | 3 |
| hold_min_median | 144.0 |
| actual_RR_below_1_share | 0.5555555555555556 |
| would_fill_under_former_c1_share | 0.4444444444444444 |
| max_entry_risk_normalized | {'net_R_mean': -0.30566828985236044, 'total': -2.751014608671244, 'entry_risk_weight_mean': 0.8072758520491354} |
| adverse_gaps | {'n': 1, 'net_R_sum': -1.007514894855857, 'net_R_min': -1.007514894855857} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 2} |
| week_block_ci95 | [-0.8277626383114138, -0.15463416803013083] |

Chronological equity: {'planned_R': {'realized_drawdown': 3.4110929231150267, 'chrono_minute_close_drawdown': 3.4110929231150267, 'approx_adverse_intraminute_drawdown': 3.466459329648783, 'final': -3.4110929231150267}, 'max_entry_R': {'realized_drawdown': 2.7510146086712446, 'chrono_minute_close_drawdown': 2.7510146086712446, 'approx_adverse_intraminute_drawdown': 2.7955403421262615, 'final': -2.7510146086712446}}

Exposure: {'max_concurrent_positions': 3, 'max_concurrent_planned_R': 3.0, 'max_concurrent_actual_risk_planned_R': 3.001241847138722, 'max_concurrent_entry_risk_weight': 2.4183863127099823, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'lifecycle_end': 61, 'gate': 19, 'filled': 9, 'recognition': 6, 'cancellation': 1}

Horizon exclusions: {}

Exit reasons: {'deadline': {'n': 7, 'net_R_mean': -0.19530423124915103}, 'stop': {'n': 1, 'net_R_mean': -1.0364484095151125}, 'stop_gap': {'n': 1, 'net_R_mean': -1.007514894855857}}

By instrument: {'SYA': {'n': 3, 'win_rate': 0.6666666666666666, 'net_R_mean': -0.062079664444013714, 'total_R': -0.18623899333204114}, 'SYB': {'n': 3, 'win_rate': 0.0, 'net_R_mean': -0.8277626383114138, 'total_R': -2.4832879149342415}, 'SYC': {'n': 2, 'win_rate': 0.5, 'net_R_mean': -0.36272624936761544, 'total_R': -0.7254524987352309}, 'SYD': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -0.01611351611351303, 'total_R': -0.01611351611351303}}

By direction: {'long': {'n': 5, 'win_rate': 0.4, 'net_R_mean': -0.2603844775934353, 'total_R': -1.3019223879671764}, 'short': {'n': 4, 'win_rate': 0.25, 'net_R_mean': -0.5272926337869626, 'total_R': -2.1091705351478502}}

By year: {'2030': {'n': 9, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.37901032479055846, 'total_R': -3.411092923115026}}

By horizon: {'intraday': {'n': 9, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.37901032479055846, 'total_R': -3.411092923115026}}

## setup_swing

| Measure | Value |
|---|---|
| n | 2 |
| win_rate | 0.5 |
| gross_expectancy_R | 0.007037274974856511 |
| net_expectancy_R | -0.017009777327010367 |
| profit_factor | 0.9661954571724078 |
| avg_win_R | 0.9723408871222556 |
| avg_loss_R | -1.0063604417762764 |
| total_R | -0.034019554654020734 |
| realized_drawdown_R | 1.0063604417762764 |
| approx_exit_order_mae_drawdown_R | 1.1446146521598215 |
| max_losing_streak | 1 |
| hold_min_median | 2076.5 |
| actual_RR_below_1_share | 0.5 |
| would_fill_under_former_c1_share | 0.5 |
| max_entry_risk_normalized | {'net_R_mean': -0.014694346732029628, 'total': -0.029388693464059257, 'entry_risk_weight_mean': 0.7966135888953867} |
| adverse_gaps | {'n': 0, 'net_R_sum': 0.0, 'net_R_min': None} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 1} |
| week_block_ci95 | [-0.017009777327010367, -0.017009777327010367] |

Chronological equity: {'planned_R': {'realized_drawdown': 1.0063604417762764, 'chrono_minute_close_drawdown': 1.411387782598302, 'approx_adverse_intraminute_drawdown': 1.539096820447651, 'final': -0.034019554654020734}, 'max_entry_R': {'realized_drawdown': 0.8138794756818412, 'chrono_minute_close_drawdown': 1.1413784568622982, 'approx_adverse_intraminute_drawdown': 1.24441491694085, 'final': -0.029388693464059257}}

Exposure: {'max_concurrent_positions': 1, 'max_concurrent_planned_R': 1.0, 'max_concurrent_actual_risk_planned_R': 1.0065687678093473, 'max_concurrent_entry_risk_weight': 0.812106053003466, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'gate': 76, 'lifecycle_end': 68, 'recognition': 6, 'filled': 2}

Horizon exclusions: {'masked_session_in_horizon': 35, 'beyond_data_end': 15}

Exit reasons: {'stop': {'n': 1, 'net_R_mean': -1.0063604417762764}, 'target': {'n': 1, 'net_R_mean': 0.9723408871222556}}

By instrument: {'SYA': {'n': 1, 'win_rate': 1.0, 'net_R_mean': 0.9723408871222556, 'total_R': 0.9723408871222556}, 'SYC': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -1.0063604417762764, 'total_R': -1.0063604417762764}}

By direction: {'long': {'n': 2, 'win_rate': 0.5, 'net_R_mean': -0.017009777327010367, 'total_R': -0.034019554654020734}}

By year: {'2030': {'n': 2, 'win_rate': 0.5, 'net_R_mean': -0.017009777327010367, 'total_R': -0.034019554654020734}}

By horizon: {'swing': {'n': 2, 'win_rate': 0.5, 'net_R_mean': -0.017009777327010367, 'total_R': -0.034019554654020734}}

## portfolio

| Measure | Value |
|---|---|
| n | 6 |
| win_rate | 0.5 |
| gross_expectancy_R | -0.01909387638155413 |
| net_expectancy_R | -0.0373386283890161 |
| profit_factor | 0.8695483640077591 |
| avg_win_R | 0.4977744124557207 |
| avg_loss_R | -0.5724516692337529 |
| total_R | -0.2240317703340966 |
| realized_drawdown_R | 1.007514894855857 |
| approx_exit_order_mae_drawdown_R | 1.007514894855857 |
| max_losing_streak | 1 |
| hold_min_median | 241.0 |
| actual_RR_below_1_share | 0.6666666666666666 |
| would_fill_under_former_c1_share | 0.3333333333333333 |
| max_entry_risk_normalized | {'net_R_mean': -0.02970203892093276, 'total': -0.17821223352559656, 'entry_risk_weight_mean': 0.8092399272641163} |
| adverse_gaps | {'n': 1, 'net_R_sum': -1.007514894855857, 'net_R_min': -1.007514894855857} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 2} |
| week_block_ci95 | [-1.007514894855857, 0.15669662490435207] |

Chronological equity: {'planned_R': {'realized_drawdown': 1.007514894855857, 'chrono_minute_close_drawdown': 1.0955221490454858, 'approx_adverse_intraminute_drawdown': 1.0955221490454858, 'final': -0.2240317703340966}, 'max_entry_R': {'realized_drawdown': 0.8114034915330206, 'chrono_minute_close_drawdown': 0.8822802534491959, 'approx_adverse_intraminute_drawdown': 0.8822802534491959, 'final': -0.17821223352559656}}

Exposure: {'max_concurrent_positions': 2, 'max_concurrent_planned_R': 2.0, 'max_concurrent_actual_risk_planned_R': 2.0327055074103795, 'max_concurrent_entry_risk_weight': 1.6387772486891756, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'lineage_closed': 53, 'gate': 24, 'filled': 6, 'capacity_block': 3, 'position_block': 2, 'cancellation': 1}

Horizon exclusions: {'masked_session_in_horizon': 1, 'beyond_data_end': 1}

Exit reasons: {'deadline': {'n': 4, 'net_R_mean': -0.0472144406501238}, 'stop_gap': {'n': 1, 'net_R_mean': -1.007514894855857}, 'target': {'n': 1, 'net_R_mean': 0.9723408871222556}}

By instrument: {'SYA': {'n': 3, 'win_rate': 0.6666666666666666, 'net_R_mean': 0.24642251965761686, 'total_R': 0.7392675589728506}, 'SYB': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -1.007514894855857, 'total_R': -1.007514894855857}, 'SYC': {'n': 1, 'win_rate': 1.0, 'net_R_mean': 0.06032908166242283, 'total_R': 0.06032908166242283}, 'SYD': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -0.01611351611351303, 'total_R': -0.01611351611351303}}

By direction: {'long': {'n': 4, 'win_rate': 0.5, 'net_R_mean': 0.10234143618384228, 'total_R': 0.40936574473536913}, 'short': {'n': 2, 'win_rate': 0.5, 'net_R_mean': -0.31669875753473287, 'total_R': -0.6333975150694657}}

By year: {'2030': {'n': 6, 'win_rate': 0.5, 'net_R_mean': -0.0373386283890161, 'total_R': -0.2240317703340966}}

By horizon: {'intraday': {'n': 5, 'win_rate': 0.4, 'net_R_mean': -0.23927453149127045, 'total_R': -1.1963726574563522}, 'swing': {'n': 1, 'win_rate': 1.0, 'net_R_mean': 0.9723408871222556, 'total_R': 0.9723408871222556}}

## portfolio_benchmark_management

| Measure | Value |
|---|---|
| n | 7 |
| win_rate | 0.42857142857142855 |
| gross_expectancy_R | 0.06712470648383456 |
| net_expectancy_R | 0.04962058684105942 |
| profit_factor | 1.7194734931708862 |
| avg_win_R | 0.27670650468269775 |
| avg_loss_R | -0.12069385154016934 |
| total_R | 0.34734410788741593 |
| realized_drawdown_R | 0.3979795274545757 |
| approx_exit_order_mae_drawdown_R | 0.774254245424269 |
| max_losing_streak | 2 |
| hold_min_median | 165.0 |
| actual_RR_below_1_share | 0.7142857142857143 |
| would_fill_under_former_c1_share | 0.2857142857142857 |
| max_entry_risk_normalized | {'net_R_mean': 0.04016319432877923, 'total': 0.2811423603014546, 'entry_risk_weight_mean': 0.8109321908910541} |
| adverse_gaps | {'n': 0, 'net_R_sum': 0.0, 'net_R_min': None} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 2} |
| week_block_ci95 | [-0.19898976372728788, 0.14906472706839832] |

Chronological equity: {'planned_R': {'realized_drawdown': 0.3979795274545757, 'chrono_minute_close_drawdown': 0.8089188606265987, 'approx_adverse_intraminute_drawdown': 0.875321825068552, 'final': 0.34734410788741593}, 'max_entry_R': {'realized_drawdown': 0.3201786460867498, 'chrono_minute_close_drawdown': 0.6507577902421982, 'approx_adverse_intraminute_drawdown': 0.7041591373851224, 'final': 0.2811423603014546}}

Exposure: {'max_concurrent_positions': 1, 'max_concurrent_planned_R': 1.0, 'max_concurrent_actual_risk_planned_R': 1.0297921188291934, 'max_concurrent_entry_risk_weight': 0.829058610481273, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'lineage_closed': 55, 'gate': 23, 'filled': 7, 'position_block': 2, 'cancellation': 1, 'capacity_block': 1}

Horizon exclusions: {'masked_session_in_horizon': 1, 'beyond_data_end': 1}

Exit reasons: {'deadline': {'n': 3, 'net_R_mean': 0.16828961137713108}, 'ema_al15_exit': {'n': 4, 'net_R_mean': -0.03938118156099438}}

By instrument: {'SYA': {'n': 3, 'win_rate': 0.6666666666666666, 'net_R_mean': 0.23370268993102727, 'total_R': 0.7011080697930818}, 'SYB': {'n': 2, 'win_rate': 0.0, 'net_R_mean': -0.19898976372728788, 'total_R': -0.39797952745457577}, 'SYC': {'n': 1, 'win_rate': 1.0, 'net_R_mean': 0.06032908166242283, 'total_R': 0.06032908166242283}, 'SYD': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -0.01611351611351303, 'total_R': -0.01611351611351303}}

By direction: {'long': {'n': 4, 'win_rate': 0.5, 'net_R_mean': 0.16168005562177806, 'total_R': 0.6467202224871123}, 'short': {'n': 3, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.09979203819989883, 'total_R': -0.2993761145996965}}

By year: {'2030': {'n': 7, 'win_rate': 0.42857142857142855, 'net_R_mean': 0.04962058684105942, 'total_R': 0.34734410788741593}}

By horizon: {'intraday': {'n': 6, 'win_rate': 0.3333333333333333, 'net_R_mean': 0.006367824014038163, 'total_R': 0.03820694408422898}, 'swing': {'n': 1, 'win_rate': 1.0, 'net_R_mean': 0.30913716380318684, 'total_R': 0.30913716380318684}}

Note: `portfolio_benchmark_management` uses the same revised entries under benchmark management; its holding periods differ, which changes later available capacity, so its fills are not identical to the structural portfolio's.

## Identical-fill management comparison (per setup book, separate from the portfolio)

### setup_intraday

{
 "overall": {
  "n": 9,
  "benchmark_net_R_mean": -0.19302096789013035,
  "structural_net_R_mean": -0.3790103247905585,
  "diff_mean": -0.18598935690042814,
  "diff_ci95_week_block": [
   -0.3496199926548511,
   -0.10417403902321665
  ]
 },
 "by_instrument": {
  "SYA": {
   "n": 3,
   "benchmark_net_R_mean": 0.14626841360241957,
   "structural_net_R_mean": -0.06207966444401373,
   "diff_mean": -0.2083480780464333,
   "diff_ci95_week_block": [
    -0.2083480780464333,
    -0.2083480780464333
   ]
  },
  "SYB": {
   "n": 3,
   "benchmark_net_R_mean": -0.4781426456565628,
   "structural_net_R_mean": -0.8277626383114138,
   "diff_mean": -0.3496199926548511,
   "diff_ci95_week_block": [
    -0.3496199926548511,
    -0.3496199926548511
   ]
  },
  "SYC": {
   "n": 2,
   "benchmark_net_R_mean": -0.36272624936761544,
   "structural_net_R_mean": -0.36272624936761544,
   "diff_mean": 0.0,
   "diff_ci95_week_block": [
    0.0,
    0.0
   ]
  },
  "SYD": {
   "n": 1,
   "benchmark_net_R_mean": -0.01611351611351303,
   "structural_net_R_mean": -0.01611351611351303,
   "diff_mean": 0.0,
   "diff_ci95_week_block": [
    0.0,
    0.0
   ]
  }
 },
 "by_direction": {
  "-1": {
   "n": 4,
   "benchmark_net_R_mean": -0.33395613102870225,
   "structural_net_R_mean": -0.5272926337869626,
   "diff_mean": -0.1933365027582603,
   "diff_ci95_week_block": [
    -0.31252211706964994,
    -0.07415088844687068
   ]
  },
  "1": {
   "n": 5,
   "benchmark_net_R_mean": -0.08027283737927289,
   "structural_net_R_mean": -0.2603844775934353,
   "diff_mean": -0.1801116402141624,
   "diff_ci95_week_block": [
    -0.900558201070812,
    0.0
   ]
  }
 },
 "by_horizon": {
  "intraday": {
   "n": 9,
   "benchmark_net_R_mean": -0.19302096789013035,
   "structural_net_R_mean": -0.3790103247905585,
   "diff_mean": -0.18598935690042814,
   "diff_ci95_week_block": [
    -0.3496199926548511,
    -0.10417403902321665
   ]
  }
 },
 "note": "paired on identical fills of one setup book; setup-book entries may overlap in time and are resampled in week blocks; bundled management differences imply no individual-rule causality"
}

### setup_swing

{
 "overall": {
  "n": 2,
  "benchmark_net_R_mean": -0.0038581122856025385,
  "structural_net_R_mean": -0.017009777327010367,
  "diff_mean": -0.0131516650414078,
  "diff_ci95_week_block": [
   -0.0131516650414078,
   -0.0131516650414078
  ]
 },
 "by_instrument": {
  "SYA": {
   "n": 1,
   "benchmark_net_R_mean": 0.30913716380318684,
   "structural_net_R_mean": 0.9723408871222556,
   "diff_mean": 0.6632037233190688,
   "diff_ci95_week_block": [
    0.6632037233190688,
    0.6632037233190688
   ]
  },
  "SYC": {
   "n": 1,
   "benchmark_net_R_mean": -0.3168533883743919,
   "structural_net_R_mean": -1.0063604417762764,
   "diff_mean": -0.6895070534018845,
   "diff_ci95_week_block": [
    -0.6895070534018845,
    -0.6895070534018845
   ]
  }
 },
 "by_direction": {
  "1": {
   "n": 2,
   "benchmark_net_R_mean": -0.0038581122856025385,
   "structural_net_R_mean": -0.017009777327010367,
   "diff_mean": -0.0131516650414078,
   "diff_ci95_week_block": [
    -0.0131516650414078,
    -0.0131516650414078
   ]
  }
 },
 "by_horizon": {
  "swing": {
   "n": 2,
   "benchmark_net_R_mean": -0.0038581122856025385,
   "structural_net_R_mean": -0.017009777327010367,
   "diff_mean": -0.0131516650414078,
   "diff_ci95_week_block": [
    -0.0131516650414078,
    -0.0131516650414078
   ]
  }
 },
 "note": "paired on identical fills of one setup book; setup-book entries may overlap in time and are resampled in week blocks; bundled management differences imply no individual-rule causality"
}

## Frozen capped benchmark (verbatim, checksum verified)

source evidence/rev4/pre_run/synthetic_run/_synthetic_benchmark_fixture/results.json sha256 6ad3ede469dcd0a082bdb9b50d180b326697e725db5aa7ef7cdd398c83d2c62a (verified against spec.json)
frozen capped immediate-breakout benchmark, reported verbatim: model.price_plan plan (0.25R capped entry), evaluate_exit management (3-session horizon for every trade, al15 EMA exit), planned-R units, stress costs; not recomputed. Differences from the revised accounting: the revised books use horizon-specific deadlines, structural management, flexible caps, rearming and setup/portfolio separation, so the figures are not paired
