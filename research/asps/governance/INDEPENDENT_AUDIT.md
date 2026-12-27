# Independent critical audit

**Audited:** revision 1 of the draft (commit `0d5e91e`), 2026-12-27. **Reviewer:** a separate AI reviewer that did not write the draft, worked from the records and changed no file. **Part 1** is the author's response. **Part 2** is the reviewer's report, with only heading levels changed; its section and file references are to revision 1.

## Part 1. What was done with each finding

I checked the main claims against their sources. All nine material findings were correct and are fixed in revision 2.

| Finding | Action in revision 2 |
|---|---|
| **M1** The sequence allowed mechanics to be built before an advantage was measured | Fixed, §18. The most important correction |
| **M2** A second "governing architecture" file was missed | Fixed: §0, §5, D-23, A-1a, A-9 |
| **M3** §1 left out the objective sentence and mixed sources | Fixed: sentence quoted; items from the 2026-12-27 directive marked |
| **M4** V3's execution described wrongly | Fixed: V3 and B1 have separate columns, §11.2 |
| **M5** Drift warning gave the wrong period | Fixed, §4 and E-09 |
| **M6** Owner's 2026-12-20 win-rate decision not cited | Fixed: §1, D-06, A-6 |
| **M7** The nine questions had no pass standard and unclear entry | Fixed, §15 and §18. These are proposals for the owner (A-1c) |
| **M8** Closed list incomplete | Fixed, §15 |
| **M9** Wrong statement about the ERC audit code | Fixed, E-32 |
| **Minor 1–9, 11–16** | Fixed |
| **Minor 10** Option-data samples not listed | Fixed, §16.1 |
| **O1, O2, O4, O5** | Reflected in A-1, A-4 and A-7 |
| **O3** SR closure stated before confirmation | Fixed, §6.3 |
| **O6** Authority order | Fixed, §0: a frozen contract changes only by a dated amendment that names it |

**Not fully adopted**
- **Length.** HTC figures still appear in §12, §14 and §20, because each supports a different decision. The duplicate in §7 was removed.
- **Minimum counts and cost ratios** are starting points in §18, not limits. No evidence supports fixed values.

**Closing check.** The full report is in [`SECOND_AUDIT_AND_CORRECTIONS.md`](SECOND_AUDIT_AND_CORRECTIONS.md). The same reviewer then checked revision 2. It found M1–M9 substantively fixed and no frozen class or contract value changed. It raised one more material point and seven small ones:
- *Material:* the new measurement step had no frozen test or review before it. Fixed in §18, which now also says what scope approval does and does not authorize.
- *Minor:* wording in §1, §7, §14, §15, §18 and §20. All fixed.
- Its verdict was that the draft is fit to present once the material point is corrected. These last edits are the author's and have not been reviewed again.

**Still open**
- The reviewer worked from a condensed version of the owner's directive, so the exact wording was not independently compared.
- Controls, confidence ranges and signals were compared with reports, not re-derived.
- Author and reviewer are both AI and may share blind spots. The owner's reading is the final check.

---

## Part 2. The reviewer's report

### Independent audit: ASPS draft governing methodology, revision 1

#### Overall verdict
**Not ready to approve. Fixable in one revision.** The figures are very good: every ledger headline I recomputed with my own script matched. The faults are in rules and records:
- the approved sequence allows the central historical error to be repeated;
- an older document that calls itself the "governing architecture" is not mentioned;
- several statements about the repository are wrong;
- the nine-question gate has no usable pass standard.

Paths are relative to `research/asps/` unless noted.

#### MATERIAL: fix before approval

**M1. §18 "What passing means": the sequence permits the central historical error.**
- It runs: scope → specification frozen → opportunity count → one evaluation. A full set of mechanics can therefore be built and frozen before any advantage is measured. §2 names exactly that as the central error.
- Sources: `STRATEGIC_REASSESSMENT.md` §6 (premise gate before any rule) and `PROJECT_REVIEW_2026-12.md` §1.7 (the same mistake repeated in B1 V4, D5, DSC, FBR and HCR).
- `RECONCILIATION_RECORD.md` part 2 describes the change only as "wider". It is also weaker, because the stage disappeared.
- **Fix:** add a stage after the count: "measure the claimed advantage, by the test suited to its type in §2, against matched entries; fail = stop". For payoff or management claims, use identical entries.

