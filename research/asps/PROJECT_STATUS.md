# ASPS project status

| Status | Work | Result |
|---|---|---|
| Frozen and retained | B1 historical benchmark | +88.38R stressed on 366 development portfolio trades. V3_D +74.51R on 491. Original B1 rules, configuration, selection and development results preserved. The historical reference aggregate in the report is not independent validation. |
| Completed | Root-cause audit | Opening gap attribution, controlled intraday holding comparisons, bearish execution, prolonged drawdown, terminal-bar diagnosis and annotated chart evidence. |
| Frozen and retained | Corrected execution foundation | Conservative research benchmark. 201 trades, −21.29R stressed, 405 submissions, 204 cancellations and 820 pre-submission rejects. Profitability has not been demonstrated. |
| Completed, failed promotion | Bounded adaptive cycle | Immediate −2.84R/17, retest +4.98R/73, continuation −7.48R/23. Retest was negative on QQQ and positive in three years. None passed all standalone criteria. |
| Diagnostic only | Integrated and management | Full exit −4.24R, matched half at +1R +2.87R, separate close overlay +1.49R, each on 102 entries. Management comparisons hold entries fixed, so changed holding intervals were not replayed under portfolio capacity. No new rule was promoted. |
| Implemented as observation | Reversals, countertrend and bearish recognition | Observation rows cannot submit orders. Executable shorts, borrow cost, availability and distribution handling remain unimplemented. |
| Proposed | Other adaptive decisions | Late-entry expansion, structural stop advancement and further adaptive allocation were not run or promoted in the latest cycle. |
| Unimplemented or unverified | Options, futures, live and prospective | No 30% options premium target, futures profitability, live execution or prospective validation. Prior prospective protocols remain preserved and inactive. |
| External if reported elsewhere | Canceled-trade diagnostic replay | Local original canceled-order rows are included. A separate replay and its counterfactual records could not be verified here. |

Frozen source snapshot: local commit 1f5dbee18d5bed11f981f021649779d4130400a9. The archived prototype and partial master files are provenance. Use the later reconciliation and frozen continuation for benchmark interpretation.

## 2026-12-09: capped-entry cycle (asps-development)
- Pre-registration: 946d60f.
- `capped_entry_025R` portfolio: 338 trades at −0.0534 R per trade stressed (control: 201 trades at −0.1059 R); −18.07 R net (control: −21.29 R).
- Fails the SPY, QQQ and pooled expectancy gates, PF (0.902) and the lower CI (−0.174). Passes the trade-count, positive-year (4/6) and drawdown gates.
- Label: **research-foundation improvement**, not an edge. The gain comes from capacity displacement (+6.71 R); the admitted fills contribute −4.65 R.
- Outcome-blind audit of the 820 rejections: Poor 420, Close target 240, Premature 90, Tight-but-valid 59, Overextended 11.
- Two proposals are registered and not run (cost-share floor; tight-but-valid admission).
- See `capped_entry/REPORT.md`.
- Owner decision: P1 and P2 will not be run (P1 is confounded with 2016–2017).
- Overnight decomposition (`capped_entry/OVERNIGHT.md`): realized overnight +2.63 R vs matched drift +19.01 R; excess −16.4 R, CI [−42.4, +7.2]. It does not exceed drift.
- **Hold:** no new configurations until the owner's real trades arrive for the recall check.

## 2026-12-10: H1 range fade
- Pre-registered (2f96ece).
- Stopped at the feasibility check: 1 qualifying opportunity (≥100 required).
- Binding constraint: few family-C rejections occur in the router's range state, and in that state the zone is rarely at the 1H range low.
- Not run, no confirmation runs, no downloads. No new hypothesis started.

## 2026-12-10: H2 structure-first recognition
- Pre-registered (1263a41).
- Outcome-blind audit: 163 ranges, 113 lower interactions, 85 rejections, 16 qualified (QQQ 10 / SPY 6).
- Recognizes boundaries, not interior zones.
- Binding: short-lived ranges, the 2.5 ATR cap on the structural stop, and target < 0.5R.
- No profitability test was run. Awaiting review.

## 2026-12-10: H2 accepted as a feasibility experiment; recognition assessment
- Contract clarified: cap = close + 0.25ρ. The H1/H2 discrepancy is documented and had no evidence impact.
- Assessment (`h2_structure_first/assessment/ASSESSMENT.md`):
  - ranges are recognized late (75% of observed life has passed) and require symmetric four-swing boxes (15% of swing sets);
  - "transition" is a residual category;
  - stops are wide from boundary construction;
  - target room is lost to band geometry.
