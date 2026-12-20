# Consolidated evaluation of six frozen candidates, 2016 to 2026-12-18

Owner directive of 2026-12-20. One run, `run_all.py`. Results are in `evidence/results.json` and the trade ledgers in `evidence/trades_*`.

The rules were fixed before any new outcome was computed: protocol `cc43e26`, addendum and code freeze `228a58f` (`consolidated_freeze.sha256`). The data release is allocation amendment 3 (`053fb17`), for SPY/QQQ 2025-01-02..2026-12-18. No strategy rule, parameter or threshold was changed, and no sweep was run. HTC-A's paper-observation protocol (amendment 2) is unchanged. Sessions after 2026-12-18 remain prospective validation.

## 1. Outcome in brief

**All six candidates classify REMAIN_CLOSED under the frozen rules. None qualifies for finalization or for "meaningful potential".**

- **HTC-A and HTC-B.** Both meet every 2016–present objective except HTC-B's win rate. They fail only the 2025–2026 clause of the frozen rule: 9 trades with negative expectancy. Section 6 explains why 9 trades contradict them only weakly, and that these two remain the strongest candidates by a wide margin.
- **V3_D, V3_E, B1 R3 and B1 T.** Each fails several objectives over 2016–present, and each is negative in 2025–2026. For V3, correcting the known execution defects removes the development-period edge entirely.

Frozen ranking (reliability, profitability, contemporary relevance, usability):

1. HTC-B
2. HTC-A
3. V3_E
4. B1 T
5. B1 R3
6. V3_D

B1 T and B1 R3 tie on overall mean rank (4.5); B1 T is placed fourth on the reliability tie-break.

## 2. Pre-evaluation defect audit and identity checks (all passed)

| Candidate | Known defect | Treatment | Identity evidence (`evidence/verify/`) |
|---|---|---|---|
| V3_D, V3_E | Zero-latency fill at the decision-minute open with no slippage; favourable gap fills above the target credited at the open; no exit slippage; family-B terminal-bar entry | The historical engine is kept as the preserved benchmark. A corrected execution layer (`v3x.py`, engine hooks only) is applied, and V3 is classified on it | v3x with historical parameters reproduces the original engine trade for trade: P1 V3_D 564 trades / portfolio 491, V3_E 422; P2 V3_D 301 / portfolio 271 (frozen keys equal) |
| B1 R3, B1 T | None (already on the corrected contract: 1-min latency, IOC limit, capped gap fills, slippage) | Unchanged | P1 and P2 setup and portfolio ledgers equal the committed ledgers (R3 153/146 and 77/76; T 42/39 and 16/16). All runner-integrity checks true |
| HTC-A, HTC-B | No previously identified defect. Entry at the 30m bar open + 0.02 (zero latency at the bar open) | Frozen. A 1-minute latency sensitivity is reported but not used for classification | P1 A and B and P2 A equal the committed htc2 ledgers (44/41, 44/41, 22/22) |

Other checks:

- Look-ahead: the B1 and HTC causality suites ran in earlier stages. The V3 corrected plan uses only the decision close.
- Accounting: R is on planned risk; costs are base 0.02 and stressed 0.04 per share round trip, as frozen.
- 2025–2026 data: 493/493 sessions, 0 missing or duplicate minutes, no splits. Replay-reserved sessions excluded, by script and counts only (P2 125, P3 5).

Synthetic tests (`test_v3x.py`, 6 tests) cover the corrected fill, cap, trade-through, stop-first, time-exit and terminal-cut semantics.

## 3. Primary book (portfolio, executable), stressed costs

V3 figures use corrected execution.

