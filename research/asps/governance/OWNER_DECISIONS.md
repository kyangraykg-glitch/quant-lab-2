# Owner decisions

**Updated:** 2026-12-27, after the owner's final governance approval.

## 1. Decision record

| # | Decision | Status, 2026-12-27 | Owner's terms | Put into effect in |
|---|---|---|---|---|
| **A-1a** | Governing document | **Approved** | Subject to final integrity checks, which passed | Revision 5, §21 |
| **A-1b** | Meaning of maintenance | **Approved** | Not tied to HTC's timetable | §20 |
| **A-1c** | Nine-question framework | **Approved, qualified** | Two pages is a default. Counts, cost ratios and condition limits are guidance. Closed items without a reopening policy need owner approval. Good reasoning does not establish profit. Evaluation in proportion to the question | §18 |
| **A-1d** | Seven reserved-data conditions | **Approved** | — | §16.2 |
| **A-1e** | Implementations against concepts | **Approved** | — | §15 |
| **A-2** | Structural Recovery closed as standalone | **Approved** | Classes and evidence preserved | §6.3, §15 |
| **A-3, A-4** | Drafting of the HTC-B protocol and review framework | **Complete** | Now A-11 and A-12 | — |
| **A-5** | HTC-A's description | **Approved** | "Frozen candidate under prospective observation; latest classification REMAIN_CLOSED" | §14 |
| **A-6a** | Objective hierarchy | **Approved** | — | §1 |
| **A-6b** | 15R drawdown | **Approved** | Preferred. Exceptions need explicit owner acceptance | §1 |
| **A-6c** | Win rate | **Decided against the proposal** | HTC's conditional decision is *not* universal. 65–75% preferred; frozen minimums kept; exceptions need explicit approval | §1 |
| **A-7** | Checks for future evaluations | **Approved, qualified** | Concentration and matched controls yes. A confidence bound only where the design, sample and dependence justify it | §19 |
| **A-8** | Data registry | **Approved and applied** | Dated corrections; earlier rows kept | `data_expansion/registry.csv` |
| **A-9** | Notes on old records | **Approved and applied** | — | [Notes](A9_NOTES_PENDING_FINAL_APPROVAL.md) |
| **A-10** | Original outline | **Reconciled** | Unavailable sources stay unresolved | [Reconciliation](OUTLINE_RECONCILIATION.md) |
| **A-11** | HTC-B comparison | **Approved** | Record only. Shared entries are not independent. Clustering allowed for. Must pass integrity checks before use | [Protocol](../htc/HTC_B_OBSERVATION_PROTOCOL.md) |
| **A-12** | 30-trade review | **Approved, clarified** | Eight clarifications (part 2) | [Framework](../htc/HTC_30_TRADE_REVIEW_FRAMEWORK.md), [methods](../htc/HTC_REVIEW_BENCHMARK_METHODS.md) |
| **A-13** | HTC observation materials | **Approved** | Includes a narrow recording-integrity correction. 17:00 is a precaution, not a verified solution | [Notice](../htc/HTC_CHECKLIST_SUPERSESSION_NOTICE.md), [card](../htc/HTC_A_OBSERVATION_CARD.md), [addendum](../htc/PAPER_OBSERVATION_ADDENDUM_1.md) |
| **Priority 3** | Whether a material opportunity remains | **Authorized as an assessment only** | No backtest, premise study, data, optimization or implementation | §20 |
| **Portfolio threshold** | Material underperformance | **Approved** | Below +0.30R, below 1.75, or above 15R without owner acceptance. Not the same as unprofitable | Framework §4 |
| **Repeat requests** | Re-reading observation bars | **Approved** | Integrity checks only. Same instruments, period, timeframe and source | `allocation_amendment_10.json` |
| **Recorder defect** | `paper_observe.py` with no candidate | **Approved, corrected** | Strategy logic unchanged | [Correction 1](../htc/HTC_RECORDER_CORRECTION_1.md) |
| **Commit and push** | Final package | **Approved** | This branch only; no merge | — |

## 2. A-12 clarifications

| # | Owner's clarification | Where |
|---|---|---|
| 1, 2 | Main criteria and the best-three-trades check approved | Framework §4 |
| 3 | Discontinuing is an operating decision, not proof of a negative average | §1, §4 |
| 4 | Period-dependence flag approved | §5 |
| 5 | Benchmark methods drafted and fixed. Run only at the review, with data permission | §6 and the methods file |
| 6 | At most one further review; any data extension is separate | §8 |
| 7 | 2031 count-only and insufficient rules approved | §9 |
| 8 | Both books reported. Material portfolio underperformance prevents an unqualified recommendation. Yearly consistency and frequency stay unresolved | §2, §4 |

The one-in-twelve figure is described as an illustrative simulation of selected criteria, not the review's calibrated false-pass rate (§7, §11).

## 3. What still needs you

| # | Question | When |
|---|---|---|
| 1 | Where the daily observation runs | Before 2027-01-04 |
| 2 | Data permission for the matched-control and buy-and-hold comparison | At the 30-trade review |

## 4. Not authorized
New strategy work, historical evaluation, backtests, optimization, earnings research, other market-data access or live trading.

---

# Earlier decision paper, kept as a record

*The text below is what was put to the owner before these decisions. Its recommendations are superseded by part 1.*

## 2. Decisions with a date

### A-13. Corrected HTC observation materials
[Full comparison and proposed texts](proposed/HTC_OBSERVATION_RECONCILIATION.md). Parts: **(a)** a notice that the old checklist is superseded; **(b)** a corrected card; **(c)** an addendum on how to run the approved protocol.
- **Evidence:** the checklist uses a 1-hour trigger and a stop moved to entry. The frozen code uses 30 minutes and leaves the stop alone. Separately, running the download too soon after the close could save an incomplete final bar that is never replaced.
- **If you accept:** three new files are added. No frozen file, rule or approved protocol is edited.
- **If you reject:** the old checklist stays as the only step-by-step guide. HTC-A's recording still uses the frozen rules, but the partial-bar risk has no agreed safeguard. Running later in the day should reduce it; that has not been verified.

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
- **Received:** the definition of Priority 3, now in §20. Priority 3 stays unauthorized until A-1 is approved.
- **Optional:** the six questions, your Pine V2 script, your written chart-reading method, and earlier directives.
- **If you supply them:** I compare them with the draft and list differences. Nothing is tested.
- **If you do not:** the gaps stay recorded, and the document says so.

## 5. Not requested
No new strategy, test, data access, change to a frozen candidate, Priority 3 work or live trading.
