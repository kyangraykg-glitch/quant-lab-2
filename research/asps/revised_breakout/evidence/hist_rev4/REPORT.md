# Revised breakout run report (historical)

Definitions: net R = (exit − fill − $0.04)/planned risk. Realized drawdown: closed-trade equity in exit order. Chronological drawdown: all simultaneously open positions marked at minute closes (not an exact intraminute maximum). Approximate adverse intraminute exposure applies every marked position's own minute low at once; it is not a guaranteed worst case (exit-minute excursions are not covered). `approx_exit_order_mae_drawdown_R` is a per-trade approximation that does not combine simultaneous positions. Excursions are bounds (lo/hi). Every position carries 1 planned R; max-entry-risk units divide by cap − stop. The swing quantity 2 is descriptive. Comparisons in which several rules differ imply no causality.

Opportunities: {'active': 14624, 'vetoed': 4049, 'duplicate': 164}; lifecycle ends {'retest_transition': 8877, 'vetoed': 4049, 'invalidated': 3475, 'expired': 2253, 'duplicate': 164, 'masked_boundary': 19}; re-breaks 9362; C retest observations 22299 (6241 closing beyond H[k]); A/D observations 3278.

## setup_intraday

| Measure | Value |
|---|---|
| n | 830 |
| win_rate | 0.4530120481927711 |
| gross_expectancy_R | -0.04957427199637955 |
| net_expectancy_R | -0.07319218844048934 |
| profit_factor | 0.6890221332476832 |
| avg_win_R | 0.3579799251957948 |
| avg_loss_R | -0.43028627374278633 |
| total_R | -60.74951640560616 |
| realized_drawdown_R | 64.81269211587842 |
| approx_exit_order_mae_drawdown_R | 65.02715179296287 |
| max_losing_streak | 16 |
| hold_min_median | 219.0 |
| actual_RR_below_1_share | 0.5216867469879518 |
| would_fill_under_former_c1_share | 0.4783132530120482 |
| max_entry_risk_normalized | {'net_R_mean': -0.0614019660182479, 'total': -50.96363179514576, 'entry_risk_weight_mean': 0.8303338216258028} |
| adverse_gaps | {'n': 1, 'net_R_sum': -0.9828088931075913, 'net_R_min': -0.9828088931075913} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 164} |
| week_block_ci95 | [-0.11713812868839915, -0.028458734236912767] |

Chronological equity: {'planned_R': {'realized_drawdown': 64.81269211587842, 'chrono_minute_close_drawdown': 65.80431583882007, 'approx_adverse_intraminute_drawdown': 65.8525761853641, 'final': -60.74951640560611}, 'max_entry_R': {'realized_drawdown': 54.28302264172203, 'chrono_minute_close_drawdown': 55.079578272626144, 'approx_adverse_intraminute_drawdown': 55.118309043775746, 'final': -50.96363179514573}}

Exposure: {'max_concurrent_positions': 7, 'max_concurrent_planned_R': 7.0, 'max_concurrent_actual_risk_planned_R': 7.239577202873161, 'max_concurrent_entry_risk_weight': 5.8261521180043205, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'gate': 31567, 'lifecycle_end': 13794, 'temporary_rejection': 11688, 'recognition': 4213, 'filled': 830, 'position_block': 63, 'cancellation': 42}

Horizon exclusions: {}

Exit reasons: {'deadline': {'n': 698, 'net_R_mean': -0.04604113581420697}, 'stop': {'n': 77, 'net_R_mean': -1.0366148883015125}, 'stop_gap': {'n': 1, 'net_R_mean': -0.9828088931075913}, 'target': {'n': 54, 'net_R_mean': 0.9664694756487842}}

By instrument: {'IWM': {'n': 288, 'win_rate': 0.4236111111111111, 'net_R_mean': -0.08749156731518316, 'total_R': -25.19757138677275}, 'QQQ': {'n': 277, 'win_rate': 0.44765342960288806, 'net_R_mean': -0.07495442548927764, 'total_R': -20.762375860529907}, 'SPY': {'n': 265, 'win_rate': 0.49056603773584906, 'net_R_mean': -0.0558096949369943, 'total_R': -14.78956915830349}}

