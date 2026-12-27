# ASPS reconciliation record

**Date:** 2026-12-27. Differences between earlier records and the draft governing methodology. **Nothing here has been silently resolved, and no earlier record was edited.**

**Treatment:** *Clarified* = the records agree once read correctly. *Flagged* = both versions are shown. *Owner decision* = see [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).

## 1. Discrepancies

| # | Topic | What the records say | Treatment in the draft | Decision |
|---|---|---|---|---|
| **D-01** | **Missing source documents** | The directive refers to earlier proposed Sections 0–13, a six-question framework and "Priority 3". A repository-wide search finds none of them | Included only as the directive restates them. Not verified against the originals | A-10 |
| **D-02** | **Data registry is out of date** | `data_expansion/registry.csv` still lists all 2025–26 data as "final holdout (locked; not untouched: Lab 2 test run)". Amendment 3 (`053fb17`) and later ones released SPY and QQQ, which were then evaluated. It has no rows for the 40 stocks | §16 uses the allocation records | A-8 |
| **D-03** | **HTC-B observation** | `GOVERNING_OBJECTIVES.md` says "HTC-A/HTC-B prospective observation (HTC-A from 2027-01-04)". The approved protocol, its configuration and its runner cover HTC-A only. Two reviews call B "observable alongside". The latest directive keeps the start date and 30-trade review for both, "subject to verification against their governing protocols" | **Verified for A. Not supported for B.** Stated in §14. The owner approved drafting a comparison-only protocol on 2026-12-27 | **A-11** |
| **D-04** | **HTC manual checklist** | Section 9 of `HTC_STRATEGY_SPEC.md` tells a trader to act on a 1-hour close and move the stop to entry after the first target. Section 11 (owner's corrections) removed the breakeven stop, and the frozen candidate uses 30-minute bars | §13 warns the reader. Full comparison: 14 checklist differences, 5 in other text and 11 in the observation materials ([details](proposed/HTC_OBSERVATION_RECONCILIATION.md)). No frozen file is edited | **A-13** |
| **D-05** | **Stop widening** | The rule says never widen artificially. V1 and V2 widened narrow stops to a floor. HTC and SR use a fixed 0.10 ATR buffer; V3 and B1 reject narrow stops; B1 V4 used a deeper structural point | *Clarified.* A declared buffer, a structural choice made in advance and a *rejection* are not widening. V1 and V2 did breach the principle, and are closed | None |
| **D-06** | **Drawdown limit and win-rate minimum** | Governing objectives: ≤ 15R *preferred*; win rate ≥ 50% *conditional minimum*. HTC, HTC2 and HTCX contracts treat 15R as a pass/fail criterion; HTC v1 required 65% wins, HTC2 50%. On 2026-12-20 the owner accepted about 50% for HTC's observation "given its expectancy, profit factor and drawdown" (`htc/PAPER_OBSERVATION_PROTOCOL.md`). No record extends that to other pathways | Frozen contracts keep their own values. §1 uses the governing wording | A-6 |
| **D-07** | **30-trade review and data permission** | Protocol: about 4 years at 7 trades a year. History is 6.6 a year; the last two years gave 9 trades in total. Permission ends 2031-12-31. No rule says what the review decides | Shown in §14. Draft framework prepared | **A-12** |
| **D-08** | **HTC-A's class** | The observation protocol (2026-12-20) calls it PROMISING. The consolidated evaluation later that day classed it REMAIN_CLOSED | *Clarified.* Both stand: PROMISING under HTC2's 2016–21 test; REMAIN_CLOSED under the consolidated 2016–2026 test. The later class is the current one. Observation continues by owner decision, not because of a pass | A-5 |
| **D-09** | **SR: class against closure** | Frozen class: long PROMISING, bearish UNSUCCESSFUL. The spec lets the owner decide on one improvement. The audit recommended closure. `SR_RESULTS.md` and `PROJECT_STATUS.md` say the decision is awaited. The new directive says "no reopening Structural Recovery as a standalone strategy" | The class and the decision are separate facts. The class is unchanged. **Resolved:** the owner confirmed the closure on 2026-12-27. Older files that say "awaited" stay as written; the closing entry is in `PROJECT_STATUS.md` | Done (A-2) |
| **D-10** | **Account rules and frequency** | The objectives keep "at most 3 trades a week" and "one position at a time" as measurements. The owner also wants every qualifying setup evaluated and no quota | *Clarified.* Account rules measure; they never limit the setup book or define a strategy | None |
| **D-11** | **SPY/QQQ 2025–26: used or untouched?** | Amendment 3 released it "for the six named candidates only". Later amendments used it for the account simulation and pullback tests. The observation protocol still says 2025-01 to 2026-06 was "never requested" and outcomes are "unread" | Treated as **spent** for independent confirmation. The protocol's wording was true when written | A-8 |
| **D-12** | **Candle quality** | `rule_attribution` calls two candle rules "(1) Positive, small, historical only" and "worth preserving". Later B1 reviews found no separation, and the 5-minute version failed. A separate area study found AUC 0.76, but for a label sharing the same bars | Classed **Inconclusive**, with both sides (E-08). No candle rule is carried forward as mandatory | None |
| **D-13** | **Different B1 and V3 totals** | B1: +88.38R or +89.7R; −21.29R or −20.1R. V3_D: +74.51R or +86.46R; +0.305R or +0.221R for 2022–24 | *Clarified.* The first of each pair is the portfolio book and the second the setup book, except V3_D 2022–24, where +0.305R is setup and +0.221R portfolio. Likewise D5: −19.64R portfolio, about −21R setup. B1 and V3 recalculated from ledgers | None |
| **D-14** | **"Abandon" wording** | `PROJECT_REVIEW_2026-12.md` §3.4 says abandon areas, trendlines, intraday entries and SPY/QQQ shorts. `STRATEGIC_REASSESSMENT.md` §4 says "retire permanently", and was corrected the same day to mean implementations. The owner's objectives keep intraday and bearish trading | Read as closing *implementations*. Concepts stay open but unproven, and must pass §18 | A-1 |
| **D-15** | **The +0.10R test** | Used by HTC, HTC2, HTCX and SR. Other work used other gates: ERC +0.05R; HCR +0.05; P-MR3 twice its cost, in ATR | Kept where frozen. Not universal. Separate from +0.30R expectancy | None |
| **D-16** | **"PROMISING" means different things** | HTC v1 needed 55% wins and +0.15R. HTC2 and HTCX 45% and +0.15R. SR only a positive portfolio with a directional pass | The label is always quoted with its test. SR's bar was too low, as its report says | A-7 |
| **D-17** | **An older prospective protocol** | V2_6 has a frozen prospective protocol starting 2026-12-07, and `docs/PROJECT_STATUS.md` calls V2_6 the prospective benchmark and V3_D the "current development benchmark". No observation was ever recorded, and the scheduled workflow is not on `main`. ASPS status calls prior protocols "preserved and inactive" | Treated as inactive. V3_D's benchmark role ended with the corrected result | A-9 |
| **D-18** | **ERC status** | The preliminary report says the full 40-stock run decides. The run was put on hold; the directive now rules out earnings development | Recorded as "preliminary, no verdict, stopped by the owner". Not called a failure | A-9 |
| **D-19** | **Reserved replay sessions** | Registry: 260. Protocol R: 125 more. The consolidated evaluation counts 5 in 2025–26. The commonly quoted 385 is correct for 2016–2024; 390 adds the five. `htc/paper_observation.json` says "no replay exposure after 2024", which misses those five. No effect on observation from 2027 | §16 lists all three. Counts only; the manifest stays sealed | None |
| **D-20** | **Early ground rules** | `LESSONS.md` says TEST 2020–2026 was "never run", and "no paper trading for now". Lab 2 later used that period once; HTC-A paper observation was approved later | *Clarified.* Superseded by later owner decisions | None |
| **D-21** | **Frequency** | Objective: 2–3 trades a week. HTC contracts required only 6 a year | HTC passed its own frozen test and still misses the ASPS objective. §20 shows this | None |
| **D-22** | **"HTC is profitable"** | The project review calls HTC the only family that "survives every test we have". The 2025–26 clause, HTCX and the drift adjustment qualify that | Stated as Directional, with the contrary evidence beside it (§8) | None |
| **D-23** | **A second "governing" document** | `reports/adaptive_strategy_implementation_spec.md` calls itself "Governing architecture for subsequent strategy development", and `README.md` lists it as the current specification. *Found by the independent audit; missed in revision 1* | On approval it becomes history. §5 carries its layers forward. The file is not edited | A-1, A-9 |
| **D-24** | **Stopping rule not adopted** | `PROJECT_REVIEW_2026-12.md` §7 advised ending strategy development if P-MR failed. It proved infeasible, and six more evaluations followed under later owner directives | Recorded in §20 as evidence about repeated cycles. The later work was authorized; this is not a breach | None |
| **D-25** | **HTC specification against frozen code** | The specification measures the prior high from the last higher low, and asks for two rising confirmed swing highs. The frozen code measures it from the last confirmed daily swing high, and compares it with the swing high before the last higher low | The frozen code governs, as every HTC result came from it. The corrected card follows the code | A-13 |
| **D-26** | **Lab 1 records** | Drafts 1 and 2 called Lab 1 inaccessible. Its reports are in the project's first repository, `quant-lab` | *Corrected.* E-36 now cites the source. The conclusion is unchanged | None |
| **D-27** | **Maintenance as the default** | Drafts 1 and 2 said approval would put the project into maintenance. The owner has not agreed that ASPS must wait for HTC, or that no opportunity remains | *Corrected* in §20 | A-1b |
| **D-28** | **What HTC-A's observation permission covers** | Amendment 2 allows the bars for HTC-A recording only. HTC-B recording, matched controls and a buy-and-hold comparison would be new uses of the same bars | Raised in both drafts | A-11, A-12 |

### Updates after the owner's final review, 2026-12-27

The rows above are kept as written. Current state:

| # | Now |
|---|---|
| D-01 | Outline substance reconciled. Original wording still unavailable |
| D-02, D-11 | Dated corrections added to `registry.csv` (A-8) |
| D-03, D-28 | HTC-B comparison approved; `allocation_amendment_9.json` covers the reading of HTC-A's bars. Matched-control and buy-and-hold data permission is still to be granted at the review |
| D-04, D-25 | Notice, card and addendum approved and in `htc/` (A-13) |
| D-06 | 15R preferred, with explicit owner acceptance above it. HTC's win-rate decision is not universal (A-6) |
| D-07 | Review framework approved (A-12) |
| D-08 | One label approved (A-5) |
| D-14, D-27 | Approved as proposed (A-1e, A-1b) |
| D-16 | Checks approved without a universal confidence gate (A-7) |
| D-17, D-18, D-23 | Dated notes applied (A-9) |

## 2. What the new document changes compared with earlier ones

| Earlier governance | Draft |
|---|---|
| Objectives list only | Full methodology with objectives **unchanged** |
| "Premise first": a directional advantage must come before anything else | **Wider:** an advantage may also come from payoff, timing, risk geometry, selectivity or management, each with suitable evidence. Per the owner's directive. The advantage must still be measured before mechanics are built (§18), and separate verdicts guard against misuse |
| Concepts "abandoned" | Implementations closed; concepts open but unproven |
| Six-question framework (not in the repository) | Nine questions |
| Reserved-data rules spread across amendments | Seven conditions in one place |
| Development started from broad directives | Each development step needs its own authorization. Maintenance applies only if no proposal satisfies §18. Whether a material opportunity remains is left to Priority 3 |

## 3. What was deliberately not changed
Frozen contracts and checksums; classifications; ledgers; HTC-A's protocol; `registry.csv`; `GOVERNING_OBJECTIVES.md`; earlier reports.

## 4. Missing source materials

Searched: every branch of `quant-lab-2`, the `quant-lab` repository, and this session's own conversation record. Earlier conversations are not available here. **Nothing below has been reconstructed.** M-1 to M-4 and M-7 are sources our records refer to. M-5 and M-6 may never have been written; they are listed because the document needs what they would show.

| # | Missing source | How it is known | Effect on the governing document | Needed before approval? |
|---|---|---|---|---|
| **M-1** | **The earlier outline, Sections 0–13** | **Substance received 2026-12-27** as the owner's consolidated restatement. The original wording has not been supplied | Resolved in substance. Every requirement is traced in [`OUTLINE_RECONCILIATION.md`](OUTLINE_RECONCILIATION.md) | No |
| **M-2** | **The six-question framework** | The owner's restatement lists its six topics. Exact wording not supplied | Resolved in substance. All six topics are in the nine questions, which supersede them | No |
| **M-3** | **The definition of Priority 3** | **Received 2026-12-27.** The definitions of Priorities 1 and 2 have not been supplied | Resolved. Quoted word for word in §20. Its nine points match the nine questions in §18, so no requirement had to change | No. Priority 3 was authorized as an assessment on 2026-12-27 |
| **M-4** | **The Pine V2 strategy** (script or rules) | `account/ACCOUNT_RESULTS.md` lists it as "Candidate C", deferred | Your own strategy has never been read or tested here. The document cannot say whether it overlaps a closed pathway | No |
| **M-5** | **A written account of how you read a chart** | No record shows that one exists. The project holds only fitted rules, partial replay answers and ratings | The manual-to-system problem stays unresolved (L-1, Q-1) | No |
| **M-6** | **Records of real trades, written before the outcome** | No record shows that they exist. `journal/trades.csv` has four, all logged afterwards | Nothing can be said about your real trading results | No |
| **M-7** | **Original wording of earlier directives** (before 2026-12-27) | Reports summarize or quote them | Decisions such as accepting HTC's 50% win rate are cited from reports, not the originals | No, but useful for A-6 |

**Available but not a gap in the sources:** ERC was measured on 27 of 40 stocks and stopped by the owner. The sealed replay files exist and stay unopened by design.
