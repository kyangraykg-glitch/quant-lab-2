# ASPS reconciliation record

**Date:** 2026-12-27. Differences between earlier records and the draft governing methodology. **Nothing here has been silently resolved, and no earlier record was edited.**

**Treatment:** *Clarified* = the records agree once read correctly. *Flagged* = both versions are shown. *Owner decision* = see [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).

## 1. Discrepancies

| # | Topic | What the records say | Treatment in the draft | Decision |
|---|---|---|---|---|
| **D-01** | **Missing source documents** | The directive refers to earlier proposed Sections 0–13, a six-question framework and "Priority 3". A repository-wide search finds none of them | Included only as the directive restates them. Not verified against the originals | A-10 |
| **D-02** | **Data registry is out of date** | `data_expansion/registry.csv` still lists all 2025–26 data as "final holdout (locked)". Amendment 3 (`053fb17`) and later ones released SPY and QQQ, which were then evaluated. It has no rows for the 40 stocks | §16 uses the allocation records | A-8 |
| **D-03** | **HTC-B observation** | `GOVERNING_OBJECTIVES.md` says "HTC-A/HTC-B prospective observation (HTC-A from 2027-01-04)". The approved protocol, its configuration and its runner cover HTC-A only. Two reviews call B "observable alongside". The latest directive keeps the start date and 30-trade review for both, "subject to verification against their governing protocols" | **Verified for A. Not supported for B.** Stated in §14 | **A-3** |
| **D-04** | **HTC manual checklist** | Section 9 of `HTC_STRATEGY_SPEC.md` tells a trader to act on a 1-hour close and move the stop to entry after the first target. Section 11 (owner's corrections) removed the breakeven stop, and the frozen candidate uses 30-minute bars | §13 warns the reader. The frozen file is not edited | A-9 |
| **D-05** | **Stop widening** | The rule says never widen artificially. V1 and V2 widened narrow stops to a floor. HTC and SR use a fixed 0.10 ATR buffer; V3 and B1 reject narrow stops; B1 V4 used a deeper structural point | *Clarified.* A declared buffer, a structural choice made in advance and a *rejection* are not widening. V1 and V2 did breach the principle, and are closed | None |
| **D-06** | **Drawdown limit and win-rate minimum** | Governing objectives: ≤ 15R *preferred*; win rate ≥ 50% *conditional minimum*. HTC, HTC2 and HTCX contracts treat 15R as a pass/fail criterion; HTC v1 required 65% wins, HTC2 50%. No record defines the "condition" | Frozen contracts keep their own values. §1 uses the governing wording | A-6 |
| **D-07** | **30-trade review and data permission** | Protocol: about 4 years at 7 trades a year. History is 6.6 a year; the last two years gave 9 trades in total. Permission ends 2031-12-31. No rule says what the review decides | Shown in §14 | **A-4** |
| **D-08** | **HTC-A's class** | The observation protocol (2026-12-20) calls it PROMISING. The consolidated evaluation later that day classed it REMAIN_CLOSED | *Clarified.* Both stand: PROMISING under HTC2's 2016–21 test; REMAIN_CLOSED under the consolidated 2016–2026 test. The later class is the current one. Observation continues by owner decision, not because of a pass | A-5 |
| **D-09** | **SR: class against closure** | Frozen class: long PROMISING, bearish UNSUCCESSFUL. The spec lets the owner decide on one improvement. The audit recommended closure. `SR_RESULTS.md` and `PROJECT_STATUS.md` say the decision is awaited. The new directive says "no reopening Structural Recovery as a standalone strategy" | The class and the decision are separate facts. The class is unchanged. The directive is read as the owner's decision to close | A-2 |
| **D-10** | **Account rules and frequency** | The objectives keep "at most 3 trades a week" and "one position at a time" as measurements. The owner also wants every qualifying setup evaluated and no quota | *Clarified.* Account rules measure; they never limit the setup book or define a strategy | None |
| **D-11** | **SPY/QQQ 2025–26: used or untouched?** | Amendment 3 released it "for the six named candidates only". Later amendments used it for the account simulation and pullback tests. The observation protocol still says 2025-01 to 2026-06 was "never requested" and outcomes are "unread" | Treated as **spent** for independent confirmation. The protocol's wording was true when written | A-8 |
| **D-12** | **Candle quality** | `rule_attribution` calls two candle rules "(1) Positive, small, historical only" and "worth preserving". Later B1 reviews found no separation, and the 5-minute version failed. A separate area study found AUC 0.76, but for a label sharing the same bars | Classed **Inconclusive**, with both sides (E-08). No candle rule is carried forward as mandatory | None |
| **D-13** | **Different B1 and V3 totals** | B1: +88.38R or +89.7R; −21.29R or −20.1R. V3_D: +74.51R or +86.46R; +0.305R or +0.221R for 2022–24 | *Clarified.* The first of each pair is the portfolio book and the second the setup book, except V3_D 2022–24, where +0.305R is setup and +0.221R portfolio. All recalculated from ledgers | None |
| **D-14** | **"Abandon" wording** | `PROJECT_REVIEW_2026-12.md` §3.4 says abandon areas, trendlines, intraday entries and SPY/QQQ shorts. `STRATEGIC_REASSESSMENT.md` §4 says "retire permanently", and was corrected the same day to mean implementations. The owner's objectives keep intraday and bearish trading | Read as closing *implementations*. Concepts stay open but unproven, and must pass §18 | A-1 |
| **D-15** | **The +0.10R test** | Used by HTC, HTC2, HTCX and SR. Other work used other gates: ERC +0.05R; HCR +0.05; P-MR3 twice its cost, in ATR | Kept where frozen. Not universal. Separate from +0.30R expectancy | None |
| **D-16** | **"PROMISING" means different things** | HTC v1 needed 55% wins and +0.15R. HTC2 and HTCX 45% and +0.15R. SR only a positive portfolio with a directional pass | The label is always quoted with its test. SR's bar was too low, as its report says | A-7 |
| **D-17** | **An older prospective protocol** | V2_6 has a frozen prospective protocol starting 2026-12-07, and `docs/PROJECT_STATUS.md` calls V2_6 the prospective benchmark and V3_D the "current development benchmark". No observation was ever recorded, and the scheduled workflow is not on `main`. ASPS status calls prior protocols "preserved and inactive" | Treated as inactive. V3_D's benchmark role ended with the corrected result | A-9 |
| **D-18** | **ERC status** | The preliminary report says the full 40-stock run decides. The run was put on hold; the directive now rules out earnings development | Recorded as "preliminary, no verdict, stopped by the owner". Not called a failure | A-9 |
| **D-19** | **Reserved replay sessions** | Registry: 260. Protocol R: 125 more. The consolidated evaluation counts 5 in 2025–26. Total 390, not the 385 in recent working notes | §16 lists all three. Counts only; the manifest stays sealed | None |
| **D-20** | **Early ground rules** | `LESSONS.md` says TEST 2020–2026 was "never run", and "no paper trading for now". Lab 2 later used that period once; HTC-A paper observation was approved later | *Clarified.* Superseded by later owner decisions | None |
| **D-21** | **Frequency** | Objective: 2–3 trades a week. HTC contracts required only 6 a year | HTC passed its own frozen test and still misses the ASPS objective. §20 shows this | None |
| **D-22** | **"HTC is profitable"** | The project review calls HTC the only family that "survives every test we have". The 2025–26 clause, HTCX and the drift adjustment qualify that | Stated as Directional, with the contrary evidence beside it (§8) | None |

## 2. What the new document changes compared with earlier ones

| Earlier governance | Draft |
|---|---|
| Objectives list only | Full methodology with objectives **unchanged** |
| "Premise first": a directional advantage must come before anything else | **Wider:** an advantage may also come from payoff, timing, risk geometry, selectivity or management, each with suitable evidence. Per the owner's directive. Separate verdicts guard against misuse |
| Concepts "abandoned" | Implementations closed; concepts open but unproven |
| Six-question framework (not in the repository) | Nine questions |
| Reserved-data rules spread across amendments | Seven conditions in one place |
| Research may continue by default | Maintenance is the default |

## 3. What was deliberately not changed
Frozen contracts and checksums; classifications; ledgers; HTC-A's protocol; `registry.csv`; `GOVERNING_OBJECTIVES.md`; earlier reports.