By direction: {'long': {'n': 517, 'win_rate': 0.5164410058027079, 'net_R_mean': -0.02081087620933193, 'total_R': -10.759223000224608}, 'short': {'n': 313, 'win_rate': 0.34824281150159747, 'net_R_mean': -0.15971339746128285, 'total_R': -49.990293405381536}}

By year: {'2016': {'n': 132, 'win_rate': 0.5151515151515151, 'net_R_mean': -0.004311552860588004, 'total_R': -0.5691249775976166}, '2017': {'n': 80, 'win_rate': 0.4125, 'net_R_mean': -0.11429545257448673, 'total_R': -9.143636205958938}, '2018': {'n': 157, 'win_rate': 0.49044585987261147, 'net_R_mean': -0.019023768207044885, 'total_R': -2.986731608506047}, '2019': {'n': 147, 'win_rate': 0.4013605442176871, 'net_R_mean': -0.06344146437668693, 'total_R': -9.32589526337298}, '2020': {'n': 149, 'win_rate': 0.40268456375838924, 'net_R_mean': -0.13691035434177756, 'total_R': -20.39964279692486}, '2021': {'n': 165, 'win_rate': 0.47878787878787876, 'net_R_mean': -0.11105748820148911, 'total_R': -18.324485553245704}}

By horizon: {'intraday': {'n': 830, 'win_rate': 0.4530120481927711, 'net_R_mean': -0.07319218844048934, 'total_R': -60.74951640560616}}

## setup_swing

| Measure | Value |
|---|---|
| n | 264 |
| win_rate | 0.5265151515151515 |
| gross_expectancy_R | -0.06653424116201784 |
| net_expectancy_R | -0.08827434467793051 |
| profit_factor | 0.8183810798713141 |
| avg_win_R | 0.755471560424843 |
| avg_loss_R | -1.0265197911522148 |
| total_R | -23.304426994973653 |
| realized_drawdown_R | 36.53112046476441 |
| approx_exit_order_mae_drawdown_R | 37.37794685651869 |
| max_losing_streak | 8 |
| hold_min_median | 2808.0 |
| actual_RR_below_1_share | 0.5454545454545454 |
| would_fill_under_former_c1_share | 0.45454545454545453 |
| max_entry_risk_normalized | {'net_R_mean': -0.07735584417178655, 'total': -20.42194286135165, 'entry_risk_weight_mean': 0.8282957159165651} |
| adverse_gaps | {'n': 22, 'net_R_sum': -36.88910241240394, 'net_R_min': -5.564095848324106} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 69} |
| week_block_ci95 | [-0.25565068391402557, 0.06814486536787263] |

Chronological equity: {'planned_R': {'realized_drawdown': 36.159419075573936, 'chrono_minute_close_drawdown': 38.109270623493934, 'approx_adverse_intraminute_drawdown': 38.18109097606892, 'final': -23.304426994973646}, 'max_entry_R': {'realized_drawdown': 30.51801974003468, 'chrono_minute_close_drawdown': 32.19142965921623, 'approx_adverse_intraminute_drawdown': 32.25399546256092, 'final': -20.42194286135164}}

Exposure: {'max_concurrent_positions': 6, 'max_concurrent_planned_R': 6.0, 'max_concurrent_actual_risk_planned_R': 6.076903088927965, 'max_concurrent_entry_risk_weight': 4.8998002431631695, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'gate': 45674, 'lifecycle_end': 14360, 'recognition': 4213, 'temporary_rejection': 2879, 'filled': 264, 'position_block': 73, 'cancellation': 13}

Horizon exclusions: {'masked_session_in_horizon': 1667, 'beyond_data_end': 84}

Exit reasons: {'deadline': {'n': 76, 'net_R_mean': 0.06752689880517558}, 'protected_1h_invalidation': {'n': 1, 'net_R_mean': -0.760124981892548}, 'stop': {'n': 75, 'net_R_mean': -1.033074622087676}, 'stop_gap': {'n': 22, 'net_R_mean': -1.6767773823819974}, 'target': {'n': 61, 'net_R_mean': 0.958857633690372}, 'target_gap_capped': {'n': 29, 'net_R_mean': 0.9725185203997423}}

By instrument: {'IWM': {'n': 96, 'win_rate': 0.4270833333333333, 'net_R_mean': -0.23969932377399983, 'total_R': -23.011135082303984}, 'QQQ': {'n': 93, 'win_rate': 0.6451612903225806, 'net_R_mean': 0.10774743203730704, 'total_R': 10.020511179469555}, 'SPY': {'n': 75, 'win_rate': 0.5066666666666667, 'net_R_mean': -0.13751737456185625, 'total_R': -10.313803092139219}}