| | Period | n | Win | Exp gross / base / **stressed** | PF str (base) | Net R | Max DD R | Avg win / loss | Trades/yr |
|---|---|---|---|---|---|---|---|---|---|
| **HTC-A** | 2016–21 | 41 | 51.2% | 0.670 / 0.661 / **0.652** | 2.25 (2.28) | +26.7 | 6.1 | +2.29 / −1.07 | 6.8 |
| | 2022–24 | 22 | 50.0% | 0.886 / 0.880 / **0.875** | 2.72 | +19.3 | 2.0 | +2.77 / −1.02 | 7.3 |
| | 2025–26 | 9 | 44.4% | −0.052 / −0.057 / **−0.061** | 0.91 | −0.6 | 3.8 | +1.33 / −1.18 | 4.6 |
| | 2022–now | 31 | 48.4% | **0.603** | 2.10 | +18.7 | 4.9 | | 6.2 |
| | 2016–now | 72 | 50.0% | 0.645 / 0.638 / **0.631** | 2.18 (2.20) | +45.4 | 7.7 | +2.33 / −1.07 | 6.6 |
| **HTC-B** | 2016–21 | 41 | 46.3% | **0.814** | 2.46 | +33.4 | 6.5 | +2.96 / −1.04 | 6.8 |
| | 2022–24 | 22 | 45.5% | **1.429** | 3.65 | +31.4 | 3.0 | +4.33 / −0.99 | 7.3 |
| | 2025–26 | 9 | 33.3% | **−0.163** | 0.79 | −1.5 | 3.8 | +1.81 / −1.15 | 4.6 |
| | 2022–now | 31 | 41.9% | **0.967** | 2.60 | +30.0 | 4.9 | | 6.2 |
| | 2016–now | 72 | 44.4% | 0.895 / 0.887 / **0.880** | 2.52 (2.54) | +63.4 | 8.2 | +3.28 / −1.04 | 6.6 |
| **V3_D** (corr.) | 2016–21 | 473 | 52.6% | −0.001 / −0.039 / **−0.077** | 0.86 | −36.6 | 54.6 | +0.91 / −1.17 | 78.9 |
| | 2022–24 | 265 | 61.5% | **0.170** | 1.43 | +45.1 | 8.4 | | 88.4 |
| | 2025–26 | 183 | 47.5% | **−0.164** | 0.73 | −30.0 | 34.1 | | 93.4 |
| | 2022–now | 448 | 55.8% | **0.034** | 1.07 | +15.2 | 34.1 | | 90.3 |
| | 2016–now | 921 | 54.2% | 0.032 / 0.005 / **−0.023** | 0.96 | −21.5 | 54.6 | +0.92 / −1.14 | 84.0 |
| **V3_E** (corr.) | 2016–21 | 368 | 53.3% | **−0.049** | 0.91 | −17.9 | 38.5 | | 61.3 |
| | 2022–24 | 221 | 62.0% | **0.170** | 1.42 | +37.6 | 6.6 | | 73.7 |
| | 2025–26 | 148 | 49.3% | **−0.135** | 0.77 | −19.9 | 23.3 | | 75.5 |
| | 2022–now | 369 | 56.9% | **0.048** | 1.10 | +17.7 | 23.3 | | 74.4 |
| | 2016–now | 737 | 55.1% | 0.054 / 0.027 / **−0.000** | 1.00 | −0.2 | 38.5 | +0.93 / −1.14 | 67.2 |
| **B1 R3** | 2016–21 | 146 | 57.5% | **0.110** | 1.22 | +16.1 | 18.6 | | 24.3 |
| | 2022–24 | 76 | 56.6% | **0.120** | 1.25 | +9.1 | 6.5 | | 25.4 |
| | 2025–26 | 50 | 44.0% | **−0.136** | 0.79 | −6.8 | 10.0 | | 25.5 |
| | 2022–now | 126 | 51.6% | **0.018** | 1.03 | +2.3 | 11.4 | | 25.4 |
| | 2016–now | 272 | 54.8% | 0.114 / 0.091 / **0.068** | 1.13 | +18.4 | 18.6 | +1.08 / −1.16 | 24.8 |
| **B1 T** | 2016–21 | 39 | 69.2% | **0.455** | 2.29 | +17.8 | 3.6 | | 6.5 |
| | 2022–24 | 16 | 68.8% | **0.241** | 1.53 | +3.9 | 2.5 | | 5.3 |
| | 2025–26 | 11 | 27.3% | **−0.342** | 0.54 | −3.8 | 3.8 | | 5.6 |
| | 2022–now | 27 | 51.9% | **0.004** | 1.01 | +0.1 | 5.7 | | 5.4 |
| | 2016–now | 66 | 62.1% | 0.321 / 0.296 / **0.271** | 1.61 | +17.9 | 5.7 | +1.15 / −1.17 | 6.0 |

