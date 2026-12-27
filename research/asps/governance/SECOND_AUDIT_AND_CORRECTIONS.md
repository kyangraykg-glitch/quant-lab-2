# Second audit and correction record

**Audited:** revision 2 of the draft, 2026-12-27, before it was committed. **Reviewer:** the same separate AI reviewer as the first audit, working from a condensed version of the owner's directive. **Part 1** is the author's record of what changed. **Part 2** is the reviewer's report, with only heading levels changed.

## Part 1. Correction record

All eight findings were accepted. The corrections went into commit `497fa0d` **without independent review**, which is why the owner asked for the [final re-audit](FINAL_REAUDIT.md).

| # | Finding | Before | After (`497fa0d`) | Later change (revision 3) |
|---|---|---|---|---|
| **1 Material** | The new measurement step had no frozen test and no review before it | "Define the situation; count" → "measure the claimed advantage" → "write and freeze the full specification" | A step to **freeze the measurement** (comparison, data, pass mark) and an **independent review** come first. A second review comes before the evaluation. Scope approval covers only the count and one measurement. Reused data is not independent confirmation | A table separates the minimum definitions needed to measure from full strategy building |
| **2 Minor** | §7 pullback statement too broad | "Short daily pullbacks recovered more than matched days" | Limited to pullbacks outside uptrends (P-MR3), noting that the difference did not repeat | None |
| **3 Minor** | Bearish trading listed as "never adequately tested" | "a daily bearish idea" | "a bearish idea materially different from SR's" | None |
| **4 Minor** | §15 said some closed items were in §6.3 when they were not | Listed as if in §6.3 | Protocol S, capped entry and V2_6 named separately | None |
| **5 Minor** | Entry to §18 described three ways | "New evidence → §18" | "Under §18's entry rules, if the owner asks" in all places. Author's additions disclosed in A-1c | Raising a limitation or new evidence needs no request; a proposal does |
| **6 Minor** | No outcome if an answer stays unclear | Not covered | Does not proceed unless the owner decides otherwise | None |
| **7 Minor** | "Required" labels in §1 not sourced | Unmarked | Marked as the author's reading, for the owner to confirm | None |
| **8 Minor** | §14 did not cite the 50% win-rate acceptance | Missing | Added, limited to HTC-A's observation | None |

## Part 2. The reviewer's report

### Closing check, revision 2

**Verdict: fit to present to the owner once item 1 is corrected. The rest are small wording fixes.**

M1–M9 are substantively fixed and agree with the sources, as are the minor findings, apart from the residues below. I found no changed frozen class or contract value.

#### MATERIAL

**1. §18 sequence: the new measurement stage has no frozen test and no audit.**
- The advantage is measured *before* anything is frozen. The comparison, data window and pass mark could therefore be settled after seeing results.
- §19 requires an independent audit "before any new evaluation is run". The sequence shows only one audit, after the final evaluation.
- "What passing means" says passing authorizes no testing. The sequence never says what "owner approves scope" does authorize.
- My original M1 fix also missed this.
- **Fix:** after the count, insert "freeze the measurement (matched comparison, data, pass mark) → independent review". State that scope approval covers only the count and this measurement, on named development data. Add a review before the one evaluation too. State that the evaluation is not independent confirmation if it reuses the measurement data.

#### MINOR

**2. §7, "Short daily pullbacks recovered more than matched days" is now too broad.** Candidate B was NOT SUPPORTED, and pullbacks inside uptrends were −0.31 in development. **Fix:** "Short daily pullbacks outside uptrends recovered more than matched days (P-MR3); the outside/inside difference did not repeat."

**3. §18 route 2, "a daily bearish idea" as "never adequately tested".** SR's bearish side used daily structure and failed on 1,545 setups. The phrase was mine, and it was too loose. **Fix:** "a bearish idea materially different from SR's".

**4. §15 last bullet.** It says the named items are listed in §6.3, but Protocol S, capped entry and V2_6 are not there. **Fix:** "…listed in §6.3, and also Protocol S, capped entry and V2_6", or add them to §6.3.

**5. Entry to §18 is stated three ways.**
- §18 allows two routes, both needing the owner to ask first.
- §20 "Maintenance" and the roadmap ("New evidence → §18") mention only new evidence and omit the owner's request.
- **Fix:** in both places, write "a proposal may enter under §18's entry rules, if the owner asks".
- The "owner must ask first" rule and the two-page limit are also author additions. Name them in A-1c.

**6. §18 judging.** An answer still *unclear* to both author and reviewer after its one return has no outcome. **Fix:** "If still unclear, it does not proceed unless the owner decides otherwise."

**7. §1 "Required" labels.** They are not in `GOVERNING_OBJECTIVES.md` and carry no †. Part 1 nevertheless marks M3 fixed. **Fix:** mark the source, or note "the Type column is the author's reading, for owner confirmation".

**8. §14 does not cite the owner's 2026-12-20 win-rate acceptance**, which M6 asked for. Part 1 correctly lists only §1, D-06 and A-6. **Fix:** add one sentence to §14.

#### INDEPENDENT_AUDIT.md

- **Part 1:** honest, apart from the M3 overstatement in item 7. Its "still open" list is fair. After these fixes, add a line recording this closing check.
- **Part 2:** I compared it by script with the report I delivered. It is identical except that heading levels were lowered. "Unedited" is fair; you could add "heading levels adjusted".

#### Limits

- I have only the condensed directive, so I could not confirm that the † items match its wording.
- I ran no strategy code, read no market data, opened no sealed files and changed no repository file.
- Revision 2 is uncommitted, and `INDEPENDENT_AUDIT.md` is untracked.