By direction: {'long': {'n': 175, 'win_rate': 0.6057142857142858, 'net_R_mean': 0.049382494030164294, 'total_R': 8.641936455278751}, 'short': {'n': 89, 'win_rate': 0.3707865168539326, 'net_R_mean': -0.35894790393542025, 'total_R': -31.946363450252402}}

By year: {'2016': {'n': 41, 'win_rate': 0.6585365853658537, 'net_R_mean': 0.04656383809981974, 'total_R': 1.9091173620926092}, '2017': {'n': 21, 'win_rate': 0.38095238095238093, 'net_R_mean': -0.3116320495292248, 'total_R': -6.544273040113721}, '2018': {'n': 48, 'win_rate': 0.625, 'net_R_mean': 0.16941773837250276, 'total_R': 8.132051441880133}, '2019': {'n': 40, 'win_rate': 0.625, 'net_R_mean': 0.1374204824528554, 'total_R': 5.496819298114216}, '2020': {'n': 56, 'win_rate': 0.4642857142857143, 'net_R_mean': -0.18228923862996707, 'total_R': -10.208197363278156}, '2021': {'n': 58, 'win_rate': 0.39655172413793105, 'net_R_mean': -0.3808611154080816, 'total_R': -22.089944693668734}}

By horizon: {'swing': {'n': 264, 'win_rate': 0.5265151515151515, 'net_R_mean': -0.08827434467793051, 'total_R': -23.304426994973653}}

## portfolio

| Measure | Value |
|---|---|
| n | 616 |
| win_rate | 0.44642857142857145 |
| gross_expectancy_R | -0.08039105393492425 |
| net_expectancy_R | -0.10444694665398602 |
| profit_factor | 0.6335785493100979 |
| avg_win_R | 0.4045417439086208 |
| avg_loss_R | -0.5149216971077012 |
| total_R | -64.33931913885539 |
| realized_drawdown_R | 67.84318693614469 |
| approx_exit_order_mae_drawdown_R | 68.03634329643626 |
| max_losing_streak | 11 |
| hold_min_median | 234.0 |
| actual_RR_below_1_share | 0.5097402597402597 |
| would_fill_under_former_c1_share | 0.4902597402597403 |
| max_entry_risk_normalized | {'net_R_mean': -0.08776130913072708, 'total': -54.06096642452788, 'entry_risk_weight_mean': 0.8312245280895867} |
| adverse_gaps | {'n': 9, 'net_R_sum': -18.805884831636025, 'net_R_min': -5.564095848324106} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 134} |
| week_block_ci95 | [-0.16058501641089984, -0.053153530070749425] |

Chronological equity: {'planned_R': {'realized_drawdown': 67.8128069559569, 'chrono_minute_close_drawdown': 68.44004105563437, 'approx_adverse_intraminute_drawdown': 68.47654511260731, 'final': -64.33931913885537}, 'max_entry_R': {'realized_drawdown': 56.90618143369104, 'chrono_minute_close_drawdown': 57.41000124894077, 'approx_adverse_intraminute_drawdown': 57.439297558446626, 'final': -54.060966424527905}}

Exposure: {'max_concurrent_positions': 2, 'max_concurrent_planned_R': 2.0, 'max_concurrent_actual_risk_planned_R': 2.202939340436986, 'max_concurrent_entry_risk_weight': 1.8962729528184878, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'gate': 32114, 'temporary_rejection': 12236, 'lineage_closed': 5275, 'capacity_block': 827, 'filled': 616, 'submission_spacing': 119, 'cancellation': 33, 'position_block': 23}

Horizon exclusions: {'masked_session_in_horizon': 203, 'beyond_data_end': 2}

Exit reasons: {'deadline': {'n': 476, 'net_R_mean': -0.03306708508144611}, 'stop': {'n': 78, 'net_R_mean': -1.0376391940618068}, 'stop_gap': {'n': 9, 'net_R_mean': -2.089542759070669}, 'target': {'n': 50, 'net_R_mean': 0.9659872703751579}, 'target_gap_capped': {'n': 3, 'net_R_mean': 0.947663936537344}}

