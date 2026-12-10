### counts

```
label         accepted  chop  rejected
symbol side                           
IWM    long       1498   159      1014
       short      1685    98       871
QQQ    long       1244   140       860
       short      1470   108       759
SPY    long       1326   160       831
       short      1617    80       715
```

### label_share_by_year

```
label        accepted  chop  rejected
symbol year                          
IWM    2016     0.620 0.053     0.327
       2017     0.542 0.046     0.412
       2018     0.600 0.041     0.359
       2019     0.587 0.045     0.367
       2020     0.610 0.063     0.327
       2021     0.622 0.043     0.335
QQQ    2016     0.556 0.068     0.376
       2017     0.588 0.052     0.360
       2018     0.611 0.043     0.346
       2019     0.605 0.036     0.359
       2020     0.619 0.059     0.322
       2021     0.586 0.064     0.350
SPY    2016     0.617 0.048     0.335
       2017     0.630 0.050     0.320
       2018     0.603 0.058     0.340
       2019     0.623 0.050     0.327
       2020     0.634 0.043     0.324
       2021     0.628 0.057     0.315
```

### label_share_by_context

```
                  accepted  chop  rejected     n
side  ctx_router                                
long  range          0.576 0.057     0.367   891
      transition     0.550 0.069     0.381  3551
      trend          0.574 0.058     0.368  2790
short range          0.654 0.036     0.311   924
      transition     0.640 0.040     0.320  3652
      trend          0.648 0.038     0.314  2827
```

### numeric_by_label

```
                                                 known  rejected_median  accepted_median  chop_median rejected_IQR accepted_IQR  AUC_rej_vs_acc  AUC_long  AUC_short
feature                                                                                                                                                             
area_width_atr               at k (close of entry bar)            0.000            0.000        0.000   0.00..0.15   0.00..0.10           0.544     0.546      0.542
area_strength                at k (close of entry bar)            3.000            3.000        3.000   2.00..4.00   2.00..3.00           0.516     0.521      0.512
area_age_oldest_sessions     at k (close of entry bar)           18.000           17.000       18.000  7.00..31.00  6.00..31.00           0.513     0.511      0.513
area_age_newest_sessions     at k (close of entry bar)            9.000            9.000       10.000  3.00..23.00  3.00..24.00           0.495     0.493      0.495
n_areas_entered              at k (close of entry bar)            1.000            1.000        1.000   1.00..1.00   1.00..1.00           0.447     0.440      0.451
dist_protected_1h_swing_atr  at k (close of entry bar)            3.702            2.572        2.900   0.55..6.69  -0.29..5.46           0.573     0.554      0.585
ema15_e20_slope_atr_per_bar  at k (close of entry bar)           -0.019           -0.048       -0.043  -0.12..0.09  -0.14..0.06           0.548     0.529      0.572
approach_speed_atr_per_bar   at k (close of entry bar)            0.133            0.294        0.273  -0.09..0.36   0.08..0.54           0.364     0.380      0.342
bars_since_away              at k (close of entry bar)            1.000            1.000        1.000   1.00..2.00   1.00..2.00           0.465     0.462      0.473
prior_touches_30s            at k (close of entry bar)            2.000            2.000        2.000   1.00..5.00   1.00..5.00           0.502     0.502      0.501
close_loc_entry_bar          at k (close of entry bar)            0.522            0.183        0.167   0.27..0.79   0.07..0.39           0.762     0.759      0.763
depth_into_area_atr                    after phase end            0.000            0.000        0.000   0.00..0.08   0.00..0.09           0.511     0.517      0.506
depth_beyond_area_atr                  after phase end            0.098            0.762        0.443   0.00..0.25   0.32..1.43           0.164     0.155      0.168
close_loc_phase_mean                   after phase end            0.542            0.369        0.499   0.33..0.79   0.22..0.51           0.679     0.672      0.683
bars_closing_inside                    after phase end            0.000            0.000        0.000   0.00..0.00   0.00..0.00           0.497     0.502      0.493
phase_bars                             after phase end            1.000            2.000        2.000   1.00..1.00   2.00..2.00           0.151     0.147      0.154
```

### categorical_by_label