The setup books (every qualifying setup, no caps) tell the same story, as the setup-book table in `results.json` shows. For example, at 2016–now stressed costs:

- HTC-A: 75 setups, +0.645R, PF 2.23.
- HTC-B: 75 setups, +0.893R, PF 2.57.
- V3_D corrected: 1,042 setups, −0.017R.
- V3_E corrected: 812 setups, +0.006R.
- B1 R3: 281 setups, +0.062R.
- B1 T: 69 setups, +0.242R.

### 3.1 Objectives at 2016–present (primary book)

| | O1 win ≥ 50% (pref. 65–75%) | O2 str. exp ≥ +0.30R | O3 PF ≥ 1.75 (pref. 2.0) | O4 DD ≤ 15R | O5 ≥ 2/3 years +, both instruments ≥ 0 | O6 ≥ 6/yr |
|---|---|---|---|---|---|---|
| HTC-A | ✔ 50.0% (not preferred) | ✔ 0.631 | ✔ 2.18 (preferred ✔) | ✔ 7.7 | ✔ 8/11, SPY +11.7, QQQ +33.7 | ✔ 6.6 |
| HTC-B | ✘ 44.4% | ✔ 0.880 | ✔ 2.52 (preferred ✔) | ✔ 8.2 | ✔ 8/11 | ✔ 6.6 |
| V3_D corr. | ✔ 54.2% | ✘ −0.023 | ✘ 0.96 | ✘ 54.6 | ✘ 6/11, both instruments < 0 | ✔ 84 |
| V3_E corr. | ✔ 55.1% | ✘ −0.000 | ✘ 1.00 | ✘ 38.5 | ✘ 6/11, QQQ −12.9 | ✔ 67 |
| B1 R3 | ✔ 54.8% | ✘ 0.068 | ✘ 1.13 | ✘ 18.6 | ✘ 7/11 | ✔ 24.8 |
| B1 T | ✔ 62.1% | ✘ 0.271 | ✘ 1.61 | ✔ 5.7 | ✔ 8/11, SPY +9.9, QQQ +8.0 | ✔ 6.0 |

No candidate reaches the preferred 65–75% win rate over 2016–present. B1 T reached it in 2016–2024 (69%) but fell to 27% in 2025–2026.

### 3.2 Robustness and concentration (2016–present, primary book)

| | Ex top 1 / 3 / 5 (net R) | Top-5 share of net | Bootstrap q05 / q10 (exp) | Longest underwater (days) | Underwater at 2026-12-18 since | Cost/trade (R), cost share of gross |
|---|---|---|---|---|---|---|
| HTC-A | +39.9 / +30.3 / +21.6 | 52% | +0.248 / +0.329 | 843 | 2024-07-10 | 0.015, 2.3% |
| HTC-B | +55.7 / +42.3 / +30.6 | 52% | +0.378 / +0.483 | 842 | 2024-07-10 | 0.015, 1.6% |
| V3_D corr. | −23.0 / −25.6 / −28.3 | n/a (net < 0) | −0.089 / −0.074 | 2,997 | 2025-01-22 | 0.056, 172% |
| V3_E corr. | −1.7 / −4.3 / −6.9 | n/a | −0.070 / −0.056 | 2,727 | 2025-04-28 | 0.054, 100% |
| B1 R3 | +14.0 / +7.1 / +0.7 | 96% | −0.061 / −0.030 | 1,709 | 2024-02-22 | 0.047, 41% |
| B1 T | +14.9 / +9.5 / +4.9 | 73% | +0.036 / +0.087 | 643 | 2024-05-07 | 0.051, 16% |

