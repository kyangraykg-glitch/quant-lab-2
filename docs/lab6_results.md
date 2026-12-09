# Lab 6 results: price-only discovery (Phase D), exploratory

Run once on 2026-12-09 under the frozen spec (`results/lab6_spec.sha256`; rules `docs/rules_lab6.md`).
Full numbers: `results/lab6_results.json`.

- Panel: SPY and QQQ, every 15m close, 2016–2024; 91,088 rows.
- 385 replay-reserved sessions are excluded.
- Out of fold: 63,208 rows over 2019–2024 (279 calendar weeks).
- All results are exploratory: these data were examined in Labs 1–5. The legacy holdout stayed locked.

**Gate verdict: no horizon passes, so Phase S was not run. The lab stops here.**

## Incremental predictive value beyond the baseline
The baseline uses trailing returns (1, 4, 26 and 130 bars), the opening gap, volatility, time of day, the instrument and drift. The full model adds 12 price-action, structure and EMA features. ΔIC is the full model's rank correlation with forward returns minus the baseline's.

| Horizon | IC baseline | IC full | ΔIC [98.3% CI] | ΔIC > 0 by year | ΔIC SPY / QQQ | Decile spread G full / baseline (ATR15) | 2 × stress cost | Gate a / b / c |
|---|---|---|---|---|---|---|---|---|
| H1, 60 min | 0.017 | 0.026 | +0.009 [−0.003, 0.022] | 4 of 6 | +0.013 / +0.005 | 0.033 / 0.029 | 0.104 | fail / pass / fail |
| H2, session close | 0.017 | 0.020 | +0.003 [−0.018, 0.023] | 5 of 6 | +0.003 / +0.003 | 0.020 / −0.030 | 0.108 | fail / pass / fail |
| H3, 5 sessions | 0.049 | 0.053 | +0.003 [−0.015, 0.023] | 4 of 6 | +0.006 / +0.000 | 0.176 / 0.162 | 0.108 | fail / pass / fail |

The 12 features add at most 0.009 to the rank correlation. That explains about 0.01% of the variance in forward returns. Every interval includes zero, and the added spread (at most 0.014 ATR15) is under a seventh of the cost threshold (about 0.10 ATR15).

**Per feature** (baseline plus one feature; 36 estimates, 95% intervals): 3 of 36 exclude zero, about what chance alone gives (1.8 expected).
- EMA separation at H2: +0.005 [0.000, 0.010].
- Level tests at H3: −0.002, wrong sign.
- EMA slope change at H3: −0.001, wrong sign.

No feature stands out at any horizon.

**Long and short sides** (full model, 95% CI, ATR15):
- H1: long decile +0.057 [0.004, 0.110] above the average, short decile +0.008 [−0.036, 0.055]. The long side is below 2× cost and is mostly the baseline's.
- H2: both sides include zero.
- H3: long −1.10 [−3.32, 1.09], short +1.46 [−0.19, 2.94]. The intervals are wide.

**One-bar execution delay:** ΔIC is unchanged (H1 +0.0096 [−0.000, 0.020]; H2 +0.003; H3 +0.003). The small signal that exists does not decay with a delay, but it is too small to matter.

## Notes
- **Transaction-cost sensitivity:** not applicable, because no strategy qualified. At these horizons a stress round trip is about 0.05 ATR15. The incremental decile spreads are 0.004–0.050 ATR15, below one round trip at H1 and H3.
- **What predictive structure there is sits in the baseline, not the features.** At 5 sessions the baseline alone reaches an IC of 0.049 and a decile spread of 0.16 ATR15. This was not a preregistered hypothesis, is not tested for execution, and its spread comes from the short side with wide intervals. It is recorded, not promoted.

## Decision
- **Discovery gate:** failed on every horizon. Phase S was not run, and no candidate was frozen.
- **Candidate for validation:** none.
- **Further price-only research on SPY/QQQ:** not justified. Six labs, about 560 preregistered tests and this discovery panel all point the same way:
  - Price action, levels, structure and EMA features carry, at most, information well below transaction costs.
  - That information adds nothing beyond trailing returns, volatility and time of day.
