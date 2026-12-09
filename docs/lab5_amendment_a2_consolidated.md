# Lab 5 Amendment A2, consolidated revision (proposed, 2026-12-09)

Replaces all conflicting Addendum 1 language. Owner decisions of 2026-12-09 are recorded as decided;
items marked **PROPOSED** need approval. Nothing here is implemented except the PD1 blinding fix
(commit 828eadb, docs/lab5_replay_defects.md).

**Missing source documents.**
- **Amendment A2 Revision 2.** It defines EMA questions 1–9, the consolidation, weakening and compression states, the flat-slope band and question 8. It is not in the repo.
- **Stage 1B Revision 3.** Its full text is not in the repo either; only its decisions are summarised, in `docs/rules_lab5.md` section 11.

None of the missing text is reconstructed here. Revision 2 must be supplied before the EMA state specification can be frozen.

## 1. Decisions recorded

| # | Decision |
|---|---|
| D1 | **Q4 margin.** A fixed risk-difference margin of 0.05 (convention). There is no calibration slice; 2016–2017 stay in development. |
| D2 | **Q5 margin.** An AUC change of +0.03 (classification convention, not an economic margin). AUC is the primary endpoint; log-loss is descriptive. |
| D3 | **Q4 headline.** "EMA transitions precede structural confirmation", relative to matched controls. New-extreme and existing-extreme hits are reported separately; there is no new-extreme claim. |
| D4 | **Verdicts.** The six verdicts, with the precedence in section 4. |
| D5 | **Replay EMA history.** Primary: full causal history, via script-only access to the map and manifest at its own gate. Sensitivity: in-episode history only. No held-out EMA state is computed before C1/C2 are frozen. |
| D6 | **Gaps.** The exchange calendar decides. Early closes, holidays and scheduled closures are not missing data. |
| D7 | **Detectors.** S0–S6 stay provisional. Q4 and Q9 are blocked until the readiness gate in section 5 is passed. |
| D8 | **Ledger B horizon.** 5 sessions (Q65) is primary; 3 sessions is descriptive. |
| D9 | **Costs.** Gross outcomes are stored. Each report or gate applies exactly one named schedule: base 1c per side, stress 2c per side. V = gross − stress round trip. |
| D10 | **Model evaluation.** Chronological walk-forward is primary for Q5 and Q9; leave-one-year-out is descriptive only. All preprocessing and tuning happen inside training folds. |
| D11 | **EMA definitions.** The loose asymmetric alignment is primary; strict and mirrored are comparisons. The 10-bar established trend is a descriptive label only. The primary variant and k are fixed before any outcome is seen. |

## 2. Allocation (PROPOSED)

**Conflict.** The owner's ceiling assumes "up to 10 original hypotheses". The frozen plan has 14 original base tests: H1 ×2, H2 ×2, H3 ×2, H4 ×4 (BOS and CHoCH), H6 ×2, H8 ×2. Adding every new Ledger A item to them gives 14 + 12 = 26 base tests, over the 20-test planning ceiling.

**Proposed resolution:**
- Remove redundant items.
- Keep the 144 ceiling, counted in inferential tests.
- Give EMA tests one confirmatory test each (section 3).

