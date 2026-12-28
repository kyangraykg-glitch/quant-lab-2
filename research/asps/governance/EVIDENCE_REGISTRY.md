# ASPS evidence registry

**Date:** 2026-12-27. **Status:** companion to the Consolidated Governing Methodology (approved 2026-12-27). Records to commit `ad73ec3`. No market data was read and no evaluation was run.

## How to read it

**Strength of the finding**
- **Established:** consistent across several samples, or one adequately sized frozen test that settles the question *for that implementation*.
- **Directional:** points one way, but small, in-sample, concentrated or contradicted.
- **Inconclusive:** cannot be read either way.
- **Unverified:** a claim whose basis could not be checked.

**Method of verification**
- **Reviewed:** read in the committed report. Not recalculated.
- **Partially verified:** trade count, expectancy, PF and drawdown recalculated from the committed trade ledger with [`check_ledgers.py`](check_ledgers.py) ([output](ledger_check_output.txt)). Signals and fills were not re-derived.
- **Independently reproduced:** someone other than the author re-derived the trades with separate rule code.
- **Inaccessible:** not in this repository.

"Established" never means "validated strategy". All results are stressed unless stated. Paths are relative to `research/asps/` unless they start with `docs/`, `results/` or `journal/`.

## 1. Market interpretation

| ID | Finding | Sample | Strength | Method | Source | What it does not show |
|---|---|---|---|---|---|---|
| **E-01** | At area contacts, a favorable entry-bar close (AUC 0.76) and approach speed (AUC 0.36) went with the rejected/accepted *label*. Structure, area strength and age did not (0.49–0.55). The chance of moving 1 ATR against before 1 ATR in favor stayed at 0.45–0.54 | 14,635 contacts; SPY, QQQ, IWM; 15m; 2016–21 | Established (descriptive) | Reviewed | `playbook_review/output/summary.md` | The label shares bars with the triggers. Contacts overlap. 60% of zones were single lines. Not a trading test |
| **E-02** | Touching a reference level: +0.014 ATR after 60 minutes (3,168 events) and −0.021R over five sessions (1,993). Swing zones: −0.084R (960) | SPY, QQQ; 2016–24 | Established that the effect is negligible for reference levels; swing zones inconclusive | Reviewed | `docs/lab5_a2_results.md` | Not a test of areas as a trader draws them |
| **E-03** | Once reached, nearby levels were crossed 71.0% of the time, against 65.5% for arbitrary prices at the same distance. The recovery trigger added no direction (within ±0.02 daily ATR) | 557 opportunities, 59,740 controls; 2016–24 | Established for HCR | Reviewed | `hcr/diagnostic/HCR_DIAGNOSTIC.md` | Limited to HCR's setting |
| **E-04** | Adding 12 structure, displacement and EMA features to a simple trailing-return model improved prediction by at most 0.009; every range included zero | SPY, QQQ; 60 minutes to 5 sessions | Established at those horizons | Reviewed | `docs/lab6_results.md` | Not conditional setups or longer holds |
| **E-05** | A daily or higher-timeframe trend filter has never been tested alone on long trades. HTC requires one; its contribution is unknown | — | Inconclusive | Reviewed | `rule_attribution/REPORT.md` §7; `htc/HTC_STRATEGY_SPEC.md` | — |
| **E-06** | EMA turns lead 1-hour swing confirmation (47.0% vs 23.9%, 4,095 events). In SR, trades with 5/9/20 already aligned did worse in all six years (−0.07R vs +0.34R) | Lab 5 A09; SR longs | Timing lead: Established. SR pattern: Directional, in-sample | Reviewed | `docs/lab5_a2_results.md`; `recovery/SR_RESULTS.md` §4 | A lead between two summaries of the same move is not an edge |
| **E-07** | Automated trendline bounces returned −0.15 to 0 against random entries. In SR a trendline break before the trigger showed no usable pattern | Labs 3, 3b, 4; SR | Directional (negative) | Reviewed | `docs/RESEARCH_FINDINGS_AUDIT.md`; `recovery/SR_RESULTS.md` | Hand-drawn or daily trendlines were not tested |
| **E-08** | Candle quality. **For:** requiring an upper-half trigger close removed 61 trades worth −8.40R; requiring a solid breakout bar removed 29 worth −5.39R; net book gain only +1.76R and +2.83R. **Against:** no monotone pattern in 40 capped trades; breakout-bar body and location similar for winners and losers; the 5-minute version lost 6.09R over 140 trades | B1 family; SPY, QQQ; 15m/5m; 2016–21 | **Inconclusive** | Reviewed | `rule_attribution/REPORT.md` §6.1, §7; `b1v2/REPORT.md`; `b1v3/REVISIONS_REVIEW.md`; `b1v3/FOCUSED_REPORT.md` | Gain measured on the historical engine only. See D-12 |
| **E-09** | Random long entries with the same exits earned +0.09 to +0.12R | Lab 4: TSLA, GLD, PLTR, AAPL, NVDA; 2016–24 | Established as a warning | Reviewed | `docs/lab4_findings.md` | Size varies by instrument, period and exits. HTC matched controls made +0.112R (A) and +0.050R (B); SR's random stock longs lost 0.03R |
| **E-17** | Structure-break entries: Lab 5 −0.49 ATR (**65 events**); SSS 815 trades, −0.129R, PF 0.68, 32.5% wins, no positive year | SPY, QQQ; 2016–21 (SSS) | SSS Established for that build; Lab 5 Directional | Reviewed | `docs/lab5_a2_results.md`; `sss_v1/hist/H3_RESULTS.md` | Structure as context is untested |