**M2. A rival "governing" document is missed.**
- `reports/adaptive_strategy_implementation_spec.md` opens: "Status: Governing architecture for subsequent strategy development". `README.md` lists it as "Governing architecture … Current specification", and `INTEGRATION.md` line 13 calls the folder "Governing design".
- It already defines market, opportunity and position intelligence, which §5 covers without citing it. Neither the draft nor the reconciliation record mentions it. After approval, two documents would claim to govern.
- **Fix:** add a D-entry, state in §0/§21 that it becomes history on approval, cite it in §5, and add the README pointer to A-9.

**M3. §1 omits the actual objective.**
- The first line of `GOVERNING_OBJECTIVES.md` is "an original, consistently profitable, adaptable trading strategy that the owner can reproduce manually and eventually automate". "Original" and "adaptable" do not appear in §1.
- §1 also says everything in it is "preserved from the owner's directive of 2026-12-23". These items are not in that file:
  - "never a quota";
  - "PF 2.00+ preferred" (it is in the HTC spec);
  - the priority order when objectives conflict (no source found in the repository);
  - the "Required" labels.
- They may come from the 2026-12-27 directive. **Fix:** quote the objective sentence and give each added item its own source and date.

**M4. §11.2: the V3 entry is wrong.**
- The shared "B1 / V3" column says "one minute later, limited price". That is true of B1 only.
- V3's corrected execution is a **market order with no limit and no cancellation** (`consolidated/protocol.json`, `corrections_applied`; `CONSOLIDATED_RESULTS.md` §6 item 4).
- **Fix:** split the column.

**M5. §4 drift warning: wrong period and wrong instruments.**
- It says "From 2016 to 2021, random long entries earned about +0.09 to +0.12R". The source is Lab 4: TSLA, GLD, PLTR, AAPL and NVDA, **2016–2024** (`docs/lab4_findings.md`). The draft's own E-09 has it right.
- **Fix:** correct it and add in-family controls: SPY/QQQ +0.11R (A) and +0.05R (B); SR stocks −0.03R. Drift is not one number.

**M6. D-06 says "No record defines the condition" for a 50% win rate. A relevant owner decision exists and is not cited.**
- `htc/PAPER_OBSERVATION_PROTOCOL.md`, owner decision 2026-12-20: 65–75% stays preferred; HTC's "about 50% is accepted for continued observation, given its expectancy, profit factor and drawdown". `docs/research_ledger.md` repeats it.
- **Fix:** cite it in §1, §14, D-06 and A-6. It is HTC-specific, so A-6 should ask whether to generalize it.

**M7. The gate has no pass standard, and entry to it is unclear.**
- §18: "a fail or an unresolved unclear stops the proposal". Question 5 does not say whether strong contrary evidence is a fail. Read strictly, it would have stopped HTC (see the framework test).
- §15 defines new evidence as "information that did not exist when the pathway closed", then gives "a materially different situation" as an example, which is not information. §20 lets only new evidence reach §18. So it is unclear whether a never-tested concept (daily-scale areas, a daily bearish idea) may enter.
- **Fix:**
  - Write one line per question on what passes. For Q5: "contrary evidence is stated and the proposal explains why it may not apply".
  - State two entry routes: a closed implementation needs new evidence; a never-tested concept needs only the nine questions.
  - Say who decides when author and reviewer disagree.

**M8. §15's closed list is incomplete.**
- It omits pathways §6.3 shows as failed or infeasible: DSC, HCR, H1, H2, ASRM, Strategy A, Family B, revised breakout, Protocol S, capped entry and V2_6. A reader could think they are open.
- **Fix:** add "and every implementation listed as failed, infeasible or closed in §6.3".

**M9. E-32: "audit code not in the repository" is false.**
- `earnings/audit_prelim/{cmp,own,rest,stat}.py` are tracked, committed in `3d8923c`.
- `own.py` also imports the project's corporate-action and price-ratio functions, so those inputs were shared. **Fix:** correct the statement and add the same caveat used for SR.

#### MINOR: should fix