By instrument: {'IWM': {'n': 198, 'win_rate': 0.4292929292929293, 'net_R_mean': -0.13709224741017206, 'total_R': -27.14426498721407}, 'QQQ': {'n': 211, 'win_rate': 0.44075829383886256, 'net_R_mean': -0.08150953518485221, 'total_R': -17.198511924003817}, 'SPY': {'n': 207, 'win_rate': 0.46859903381642515, 'net_R_mean': -0.09660165327361107, 'total_R': -19.99654222763749}}

By direction: {'long': {'n': 384, 'win_rate': 0.4973958333333333, 'net_R_mean': -0.06930515257735535, 'total_R': -26.613178589704457}, 'short': {'n': 232, 'win_rate': 0.3620689655172414, 'net_R_mean': -0.16261267478082292, 'total_R': -37.72614054915092}}

By year: {'2016': {'n': 93, 'win_rate': 0.4731182795698925, 'net_R_mean': -0.018146203739973197, 'total_R': -1.6875969478175075}, '2017': {'n': 60, 'win_rate': 0.43333333333333335, 'net_R_mean': -0.12286821265763642, 'total_R': -7.3720927594581855}, '2018': {'n': 109, 'win_rate': 0.4954128440366973, 'net_R_mean': -0.040608069895413594, 'total_R': -4.4262796186000815}, '2019': {'n': 109, 'win_rate': 0.43119266055045874, 'net_R_mean': -0.044685302096428875, 'total_R': -4.870697928510747}, '2020': {'n': 122, 'win_rate': 0.4098360655737705, 'net_R_mean': -0.14146422481436716, 'total_R': -17.258635427352793}, '2021': {'n': 123, 'win_rate': 0.43902439024390244, 'net_R_mean': -0.23352858908224444, 'total_R': -28.724016457116065}}

By horizon: {'intraday': {'n': 572, 'win_rate': 0.45454545454545453, 'net_R_mean': -0.07001273444684122, 'total_R': -40.04728410359318}, 'swing': {'n': 44, 'win_rate': 0.3409090909090909, 'net_R_mean': -0.552091705346868, 'total_R': -24.292035035262195}}

## portfolio_benchmark_management

| Measure | Value |
|---|---|
| n | 634 |
| win_rate | 0.42902208201892744 |
| gross_expectancy_R | -0.07008027177760133 |
| net_expectancy_R | -0.09426142173254803 |
| profit_factor | 0.6274453998867369 |
| avg_win_R | 0.3700329083398342 |
| avg_loss_R | -0.4431234597979843 |
| total_R | -59.76174137843545 |
| realized_drawdown_R | 62.16593497936251 |
| approx_exit_order_mae_drawdown_R | 62.359091339654086 |
| max_losing_streak | 16 |
| hold_min_median | 189.0 |
| actual_RR_below_1_share | 0.5110410094637224 |
| would_fill_under_former_c1_share | 0.4889589905362776 |
| max_entry_risk_normalized | {'net_R_mean': -0.07932981444880285, 'total': -50.29510236054101, 'entry_risk_weight_mean': 0.8314554837909656} |
| adverse_gaps | {'n': 7, 'net_R_sum': -15.838575055598108, 'net_R_min': -5.564095848324106} |
| giveback_before_target | {'n_mfe_lo_ge_0p5R_not_target': 125} |
| week_block_ci95 | [-0.1426839338848542, -0.04694081789880018] |

Chronological equity: {'planned_R': {'realized_drawdown': 62.16593497936251, 'chrono_minute_close_drawdown': 62.66980531559334, 'approx_adverse_intraminute_drawdown': 62.706309372566274, 'final': -59.76174137843542}, 'max_entry_R': {'realized_drawdown': 52.23624451876944, 'chrono_minute_close_drawdown': 52.64499551810125, 'approx_adverse_intraminute_drawdown': 52.6742918276071, 'final': -50.295102360541}}

Exposure: {'max_concurrent_positions': 2, 'max_concurrent_planned_R': 2.0, 'max_concurrent_actual_risk_planned_R': 2.202939340436986, 'max_concurrent_entry_risk_weight': 1.8962729528184878, 'note': '1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)'}

Decision categories: {'gate': 32057, 'temporary_rejection': 12230, 'lineage_closed': 5366, 'capacity_block': 786, 'filled': 634, 'submission_spacing': 120, 'cancellation': 33, 'position_block': 17}

