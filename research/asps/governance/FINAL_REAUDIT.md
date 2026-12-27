# Focused final re-audit

**Date:** 2026-12-27. **Audited:** revision 3 of the governing document, its companion files and the three HTC drafts (commit `201f3d3`). **Reviewer:** a separate AI reviewer that did not write this work and did not take part in the earlier audits. It was given **both owner directives in full**. It changed no file, read no market data and ran no strategy.

## Part 1. Result

**Nothing material remains, in the reviewer's final confirmation.** The package is fit for owner review. That is not approval.

It took three passes:
1. The re-audit found **7 material and 10 minor** problems.
2. A check of my corrections found **1 material and 3 minor** problems.
3. A last check confirmed those were fixed.

### The owner's eight points

| # | Point | First pass | After corrections |
|---|---|---|---|
| 1 | Prevents premature construction of detailed mechanics | Partly met | **Met** |
| 2 | Separates minimum definitions from full strategy development | Partly met | **Met** |
| 3 | Economic advantage is not limited to direction | Partly met | **Met** |
| 4 | Payoff, timing, risk geometry, selectivity and management recognized | Met | Met |
| 5 | Chart tools judged by their function | Met | Met |
| 6 | Profitable-trader perspective is substantive | Met | Met |
| 7 | Manual reproducibility stays first-order | Met | Met |
| 8 | Nothing frozen silently changed | Files met; text partly met | **Met** |

The reviewer stated the second-pass results for points 1, 2, 3 and 8. For point 8 it held back on one passage of text, which the final confirmation then cleared. Points 4 to 7 were not reopened.

### Material findings and corrections

| # | What was wrong | Correction |
|---|---|---|
| 1 | Question 6 demanded a full trade design *before* the advantage was measured. This was our central historical error in a new form | It now asks only whether a person can recognize the situation and make the claimed decision. The full design comes later |
| 2 | Question 2 could only be passed by directional ideas | Separate tests for direction, payoff, and timing, risk, selectivity or management |
| 3 | A runner added to a losing entry could pass, because it lost *less* | Such claims must also be positive after costs and compared with matched entries |
| 4 | The document gave some closed strategies a way back that the owner had not given | V3, B1, Structural Recovery, HTC expansion, IM, P-MR, earnings and relative strength need the owner to lift the closure first |
| 5 | The Structural Recovery closure was not yet in the status file and ledger | Entries added to both |
| 6 | My corrected HTC card would have picked different trades from the frozen code | Age, depth and new-high checks rewritten, then rechecked against the code |
| 7 | The 30-trade framework called one criterion "existing" when its method differed, and left out two contract criteria without saying so | Method specified, differences listed for approval |

The 10 minor findings were also corrected.

### Limits
- The checks were made by reading documents and code. The HTC card was not tested on charts or with a person.
- **The statement in Part 2 that running after 17:00 "is safe" is a judgement from reading code, not a verified fix.** See section 4a of the [HTC reconciliation](proposed/HTC_OBSERVATION_RECONCILIATION.md).
- Revision 3a (Priority 3 definition, the wording above, and the working behind the one-in-twelve figure) came after this re-audit.
- The reviewer did not recheck matched controls, the full data inventory, or the searches of other branches.
- This page was written after the final confirmation, so it has not been reviewed. Parts 2 to 4 reproduce the reports with only heading levels changed.
- The reviewer is an AI and may share the author's blind spots. The owner's reading remains the final check.

## Part 2. The re-audit report

### Focused re-audit of revision 3

**Verdict: fit to present for owner review once findings 1–7 are corrected or shown to the owner beside the package. Not ready to approve or freeze as written.**

| # | Item | Verdict | Main evidence |
|---|---|---|---|
| 1 | Prevents premature mechanics | **Partly met** | The §18 sequence now counts, freezes the measurement, reviews, then measures, before any build. But question 6 demands a full trade design earlier than that (finding 1) |
| 2 | Minimum definitions vs full strategy | **Partly met** | The table exists and is useful. Several rows cannot be measured as written (finding 3) |
| 3 | Not only directional | **Partly met** | §2 and the §18 table are right. Question 2's pass test is still directional (finding 2) |
| 4 | Other sources of edge recognized | **Met** | §2 names all of them, each with its evidence need |
| 5 | Tools judged by function | **Met** | §2 rule 1; §4 gives each tool's job, evidence and current use |
| 6 | Trader perspective substantive | **Met** | §3 (can stop a proposal), §4 reading order, §5 worked no-trade, §18 trader's case first |
| 7 | Manual reproducibility | **Met** | §13 standards and agreement test; L-1 and Q-1 stay open. One worked answer is wrong (finding 8) |
| 8 | Nothing silently changed | **Files: met. Text: partly met** | `ad73ec3`→HEAD has zero deleted lines, and all seven frozen checksums pass. But §18 loosens some closures (finding 4) |