```
label                                   n  rejected_share  accepted_share
side=long                            7232           0.374           0.562
side=short                           7403           0.317           0.645
symbol=IWM                           5325           0.354           0.598
symbol=QQQ                           4581           0.353           0.592
symbol=SPY                           4729           0.327           0.622
ctx_router=range                     1815           0.338           0.615
ctx_router=transition                7203           0.350           0.596
ctx_router=trend                     5617           0.341           0.611
ctx_4h=bearish                       4124           0.327           0.617
ctx_4h=bullish                       4761           0.351           0.602
ctx_4h=neutral                       5750           0.353           0.597
ctx_1h=bearish                       4693           0.326           0.618
ctx_1h=bullish                       4542           0.367           0.588
ctx_1h=neutral                       5400           0.343           0.605
ctx_1h_with_side=False               9894           0.346           0.603
ctx_1h_with_side=True                4741           0.344           0.606
ctx_1h_against_side=False           10141           0.343           0.606
ctx_1h_against_side=True             4494           0.349           0.600
ctx_4h_with_side=False              10088           0.349           0.600
ctx_4h_with_side=True                4547           0.336           0.613
ctx_4h_against_side=False           10297           0.345           0.604
ctx_4h_against_side=True             4338           0.344           0.604
ema15_alignment=against              7841           0.308           0.640
ema15_alignment=mixed                2503           0.340           0.604
ema15_alignment=with                 4291           0.416           0.539
ema5m_alignment=against              9877           0.299           0.647
ema5m_alignment=mixed                2422           0.371           0.582
ema5m_alignment=with                 2336           0.514           0.443
area_kinds=PD+PW                      327           0.339           0.599
area_kinds=PW                         568           0.347           0.593
area_kinds=swing_1h                  1439           0.391           0.562
area_kinds=swing_1h+PD               1989           0.348           0.597
area_kinds=swing_1h+PD+PW             230           0.352           0.604
area_kinds=swing_1h+PW                979           0.329           0.627
area_kinds=swing_1h+swing_4h         4747           0.340           0.609
area_kinds=swing_1h+swing_4h+PD       527           0.383           0.575
area_kinds=swing_1h+swing_4h+PD+PW    120           0.400           0.542
area_kinds=swing_1h+swing_4h+PW       942           0.339           0.614
area_kinds=swing_4h                  2597           0.320           0.626
area_kinds=swing_4h+PD                136           0.397           0.581
area_kinds=swing_4h+PD+PW              10           0.500           0.500
area_kinds=swing_4h+PW                 24           0.458           0.458
```

### triggers

```
                                       n  fired_share  min_from_touch_med  min_from_extreme_med  dist_from_extreme_atr_med  dist_beyond_near_edge_atr_med  dist_next_opp_area_atr_med  mfe_same_sess_med  mae_same_sess_med  mfe_2s_med  mae_2s_med  P_fav_1atr  P_adverse_1atr_first  P_extreme_broken_before_fav_1atr
trigger                  label                                                                                                                                                                                                                                                                                         
T0_touch_close           all       14635        1.000               0.000                 0.000                      0.305                         -0.024                       0.688              1.267              1.315       2.824       2.829       0.788                 0.509                             0.730
                         rejected   5050        1.000               0.000                 0.000                      0.561                          0.351                       1.536              1.667              0.920       3.314       2.421       0.875                 0.332                             0.486
                         accepted   8840        1.000               0.000                 0.000                      0.213                         -0.230                       0.462              0.931              1.648       2.278       3.329       0.719                 0.644                             0.881
                         chop        745        1.000               0.000                 0.000                      0.195                         -0.143                       0.300              2.847              0.324       6.114       0.405       1.000                 0.108                             0.594
T1_close_above_prior_bar all       14635        0.502              30.000                15.000                      1.407                          0.888                       1.290              1.230              1.237       2.928       2.795       0.787                 0.501                             0.414
                         rejected   5050        1.000              30.000                15.000                      1.428                          1.003                       1.278              1.291              1.189       2.968       2.767       0.801                 0.483                             0.388
                         accepted   8840        0.177              30.000                15.000                      1.257                          0.586                       1.358              0.743              1.763       1.714       4.134       0.645                 0.688                             0.645
                         chop        745        0.999              45.000                15.000                      1.600                          0.897                       1.327              2.209              0.673       4.941       0.875       0.988                 0.227                             0.105
T2_5m_structure_shift    all       14635        0.458              60.000                35.000                      1.762                          1.192                       1.342              1.138              1.236       2.844       2.788       0.791                 0.507                             0.398
                         rejected   5050        0.962              75.000                35.000                      1.803                          1.235                       1.315              1.202              1.168       2.903       2.748       0.805                 0.477                             0.361
                         accepted   8840        0.126              35.000                20.000                      1.335                          0.880                       1.361              0.590              1.964       1.490       4.509       0.608                 0.768                             0.745
                         chop        745        0.980              80.000                55.000                      2.218                          1.492                       1.430              1.856              0.760       4.598       1.144       0.979                 0.304                             0.118
T3_15m_structure_shift   all       14635        0.358             165.000                75.000                      2.701                          1.868                       1.285              1.342              1.224       2.884       2.801       0.811                 0.465                             0.298
                         rejected   5050        0.781             210.000                75.000                      2.747                          1.884                       1.317              1.349              1.209       2.906       2.808       0.811                 0.462                             0.275
                         accepted   8840        0.068              45.000                30.000                      1.811                          1.194                       0.963              0.824              1.937       1.529       4.711       0.651                 0.676                             0.716
                         chop        745        0.929            1065.000               165.000                      3.255                          2.435                       1.440              1.907              0.811       4.163       1.341       0.948                 0.301                             0.068
```

