# SSS v1.1: critical specification and implementation audit

Scope: *SSS Consolidated Technical Specification v1.1*, reviewed against the pinned source (377cbd3), the inherited configuration and the recurring failures recorded in `docs/research_ledger.md`. Those failures are early or late entries, tight stops, giveback, IOC cancellation of winners, overnight dependence and the absence of any positive executable family other than the capped immediate breakout.

All evidence below is **synthetic**. No historical data was opened and no P&L claim is made. The counts come from `output/comparison.json` and from the five random synthetic worlds that the runner generates (seeds 3, 5, 7, 9, 11; 14 sessions each).

Each finding is classed as one of:
- **[FIXED]**: an implementation defect found and corrected here.
- **[SPEC]**: a property of the specification, implemented as written and reported rather than "fixed" with an invented rule.
- **[INTERP]**: a resolved ambiguity (the full list is in `UNRESOLVED.md`).

## 1. Summary for the reviewer

1. **The contextual layer changes decisions, mostly through branches 2 and 4. Branch 3 never changed an entry.** Across the five random worlds:
   - The contextual book filled 83 orders; the baseline filled 100.
   - 21 fills occur only in the contextual book and 38 only in the baseline.
   - Branch 2 (local conflict) changed the action of 43 distinct lineages.
   - Branch 4 (warning with opposing EMA) changed 71 distinct lineages.
   - Branch 4 blocked for unknown EMA in 25 distinct lineages.
   - Branch 3 (contested) produced 4 decision-row differences in one world and none of them changed an entry.

   Branch 3 is structurally almost redundant (§3.1). Following the spec, it is reported, not removed.
2. **Branch 4 is reachable, but mostly through stale evidence.** The spec sets no recency limit on attempts. In the random worlds, 24% of decisions carrying a warning had a first attempt more than one session (26 bars) old. This is a probable unintended restriction (§3.2).
3. **Opportunities never expire.** "Passage of time does not suffice" for a new lineage, and the spec defines no expiry for an existing one. 22% of entries came from lineages older than one session, and 3% from lineages older than three sessions (§3.3).
4. **"Wait for a changed executable plan" behaves like a resting limit order.** An event that fails economics stays entitled, and it enters on whichever later bar first makes the plan viable, usually after a pullback. 35 of 115 entry decisions (30%) were such reassessments (§3.4). The spec mandates this behavior. Whether it is intended is an owner decision.
5. **Tight episode-extreme stops persist.** The median intraday retest stop is 0.73 ATR15 (interquartile 0.50–1.16). The historical tight-stop failure therefore remains an empirical risk. No floor was added (§3.5).
6. **Seven implementation defects were found and fixed during synthetic verification (§4).** The serious ones were duplicate entitlements, a stale consumed impulse, and an invisible missing bar.

## 2. Pre-implementation review of the specification

