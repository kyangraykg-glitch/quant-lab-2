# Decisions for the owner

**Updated:** 2026-12-27, after the owner's second directive. Nothing marked *open* is in force.

## 1. Summary

| # | Decision | Status | Recommendation |
|---|---|---|---|
| **A-1** | Approve the governing document | **Deferred by owner** | Review first |
| **A-2** | Close Structural Recovery as a standalone strategy | **Approved 2026-12-27** | — |
| **A-3** | Draft an HTC-B comparison protocol | **Drafting approved; draft delivered** | See A-11 |
| **A-4** | Draft a 30-trade review framework | **Drafting approved; draft delivered** | See A-12 |
| **A-5** | HTC-A's current label | Deferred | Accept |
| **A-6** | Meaning of the objectives | Deferred | Accept, in three parts |
| **A-7** | Three checks for future evaluations | Deferred | Accept |
| **A-8** | Update the data registry | Deferred | Accept |
| **A-9** | Housekeeping on old records | Deferred | Accept, in three parts |
| **A-10** | Supply missing sources | Deferred | Supply the outline and Priority 3 first |
| **A-11** | Approve the HTC-B protocol | **Open. Decide before 2027-01-04** | Approve |
| **A-12** | Approve the 30-trade framework | **Open. Decide before the first observed trade closes** | Approve |
| **A-13** | Approve the corrected HTC materials | **Open. Decide before 2027-01-04** | Approve all three parts |

## 2. Decisions with a date

### A-13. Corrected HTC observation materials
[Full comparison and proposed texts](proposed/HTC_OBSERVATION_RECONCILIATION.md). Parts: **(a)** a notice that the old checklist is superseded; **(b)** a corrected card; **(c)** an addendum on how to run the approved protocol.
- **Evidence:** the checklist uses a 1-hour trigger and a stop moved to entry. The frozen code uses 30 minutes and leaves the stop alone. Separately, running the download too soon after the close could save an incomplete final bar that is never replaced.
- **If you accept:** three new files are added. No frozen file, rule or approved protocol is edited.
- **If you reject:** the old checklist stays as the only step-by-step guide. HTC-A's recorded results are still correct, provided the script is run late enough in the day.

### A-11. HTC-B comparison record
[Draft protocol](proposed/HTC_B_OBSERVATION_PROTOCOL_DRAFT.md).
- **Evidence:** on the same 75 past setups, B averaged 0.25R more than A, with fewer wins (45% against 51%). In 2025–26 it did worse.
- **If you accept:** a small separate script is written and tested, and a short data amendment lets it read bars already fetched. B stays a record, not a candidate.
- **If you reject:** only HTC-A is recorded. B's results could be worked out later from the same bars, but would be labelled reconstructed.

### A-12. 30-trade review framework
[Draft framework](proposed/HTC_30_TRADE_REVIEW_DRAFT.md). Its section 10 lists every new item. You can accept or reject each.
- **Evidence:** the approved protocol says you review at 30 trades, but not what a result means.
- **If you accept:** the review can end in reject, inconclusive or consider further validation. It can never validate HTC or authorize live trading.
- **If you reject:** HTC-A is still observed, but results would be judged without a standard agreed beforehand.

## 3. The governing document

### A-1. Approve the governing document
Best decided after reading the document and the [final re-audit](FINAL_REAUDIT.md). Each part can be accepted separately.

| Part | If you accept | If you reject |
|---|---|---|
| **a. The document,** replacing the older "governing architecture" file | One governing document. Frozen contracts are unchanged | The 2026-12-23 objectives and frozen contracts still govern. Two files still claim to be the architecture |
| **b. The definition of maintenance.** It is a legitimate state if no proposal passes. It is **not** tied to HTC's timetable, and does not say that no opportunity remains | Activities are separated: upkeep, spotting limitations, considering evidence, and development. *My proposal:* the first three need no separate request; development always does | The boundary between review and development stays unwritten |
| **c. The decision framework.** My additions: what counts as a pass; the trader's case first; minimum definitions; measuring before building; a two-page limit; a proposal needs your request; timing, risk, selectivity and management claims must also be positive after costs and compared with matched entries; and which closed items may return with new evidence and which need you to lift the closure first | New ideas face one agreed test | Your nine questions stand, without agreed pass standards |
| **d. The seven reserved-data conditions** | One rule for all reserved data | Conditions stay spread across the data amendments |
| **e. "Abandon" in older reviews** closes implementations, not concepts | Intraday and bearish trading stay open as concepts | Older wording conflicts with your objectives |