1. **§4 and E-12, cost comparison.** "From 5–10% of risk to about 2%" mixes bases: HTC's 1.6–2.3% is a share of *gross profit*. E-12 admits this; §4 does not. Like for like, HTC costs 0.015R a trade, about **1.5% of risk** (`CONSOLIDATED_RESULTS.md` §3.2).
2. **§13 HTC-A table (checked against spec §11 and `htc.py`).** The stop rises only **after the first target**, and only on a 4-hour higher low formed after entry. As written it describes HTC-B, which can raise its stop earlier. Also missing: entry at the next 30-minute open; cancel if that open is at or above the prior high, or at or below the stop; only the first trigger per correction counts.
3. **§8 omits two pieces of contrary HTC evidence.**
   - Price reached the prior high before the stop 41.9% of the time against about 41% from geometry alone, on the 10-ETF build (`htc/HTC_RESULTS.md`). The entry did not tilt that race.
   - The move after the prior high broke was no larger than approximate drift on 326 stock breaks (−0.03 ATR) and in SPY/QQQ 2016–21 (−0.07 ATR, 22 breaks). 2022–24 was +1.48 on 11 (`recovery/DIRECTION_2026-12-27.md`). This bears on "runners helped" (E-16).
4. **P-MR3 (§7, §8, E-30).** Add that the difference between pullbacks outside and inside bullish structure was **NOT REPEATED**, and that inside pullbacks were also positive (+0.11). The context was a development artifact.
5. **§14 and A-3.** The frozen selection rule chose A and found B ineligible (`htc/HTC2_RESULTS.md` §1). Say so where the owner decides on observing B.
6. **§8 "HTC's rules generalize".** +0.055R is the portfolio book and +0.061R is setup-book excess (setup expectancy +0.074R). Label the books.
7. **§1 table.** 45% row: 1.98R should be **1.97R**. "Nearly twice" at 50% is 1.75 times.
8. **D-19.** 385 is not an error. It is the correct count for 2016–2024 (`docs/RESEARCH_FINDINGS_AUDIT.md` §2). 390 adds five from 2025–26.
9. **D-02.** The registry line reads "final holdout (locked; **not untouched: Lab 2 test run**)". Quote it in full.
10. **§16 inventory, additions:**
    - SPY/QQQ 2025–26 was first exposed by the Lab 2 test run (2020-12-05 to 2026-12-04), not first by the 2026-12-20 release.
    - "40 stocks 2022–24" is at most 38: CELG data ends 2019-11 and AGN 2020-05.
    - SPY/QQQ option bars, sampled under amendments 4, 4a and 5, are not listed.
11. **Missed record conflict.** `htc/paper_observation.json` says "no replay exposure after 2024"; the consolidated run excluded five reserved sessions in 2025–26. No effect on observation from 2027, but log it.
12. **Missed: an unadopted stopping rule.** `PROJECT_REVIEW_2026-12.md` §7 advised stopping strategy development if P-MR failed. P-MR was then infeasible, yet Candidate B, P-MR3, IM, HTCX, ERC and SR followed on later owner directives. This is direct evidence about repeated failure. Record it.
13. **Version names.** "V4" in E-28 is B1 V4 on corrected execution; "V1–V4" in L-4 is the older Strategy line. "V3" and "B1 V3" also collide. Add a short glossary.
14. **E-28.** D5 −19.64R is the portfolio book; the reviews quote −21R (setup book). Add to D-13.
15. **E-38.** All four journal rows say "logged after the fact", not "two or more".
16. **§20 scorecard** has no row for manual reproducibility ("never tested") or for consistency (8 of 11 years positive).

#### OWNER matters

- **O1. A-1 bundles too much:** approval, maintenance, the framework, data rules and the reading of "abandon". Let the owner accept or reject each.
- **O2. A-4's suggested thresholds are weak at 30 trades.** With a spread of about 2R (standard error about 0.36R):
  - a worthless strategy averages +0.30R or more about 20% of the time (before the PF condition);
  - a true +0.30R strategy averages 0R or below about 20% of the time.

  The owner should see these odds before agreeing.
- **O3. SR and earnings.** §6.3 states as fact "closed by the owner" while A-2 still asks for confirmation. Say "closed under the 2026-12-27 directive; confirmation pending".
- **O4. +0.10R threshold.** `recovery/SR_SPEC.md` line 121 notes that random synthetic data gave +0.03R and +0.07R excess, so +0.10R alone can be chance. Ask whether future tests must also have a lower bound above zero.
- **O5. A-7** (day-weighting and geometry-matched controls) should be a condition of any future evaluation. Only the audit caught SR's concentration.
- **O6. §0 authority order.** The "most recent instruction" outranks frozen contracts. Require a dated, logged amendment, so a casual remark cannot change one.

#### CONFIRMED