- Proposed direction (not implemented): area-first, context-gated 15m local structure shift.

## 2026-12-10: ASRM (area-first local structural rejection), stopped at feasibility
- Pre-registration 503b54a: one configuration, `research/asps/asrm/`.
- Outcome-blind feasibility (`asrm/REPORT.md`):
  - 1,853 bullish interactions; 72% close through the area within about 1 bar;
  - 587 confirmed local lows, 151 recoveries above the local lower high, 68 context-eligible, 41 ready, **8 qualified** (needed ≥ 100, ≥ 25 per ETF).
- Causal verification (151/151) and prefix invariance (710 interactions) pass.
- Recovery needs about 3 ATR of displacement from the low, so ρ is 2.2 ATR and the target room is 0.87R (median, qualified).
- No profitability test. Awaiting review.

## 2026-12-10: playbook visual review (descriptive; for external analysis)
- Data allocation committed first (662f77c). IWM 2016–2021 added to development; GLD/TLT/XLE 2016–2024 and IWM 2022–2024 sealed for validation.
- 14,635 area interactions: 34.5% rejected, 60.4% accepted through, 5.1% chop. 60% of zones are single-price lines.
- Entry-bar close location (AUC 0.76) and approach speed separate the label. Context and area strength do not.
- No decision-time feature or trigger moves the ±1 ATR excursion race far from 50/50. T3 (15m structure shift) is 0.47, but needs about 2.7 ATR to the invalidation.
- Candidate rules H1–H6 are unvalidated. Deliverables in `research/asps/playbook_review/output/`. Stopped.

## 2026-12-10: multi-strategy system, Strategy A (continuation_a)
- Step 1 choice of A (with-trend T3 continuation) was made from the playbook-review evidence. Pre-registered in 711274b; feasibility in d7b3a88 (374 distinct qualified).
- Standalone portfolio: 251 trades, +0.057R stressed, PF 1.14, win rate 53.8%, beats matched random (p = 0.006).
- **Fails the lower-CI gate** (−0.080). The setup book is −0.020R (PF 0.96). The TP1 partial is negative; all-runner would have been +0.10R portfolio, but that is a control only and is not promoted.
- Status: **failed standalone; may not initiate trades.** Stopped for review: no variants, no second strategy, no decision engine. See `continuation_a/REPORT.md`.

## 2026-12-10: MPO frozen initial strategy test (mpo/)
- Pre-registration 654fa52; feasibility a07ff87 (geometry screen reproduced exactly, 1,244; 1,130 qualified).
- One run: 736 fills; 215 cancelled at the cap and 179 at the cost floor.
- Stressed expectancy per trade: A −0.198R, B −0.165R, C −0.168R. Gross is negative too. PF about 0.70. Adjusted CIs are entirely negative. No positive year.
- Entry location is no better than matched random nearby bars (A p = 0.34, B p = 0.26). C beats random only between two negative values.
- Management differences (B−A +0.033, C−A +0.030) are not significant.
- Status: **not promoted; do not trade.** Stopped after delivery. See `mpo/REPORT.md`.

## Rule attribution (2026-12-10)
- Existing ledgers re-aggregated only; no new runs. Report: `rule_attribution/REPORT.md`.
- Recommended single foundation: immediate structural breakout under the corrected contract with the capped entry (close + 0.25ρ). Least-refuted, not validated: portfolio +0.033R (CI spans zero), 2016 −11R.
- Retest, Family B continuation, MPO and standalone Strategy A remain rejected. Stopped after delivery.

## 2026-12-10: Adaptive Playbook V1 (adaptive_playbook_v1/), single controlled run
- **Process.** Data re-download verified by content (a110085). Audit (956d52b), then the frozen specification with owner resolutions U1–U17 (fc1e8a2). Implementation and pre-run errata E1–E2 (4795846). One run; no sweeps or variants.
- **Verification.** Corrected and capped-entry benchmarks reproduced exactly. 8/8 unit tests pass; prefix invariance passes.
- **Result: fails; no reliable profitable foundation.** Portfolio A/B/C:

  | Fills | Stressed net/trade | PF | CI | DD | Positive years |
  |---|---|---|---|---|---|
  | 431 | −0.099R | 0.68 | [−0.166, −0.032] | 48R | 2/6 |

  Gross is −0.071R. Setups: B −0.042R (311), C −0.128R (183), A −0.208R (74), D 1 fill.