| # | Clause | Finding | Class | Resolution |
|---|---|---|---|---|
| P1 | 2 / 3 ("no new reference can be used as a boundary broken by its own confirming candle") vs inherited `engine_v2` | The inherited zones and trendlines use swings confirmed at the same close (inclusive availability). | [SPEC] deliberate change | Two availability modes. *strict* (confirmed before t) applies to boundaries that can be broken at t. *inclusive* applies to stops, supports and destinations. Inclusive mode reproduces engine_v2 exactly (`test_reproduction`). Recorded in `inherited_manifest.json` under `deliberate_changes`. |
| P2 | 3 ("equality is not a strict break") vs inherited 0.15 ATR break buffer | The inherited break buffer conflicts with the exact tick comparison. | [SPEC] deliberate change | Tick-exact strict comparison, no buffer. Recorded. |
| P3 | 2 (symmetric EMA ordering) vs inherited loose bear (e20 > e5 and e20 > e9) | The inherited EMA classification is asymmetric. | [SPEC] deliberate change | Symmetric fast ordering `d·(e5 − e9)`. Values are reproduced from `lab5.ema.core.emas`. |
| P4 | 2 (fractal n = 2) vs lab5 S0 default n = 3 | The source contains two values. | [SPEC] | n = 2, following rules_v2 internal and the spec. Recorded. |
| P5 | 3.2 branch 3 vs 3.1 event definitions | Every breakout-family actionable event (crossing, reclaim, acceptance, renewed expansion) requires a close > u, and a close > u also clears the contested state. Branch 3 can therefore bind only a continuation event attached to a breakout lineage that closes inside a wide zone. | [SPEC] near-redundant | Implemented as written. Reachability is measured (§1). Not removed. |
| P6 | 3.2 branch 4 ("wait for a close beyond that reference") | The spec does not say how far back the two attempts may lie. | [SPEC] ambiguity → [INTERP] | The window runs from the boundary's availability (`since_j`), with no other lookback, so no threshold is invented. Consequence: §3.2. |
| P7 | 4 (lineage) | There is no expiry for an active opportunity. "Passage of time does not suffice" only governs *new* lineages. | [SPEC] | Not invented. Consequence: §3.3. |
| P8 | 3.2 branch 5 ("if economics fail, wait for a changed executable plan") | This creates a standing entitlement that re-enters at a later, better price. | [SPEC] | Implemented. An identical S/T/cap is not "changed" (UNRESOLVED U2). Consequence: §3.4. |
| P9 | 5.1 (breakout stop "latest intact causal supporting swing belonging to breakout leg … no unrelated candle fallback") | A fast breakout from a fresh, still-unconfirmed low has no confirmed supporting swing, so the intraday stop is unavailable and the decision waits. | [SPEC] restriction | Implemented. Visible as `intraday_stop_unavailable` in the logs. |
| P10 | 5.1 emerging swing "even if not yet formally assigned" | With S2 (2 ATR reversal) 1H swings, a leg's swing low is normally confirmed before price can close above the prior swing high, so a formal replacement already exists. | [SPEC] near-unreachable | Implemented (`Engine.emerging_unassigned`, M1 handling). Observed 0 times in the random worlds (`test_emerging_swing_reference_properties_and_reachability`). |
| P11 | 5.2 accepted-boundary exclusion | "Accepted … unless challenged by later rejection." A rejection back through the adverse edge is a failed crossing, so challenged-but-intact acceptance has almost no states. | [INTERP] | Implemented as the exclusion of boundaries accepted by non-failed lineages (`Engine.accepted_boundaries`). |
| P12 | 6 M2-A recovery reset | When the target is the exact near edge, any close beyond it implies a trade-through, so the target executes and the trade ends. The reset of branch A is therefore unreachable for barrier targets. | [SPEC] unreachable sub-predicate | Not implemented separately. Branch B's reset is implemented and tested. |
| P13 | 3.1 compression definition | "Overlapping ranges with decreasing range and no closing advancement on two consecutive completed bars" is ambiguous between 2 and 3 bars. | [INTERP] | Three bars k−2..k: two consecutive decreases, the range must contain the reference. |
| P14 | 4 (simultaneous crossing of several boundaries by one bar) | The spec says "deduplicate same opportunity" but gives no rule. | [INTERP] | One lineage, frozen on the crossed boundary nearest the close; the others are logged as aliases (D3). |
| P15 | 5.3 / 6 M2 profit test "estimated net liquidation profit" | Base or stress fee is not specified. | [INTERP] | Stress fee: authorization uses stress, and this is the conservative choice. |
| P16 | 2 "no crossover across missing/invalid observations" vs inherited aggregation | `lab2.bars.aggregate` emits no row for a bar with zero minutes, so the gap is invisible to `low_coverage`. | [FIXED] (D5) | A `gap_before` flag blocks the first bar after a gap and excludes EMA knownness. Inherited values are unchanged. |

No contradiction between clauses was found that forced a choice between two written rules. The items above are ambiguities, near-unreachable predicates, or consequences of literal readings.

## 3. Post-implementation findings, with synthetic evidence

### 3.1 Branch 3 is effectively redundant
In every scripted contested case (`contested_then_reclaim`), the bar that resolves the contest (close > u) is the same bar as the actionable reclaim. Contextual and baseline actions are therefore identical. In the random worlds, branch 3 waited 7 times across five worlds and changed no entry. Recommendation for review: retain as an annotation, or remove *after review*.

### 3.2 Branch 4 rests largely on old attempts
- Branch 4 waited 900 times and blocked 165 times.
- 1,735 decisions carried a warning: deferred, blocked, or allowed to proceed because the fast EMA was not opposing.
- In 24% of those warnings, the first attempt was more than 26 bars old; the median age is 11 bars.
- In every scenario world, the deterministic background (bars 104–179) alone produces 45 branch-4 waits. 39 of them fall on one reversal lineage recognized on synthetic 2014-01-06; the other 6 are on breakout lineages.

The branch is reachable and changes actions, but much of its effect comes from the missing recency definition (P6) combined with missing expiry (P7). The scripted exhaustion and compression predicates are verified with counterexamples (`test_predicates`). A clean scripted initial-crossing case with opposing EMA could not be produced without an implausible V-shaped bar: a crossing bar is itself a strong up-close, which normally turns e5 above e9. This is why the branch acts mainly on reassessments and old attempts.