#### MATERIAL

**1. §18 question 6 brings the central error back in.**
- It passes only when "the seven answers of §13 fit on one page". Those answers include the trigger, invalidation, rejection rules and management. A proposer must therefore design the whole trade before the advantage is measured, which contradicts "Minimum definitions, not a strategy".
- **Fix:** "Passes when: a person could recognize the situation and make the claimed decision by hand, in plain words. Parts the claim does not need are marked 'not yet designed'. All seven §13 answers are required only before the full specification is frozen."

**2. §18 question 2 and the "trader's case" are directional.**
- They require "who may be wrong or forced to act, and why price should move". A management, risk-geometry or selectivity claim (for example Q-7) cannot answer that, yet a fail stops the proposal.
- **Fix, add to both:** "For a timing, risk, selectivity or management claim: why this choice should keep more, or lose less, on trades already worth considering."

**3. The §18 minimum-definition table is incomplete, and a losing idea can pass it.** I tested it on four ideas.

| Idea | Result |
|---|---|
| SR "wait for EMA alignment" (timing) | Comparison is right, but no exit or holding period is defined, so nothing can be measured |
| Hypothetical closer stop (risk geometry) | Same gap: no exit or time limit |
| HTC-B against HTC-A (management) | Works |
| A runner on a losing entry (management) | **Passes** if it merely loses less, then proceeds to a full specification |

- The last case is what the owner's directive forbids: using management to disguise the absence of an advantage.
- **Fix, add below the table:** "Every row also needs one fixed outcome measure (exit or holding period) and stated costs. Selectivity needs a fixed set of trades to select from. For timing, risk, selectivity and management claims, beating the alternative is not enough: the resulting trades must also be positive after costs, and be compared with matched entries, before a full specification."

**4. §18 "Who may enter" weakens owner closures.**
- It says any closed implementation may return with new evidence plus the nine questions. The first directive gives that exception only to retest, FBR, SSS, MPO and APv1. V3/B1 optimization, standalone Structural Recovery, HTC expansion, earnings and the relative-strength pivot have none.
- **Fix, add:** "This route does not apply to V3, B1, standalone Structural Recovery, HTC expansion, earnings or relative strength. Those need the owner to lift the closure explicitly first."

**5. The A-2 closure is not recorded where the package says it is.**
- D-09 says "the closing entry is in `PROJECT_STATUS.md`". That file still says "Formal confirmation is decision A-2" and has no approval entry. The research ledger also still reads "Recommended".
- **Fix:** append a dated entry to both: closure confirmed by the owner 2026-12-27; long PROMISING, bearish UNSUCCESSFUL and all evidence preserved.

**6. The corrected HTC card would produce different trades from `htc.py`.**
- **Age (step 3):** the card counts sessions the evening before. `scan` counts to the *trigger* session. The card would wrongly reject the first session after the high and wrongly allow the 21st.
- **Depth (step 4):** the card checks only after the close. The code includes lows up to and including the trigger bar, so the card misses corrections that reach one ATR during the session.
- **New high (step 3):** the code blocks triggers for the rest of a session once price trades above the prior high. The card has no in-session check.
- **Fix, steps 3–4:** "Will the next session be 1 to 20 sessions after the prior high's session?" Then before step 7: "At the trigger close, recheck: price is at least one daily ATR below the prior high at its lowest since that high, including today; and today has not traded above the prior high. If not, this close does not count and does not use up the correction."

**7. 30-trade framework: criterion 5 is mislabelled "existing", and omissions are undisclosed.**
- HTC's C6 is a *month-block bootstrap* (5,000 draws, seed 0) on the *portfolio book*. The draft names no method, uses the setup book, and its odds use a simple normal formula.
- The contract's C5 (consistency by year) and C8 (at least 6 trades a year) are dropped without saying so. All its headline criteria apply to the portfolio book.
- "30 *more* trades" does not say whether the next review uses the new 30 or all 60. At 6.8 a year, 60 trades by the end of 2031 has almost no chance (about 0.004%), so this path conflicts with the deadline.
- **Fix:** specify the bootstrap or label it proposed; add a line stating the change of book and that C5 and C8 are omitted; define the second-review sample; state that a second review needs an extension.