**Recomputed with my own code, stressed:**
- HTC-A and HTC-B: all three periods and the total, both books, including average win/loss, drawdown, best-five share (52%) and spread (1.98R / 2.54R).
- V3_D and V3_E: historical and corrected, all of table 2a. B1 R3 and B1 T: all periods.
- B1: +89.65R (411) → −20.15R (217), and +88.38R (366) → −21.29R (201).
- SR long (941), bearish (1,545) and SPY/QQQ (34); 443 entry days; equal-day average −0.03R; EMA-aligned entries worse in six of six years.
- FBR (363), HTCX (520) and HTC v1 30-minute (191).

**`check_ledgers.py` is sound.** The B1 cost formula (R − 0.04/risk) matches the project convention, and drawdown correctly starts from zero. HTCX drawdown depends on tied exit times: I got 28.1R against 27.7R. That is immaterial.

**Checked against reports or contracts:**
- SR controls and intervals, the matched-short figure (−0.35R), P-MR3, IM, ERC, HCR (71.0% / 65.5%), DSC, SSS, APv1, MPO, Strategy A, revised breakout, V4;
- candle quality (−8.40R / −5.39R), breakeven and trailing (−56.2R / −10.3R), Lab 5, replay (0.30 / 0.39 / 0.45; 14 of 120), blind review (46.9%);
- HTC, HTC2 and SR contract values;
- time and power: 6.6 trades a year, about 4.5 years, ±0.6R, 2031-12-31 expiry.

**Data status:**
- Fetch logs show no price requests for TLT, XLE or GLD, none for the sector ETFs after 2021, and none for the 40 stocks' bars after 2021.
- AAPL, NVDA and TSLA were excluded from the 40, so no Lab 4 contamination.
- I found **no false "untouched" claim**.

**Fidelity:**
- The first principle, the recognition/anticipation statement, the historical-error statement, the seven edge sources, sections 0–21, the seven data conditions and the nine questions are all present.
- I found no frozen class changed.
- HTC-B's missing protocol (D-03) and the outdated HTC checklist (D-04) are correctly caught.

#### Five-perspective assessment

- **Profitable trader:** partly real. The §4 reading order and the "why should it pay / is there room" path are useful, and §3 changes where work starts. But every tool verdict in §4 is a research verdict, and the only worked example is a bullish swing. Add one short bearish or range example ending in *no trade*, clearly labelled as reasoning, not a rule.
- **Mentor:** §13 is the best section, honest that agreement was never tested. Item 2 above must be fixed, because someone would trade from that table.
- **Architect:** the layers are clear and nothing is stacked. The gap is that §5 ignores the earlier architecture (M2).
- **Quantitative researcher:** claims are cautious and sample sizes shown. The weak points are M1 and the lack of any minimum opportunity count or cost-to-move check. The project review proposed at least 15 events a year per instrument, moves at least 20 times cost, and at most three conditions. Offer these as defaults or explain leaving them out.
- **Auditor:** contradictions are shown fairly. The document diagnoses the causes of failure well but does not fully block them. Author and reviewer may both be the same AI; §19 says so.

**Restrictions:** well balanced. They close implementations and keep concepts open. M7 is the exception.

**Length:** about 7,650 words, plus 4,400 in companion files. It is readable, but status facts repeat in the brief, §6.3, §7, §8, §14 and §20. Keep HTC figures in §12 and refer to them elsewhere.

#### Framework test on past cases

- **DSC (6 setups):** the nine questions probably would *not* have stopped it. A daily target inside an intraday trade can be argued as "materially different". The opportunity count would have, after a full build. A cost and room check before building would have caught it earlier.
- **HCR:** should fail question 4, since DSC had just failed for lack of room. Question 5 also counts against it.
- **HTC v1:** at risk of wrongful rejection. The reassessment had called swing scale "materially different, but **not supported**". Under "unclear stops", the only candidate worth observing could have been refused. This is the strongest argument for M7.
- **SR:** passes the questions, reasonably. Its weakness was visible only through the A-7 checks.

**Conclusion:** the framework can say no to repeats. It cannot yet reliably say yes to a good idea, and it catches geometry failures late.

#### Limits of this audit
- I had only a condensed version of the owner's directive, so fidelity to its exact wording is not verified.
- I read no price data and ran no strategy code. Signals, controls and bootstrap ranges were compared with reports, not re-derived.
- Not independently checked: Lab 1; the $250,000 window count beyond its report; the 403-of-403 bearish SR match, which I found in no committed report.
- Sealed replay and chart-review files were not opened. A directory listing showed their names only.
- I share the author's likely blind spots as an AI reviewer. No repository file was changed.