Concentration: HTC-A's 2022–2024 result rests on a few large runners. Its top 5 trades are 99% of the P2 net, and P2 ex-top-5 is only +0.14R. Over 2016–present the concentration is moderate (52%), and the result survives removing the top 5 (+21.6R).

The "underwater since" column was computed from the ledgers by exit time. The "longest underwater" metric in `results.json` counts only completed drawdowns. Both HTC books are still below their July 2024 equity high (about 890 days at 2026-12-18).

### 3.3 Annual and instrument consistency (stressed net R by year, primary book)

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HTC-A | −0.9 | +4.8 | +2.8 | +14.6 | +8.0 | −2.6 | +0.3 | +11.8 | +7.1 | −2.8 | +2.2 |
| HTC-B | −1.5 | +7.7 | +5.5 | +17.0 | +9.6 | −4.9 | +2.1 | +19.5 | +9.8 | −1.8 | +0.3 |
| V3_D corr. | −31.7 | −19.9 | +3.2 | +0.9 | +13.8 | −3.1 | +7.3 | +20.6 | +17.3 | −7.8 | −22.2 |
| V3_E corr. | −23.7 | −12.0 | +5.0 | −2.4 | +14.9 | +0.2 | +2.6 | +20.3 | +14.7 | −2.8 | −17.1 |
| B1 R3 | −12.2 | +0.7 | +1.1 | +8.1 | +10.5 | +7.8 | −1.1 | +7.8 | +2.4 | −2.9 | −3.9 |
| B1 T | +0.4 | +0.5 | +0.3 | +6.8 | +5.8 | +3.9 | +2.4 | +2.3 | −0.8 | −0.9 | −2.9 |

Instruments (2016–present net R):

- HTC-A: QQQ +33.7, SPY +11.7.
- HTC-B: QQQ +44.4, SPY +18.9.
- B1 T: SPY +9.9, QQQ +8.0.
- B1 R3: QQQ +12.9, SPY +5.5.
- V3_D corrected: QQQ −17.1, SPY −4.3.
- V3_E corrected: QQQ −12.9, SPY +12.7.

In 2025–2026, HTC was positive on QQQ (+1.2 / +1.0) and negative on SPY.

**Bullish / bearish split:** not applicable. All six candidates are long-only by their frozen specifications.

## 4. Intraday vs overnight contribution (gross price R, 2016–present, primary book)

| | Overnight | Intraday | Overnight share of gross |
|---|---|---|---|
| HTC-A | +28.0 | +17.6 | 61% |
| HTC-B | +32.1 | +30.7 | 51% |
| V3_D corr. | +74.9 | −45.2 | 232% (intraday loses) |
| V3_E corr. | +78.5 | −38.6 | 197% |
| B1 R3 | +50.2 | −19.2 | 162% |
| B1 T | +27.8 | −6.6 | 131% |

V3 and B1 lose money intraday under realistic execution. Whatever they earn comes from holding long through session gaps in two rising index ETFs, which is beta exposure rather than the intraday signal they were designed around. HTC is the only family where both components are positive.

## 5. Distinguishing strategy, market and execution effects

### 5.1 Execution model (V3)

Correcting the documented defects moves V3 at stressed costs (portfolio, historical → corrected) as follows:

| Period | V3_D | V3_E |
|---|---|---|
| 2016–21 | +0.152 → **−0.077** (−0.229R per trade) | +0.199 → **−0.049** (−0.248) |
| 2022–24 | +0.221 → +0.170 (−0.051) | +0.229 → +0.170 (−0.059) |
| 2025–26 | −0.040 → −0.164 (−0.124) | +0.012 → −0.135 (−0.146) |

The original V3 development edge was produced by the execution model: zero latency, free gap fills above the target and missing slippage. Even under the historical model, V3 earns nothing in 2025–2026. V3's frozen 2022–2024 results (+0.305R setup, PF 1.79) were the strongest public figures, but they came from the defective engine, and 2022–2024 was not out of sample (it had been examined during V2).

### 5.2 Execution model (HTC)