#### MINOR

**8. §13, first answer.** "Last two swing highs and lows rising" is the old specification rule that D-25 and S4 say the code does not use. **Fix:** "the prior high is above the swing high before the last higher low, and that low is above the one before it".

**9. Checklist table misses its own item 1.** The same old uptrend rule is in checklist step 1 but appears only as S4. **Fix:** add as C14.

**10. S5 is not an inconsistency.** `open_risk_at` returns zero when the stop is at or above entry, as the specification says. **Fix:** remove it, or say only that breakeven is no longer automatic.

**11. S1 and the supersession notice omit two places.** The 1-hour trigger is also in specification §2 (definitions of H and K) and §3 Rule T. **Fix:** name §2 and Rule T in both.

**12. Other card details**
- Step 11: the trigger-bar check uses the close *without* the $0.02.
- Step 15: the confirming close must come at or after the *second* bar after the low. The low must be in a 4-hour bar after the entry's own bar, and the reference high includes that whole entry bar.
- Step 16: the correction low is fixed at the trigger.
- Missing: a last-bar trigger enters at the next session's open; price at or below the stop exits everything; limits need $0.01 trade-through; the stop counts first.
- Step 5: add "since the prior high's session".

**13. Observation gaps missed**
- `paper_observe.py` never checks for missing bars or sessions.
- `htc2_freeze.sha256` does not cover `paper_observe.py`, `fetch_paper.py`, `gate.py` or `paper_observation.json`, so O2's fix leaves the runner unchecked.
- No script produces the "account book beside" that addendum item 3 promises.
- **Fix:** add these to section 4 and the addendum.

**14. Two rates for one count.** §14 uses 6.6 a year (portfolio) for the 30 trades. The framework uses 6.8 (setups), which is what is counted. **Fix:** use 6.8 in §14.

**15. §20 activity 3.** "Reading and assessing: standing" is the author's reading. The owner separated the activities but did not grant this. **Fix:** mark it as a proposal under A-1b.

**16. HTC-B draft §7.** It does not say what happens to a B trade still open when HTC-A's observation ends. **Fix:** follow it to its exit, or report it as unpaired.

**17. Matched control.** Amendment 2 limits warm-up bars to HTC-A recognition. The control's daily state may need them too. **Fix:** say so in framework §6.

#### Confirmed myself
- **Second-audit fixes:** findings 1–4 and 6–8 are in `497fa0d`. Finding 5 is resolved in the current text.
- **Partial-bar risk (O1):** real. The fetch ends 16 minutes before now, and the next starts 30 minutes after the last saved bar, so a partial bar is never replaced. After 17:00 is safe.
- **A/B table:** matches `simulate` and `simulate_full`. C1–C13 are otherwise correct.
- **Figures, with my own code:** HTC-A/B setup and portfolio headlines, 2025–26 results, concentration, and the 75 pairs (+0.25R; 26/14/35; correlation 0.96). Review odds agree within about 1 point (worthless strategy passes 8%; true +0.30R rejected 20%, passes 30%). Deadline odds are 78% and 9%. The §1 arithmetic is right.
- **Both drafts** otherwise cover every A-3 and A-4 requirement. Neither authorizes validation or live trading.
- **Owner positions:** A-1 to A-10 statuses are accurate. Maintenance is no longer tied to HTC. No text claims that no opportunity remains. "Priority 3" and the six-question framework are absent from this repository's records outside `governance/`.

#### Limits
- I ran no strategy code, read no market data and opened no sealed files. The card and partial-bar findings come from reading code, not testing.
- I did not independently re-check V3's room rule, the full data inventory, matched controls, or the searches of other branches and the first repository.
- `FINAL_REAUDIT.md` is linked but does not exist yet. Corrections made after this report are again unreviewed, and the owner should be told so.
- I am an AI reviewer and may share the author's blind spots.

## Part 3. The check of the corrections

### Closing check of the corrections (working tree)

I checked by reading code and text only. No strategy code was run, no market data or sealed file was read, and nothing was changed.

**Fitness:** fit to present for owner review once item A is corrected. Not approved or frozen.