## 2. Execution and costs

| ID | Finding | Sample | Strength | Method | Source | What it does not show |
|---|---|---|---|---|---|---|
| **E-10** | B1 setup book: **+89.65R (411) → −20.15R (217)** under the corrected contract. Portfolio book: **+88.38R (366) → −21.29R (201)**. Cancelled orders held +75.7R of the historical result; filled orders +7.5R | SPY, QQQ; 2016–21 | Established | Partially verified; the +75.7/+7.5 split Reviewed | `execution_foundation/release_evidence/`; `reports/execution_foundation_report.md`; `rule_attribution/REPORT.md` | Mechanisms overlap and are not additive |
| **E-11** | V3 corrected, portfolio, R per trade: see table 2a | SPY, QQQ | Established | Partially verified | `consolidated/evidence/`; `consolidated/CONSOLIDATED_RESULTS.md` §5.1 | 2022–24 is positive, but was already examined |
| **E-12** | Costs took about 5–10% of risk on small intraday stops, and about 1.5% of risk for HTC (0.015R a trade; 1.6–2.3% of gross profit) | Several cycles | Established | Reviewed | `PROJECT_REVIEW_2026-12.md` §1.1; `consolidated/CONSOLIDATED_RESULTS.md` §3.2 | — |
| **E-13** | Shorts lost: −0.18 to −0.37R in Labs 2–4, V1 and B1; FBR bear −0.251R (171); SR bear −0.323R (1,545) | ETFs and stocks | Established for those builds | FBR, SR Partially verified; rest Reviewed | `docs/RESEARCH_FINDINGS_AUDIT.md`; `fbr/evidence/period/`; `recovery/evidence/` | SR's matched random shorts lost 0.35R, so the market, not only the rules, was against shorts |
| **E-14** | High win rates came with early targets, drift or favorable fills: V3_D 63% (2022–24, historical), B1 T 69% (2016–21) falling to 27% in 2025–26 (**11 trades**) | SPY, QQQ | Established for V3 and B1 | Win rates Partially verified; cause Reviewed | `STRATEGIC_REASSESSMENT.md` §1; `consolidated/evidence/` | It does not show that a true high-win-rate method is impossible |
| **E-18** | The corrected execution model reproduces the frozen ledgers trade for trade and passes its timing checks | Research engine | Established as research infrastructure | Reviewed | `execution_foundation/`; `consolidated/CONSOLIDATED_RESULTS.md` | Real fills. No quote or order-book evidence |

**2a. V3, historical engine → corrected execution (portfolio book, R per trade)**

| | 2016–21 | 2022–24 | 2025–26 | 2016–2026, corrected |
|---|---|---|---|---|
| V3_D | +0.152 → **−0.077** | +0.221 → **+0.170** | −0.040 → **−0.164** | 921 trades, −0.023R, PF 0.96, DD 54.6R |
| V3_E | +0.199 → **−0.049** | +0.229 → **+0.170** | +0.012 → **−0.135** | 737 trades, −0.000R, PF 1.00, DD 38.5R |

## 3. Management