## 4. Deferred decisions, in full

### A-5. HTC-A's current label
**Proposal:** "frozen candidate under observation; latest class REMAIN_CLOSED".
- **Evidence:** the observation protocol calls it PROMISING (2016–21 test). The later consolidated evaluation classed it REMAIN_CLOSED, because it lost slightly over 9 trades in 2025–26 (D-08, E-19 to E-21).
- **If you accept:** new documents use one label. Both historical classes are kept.
- **If you reject:** reports must quote both labels each time. Observation is unaffected.

### A-6. Meaning of the objectives
Your 2026-12-23 objectives give the numbers. They do not fully say which are limits and which are preferences.

| Part | Proposal | Evidence | If you accept | If you reject |
|---|---|---|---|---|
| **a. Labels** | Expectancy, profit factor, manual use and durability are *required*. A 65–75% win rate is *preferred*. Frequency is a *goal* | §1 of the document. "Required" is my reading | Future contracts use the same meaning | Each contract interprets them itself |
| **b. Drawdown** | 15R stays a preference. Anything above it needs your explicit acceptance | Your objectives say "preferred"; HTC's contracts used it as a limit (D-06) | A strong strategy with a 16R drawdown reaches you for a decision | You could choose a hard limit instead: simpler and stricter |
| **c. Win rate of 50–65%** | Acceptable only if expectancy, profit factor and drawdown all meet their objectives | You accepted about 50% for HTC on 2026-12-20, for those reasons. No record extends it further | One condition for every pathway | It stays an HTC-only decision, and other pathways need a case-by-case ruling |

No frozen contract changes either way.

### A-7. Three checks for any future evaluation
**Proposal, for each new contract:**
1. Results without the best days, and with every entry day weighted equally.
2. Matched controls that also match the trade's size and shape, not only its timing.
3. A lower confidence bound above zero beside any +0.10R test.

- **Evidence:** Structural Recovery passed its frozen test for longs, but fell from +0.14R to −0.03R when days were weighted equally, and its best 5 of 443 days carried the profit. Random data produced up to +0.07R in its calibration (E-33).
- **If you accept:** weak results are caught earlier. Some real but small advantages will also be missed.
- **If you reject:** such weaknesses are found only if an auditor thinks to look.
- It changes no past result. HTC's frozen contract is not altered.

### A-8. Update the data registry
**Proposal:** add dated rows to `registry.csv`, and treat SPY and QQQ from 2025-01-02 to 2026-12-18 as **used**, so not available for independent confirmation.
- **Evidence:** the registry still says "final holdout (locked; not untouched: Lab 2 test run)". Later amendments released that data and several candidates were evaluated on it. The 40 stocks are missing from it (D-02, D-11).
- **If you accept:** the record matches what happened. The only independent SPY and QQQ data left is new data as it arrives.
- **If you reject:** someone could mistake used data for untouched data. The governing document's own table is correct either way.

### A-9. Housekeeping on old records
Part (ii) of the earlier list, the corrected card, is now A-13.

| Part | Evidence | If you accept | If you reject |
|---|---|---|---|
| **i.** Mark the V2_6 prospective protocol inactive | It started 2026-12-07 on paper. Nothing was recorded, and V2_6 is closed (D-17) | One active observation: HTC-A | An unused protocol still looks live |
| **iii.** Mark earnings research "stopped, no verdict" | 27 of 40 stocks were run, then you stopped it (D-18) | It is not mistaken for a failure or a plan | Its status stays "on hold" |
| **iv.** Mark the old architecture file as history. *Only if A-1a is accepted* | `README.md` lists it as the current specification (D-23) | One architecture | Two |

Each is a dated note beside the old record. Nothing is deleted or rewritten.

### A-10. Missing sources
The exact list and effects are in [part 4 of the reconciliation record](RECONCILIATION_RECORD.md#4-missing-source-materials).
- **Most useful before you approve the document:** the earlier Sections 0–13 outline. You asked for its requirements to be included, and I can confirm only what your directive restates.
- **Needed before Priority 3 starts:** the message or document defining Priorities 1 to 3.
- **Optional:** the six questions, your Pine V2 script, your written chart-reading method, and earlier directives.
- **If you supply them:** I compare them with the draft and list differences. Nothing is tested.
- **If you do not:** the gaps stay recorded, and the document says so.

## 5. Not requested
No new strategy, test, data access, change to a frozen candidate, Priority 3 work or live trading.