Horizon exclusions: {'masked_session_in_horizon': 203, 'beyond_data_end': 2}

Exit reasons: {'deadline': {'n': 347, 'net_R_mean': 0.07262009402205322}, 'ema_al15_exit': {'n': 202, 'net_R_mean': -0.38541829603512145}, 'stop': {'n': 33, 'net_R_mean': -1.0510684232462122}, 'stop_gap': {'n': 7, 'net_R_mean': -2.2626535793711584}, 'target': {'n': 42, 'net_R_mean': 0.9660576906694693}, 'target_gap_capped': {'n': 3, 'net_R_mean': 0.947663936537344}}

By instrument: {'IWM': {'n': 203, 'win_rate': 0.4088669950738916, 'net_R_mean': -0.12275831575314723, 'total_R': -24.91993809788889}, 'QQQ': {'n': 218, 'win_rate': 0.41743119266055045, 'net_R_mean': -0.0827313215114852, 'total_R': -18.035428089503775}, 'SPY': {'n': 213, 'win_rate': 0.460093896713615, 'net_R_mean': -0.07890316991099898, 'total_R': -16.806375191042783}}

By direction: {'long': {'n': 394, 'win_rate': 0.48984771573604063, 'net_R_mean': -0.06609149102055106, 'total_R': -26.04004746209712}, 'short': {'n': 240, 'win_rate': 0.32916666666666666, 'net_R_mean': -0.140507057984743, 'total_R': -33.72169391633832}}

By year: {'2016': {'n': 94, 'win_rate': 0.4574468085106383, 'net_R_mean': -0.07970914371415745, 'total_R': -7.4926595091308}, '2017': {'n': 61, 'win_rate': 0.47540983606557374, 'net_R_mean': -0.06439169053373658, 'total_R': -3.927893122557932}, '2018': {'n': 111, 'win_rate': 0.4774774774774775, 'net_R_mean': -0.00011828969981200479, 'total_R': -0.013130156679132532}, '2019': {'n': 114, 'win_rate': 0.40350877192982454, 'net_R_mean': -0.06373303436596, 'total_R': -7.2655659177194405}, '2020': {'n': 127, 'win_rate': 0.4015748031496063, 'net_R_mean': -0.12683545688068948, 'total_R': -16.108103023847566}, '2021': {'n': 127, 'win_rate': 0.3937007874015748, 'net_R_mean': -0.19649125707480758, 'total_R': -24.954389648500563}}

By horizon: {'intraday': {'n': 586, 'win_rate': 0.43686006825938567, 'net_R_mean': -0.06486522966353893, 'total_R': -38.01102458283381}, 'swing': {'n': 48, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.4531399332417007, 'total_R': -21.750716795601633}}

Note: `portfolio_benchmark_management` uses the same revised entries under benchmark management; its holding periods differ, which changes later available capacity, so its fills are not identical to the structural portfolio's.

## Identical-fill management comparison (per setup book, separate from the portfolio)

### setup_intraday

{
 "overall": {
  "n": 830,
  "benchmark_net_R_mean": -0.05977672435758931,
  "structural_net_R_mean": -0.07319218844048934,
  "diff_mean": -0.01341546408290002,
  "diff_ci95_week_block": [
   -0.02869702842544847,
   0.002762083569538615
  ]
 },
 "by_instrument": {
  "IWM": {
   "n": 288,
   "benchmark_net_R_mean": -0.07911568811721131,
   "structural_net_R_mean": -0.08749156731518316,
   "diff_mean": -0.008375879197971855,
   "diff_ci95_week_block": [
    -0.02883802387771169,
    0.011607548388746808
   ]
  },
  "QQQ": {
   "n": 277,
   "benchmark_net_R_mean": -0.05904497316120019,
   "structural_net_R_mean": -0.07495442548927765,
   "diff_mean": -0.015909452328077455,
   "diff_ci95_week_block": [
    -0.04090716481806498,
    0.011548065303167116
   ]
  },
  "SPY": {
   "n": 265,
   "benchmark_net_R_mean": -0.03952417159769742,
   "structural_net_R_mean": -0.05580969493699432,
   "diff_mean": -0.016285523339296868,
   "diff_ci95_week_block": [
    -0.04750204648698142,
    0.01590932058324516
   ]
  }
 },
 "by_direction": {
  "-1": {
   "n": 313,
   "benchmark_net_R_mean": -0.1343025944933532,
   "structural_net_R_mean": -0.15971339746128285,
   "diff_mean": -0.025410802967929677,
   "diff_ci95_week_block": [
    -0.053054876442069646,
    0.0014014779361091626
   ]
  },
  "1": {
   "n": 517,
   "benchmark_net_R_mean": -0.014657580542320268,
   "structural_net_R_mean": -0.020810876209331933,
   "diff_mean": -0.006153295667011661,
   "diff_ci95_week_block": [
    -0.02668851554204981,
    0.013400318694507779
   ]
  }
 },
 "by_horizon": {
  "intraday": {
   "n": 830,
   "benchmark_net_R_mean": -0.05977672435758931,
   "structural_net_R_mean": -0.07319218844048934,
   "diff_mean": -0.01341546408290002,
   "diff_ci95_week_block": [
    -0.02869702842544847,
    0.002762083569538615
   ]
  }
 },
 "note": "paired on identical fills of one setup book; setup-book entries may overlap in time and are resampled in week blocks; bundled management differences imply no individual-rule causality"
}