| ID | Finding | Sample | Strength | Method | Source | What it does not show |
|---|---|---|---|---|---|---|
| **E-15** | On B1's historical engine, breakeven at 0.5R cost 56.2R and structural trailing cost 10.3R | B1; 2016–21 | Directional | Reviewed | `rule_attribution/REPORT.md` §6.1 | Other setups or realistic fills |
| **E-16** | Keeping a runner beat full early exit on identical entries: adaptive cycle +7.11R (102 trades); Strategy A; MPO (+0.033R, not significant). In HTC v1 the runner averaged +1.17R when the first target was reached, while a full exit there made about +0.01R | Four samples | Directional | Reviewed | `rule_attribution/REPORT.md` §6.2; `htc/HTC_RESULTS.md` | **Contrary:** in V2 a full exit at +1R gave a similar average with less drawdown (`docs/strategy_v2_results.md` §3). The move after the prior high broke matched approximate drift: −0.03 ATR on 326 stock breaks; −0.07 on 22 SPY/QQQ breaks in 2016–21; +1.48 on 11 in 2022–24 (`recovery/DIRECTION_2026-12-27.md` §1) |

## 4. HTC family (SPY, QQQ; long; fewer than 100 trades)

| ID | Finding | Strength | Method | Source |
|---|---|---|---|---|
| **E-19** | 2016–21 portfolio, 41 trades. **A:** 51.2%, +0.652R, PF 2.25, DD 6.1R. **B:** 46.3%, +0.814R, PF 2.46, DD 6.5R. Setup-book excess over matched entries +0.561R / +0.790R (44 setups). Both PROMISING | Directional | Partially verified; controls Reviewed | `htc/HTC2_RESULTS.md`; `htc/evidence/htc2/` |
| **E-20** | 2022–24, 22 trades. **A:** 50.0%, +0.875R, PF 2.72, only +0.14R without the best five. **B:** 45.5%, +1.429R, PF 3.65. A's frozen label CONFIRMS; not independent validation | Directional | Partially verified; label Reviewed | same; `consolidated/evidence/` |
| **E-21** | 2016 to 2026-12-18, 72 trades. **A:** 50.0%, +0.631R, PF 2.18, DD 7.7R, wins/losses +2.33/−1.07R. **B:** 44.4%, +0.880R, PF 2.52, DD 8.2R, +3.28/−1.04R. 2025–26, **9 trades:** A −0.061R, B −0.163R. Both REMAIN_CLOSED | Directional; 2025–26 alone Inconclusive | Partially verified | `consolidated/CONSOLIDATED_RESULTS.md` |
| **E-22** | One-minute delay costs 0.036R / 0.044R. Best five trades are 52% of profit. Below the July 2024 high for about 890 days at 2026-12-18. After removing average drift over the holding period: A +0.092R, B +0.348R (a harsh, upper-bound adjustment). 8 of 11 years positive (A) | Directional | Reviewed | `consolidated/CONSOLIDATED_RESULTS.md` §3, §5, §6 |
| **E-23** | HTC v1 as designed: 1-hour version INFEASIBLE (104 of 150 setups). 30-minute version on 10 ETFs: 191 trades, 39.8%, +0.136R, PF 1.20, DD 22.7R, excess +0.155R, UNSUCCESSFUL. The prior high was reached before the stop 41.9% of the time, against about 41% from geometry alone. The SPY/QQQ focus was chosen after this result | Established for that build | Partially verified; excess Reviewed | `htc/HTC_RESULTS.md`; `htc/evidence/evaluation/` |
| **E-24** | HTCX, the same rules on 40 stocks, 2016–21: 520 trades, 40.0%, +0.055R, PF 1.08, DD 27.7R (portfolio); setup book 996, +0.074R, excess +0.061R; about 5.2 independent instruments. UNSUCCESSFUL | Established for that build | Partially verified. An auditor reproduced it by re-running the frozen functions, so not independently | `stocks/HTCX_RESULTS.md` |
| **E-41** | A against B on the same 75 setups: B +0.25R better on average (26 better, 14 worse, 35 equal; correlation 0.96). Odds for the draft 30-trade review | Directional | Partially verified; arithmetic on committed ledgers | [`proposed/review_odds.py`](proposed/review_odds.py) |

## 5. Other pathways