- **Diagnostics.** Grades do not order outcomes. The primary deterioration management is worse than the inherited +1R control on identical fills.
- Report: `adaptive_playbook_v1/REPORT.md`. Stopped after delivery.

## 2026-12-23: governing update
The $500→$250k plan is retired; dollar goals become capital-dependent benchmarks (`GOVERNING_OBJECTIVES.md`). HTCX (frozen HTC-A on 40 stocks) was development UNSUCCESSFUL (`stocks/HTCX_RESULTS.md`). Next: one bounded earnings-reaction continuation premise test (`earnings/`).

## 2026-12-27: ERC preliminary evaluation (27 of 40 stocks)
Gates not met: net −0.002R per trade after costs; matched excess +0.093R, not distinguishable from zero. Preliminary only; the full 40-stock run follows with identical frozen rules once 13 more stocks are acquired. See `earnings/ERC_PRELIM_RESULTS.md`.

## 2026-12-27: development direction (proposal, awaiting authorization)

- `recovery/DIRECTION_2026-12-27.md` recommends one strategy: Structural Recovery. Nothing is frozen, implemented or run.
- The full 40-stock ERC run is on hold. Only the collection of earnings dates continues.

## 2026-12-27: Structural Recovery evaluated
- Authorized, frozen and run once (`recovery/SR_RESULTS.md`). Long class PROMISING (portfolio +0.08R, PF 1.13); bearish mirror UNSUCCESSFUL.
- The independent audit found the profit concentrated in a few market-wide rebound days. Recommendation: close as standalone; awaiting the owner's decision.
- 2022–2024 stock data untouched. HTC-A/B unchanged; prospective observation starts 2027-01-04. Scheduled earnings-data pull disabled.

## 2026-12-27: consolidated governing methodology, DRAFT pending owner approval
- Draft, evidence registry, reconciliation, independent audit and owner decisions are in `governance/`. The draft supersedes nothing until the owner approves it.
- The owner's directive of 2026-12-27 rules out reopening Structural Recovery as a standalone strategy. Its frozen class is unchanged (long PROMISING, bearish UNSUCCESSFUL). Formal confirmation is decision A-2.
- No market data read, no evaluation run, no frozen file changed. No development is active.

## 2026-12-27: owner decisions on the draft governing methodology
- **Structural Recovery: closure as a standalone strategy confirmed by the owner (A-2).** Frozen classes stay long PROMISING and bearish UNSUCCESSFUL. All evidence is preserved.
- Approval of the governing document (A-1) and decisions A-5 to A-10 are deferred. The document is a draft (revision 3) and supersedes nothing.
- Drafted for separate approval, not in force: HTC-B comparison protocol, 30-trade review framework, corrected HTC observation materials (`governance/proposed/`).
- **Do not use the checklist in section 9 of `htc/HTC_STRATEGY_SPEC.md`:** it does not match the frozen HTC-A rules.
- HTC-A's approved observation is unchanged. No market data read, no evaluation run, no frozen file changed. Priority 3 is not authorized.

## 2026-12-27: owner's final review; governing methodology conditionally approved
- Governing methodology revision 4 is **conditionally approved** (A-1a). It supersedes nothing until the owner confirms. Decision record: `governance/OWNER_DECISIONS.md`.
- The original outline (Sections 0–13) is reconciled in `governance/OUTLINE_RECONCILIATION.md`.
- **HTC observation from 2027-01-04:** follow `htc/PAPER_OBSERVATION_ADDENDUM_1.md` (run `htc/paper_run.py`, not `paper_observe.py` alone). HTC-B is recorded as a comparison only. Review framework: `htc/HTC_30_TRADE_REVIEW_FRAMEWORK.md`.
- The download script no longer saves bars from unsettled sessions. Tested on invented bars only; not yet run against the provider.
- HTC-A: frozen candidate under prospective observation; latest classification REMAIN_CLOSED. No frozen file, class or result changed. No market data read, no evaluation run. Priority 3 is not authorized.