### setup_swing

{
 "overall": {
  "n": 264,
  "benchmark_net_R_mean": -0.10379467323019032,
  "structural_net_R_mean": -0.08827434467793051,
  "diff_mean": 0.015520328552259828,
  "diff_ci95_week_block": [
   -0.08302276938585818,
   0.10605923989899581
  ]
 },
 "by_instrument": {
  "IWM": {
   "n": 96,
   "benchmark_net_R_mean": -0.14454240532385412,
   "structural_net_R_mean": -0.2396993237739998,
   "diff_mean": -0.09515691845014569,
   "diff_ci95_week_block": [
    -0.2350415234972453,
    0.0355200167362384
   ]
  },
  "QQQ": {
   "n": 93,
   "benchmark_net_R_mean": -0.053538930899352445,
   "structural_net_R_mean": 0.10774743203730704,
   "diff_mean": 0.1612863629366595,
   "diff_ci95_week_block": [
    -0.020689287241805517,
    0.33109609401281104
   ]
  },
  "SPY": {
   "n": 75,
   "benchmark_net_R_mean": -0.11395469664053955,
   "structural_net_R_mean": -0.13751737456185625,
   "diff_mean": -0.023562677921316694,
   "diff_ci95_week_block": [
    -0.17610403137384,
    0.13338319477405672
   ]
  }
 },
 "by_direction": {
  "-1": {
   "n": 89,
   "benchmark_net_R_mean": -0.20825337515836304,
   "structural_net_R_mean": -0.35894790393542025,
   "diff_mean": -0.1506945287770572,
   "diff_ci95_week_block": [
    -0.3424811995835371,
    0.04029563212029102
   ]
  },
  "1": {
   "n": 175,
   "benchmark_net_R_mean": -0.05066996196386248,
   "structural_net_R_mean": 0.049382494030164294,
   "diff_mean": 0.10005245599402676,
   "diff_ci95_week_block": [
    0.0016034629448258395,
    0.20051237289404777
   ]
  }
 },
 "by_horizon": {
  "swing": {
   "n": 264,
   "benchmark_net_R_mean": -0.10379467323019032,
   "structural_net_R_mean": -0.08827434467793051,
   "diff_mean": 0.015520328552259828,
   "diff_ci95_week_block": [
    -0.08302276938585818,
    0.10605923989899581
   ]
  }
 },
 "note": "paired on identical fills of one setup book; setup-book entries may overlap in time and are resampled in week blocks; bundled management differences imply no individual-rule causality"
}

## Frozen capped benchmark (verbatim, checksum verified)

source /home/user/quant-lab-2/research/asps/revised_breakout/../capped_entry/evidence/run/results.json sha256 ee0b24bf446372ec4d5388c8dbfbd2ca0f5b47a5130f427ecd7d6d951ba883e3 (verified against spec.json)
frozen capped immediate-breakout benchmark, reported verbatim: model.price_plan plan (0.25R capped entry), evaluate_exit management (3-session horizon for every trade, al15 EMA exit), planned-R units, stress costs; not recomputed. Differences from the revised accounting: the revised books use horizon-specific deadlines, structural management, flexible caps, rearming and setup/portfolio separation, so the figures are not paired