| ID | Finding | Strength | Method | Source |
|---|---|---|---|---|
| **E-25** | **B1 V3 (A0 × R3)** portfolio: 2016–21 146 trades, +0.110R, PF 1.22; 2022–24 76, +0.120R; 2025–26 50, −0.136R; all 272, +0.068R, PF 1.13, best five trades 96% of profit. **B1 T:** 39 trades +0.455R; 16, +0.241R; 11, −0.342R. Both REMAIN_CLOSED | B1 V3 weak: Established. B1 T: Inconclusive | Partially verified | `consolidated/`; `REMAINING_DIRECTIONS_RESULTS.md`; `b1v3/T_REFERENCE_REPORT.md` |
| **E-26** | **APv1:** 431 fills, −0.099R, PF 0.68. Link between setup score and result 0.002; higher grades did not do better | Established for that build | Reviewed | `adaptive_playbook_v1/REPORT.md` |
| **E-27** | **Too few opportunities:** H1 (1), DSC (6), ASRM (8), H2 (16), HCR (26 and 20), Protocol S (31), HTC 1-hour (104). P-MR on 2016–21 also infeasible | Established | Reviewed | `PROJECT_REVIEW_2026-12.md` §1.5; each cycle's report |
| **E-28** | **Intraday builds, R per trade:** capped entry −0.053 (338); Strategy A +0.057 portfolio (251), −0.020 setup; MPO −0.165 to −0.198 (736); revised breakout −0.104 (616), "NOT CREDIBLE"; D5 −19.64R in total (portfolio), rejected; B1 V4 +0.063 setup, +0.073 portfolio, not promoted | Established that none met its criteria | Capped entry Partially verified; rest Reviewed | `capped_entry/`, `continuation_a/`, `mpo/`, `revised_breakout/`, `b1v3/` reports |
| **E-29** | **FBR:** 363 trades, 30.6%, −0.189R, PF 0.74, DD 70.0R; one of nine years positive | Established for that build | Partially verified | `fbr/FBR_RESULTS.md` |
| **E-30** | **Pullbacks.** Candidate B NOT SUPPORTED. P-MR3 (outside daily uptrends, 2022–26): 167 events, +0.211 ATR over matched days (5% bound +0.048), positive every year and in both instruments; net-positive only 57.5% against a 60% gate; about 88% earned overnight; 0.64 a week. The difference from pullbacks *inside* uptrends (also positive, +0.11) was NOT REPEATED. CLOSED | Directional | Reviewed | `pmr/PMR2_RESULTS.md`; `pmr/PMR3_RESULTS.md` |
| **E-31** | **IM:** 2,478 sessions, −1.36 bp after costs, 45.0% wins. NOT SUPPORTED | Established for that build | Reviewed | `im/IM_RESULTS.md` |
| **E-32** | **ERC, 27 of 40 stocks, PRELIMINARY:** 547 events, −0.002R, PF 1.00; excess +0.093R (−0.087 to +0.275); two gates failed. The full run was never made | Inconclusive | **Independently reproduced** (547 of 547, separate rule code; it reused the project's corporate-action functions) | `earnings/ERC_PRELIM_RESULTS.md`; `earnings/audit_prelim/` |
| **E-33** | **SR.** See table 5a | Long: Directional. Bearish failure: Established for that build. Standalone closure confirmed by the owner 2026-12-27 | Trades **independently reproduced** (note below); headline figures also Partially verified | `recovery/SR_RESULTS.md`; `recovery/evidence/` |
| **E-35** | **V2_6:** +0.079R (720) in 2016–21; +0.232R, 58.6% (367) in 2022–24, all six criteria passed. Historical engine. V2_6 itself was never re-run with corrected execution | Unverified as an executable result | Reviewed | `docs/strategy_v2_results.md` |
| **E-36** | **Early leads:** Lab 1 key-area sweeps +0.111 ATR in five of five years, negative after costs. Lab 4 "C long" +0.02R / +0.05R over random, mostly from GLD | Inconclusive | Reviewed | Lab 1: repository `quant-lab`, `docs/v3_market_structure_research.md`, test T11 (966 events; −0.019 against −0.131 for its baseline; p = 0.126 after correcting for multiple tests); `docs/lab4_findings.md`. *Revision 3 correction: earlier drafts called the Lab 1 record inaccessible. It is in the project's first repository* |

**5a. Structural Recovery, 40 stocks, 2016–21**

| Measure | Long | Bearish mirror |
|---|---|---|
| Frozen class | **PROMISING** | **UNSUCCESSFUL** |
| Setup book | 941 trades, 3.05 a week, 45.6%, +0.139R, PF 1.24, DD 66.4R | 1,545 trades, 29.7%, −0.323R, PF 0.59 |
| Portfolio (median of 200 orderings) | 372 trades, 1.2 a week, 43.0%, +0.078R, PF 1.13, DD 29R | — |
| Excess: readiness control | +0.174R (+0.043 to +0.312) | +0.027R |
| Excess: bounce control | +0.165R | −0.023R |
| Excess: random same-stock control | +0.172R | +0.072R |
| Excess matched on leg size (audit) | +0.08R (−0.05 to +0.22) | — |
| Every entry day weighted equally (audit) | −0.03R; excess +0.02R | — |
| Without the best 5 of 443 entry days (audit) | +0.01R | — |

SPY and QQQ: **34 trades**, +0.389R. Not evidence.

**SR reproduction, exactly what was done.** The auditor wrote separate rule code and matched 940 of 941 long trades on 40 stocks, and 403 of 403 bearish trades on 10 stocks. The bearish match is known from the audit session only and appears in no other committed report. The code reused the project's loader for bars, dividends, price breaks and reserved dates, so those inputs were not independently checked. The long re-derivation script is now preserved at `recovery/evidence/audit/independent_rederivation.py`.

## 6. The human side

| ID | Finding | Strength | Method | Source |
|---|---|---|---|---|
| **E-34** | **Replay:** rules fitted to the owner's decisions agreed 0.30 (0.17–0.54) and 0.39 (0.23–0.58) with held-out decisions; always waiting scored 0.45. 14 of 120 checkpoints answered; one protocol deviation; order-ticket defect. **Blind review:** quality ratings on 35 executed trades ranked a winner above a loser 46.9% of the time (30–64%). **Manual-use scores** (author's judgement, fixed before results): HTC 4, V3 2, B1 1 | Inconclusive about the owner's skill; Established that those two rules did not capture it | Reviewed | `docs/lab5_a2_results.md`; `docs/RESEARCH_FINDINGS_AUDIT.md` §8; `b1v3/B1_V4_SPEC.md` §1; `consolidated/CONSOLIDATED_RESULTS.md` §7 |
| **E-37** | Owner's Pine V2 strategy | Unverified | **Inaccessible** | `account/ACCOUNT_RESULTS.md` ("Candidate C") |
| **E-38** | Owner's real trades: **4 journaled**, all logged after the fact | Inconclusive | Reviewed | `journal/trades.csv` |
| **E-39** | The $500 plan was unreachable: no 12-month window reached $250,000 | Established | Reviewed | `account/ACCOUNT_RESULTS.md` |