## 2026-12-27: governing methodology approved
- **`governance/ASPS_CONSOLIDATED_GOVERNING_METHODOLOGY.md` revision 5 is the authoritative ASPS document** (A-1a), frozen in `governance/GOVERNING_FREEZE.sha256`.
- `reports/adaptive_strategy_implementation_spec.md` is **historical** (A-9).
- Earnings research (ERC) **stopped by the owner, no verdict** (A-9). 27 of 40 stocks were run. This is neither a failure nor a plan to resume.
- V2_6 prospective protocol inactive (A-9).
- Recorder defect corrected (`htc/HTC_RECORDER_CORRECTION_1.md`). Strategy logic unchanged.
- Where the HTC observation will run is not decided. Priority 3 is authorized as an assessment only.

## 2026-12-27: active development concluded; maintenance
- **Owner decision:** Priority 3 is complete and its outcome is maintenance (Option B). No identified direction satisfies the governing framework.
- **The original objective is unchanged and has not been achieved.** This is a project decision, not a conclusion that technical trading cannot be profitable.
- **Preserved unchanged:** the frozen governing methodology, specifications, evidence, corrected execution contracts, classifications and the HTC-A/HTC-B observation protocols.
- **Permitted:** passive HTC observation, and only the operational arrangements it needs, subject to data permission, feasibility and the owner's authorization.
- **Not to be started or proposed:** development, backtests or evaluations, optimization, new indicators or filters, further assessments or audit cycles, strategy-representation work, discretionary decision recording, reopening closed implementations, or governance changes without a material defect.
- **Reconsideration:** only on genuinely new evidence that arises independently of a research cycle, through the frozen framework, with the owner's explicit approval. Nothing reopens automatically.
- **Clarification:** the 20 replay episodes were blind, first-viewing decisions recorded before outcomes. The gap was too few complete decisions, not missing blinding.

## 2026-12-27: V2_6 reconsideration closed without a run
- **Owner decision:** V2_6 is rejected as a suitable foundation on current evidence. No evaluation was run and none is planned.
- **Preserved:** V2_6's original results, rules and classification (E-35). The corrected-execution figures are **estimates, not verified results** (E-49).
- **HTC-A/B unchanged.**
- **The original objective is unchanged and has not been achieved.** This decision does not abandon developing a profitable technical trading strategy.
- **Not to be started:** another strategy proposal, assessment, optimization cycle or audit.
- **Index Pullback Strategy v0.1:** a design delivered to the owner on 2026-12-27. Not approved, coded, counted or tested. Inactive.
- **Data incident:** an unapproved SPY download is recorded in `docs/research_ledger.md`. The new check is in `CLAUDE.md`.

**Findings kept from earlier strategies** (sources in the evidence registry; findings, not proven rules):

| Area | Finding |
|---|---|
| **Entry quality** | Later confirmation leaves less room: HTC's 1-hour trigger gave 104 setups against 217 on 30 minutes. Waiting for full EMA alignment did worse in Structural Recovery. Grades have been inconsistent: no help in APv1, while V2_6's grade A trades won 64% against 55% in 2022–24 on its original fills |
| **Structural risk** | Stops at daily scale cut costs to about 1.5% of risk, against 5–10% on small intraday stops. V2_6's widened stops averaged −0.176R in its original results |
| **Payoff management** | HTC's gains came mostly from holding part of the trade beyond the prior high. Early breakeven stops cost B1 56R on its older fills. Selling everything at +1R leaves V2_6 needing about 68% wins to average +0.30R |
| **Opportunity recognition** | Pullbacks in daily uptrends (HTC) have the strongest support, on fewer than 100 trades. HTC rejected 166 SPY and QQQ setups for lack of room and took 75 (counted from committed records on 2026-12-27). Touching a level gave no advantage |
| **Execution** | Overnight gap profits must be checked before trusting a result. They explained most of the historical profit in B1 and V2_6 |

## 2026-12-28: V2_6 contemporary evaluation, failed; closed definitively
- **One frozen run, approved by the owner.** V2_6 passed 1 of 9 retention tests. Portfolio, corrected fills, stressed costs: 2025–26 −0.121R (222 trades); 2019–26 +0.003R (872 trades), PF 1.01, drawdown 31.5R. See `v2_6_contemporary/RESULTS.md` and E-50.
- **V2_6 is closed definitively.** No repair, variant or follow-up.
- **HTC-A/B unchanged.** V2_6 did not improve on HTC-A alone.
- **2025 to 2026-12-18 is now also used for V2_6.** Sessions after 2026-12-18 were not requested by this evaluation.
- **The original objective is unchanged and has not been achieved.**