### triggers_by_symbol_year

```
                        n  rejected_share  fired  P_fav_1atr  P_adverse_1atr_first
trigger symbol year                                                               
T1      IWM    2016   786           0.327    395       0.813                 0.478
T3      IWM    2016   786           0.327    287       0.854                 0.422
T1      IWM    2017   878           0.412    479       0.789                 0.530
T3      IWM    2017   878           0.412    345       0.820                 0.472
T1      IWM    2018   783           0.359    384       0.799                 0.456
T3      IWM    2018   783           0.359    298       0.879                 0.436
T1      IWM    2019   858           0.367    434       0.760                 0.486
T3      IWM    2019   858           0.367    316       0.744                 0.491
T1      IWM    2020   893           0.327    460       0.802                 0.515
T3      IWM    2020   893           0.327    321       0.779                 0.498
T1      IWM    2021  1127           0.335    549       0.797                 0.502
T3      IWM    2021  1127           0.335    386       0.844                 0.432
T1      QQQ    2016   946           0.376    512       0.807                 0.477
T3      QQQ    2016   946           0.376    364       0.863                 0.445
T1      QQQ    2017   619           0.360    317       0.779                 0.451
T3      QQQ    2017   619           0.360    221       0.774                 0.525
T1      QQQ    2018   789           0.346    399       0.757                 0.546
T3      QQQ    2018   789           0.346    289       0.796                 0.467
T1      QQQ    2019   744           0.359    372       0.788                 0.511
T3      QQQ    2019   744           0.359    256       0.840                 0.457
T1      QQQ    2020   683           0.322    341       0.798                 0.510
T3      QQQ    2020   683           0.322    247       0.777                 0.453
T1      QQQ    2021   800           0.350    400       0.779                 0.521
T3      QQQ    2021   800           0.350    296       0.775                 0.447
T1      SPY    2016   946           0.335    461       0.813                 0.477
T3      SPY    2016   946           0.335    350       0.851                 0.420
T1      SPY    2017   635           0.320    308       0.786                 0.523
T3      SPY    2017   635           0.320    196       0.796                 0.490
T1      SPY    2018   745           0.340    374       0.709                 0.543
T3      SPY    2018   745           0.340    263       0.760                 0.544
T1      SPY    2019   786           0.327    381       0.814                 0.467
T3      SPY    2019   786           0.327    264       0.780                 0.504
T1      SPY    2020   816           0.324    405       0.768                 0.511
T3      SPY    2020   816           0.324    270       0.763                 0.541
T1      SPY    2021   801           0.315    383       0.786                 0.507
T3      SPY    2021   801           0.315    264       0.852                 0.379
```

### geometry_invalidation_targets

```
                     n trigger_to_extreme_atr (natural invalidation) p25/50/75 trigger_to_nearest_15m_swing_atr next_opposing_area_atr mfe_before_extreme_break_atr mfe_same_session_atr mfe_2_sessions_atr
set      trigger                                                                                                                                                                                           
all      T1       7354                                          1.03/1.41/1.94                   0.02/0.07/0.21         0.54/1.29/2.79               0.44/1.43/4.02       0.55/1.23/2.37     1.22/2.93/5.11
         T3       5233                                          1.76/2.70/3.94                   0.02/0.07/0.24         0.54/1.29/2.70               0.69/2.12/4.64       0.60/1.34/2.52     1.33/2.88/5.30
rejected T1       5048                                          1.06/1.43/1.95                   0.02/0.07/0.22         0.53/1.28/2.73               0.53/1.57/4.24       0.60/1.29/2.41     1.29/2.97/5.21
         T3       3942                                          1.80/2.75/3.98                   0.02/0.07/0.25         0.58/1.32/2.69               0.78/2.20/4.75       0.62/1.35/2.51     1.35/2.91/5.31
```

### label_separators_vs_excursions