## 7. Data inventory

| ID | Finding | Strength | Method | Source |
|---|---|---|---|---|
| **E-40** | Status in methodology §16.1 | Established from records; cannot cover what a person has seen on charts | Reviewed | `data_expansion/allocation.json` and amendments 1–8; `EXPOSURE_AUDIT.md`; `results/test_ledger.json`; `docs/research_ledger.md` |

## 8. Added from the original outline (revision 4)

Figures marked *partially verified* were added up again from committed ledgers by [`check_outline_findings.py`](check_outline_findings.py) ([output](check_outline_findings_output.txt)). SPY and QQQ, 2016–2021, stressed.

| ID | Finding | Strength | Method | Source | What it does not show |
|---|---|---|---|---|---|
| **E-42** | **Late or mislabeled structure.** A 1-hour swing is confirmed a median 11 fifteen-minute bars (about 2.75 trading hours) after its extreme; major swings a median 1,118 clock minutes, overnight included. Ranges were recognized after a median 75% of their observed life. "Transition" was a leftover category (about 1,411 labels). APv1 used the latest ordinary 1-hour low as the protected level | Established for those detectors | Reviewed | `h2_structure_first/assessment/ASSESSMENT.md`; `b1v3/EA_AUDIT_REPORT.md` §3; `pre_implementation_contract_audit/AUDIT.md` §1.4; `revised_breakout/REVIEW.md` | How fast a trader reads the same structure |
| **E-43** | **Consolidation gate removed (C1).** Setup book: 153 trades and +14.65R became 161 and +17.24R. Range of the difference −3.51R to +9.42R. Eight new trades added +2.62R. **Rejected by its frozen rule:** drawdown 23.35R against 22.45R | Inconclusive | Partially verified; range Reviewed | `b1v3/EA_AUDIT_REPORT.md` §1 | That the gate is useful or useless |
| **E-44** | **EMA-free entries (N1).** Setup book: 153 trades and +8.22R became 308 and **−7.79R**; drawdown 21.8R to 42.4R. The range of the difference includes zero (−48.3R to +16.7R) | Rejected: Established for that build. Size of the harm: Directional | Partially verified; range Reviewed | `b1v3/REVISIONS_REPORT.md` | That EMAs predict. They removed trades that the other B1 rules let in |
| **E-45** | **Bearish 1-hour group in B1.** Long breakouts with a bearish 1-hour label: **44 trades**, +15.61R, more than the whole book's +14.65R. The later frozen test (B1 T): 39 trades +0.455R; 2022–24, 16 trades +0.241R, INCONCLUSIVE; 2025–26, 11 trades −0.342R | Inconclusive | Subgroup Reviewed; B1 T Partially verified | `b1v3/EA_AUDIT_REPORT.md` §3; `b1v3/T_REFERENCE_REPORT.md`; `consolidated/evidence/` | An edge: the group was chosen after seeing results |
| **E-46** | **B1 V4: more trades, less from each.** Setup book 153 to 220 trades; +0.096R to +0.063R each; PF 1.19 to 1.13; drawdown 22.4R to 24.8R; total +14.65R to +13.82R. Portfolio 146 to 200 trades; +0.110R to +0.073R | Established that it met neither its criteria nor the objectives | Partially verified | `b1v3/V4_EVALUATION_REPORT.md` | — |
| **E-47** | **Immediate breakouts against retests, with entry capped at 0.25R above the close.** Portfolio book: 136 immediate +0.033R each; 177 retests −0.117R. The range for immediate breakouts includes zero (−0.143R to +0.203R) | Directional | Reviewed | `rule_attribution/REPORT.md` §§1–4 | A profitable breakout |
| **E-48** | **Options and futures.** An options affordability review and a futures feasibility note exist. No strategy was tested on either. ETF findings are not evidence for them | Unverified | Reviewed | `account/OPTIONS_REVIEW.md`; `docs/lab5_futures_feasibility.md` | Any applicability |

