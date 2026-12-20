# FBR feasibility result and critical review

- **Freeze:** `c483324` (`fbr_freeze.sha256`; 8 files, all checksums verified before the run).
- **Data:** SPY/QQQ development data, 2016–2021, 1-minute SIP.
- **Scope:** outcome-blind. No exit, R, P&L or forward return was computed. No reference (2022–2024) or holdout data was read. HTC-A and its paper observation are unchanged.
- **Evaluation:** not run. `fbr_eval.py evaluate` refuses to run without a passed gate.

## Verification (before the freeze)

- **Synthetic tests:** 19, covering:
  - break, trigger and stop;
  - acceptance and expiry (including the 12-bar boundary);
  - the trigger window consuming an opportunity;
  - overlapping PD/OR levels giving one opportunity, and a later distinct level giving a new one;
  - room failure keeping the stop unchanged and never bypassing an obstacle;
  - internal 15m destinations;
  - time-scaled reachability;
  - the cost-share risk floor;
  - exits (stop-first, gap-through, trade-through, target gap, time) and the three cost books;
  - the structural stop, which moves only after a confirmed swing low and a new closing high;
  - mirror symmetry;
  - the portfolio rule;
  - the data-scope guard.
- **Real-data checks:**
  - 1,157 triggers;
  - prefix invariance 1,157/1,157;
  - 0 violations of stop identity, distinct opportunities and causality.
- **Pre-freeze causality fix:** opening-range values are no longer recorded before 10:00 (spec §11.9).

## Feasibility: INFEASIBLE (per-year requirement)

| | Required | Result |
|---|---|---|
| Executable setups | ≥ 150 | **189** (bull 100, bear 89; OR 151, PD 38; SPY 93, QQQ 96) |
| Per year | ≥ 15 each | 2016: **10** · 2017: **0** · 2018: 29 · 2019: 39 · 2020: 50 · 2021: 61 |

**Funnel, by year:**

| Year | Triggers | Risk-floor fail | Room fail | Reach fail | Executable | Median ATR_d (SPY / QQQ) | Median risk |
|---|---|---|---|---|---|---|---|
| 2016 | 217 | 155 | 52 | 0 | 10 | 1.93 / 1.28 | $0.30 |
| 2017 | 185 | 172 | 13 | 0 | 0 | 1.40 / 1.17 | $0.25 |
| 2018 | 213 | 72 | 111 | 1 | 29 | 2.92 / 2.70 | $0.51 |
| 2019 | 157 | 42 | 75 | 1 | 39 | 2.86 / 2.38 | $0.49 |
| 2020 | 204 | 13 | 138 | 3 | 50 | 5.81 / 5.21 | $0.93 |
| 2021 | 181 | 1 | 117 | 2 | 61 | 4.23 / 4.79 | $0.84 |

**Other outcome-blind facts:**
- Every risk-floor failure fails the cost-share condition (stressed $0.04 ≤ 10% of risk, i.e. risk ≥ $0.40), not the 0.10 ATR_d floor.
- On room failures, the nearest obstacle was the session extreme 150 times, the prior-day midpoint 119, and other levels the rest.
- Among executable setups:
  - targets: session extreme 84, internal 15m swing 23, the rest prior-day and opening-range levels;
  - median risk 0.16 ATR_d, median room 1.91R;
  - the trigger came within one bar of the break in most cases (median 1 bar).

## Critical review

| Category | Finding |
|---|---|
| Implementation defects | None found: the tests and the real-data checks are clean. The one causality issue, a recording-only matter, was fixed before the freeze. |
| Execution limitation (binding) | The natural FBR stop, the excursion extreme plus 0.05 ATR_d, is small: a median of $0.25–0.30 in 2016–2017. The frozen cost model ($0.04 stressed round trip) then exceeds 10% of risk on nearly every trigger in low-volatility years. 2017 yields zero executable setups. This is the cause of the gate failure. |
| Strategy design | The geometry is internally consistent but restrictive. A failed break at one edge of the session usually has the session extreme or the prior-day midpoint within 1.5R (506 room failures). Where the room is there, the destination is mostly the session extreme. Nothing here is a defect, and no rule was changed after the counts. |
| Management | Not assessed (no outcomes). |
| Directional advantage | Not assessed. The gate failed before any outcome was computed, so this cycle neither confirms nor refutes the premise. |

**Conclusion.** Under the frozen rules and the frozen execution contract, FBR cannot provide consistent frequency across volatility regimes. In calm years (2016–2017) its natural risk is too small to carry realistic costs. That contradicts the objective of practical, consistent frequency that would complement HTC. The 189 total setups would concentrate any evaluation in 2018–2021 (179 of 189).

Following the protocol, the single evaluation was not run, and no rule, constant or cost assumption was changed. Relaxing the cost-share floor would weaken the execution realism that the directive retains. Running the evaluation despite the per-year failure would be an exception to the frozen gate, and only the owner can grant it.