```
                                                n  rejected_share  T0_P_adverse_1atr_first  T0_mfe_2s_med  T0_mae_2s_med  T1_fired_share  T1_P_adverse_1atr_first  T1_P_extreme_broken_first  T3_fired_share  T3_P_adverse_1atr_first  T3_P_extreme_broken_first
close_loc_bin=(-0.01, 0.25]              6942.000           0.163                    0.507          2.799          2.799           0.344                    0.504                      0.424           0.243                    0.472                      0.337
close_loc_bin=(0.25, 0.5]                3426.000           0.381                    0.517          2.825          2.913           0.530                    0.483                      0.412           0.373                    0.476                      0.307
close_loc_bin=(0.5, 0.75]                2209.000           0.522                    0.506          2.822          2.899           0.668                    0.513                      0.422           0.476                    0.457                      0.276
close_loc_bin=(0.75, 1.01]               2058.000           0.709                    0.509          2.916          2.739           0.814                    0.504                      0.396           0.593                    0.452                      0.252
approach_speed_quartile=(-1.613, 0.0123] 3659.000           0.491                    0.488          2.913          2.727           0.626                    0.504                      0.421           0.556                    0.465                      0.388
approach_speed_quartile=(0.0123, 0.241]  3659.000           0.369                    0.509          2.746          2.788           0.526                    0.485                      0.425           0.384                    0.467                      0.274
approach_speed_quartile=(0.241, 0.479]   3658.000           0.301                    0.500          2.876          2.859           0.478                    0.507                      0.420           0.296                    0.458                      0.219
approach_speed_quartile=(0.479, 1.913]   3659.000           0.219                    0.539          2.759          2.974           0.380                    0.509                      0.381           0.193                    0.475                      0.206
ema5m_alignment=against                  9877.000           0.299                    0.514          2.824          2.860           0.462                    0.496                      0.405           0.286                    0.458                      0.228
ema5m_alignment=mixed                    2422.000           0.371                    0.502          2.693          2.810           0.535                    0.515                      0.434           0.391                    0.470                      0.283
ema5m_alignment=with                     2336.000           0.514                    0.495          2.906          2.765           0.639                    0.502                      0.427           0.626                    0.476                      0.441
ema15_alignment=against                  7841.000           0.308                    0.513          2.858          2.824           0.469                    0.496                      0.408           0.293                    0.459                      0.227
ema15_alignment=mixed                    2503.000           0.340                    0.511          2.831          2.853           0.502                    0.498                      0.414           0.356                    0.444                      0.278
ema15_alignment=with                     4291.000           0.416                    0.501          2.779          2.829           0.564                    0.509                      0.425           0.477                    0.482                      0.386
area_has_width=False                     8802.000           0.318                    0.502          2.890          2.877           0.478                    0.493                      0.404           0.339                    0.464                      0.293
area_has_width=True                      5833.000           0.386                    0.520          2.738          2.779           0.540                    0.511                      0.428           0.385                    0.467                      0.305
side=long                                7232.000           0.374                    0.500          3.131          2.695           0.540                    0.483                      0.378           0.394                    0.447                      0.264
side=short                               7403.000           0.317                    0.518          2.475          2.963           0.466                    0.520                      0.455           0.322                    0.488                      0.339
```

### T3_by_side_and_context

```
                                    n  T3_fired_share  T3_P_adverse_1atr_first  T3_P_extreme_broken_first
side                                                                                                     
long  ctx_router=range        891.000           0.382                    0.474                      0.279
      ctx_router=transition  3551.000           0.407                    0.456                      0.268
      ctx_router=trend       2790.000           0.380                    0.425                      0.253
short ctx_router=range        924.000           0.334                    0.544                      0.417
      ctx_router=transition  3652.000           0.323                    0.497                      0.339
      ctx_router=trend       2827.000           0.317                    0.456                      0.312
long  ctx_4h_with_side=False 4821.000           0.393                    0.438                      0.252
      ctx_4h_with_side=True  2411.000           0.395                    0.464                      0.286
short ctx_4h_with_side=False 5267.000           0.331                    0.493                      0.345
      ctx_4h_with_side=True  2136.000           0.302                    0.475                      0.322
long  ctx_1h_with_side=False 4915.000           0.397                    0.450                      0.272
      ctx_1h_with_side=True  2317.000           0.386                    0.439                      0.246
short ctx_1h_with_side=False 4979.000           0.334                    0.498                      0.351
      ctx_1h_with_side=True  2424.000           0.300                    0.464                      0.311
```

### long_trend_T3_by_year_symbol

```
                 n  T3_fired_share  T3_P_adverse_1atr_first  T3_P_extreme_broken_first
year=2016  429.000           0.371                    0.358                      0.189
year=2017  373.000           0.402                    0.507                      0.240
year=2018  429.000           0.368                    0.418                      0.278
year=2019  459.000           0.392                    0.500                      0.256
year=2020  570.000           0.365                    0.447                      0.308
year=2021  530.000           0.389                    0.335                      0.233
symbol=IWM 991.000           0.392                    0.384                      0.242
symbol=QQQ 949.000           0.390                    0.454                      0.243
symbol=SPY 850.000           0.356                    0.442                      0.277
```

### extreme_beyond_far_edge

```
      rejected  accepted  chop
0.25     0.000     0.318 0.224
0.50     0.098     0.762 0.443
0.75     0.253     1.431 0.705
0.90     0.499     2.472 1.096
```