A one-minute entry latency costs HTC −0.036R (A) and −0.044R (B) per trade over 2016–present. Every classification-relevant figure survives it: HTC-A 0.595R, PF 2.11, q05 +0.22. HTC's results are not an artifact of its execution model.

### 5.3 Market conditions

| Period | SPY buy-and-hold | QQQ buy-and-hold | Mean daily range SPY / QQQ |
|---|---|---|---|
| 2022–2024 | +23% | +29% | 1.25% / 1.72% |
| 2025–2026 | +24% | +33% | 1.12% / 1.53% |

The 2016–2021 buy-and-hold figure was not computed because of a first-row reporting gap in `market_context`. It is descriptive only and affects no metric.

All six candidates were negative in 2025–2026, a strongly rising and calmer market, while buy-and-hold gained 24–33%. The 2025–2026 failure is therefore not a hostile-trend effect. These long-only pullback and breakout systems simply found few or poor setups in a smooth trend. HTC took 9 trades in two years (4.6 a year against 6.6 historically); 39 HTC signals failed the R2 room rule.

### 5.4 Drift adjustment

Removing the instrument-year mean daily drift over the sessions held shrinks every candidate's 2016–present expectancy:

| | Drift-adjusted 2016–present |
|---|---|
| HTC-A | +0.092 |
| HTC-B | +0.348 |
| B1 T | +0.132 |
| B1 R3 | −0.041 |
| V3_D corrected | −0.102 |
| V3_E corrected | −0.077 |

This adjustment overstates passive drift for systems that hold winners longer, because hold length is endogenous. It is an upper bound on the market contribution, not a precise one. HTC2's matched random-entry control in development is the better comparison, and it measured an excess of +0.56R for A and +0.79R for B per trade. Both measures say HTC-B's runner management captures more than drift. For HTC-A, a substantial part of the measured edge is consistent with being long a rising market for several sessions.

### 5.5 Genuine improvements vs favourable conditions

- **V3_D → V3_E** (acceptance filter): +0.02R in 2016–present under corrected execution, with no positive period except 2022–2024. This is not a genuine improvement.
- **B1 R3 → B1 T** (transition subset): better 2016–2024, worse 2025–2026. The subset was selected on development data. Its 2025–2026 reversal (27% wins) indicates selection, not a durable improvement.
- **HTC-A → HTC-B** (full-position runner management): consistently higher expectancy in every period where HTC was positive, and lower win rate. The gain comes from a few large runners (average win 3.28R vs 2.33R). The two are the same entries with different exits, so they are not independent evidence.
- **HTC family vs earlier families:** the HTC advantage holds under both execution models, across 2016–2021 and 2022–2024, and in both instruments. It is the only family whose edge is not explained by execution defects. The 2025–2026 shortfall is unresolved (Section 6).

## 6. Independent critical review

1. **The frozen rule makes HTC REMAIN_CLOSED on 9 trades.** The P3 clause ("≥ 8 trades with positive expectancy and PF ≥ 1.30") was set before results. HTC has 9 trades in P3, so the clause applies.
   - HTC-A lost 0.55R over those 9 trades (5 stops, 3 runner exits, 1 target). HTC-B lost 1.47R.
   - With the 2016–2024 per-trade dispersion (SD 2.0R for A, 2.6R for B), a 9-trade mean has a standard error of about 0.68R (A) and 0.87R (B). The observed shortfall from the 2016–2024 means is 1.2 and 1.4 standard errors.
   - The 2025–2026 result does not establish a breakdown. It also does not confirm the edge.
   - The classification stands as frozen. The appropriate evidence for HTC-A is the already-protocolled prospective paper observation from 2027-01-04, which this evaluation leaves unchanged.