### V2_6 under realistic execution (added 2026-12-27)

E-35 stands unchanged. **The figures below are estimates from the saved 2016–2021 trades in `results/v4_export/trades.parquet` (720 trades, stressed costs). They are not a corrected-execution run and have not been independently verified.**

| ID | Finding | Strength | Method | What it does not show |
|---|---|---|---|---|
| **E-49** | **V2_6 depended on generous fills.** As published: +0.079R. Limiting 54 overnight gap exits to the +1R target: **−0.032R**; those gaps supplied 80R above target, against 57R for the whole book. Adding slippage: about −0.10R, or about +0.01R if gaps fill at the open. Same-session trades: 592, −0.058R. Widened stops: 53, −0.176R. 10% of entries came while HTC held the same instrument | Directional | Estimated from saved trades; not re-run | The exact corrected result. Delayed fills and changed entries were not simulated. 2022–24 was not estimated |

### V2_6 corrected-execution evaluation (added 2026-12-28)

This is an actual run. It supersedes the E-49 estimates for 2019 onward. E-35 and E-49 stay as written.

| ID | Finding | Strength | Status | Source | What it does not show |
|---|---|---|---|---|---|
| **E-50** | **V2_6 failed under realistic fills (1 of 9 retention tests).** Portfolio, stressed: 2019–21 −0.027R (320); 2022–24 +0.115R (330); **2025–26 −0.121R (222)**; 2019–26 +0.003R (872), PF 1.01, drawdown 31.5R. Advantage over matched entries +0.074R overall, −0.042R in 2025–26. Added to HTC-A, it lowered total R and raised drawdown | Established for V2_6 | One frozen run; original results reproduced first; not independently re-derived | `v2_6_contemporary/RESULTS.md` | Corrected results for 2016–18, which were not rerun |

## 9. Not recalculated

Matched controls, bootstrap ranges, HCR, IM, P-MR3, APv1, MPO, Strategy A, SSS, revised breakout, D5 and all Lab results are quoted from their reports. They could be checked further from committed files without new market data, if the owner wants it.