| Ledger | Slot | Base tests | Status | Inferential tests |
|---|---|---|---|---|
| A | Originals H1, H2, H3, H4, H6, H8 (unchanged) | 14 | Frozen (plan section 5) | 84 (6 each) |
| A | Horizontal zones (support and resistance; multi-touch zones, distinct from H2's single swing level) | 2 | New, needs a frozen zone detector | 12 |
| A | Trendlines (respect and break) | 2 | New, needs a frozen trendline detector | 12 |
| A | Internal/external structure | 0 | **Dropped:** already tested by H1 (major vs internal break) and H4 | 0 |
| A | Replay-derived reservation | 2 | Reserved, unnamed, untouched by EMA | 12 |
| A | EMA Q4 (transition precedes 1H confirmation) | 1 | New, blocked on the 1H swing detector | 1 |
| A | EMA Q9 (EMA-informed selection vs structure only) | 1 | New, blocked on detectors | 1 |
| A | Open slot (Q8 may use only this) | 0 | Not created unless justified | 0 |
| B | EMA Q5 (reversal classification, AUC) | 1 | New | 1 |
| B | Horizontal-level swing | 1 | New, needs the zone detector | 3 |
| B | Trendline swing | 1 | New, needs the trendline detector | 3 |
| B | Structure swing | 1 | New, needs the swing detector | 3 |
| **Total** | | **A 22, B 4** | | **132 of 144** |

Notes:
- EMA uses 3 base tests (Q4, Q9, Q5), the maximum.
- Price-action base tests: 18 in Ledger A and 3 in Ledger B.
- A slot that fails its power gate returns to its own ledger only.
- Under the owner's 20-base-test cap, two new Ledger A tests would have to be dropped. The candidates are the 2 zone tests, which overlap partly with H2. I recommend keeping them, since horizontal levels are a stated priority.

## 3. Statistical plan and error budget (PROPOSED)

**Budget.** The current approved Tier 1 budget (FWER 5%: P 3.5%, I 1.5%) is replaced as a whole. It does not run alongside the new one.

| Family | Tests | Alpha | Procedure |
|---|---|---|---|
| Ledger A, P (pooled primaries) | 14 original + 4 new price-action + 2 reserved + Q4 + Q9 = 22 | 2.8% | Holm |
| Ledger A, I (SPY and QQQ separately, price action only) | 28 original + 12 new = 40 | 1.2% | Holm |
| Ledger B, P (pooled primaries) | 4 (Q5 + 3 swings) | 0.7% | Holm |
| Ledger B, I (swings only) | 6 | 0.3% | Holm |
| Combined FWER | | 5.0% | |
| Tier 2: robust1, robust2, regime (Ledger A price action) | 42 original + 18 new = 60 | FDR 10% | BY |

- **Effect on the originals.** Their pooled alpha falls from 3.5% to 2.8% and is spread over 22 tests instead of 14. The power gate (G2) will show the cost, and it may move some tests to estimation-only. This is the trade-off of D9 and the new slots.
- **EMA tests.** Q4, Q9 and Q5 each have one confirmatory test. Their SPY, QQQ, direction, variant, k and short-history results are descriptive and outside every family. They have no robustness or regime tests, because the variant is fixed in advance (D11).
- **Arithmetic.** 22 + 40 + 4 + 6 = 72 confirmatory tests, plus 60 Tier 2 tests. Total 132 (= 84 + 36 + 2 + 1 + 9).
  - Ledger B swings have pooled + SPY + QQQ tests only (3 each); robustness is descriptive.
  - The full test table is generated from `config/lab5.yaml` when this is approved.

**Methods per test** (existing machinery reused):

| Test | Statistic | Inference | Power requirement |
|---|---|---|---|
| Price action (A and B) | Δ vs matched controls (existing) | Week-block studentized bootstrap (existing) | Existing gate |
| Q4 | Risk difference in the pivot-in-window rate, transition − control | Same bootstrap | Minimum detectable effect ≤ 0.05 at the family's Holm alpha |
| Q9 | Walk-forward net-per-event difference, M1 − M0 | Permutation within day blocks and structure strata, M1 refit each time; session-cluster bootstrap interval | Same rule with M = stress round trip / median ATR15 |
| Q5 | Walk-forward AUC change | Session-cluster bootstrap | Minimum detectable AUC change ≤ 0.03 |

**Walk-forward.**
- Expanding training window, each test year in 2019–2024.
- The first training span starts where full state history is available.
- 5 sessions are purged before each test year.
- The replay reservation is excluded.

**Q4 window.**
- The next 4 completed regular-session 1H bars after the transition timestamp. The window may cross into the next session; the overnight period is not a bar.
- A window containing an invalid bar or a missing session excludes the event, which is counted.
- Controls follow the same rule and are matched on time of day.

**Ledger B, 5-session window.**
- Session 1 is the entry session, partial from the event bar's close.
- The window ends at the close of session 5.
- Opening gaps beyond a level fill at the open.
- A bar touching both sides in the same 1m bar counts as stop first, is labelled ambiguous, is excluded from the primary analysis and is counted.
- An event open at the end is unresolved (right-censored): kept, reported by state, and a third class in Q5's sensitivity analysis.

**Validation before any outcome is seen.**
- The permutation and bootstrap code is run on synthetic null data: independent data, AR(1) serial dependence, and same-day shocks hitting both symbols.
- It must reject at 0.05 ± 2 Monte Carlo SE.

**Verdicts.** Applied in order; the first rule that matches is the verdict. M is the margin and the interval is at the test's own alpha.

| Order | Verdict | Condition |
|---|---|---|
| 1 | Failed gate | The power gate failed before any outcome was seen |
| 2 | Meaningful harm | Interval upper end ≤ −M |
| 3 | Supported | Passes alpha in the positive direction and interval lower end ≥ +M |
| 4 | Detectable, below margin | Passes alpha in the positive direction and interval lower end < +M |
| 5 | Not supported (negligible) | Whole interval inside (−M, +M) |
| 6 | Inconclusive | Anything else, including a negative pass with upper end > −M, which is flagged "reverse-sign" |

**Warm-up.**
- An EMA needs 100 valid causal bars on its timeframe.
- Percentile features need 250 prior sessions. Full state is therefore unavailable until about January 2017; before that the state is "unavailable", with no shortened or backfilled window.
- Coverage is reported separately for raw alignment and for the full state classifier.

**Bars.**
- A bar with less than 50% of its expected minutes is invalid. An EMA does not update on an invalid bar, and no price is synthesised for it. State counters pause, and the next 20 valid bars are excluded from primary tests.
- A missing session restarts the warm-up.
- Partially covered bars (50–99%) are used and flagged.
- Sensitivity analysis: every partially covered bar treated as invalid.

**Costs.** Reword `docs/rules_lab5.md:265-267` to match D9, then re-hash. Tests cover:
- one schedule per report;
- no deduction from an already-net quantity;
- V = gross − 2 × base round trip.

## 4. Detector readiness and dependencies (PROPOSED)

Three separate stages, each with its own record:
1. **Experimentally frozen:** specified, causality-tested (`lab5_causality_check` method), hashed.
2. **Behaviourally checked:** agreement with the owner's charts or replay drawings, counts only.
3. **Statistically validated:** only through G4 tests.

Order of work, structure first. EMA does not shape any definition.

| # | Detector | Needed by | Basis |
|---|---|---|---|
| 1 | Causal 1H/4H swing pivots (confirmation time ≠ extreme time) | Q4, Q9, structure swing, H1–H4 | Choose from S0–S6 by gate G1's criteria, or define new; no edits to `lab5/structure/` |
| 2 | Horizontal zones and protected levels | Zones A, level swing B, Q9's nearest level | Merge rule over the swing pivots of #1 |
| 3 | Trendlines (anchors, touches, breaks) | Trendlines A, trendline swing B | New |
| 4 | Range boundaries and internal/external labels | H1/H4 slots, Q9 event type | Derived from #1 |

The EMA module (`lab5/ema/`) consumes detector outputs read-only. It can be built and synthetically tested in parallel, but Q4 and Q9 run only after #1, #2 and #4 are frozen.

## 5. Candidate rules, revised (not frozen)

Inputs:
- the authorised fitting-half evidence (redacted reports);
- the owner's documented statements (A2 objectives, the reasons written in the logs).

No new episode-specific owner feedback is used (PD1). Labels: **O** = observed, **S** = owner-stated, **I** = inference, **U** = unsupported assumption.

| Element | C1r (trend at first decision) | C2r (trend, wait for a key area) | Basis |
|---|---|---|---|
| Direction | 4h trend over 6 bars | Same | I: 6 of 8 longs were with the trend |
| Timing | First flat decision | Wait until the last close is within the existing merge tolerance (0.25 ATR15) of a drawn-type 4h pivot level; replaces C2's clock wait | S: "waiting to hit key area"; the tolerance reuses an existing constant (U) |
| State overrides | Hold in position; wait with an order pending | Same | O |
| Stop | 0.25 ATR15 beyond the adverse 4h pivot; fallback 6 ATR15 | Same | I (pivot); O (6 = observed median) |
| Target | Next 4h pivot; **no plan with reward to risk < 1** (the target moves to 1R, otherwise no entry) | Same | U, at the owner's instruction not to adopt inverted plans |
| Fades and sweeps at the open (3 shorts, 1 long against the trend) | Not modelled | Not modelled | Too few (4) to define; noted as a gap |

Cut:
- C2's 10:00 clock rule (no basis);
- the copied 1.8R fallback (an observed median, not a preference).

**Missing information.** A fade or sweep rule is not supported by the 4 examples available. More discovery data would be needed, under a separate protocol with a fresh split. It is not proposed now.

## 6. Roadmap

| Item | Status |
|---|---|
| PD1 redaction and tests | **Done** (828eadb) |
| Decisions D1–D11 | **Approved** |
| Allocation (section 2), budget (section 3), verdict order, readiness plan (section 4) | **Pending approval** |
| A2 Revision 2 text (EMA state definitions, Q1–Q9, Q8) | **Blocked: owner to supply** |
| Cost wording fix, rules re-hash, cost tests | Ready once approved |
| Detector #1 → #2 → #4 → #3, readiness records | Ready once approved |
| `lab5/ema/` with synthetic tests and counts-only census | Ready once approved and Revision 2 is supplied |
| Synthetic null validation of the bootstrap and permutation | Ready once approved |
| C1r/C2r code and fitting-half in-sample counts, then freeze and hash | Ready once approved |
| Held-out agreement evaluation (once, after the freeze; PD1 caveat) | Pending the freeze |
| Script-only map/manifest access for replay EMA states | Separate gate, after the freeze |
| G2 power gate, then G3/G4 outcome run | Blocked by the above; separate approval |