2. **HTC sample size and dependence.** 72 portfolio trades over 11 years, with A and B sharing identical entries. HTC-A's win rate (50%) is at the conditional floor and far below the preferred 65–75%. HTC-B fails O1. HTC is a low-win-rate, large-winner system. If the 65–75% preference is binding, neither fits.
3. **The HTC results are still below their 2024 high.** HTC-A has been underwater for about 890 days at the end of the data. Its 2022–2024 P2 result depends almost entirely on its top 5 trades (P2 ex-top-5 +0.14R). The 2016–present figures are carried by 2019, 2020, 2023 and 2024.
4. **V3's reputation rested on a defective engine.** Under corrected execution V3_D and V3_E are flat to negative over 11 years. Their only good period, 2022–2024, had been examined during V2 and is not out of sample. The correction is faithful to the documented defects and changes no strategy rule; the identity check proves the replay layer is otherwise exact. The correction choices are a market entry, a 1-minute latency, target fills capped at the target and slippage of 0.02. A different but still realistic model could move results by a few hundredths of R, not 0.2R.
5. **B1 R3 and B1 T** were already on the corrected contract, so their deterioration is not an execution artifact. B1 R3's 2016–present result is +0.068R with q05 < 0, and 96% of its net comes from its top 5 trades. B1 T's development cohort was selected on 2016–2021. Its 2022–2024 confirmation was weaker (+0.24R, PF 1.53), and 2025–2026 reversed (−0.34R).
6. **Combined-period construction.** P4 and P5 concatenate per-period ledgers. Portfolio limits are applied within each period, so a position spanning a boundary is not cross-constrained; this affects at most a handful of trades. P2 excludes 125 replay-reserved sessions, which lowers P2 frequency for every candidate equally.
7. **Measurement caveats.** MAE sign conventions differ by engine (HTC negative, the others positive). Hold minutes are calendar minutes for HTC and V3 and the frozen definition for B1. These are descriptive and do not enter classification.
8. **No leakage into the holdout.** The 2025–2026 data was first read after the protocol and code freeze. The run is single (the script refuses a second run). Sealed TLT/XLE, restricted GLD/IWM and the sector confirmation reserve were not touched.

## 7. Practical usability and manual reproducibility

| | Trades/yr | Typical hold | Manual score (fixed before results) | Usability rank |
|---|---|---|---|---|
| HTC-A | 6.6 | multi-session (median about 7 calendar days) | 4 | 2 |
| HTC-B | 6.6 | multi-session | 4 | 1 |
| V3_D / V3_E | 84 / 67 | about 1.5 h | 2 | 3 |
| B1 R3 | 25 | about 3 h | 1 | 5 |
| B1 T | 6 | about 5 h | 1 | 6 |

HTC is the only family a person can run by hand: daily structure, 30m decisions at bar closes, and few rules. Its costs are negligible (about 2% of gross).

## 8. Determination

| Candidate | Frozen classification | Assessment |
|---|---|---|
| **HTC-A** | REMAIN_CLOSED (fails only the P3 clause; meets O1–O6, ex-top-5 and q05 at 2016–present) | Strongest in reliability among the candidates that meet O1, and the most usable. Not finalized. Continue only through its unchanged prospective paper observation from 2027-01-04. No rule changes. |
| **HTC-B** | REMAIN_CLOSED (fails O1 win rate and the P3 clause) | Highest expectancy and bootstrap bounds, but shares HTC-A's entries and depends on large runners with a 44% win rate. Its 2022–2024 figures were a first look in this evaluation. Not a separate line of work; observable alongside HTC-A as a management variant at no extra cost, if the owner wishes. |
| V3_D | REMAIN_CLOSED | Close. The edge was an execution artifact. |
| V3_E | REMAIN_CLOSED | Close. As V3_D; the acceptance filter adds nothing under realistic execution. |
| B1 R3 | REMAIN_CLOSED | Close. Weak throughout, negative in 2025–2026, and heavily concentrated. |
| B1 T | REMAIN_CLOSED | Close. A development-selected subset that reversed in 2025–2026. |

**Warrant finalization:** none.

**Meaningful potential (judgement, outside the frozen class):** the HTC family only. The rule-based class is REMAIN_CLOSED because 9 recent trades were negative, a result that is statistically weak in both directions.

**Remain closed:** V3_D, V3_E, B1 R3, B1 T.

Future sessions after 2026-12-18 are the prospective independent validation set.