| Finding | Status | Finding | Status |
|---|---|---|---|
| 1 Question 6 | Fixed | 10 S5 removed | Fixed |
| 2 Question 2 | Fixed (see B) | 11 Notice sections | Fixed |
| 3 Minimum table | Fixed (see C) | 12 Card details | Fixed (see D) |
| 4 Closures | **Partly** (see A) | 13 Observation gaps | Fixed |
| 5 A-2 recorded | Fixed | 14 Trade rate | Fixed |
| 6 Card logic | Fixed | 15 Activity 3 | Fixed |
| 7 Review framework | Fixed | 16 Open B trades | Fixed |
| 8 §13 uptrend | Fixed | 17 Warm-up limits | Fixed |
| 9 C14 added | Fixed | | |

**Card against `htc.py`:** steps 1–17 now match `context`, `scan`, `simulate` and `higher_low_events`, apart from the small points in D.

**Four test ideas through §18**
- **Waiting for EMA alignment:** now measurable. As a Structural Recovery variant, it stops at entry unless the owner lifts the closure.
- **Closer stop:** now measurable.
- **HTC-B against HTC-A as a management claim:** the comparison still works. As a proposal, it would need the HTC closure lifted.
- **Runner on a losing entry:** now fails, as it should.

#### Remaining problems

**A. MATERIAL: §18, third entry route.** It says "the owner's directives do not name" the other closed implementations. That is wrong for IM and P-MR. `GOVERNING_OBJECTIVES.md` (owner directive, 2026-12-23) lists both as "Closed to variation", and the first directive preserves existing closures. Replace the second and third bullets with:

> - **V3, B1, standalone Structural Recovery, HTC expansion or optimization (including HTCX), IM, P-MR, earnings and cross-sectional relative strength** have no such route. The owner must first lift the closure explicitly.
> - **Other closed implementations in §15** are treated like the first group. *This is a proposal (A-1c): the owner's directives set no reopening rule for them.*

Also add to the last item of §15's closed list: "(proposed reopening route: §18)". That list currently allows no exception for them.

**B. MINOR: question 2 groups payoff with direction.** It asks a payoff claim to say "why price should move", which sits badly with the note that payoff claims need not show directional prediction. Add:

> For a claim about payoff: it says why gains should be larger than losses, beyond what the chosen stop and target create.

Then remove "or payoff" from the first sentence.

**C. MINOR: the "positive after costs" rule**
- It does not say when the check happens, although scope approval covers only one measurement. Add: "Both checks are part of the same single, frozen measurement."
- It is a new pass condition but is not named in A-1c. Add there: "timing, risk, selectivity and management claims must also be positive after costs and compared with matched entries".

**D. MINOR: card wording**
- Step 8 says "check two things" but lists three. Use "check the following".
- If today has traded above the prior high, "Keep waiting" is misleading, because no trigger can count for the rest of that session. Add: "If today has traded above the prior high, stop for today and start again at step 1 after the close."
- Target fills: add "or if a bar after entry opens at or beyond it".

I found no other new errors or invented owner positions.

#### Verdicts on the owner's list
- **Item 1, prevents premature mechanics:** Met.
- **Item 2, minimum definitions against full strategy:** Met.
- **Item 3, not only directional:** Met, with wording fix B advised.
- **Item 8, nothing silently changed:** Met for files. All seven frozen checksums pass, and the status file and ledger were only appended to. The text is partly met until A is corrected.

**Limit:** any edits made after this check are again unreviewed. `FINAL_REAUDIT.md` should say so.

## Part 4. The final confirmation

### Final confirmation

**Nothing MATERIAL remains.** I read the corrected text in the working tree.

- **A, closures:** applied correctly. IM, P-MR and HTCX now need the owner to lift the closure first. §15 and §18 agree, and the route for other closed items is marked as a proposal.
- **B, question 2:** applied correctly. Payoff has its own test, consistent with the minimum-definition notes.
- **C, "positive after costs":** applied correctly in §18 and disclosed in A-1c.
- **D, card:** applied correctly. Steps 8 and the target-fill rule match my earlier reading of `htc.py`.

I found no contradictions within or between these sections. The changes touch only governance drafts, plus appended lines in the status file and ledger.

**Verdict:** fit to present for owner review. This is not approval or a freeze.

**Limits:** checked by reading only; nothing was run. `FINAL_REAUDIT.md` and any later edits are not covered.