### 3.3 Stale opportunities
22% of entries come from lineages more than one session old; the median age is 4 bars. Example: a reversal lineage recognized on synthetic 2014-01-06 remains entitled and reassesses on 2014-01-13 (visible in every scenario's long ledger). Any expiry rule would be new; none was added.

### 3.4 Economic waits turn into pullback entries
- 35 of 115 entry decisions are `reassess_changed_plan`, which is the largest entry source.
- `correction_conflict_recovery` shows the mechanism. A renewed-expansion event fails economics (the cap is below close + slippage, i.e. chasing). Six bars later, during the correction, the stop moves to the newest intact swing, the plan becomes viable, and the same old event "enters" at a lower price.

This is spec-literal. It may be desirable (it avoids chasing) or undesirable (an unconfirmed counter-move entry). It needs an owner decision.

### 3.5 Stop geometry (normalized by ATR15 at the decision)
| Pathway / horizon | n | median | IQR |
|---|---|---|---|
| breakout intraday | 45 | 1.44 | 1.30–1.75 |
| retest intraday | 40 | 0.73 | 0.50–1.16 |
| reversal intraday | 14 | 2.26 | 1.29–2.28 |
| breakout swing | 11 | 4.52 | 4.29–5.77 |
| retest swing | 3 | 7.83 | 5.99–8.21 |

Retest stops at the observed episode extreme are tight. That is the same family of failure recorded historically ("tight stops"). Swing stops on the 1H protected reference are 4–8 ATR15 and can be capped out by economics. No floor or cap was added, because the spec forbids one.

### 3.6 Contextual versus baseline: meaningful but not demonstrated beneficial
The decision differences are real: different fills in every random world, and contextual-only fills exist. Nothing here shows that they are *better*. Synthetic random walks have no edge to discover, and the spec itself labels these branches as unvalidated hypotheses. No P&L comparison was computed on synthetic data, deliberately.

## 4. Implementation defects found and fixed during verification

| ID | Defect | Evidence | Fix | Test |
|---|---|---|---|---|
| D1 | `resolved_now` was never reset, which inflated the same-bar-resolution count. | Counter grew without conflicts. | Reset at the start of `_update_context`. | `test_local_conflict_waits_then_resolves_on_same_actionable_close` |
| D2 | A new zone version sharing a constituent with an old *trendline* lineage was aliased to it, which suppressed a valid breakout. | BO scenario: no entry at j188. | The relation alias requires both boundaries to be zones. | `test_crossing_below_prior_wick_enters_if_viable` |
| D3 | One bar crossing two zones created two lineages, i.e. two entitlements for one move. | `multi_zone_one_bar`. | One lineage, with same-bar aliases. | `test_one_bar_crossing_several_zones_is_one_lineage` |
| D4 | A continuation correction inside the impulse leg containing a breakout created a second lineage. The alias window started at the first expansion close, not at the leg origin. | `correction_conflict_recovery`: two lineages actionable at the same bar. | The alias window starts at the leg's preknown 15m supporting swing. | `test_two_close_retreat_correction_aliases_breakout_and_recovery_enters` |
| D5 | A fully missing 15m bar was invisible (inherited aggregation drops it). Decisions compared closes across the gap. | `test_missing_or_low_coverage_bar_blocks…[15]`. | `gap_before` blocks the decision; EMA knownness is excluded. | same |
| D6 | After the breakout lineage was filled and consumed, a correction in the *same* impulse formed a fresh continuation lineage and filled again. | Chart `correction_conflict_recovery` (second fill at j200). | The alias also covers consumed breakout lineages, which stay consumed. | `test_consumed_breakout_impulse_gives_no_second_entitlement` |
| D7 | The swing horizon ignored the spec's emerging-but-unassigned 1H reference, and M1 had no stored-reference trigger. | Code review against 5.1 / 6. | `emerging_unassigned`, and M1 on the stored reference. | `test_emerging_swing_reference_properties_and_reachability` (reachability 0, P10) |

An earlier defect fixed before this verification round is recorded for completeness: the failed-economics fingerprint omitted S/T, which caused re-entry churn on identical plans.

Known gap, not fixed:

- **G1. Typed objects.** Spec 7 lists eight typed objects. Five are used as typed objects: StructuralReference, Boundary, Opportunity, TradePlan and EntryDecision. MarketSnapshot, Evidence, BehaviorEvent and PositionState are declared in `sss/types.py` but not instantiated. Events and evidence are written as dict ledger rows with the same fields (id, kind, source bar, availability time, reference version, direction, lineage). The atomic snapshot is the per-bar array state plus `structure.at_time`. This is a structural, not behavioral, deviation; converting the rows to dataclasses would not change any decision.

## 5. Causality, symmetry and execution checks

- **Prefix causality:** for three cut points and both interpretations, removing all data after the cut leaves every decision at or before the cut, and every order due before it, identical.
- **Mirror symmetry:** for the random world and the 13 named scenarios, the price mirror x → 200 − x reproduces the identical normalized decision, event and trade sequence on the short side.
- **Determinism:** two runner executions give byte-identical ledgers (`output/SHA256SUMS`; PNG files excluded from that comparison).
- **Execution:** the inherited `model.arrival` is called unchanged. Tests cover:
  - stop-first on an ambiguous minute;
  - the $0.01 target trade-through;
  - a capped target gap, and a stop gap at the open minus slippage;
  - no target credit on the entry minute;
  - unwind of a fill beyond the stop;
  - flat 5 minutes before the actual (early) close;
  - a missing liquidation minute (next observable open, else unresolved);
  - the allocated versus actual R identity.

## 6. What this audit does not establish
It establishes no profitability, no win rate and no robustness of any branch. It also does not show that the stale-opportunity or pullback-entry behaviors are bad: they are flagged for decision. Historical evaluation remains unauthorized (`config/sss_v1.json: historical_evaluation_authorized = false`; the runner refuses it).
