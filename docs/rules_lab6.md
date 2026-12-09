# Lab 6 rules: price-only discovery and minimal strategy (exploratory)

Approved by the owner 2026-12-09. Final focused price-only cycle on SPY/QQQ 2016–2024. All results
are exploratory (the data were examined in Labs 1–5); a candidate needs fresh-data validation. The
legacy holdout stays locked. Parameters: `config/lab6.yaml`. Frozen by `results/lab6_spec.sha256`
before any outcome is computed; Phase D runs once, Phase S runs once and only if the gate passes.

## 1. Panel
Every 15m close t (bar j) of SPY and QQQ except the last bar of a session; decisions in Lab 5's
replay-reserved sessions are dropped. Rows with any undefined feature (warm-up) are dropped.
A = ATR15 (Wilder 14) at bar j. Features use bars ≤ j only (truncation test in tests/).

**Baseline (B):** returns (C_j − C_{j−k})/A for k = 1, 4, 26, 130; the session's opening gap /A;
A/C in bp; percentile of A among the previous 60 sessions' bars; time-of-day bucket (7 buckets, 6
dummies); QQQ dummy; intercept (drift).

**Full (F) = B + 12 features:**
1. disp: signed body of the largest-body bar among the last 4, /A.
2. eff8: (C_j − C_{j−8}) / Σ|ΔC| over the last 8 bars.
3. sqz: compression then expansion: body_j/A if the 8-bar range before j (/A_{j−1}) is at or below
   its trailing 60-session 25th percentile and range_j ≥ 1.5 × mean range of the previous 20 bars; else 0.
4. cdepth: over the last 26 bars, leg = +1 if the high came after the low, else −1; depth = retracement
   from the leg extreme as a fraction of the 26-bar range; cdepth = leg × depth.
5. cdur: leg × (bars since the leg extreme)/26.
6. int_brk: direction × exp(−age/8) of the latest S2 internal (15m) BRK/BOS/CHoCH, age ≤ 26 bars, else 0.
7. ext_brk: the same for S2 major (1h) structure events.
8. fbr: failed break and reclaim at PDH/PDL/PWH/PWL in the current session: +1 if a close in the
   previous 8 bars was below a level by ≥ 0.15A and C_j is above it; −1 for the mirror; summed, clipped to ±1.
9. ltests: side of the nearest reference level × min(n, 4)/4, n = bars this session whose range came
   within 0.25A of it; 0 if the level is more than 2A away.
10. esep: (EMA5 − EMA20)/A on 15m (Lab 5 EMA code, session restarts).
11. eslope: esep_j − esep_{j−4}.
12. align1h: loose 1h EMA alignment (+1/−1/0) of the last closed 1h bar; 0 in warm-up or exclusion.

## 2. Labels
Entry = open of the first 1m bar starting at or after t (same session). Exits: H1 the close of bar
j+4, cut at the session's last bar; H2 the session's last 1m close; H3 the last 1m close of the 5th
later session (gaps included). y_h = (exit − entry)/A, long sign. Delayed labels: entry one 15m bar
later (same session), H1 exit shifted one bar, H2/H3 exits unchanged. Stress cost c = 0.04/A, base
0.02/A, per round trip.

## 3. Models (walk-forward, training-fold only)
Test years 2019–2024, expanding training window of earlier years; training rows whose label ends at
or after the first test observation are purged. Within each fold: features winsorised at the
training 0.5/99.5 percentiles, labels at 1/99 for fitting only, standardised, ridge with λ = n ×
{1e-4, 1e-3, 1e-2, 1e-1} chosen by 3-fold CV over training years. Deciles: the training fold's
in-sample prediction 90th and 10th percentiles. Pooled over instruments. Fits: B and F per horizon
(3 pooled discovery models) and B + each single feature (36 descriptive estimates).

## 4. Discovery metric and gate (per horizon, no change after results)
IC(M) = Pearson correlation of within-test-year percentile ranks of the out-of-fold prediction and
y, pooled over 2019–2024 and both instruments. ΔIC = IC(F) − IC(B). Interval: percentile bootstrap
of ΔIC resampling calendar-week blocks (H1, H2: 1 week; H3: 4 weeks; SPY and QQQ share blocks),
2000 reps, level 1 − 0.05/3. Decile spread G(M) = ½(mean y of long set − mean y of short set);
long set pred ≥ fold 90th percentile, short set ≤ 10th. c̄ = mean stress c over F's long and short sets.

A horizon passes if all hold: (a) the ΔIC interval's lower end > 0; (b) ΔIC > 0 in ≥ 4 of 6 test
years and in SPY and in QQQ separately; (c) G(F) − G(B) ≥ 2c̄ and G(F) ≥ 2c̄. No horizon passes →
stop. Descriptive (not gating): per-feature ΔIC with 95% intervals; long side (long-set mean − all)
and short side (all − short-set mean); ΔIC and G on the delayed labels; ΔIC by year and instrument.

## 5. Phase S (only if a horizon passes; selection-biased same-data result)
Horizon h* = the passing horizon with the largest ΔIC lower bound. Signals from h*'s walk-forward F
model with its fold cutoffs: long if pred ≥ 90th, short if ≤ 10th. Entry at the label entry price.
One open position per instrument (signals while open are ignored); SPY and QQQ independent. Risk
unit 1R = A per share. V1: stop 1A, target 1.5A from the fill, exit at h*'s horizon close if
unresolved; a bar opening beyond the stop or target exits at that open; stop and target in one bar
= stop. V2: exit at h*'s horizon close. Costs subtracted once per trade. Equity ordered by exit time.
Comparisons with the same exits, costs and concurrency: 200 random-entry runs drawn within
(instrument, year, time bucket, direction) with the strategy's raw signal counts; the baseline B
model with its own cutoffs.

**Freeze criteria (stress costs, long and short combined; each reported separately):** net
expectancy > 0; profit factor ≥ 1.2; net R > 0 in ≥ 4 of 6 years and in SPY and in QQQ; net
expectancy above the 95th percentile of the random runs; max drawdown ≤ 15R; ≥ 300 trades and ≥ 100
distinct calendar weeks with an entry (the effective-sample floor). 50 trades a year is preferred,
reported. If both variants pass, the one with the higher stress expectancy is frozen
(`results/lab6_candidate.json`) and the lab stops before validation. Otherwise stop.
