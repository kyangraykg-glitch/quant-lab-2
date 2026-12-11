# SSS v1.1: unresolved issues, ambiguities and interpretations

These items need an owner or reviewer decision before any freeze for historical evaluation. Where the implementation had to choose, the choice is stated, together with the code that implements it. No new trading rule (no threshold, filter, expiry or floor) was invented for any of them.

## A. Decisions required (material)

| ID | Issue | Current behavior | Options |
|---|---|---|---|
| U1 | **No opportunity expiry** (spec 4 defines endings only by failure, invalidation or cycle completion). | Lineages stay entitled across sessions. 22% of synthetic entries come from lineages older than one session. | Keep it, or add an explicit expiry (for example, the session of recognition plus N). This would be a new rule. |
| U2 | **"Changed executable plan"** (3.2 branch 5). | A plan is changed when its fingerprint (pathway, horizon, S, T, cap) differs from the last failed or blocked one. Most reassessment entries arise because the latest-intact-swing stop moves during a pullback (`SPEC_AUDIT` §3.4). | Keep it, or require a new actionable event after an economics failure. The latter would remove pullback entries on stale events. |
| U3 | **Branch-4 lookback** (3.2 branch 4 / 3.1 exhaustion and compression). | Attempts are searched from the boundary's availability (`since_j`), with no other limit. 24% of warnings rest on attempts more than one session old. | Keep it, or bound the lookback to the current episode (for example, since the crossing's leg origin). |
| U4 | **Branch 3 near-redundant** (spec P5). | Implemented as written; no observed entry change. | Keep it as an annotation, or remove it after review. |
| U5 | **Tight episode-extreme stops** (5.1). | The median intraday retest stop is 0.73 ATR15. | No floor is allowed by the spec. Historical risk remains. |
| U6 | **Primary management**: the spec designates no primary among M0/M1/M2. | All three are reported on identical fills (setup book). The portfolio book runs one management per call. | Name the primary before evaluation. |

## B. Interpretations made (documented, reversible)

| ID | Clause | Interpretation | Code |
|---|---|---|---|
| I1 | 5.1 breakout "leg origin" | The lowest low since the latest preknown confirmed 15m swing high at or above the boundary's favorable edge. The stop is the latest intact supporting 15m swing in that leg; an older one is used only if it is the actual leg origin. This is the rev-3 approved resolution A-R3-1. | `Engine.breakout_stop` |
| I2 | 2 protection status | *established* if the previous break was in the same direction, otherwise *emerging*. Prevailing control means intact protection exists. A local transition does not clear the other side. | `structure.track` |
| I3 | 4 protected references as breakout boundaries | 1H and 4H protected references only (15m protection is current movement, not a location). | `Engine.protected_refs` |
| I4 | 5.1 swing stop "unless 15m setup origin is explicitly the entry invalidation" | Not implemented: the swing stop is always the 1H reference (protected, or stored emerging). No pathway in the spec declares the 15m origin as the swing invalidation. | `Engine._plan` |
| I5 | 4 reversal "new extreme attempt and closes back inside previous range" | One completed bar makes a low strictly below the opposing leg's prior lowest low (since the latest preknown 15m swing high), closes strictly back above that prior low, and its range intersects a significant zone or protected reference. It becomes actionable on a later close beyond the preknown opposing 15m swing high. | `Engine._reversal` |
| I6 | 4 5m refinement ("may") | Not implemented. 15m events are sufficient and 5m swings are only perceived. | |
| I7 | Actionable event outside 09:45–15:30 or after the liquidation time | Logged as `observe`, with no reassessment entitlement from that bar. | `Engine.step` |
| I8 | 3.2 contextual wait resumption | A wait resumes at the bar that satisfies the branch's resolving condition, as a `context_resolved_branchN` event. | `Engine._actionable` |
| I9 | 6 M2 profit test | Uses the stress round trip and exit slippage. | `execution.m2_trigger` |
| I10 | 3.2 branch-2 conflict | Tracks the most recently broken supporting 15m swing. It resolves by reclaiming it, or by a close beyond the opposing leg's internal swing. | `Engine._update_context` |
| I11 | 3.1 compression | Three bars with two strictly decreasing ranges, overlapping ranges and no closing advancement; the range must contain the entry reference. It resolves by a close beyond its high or an opposing structural break. | `Engine._warning` |
| I12 | 4 same-bar multiple crossings | One lineage on the crossed boundary nearest the close; the others are aliases. | `Engine._recognize_breakouts` |
| I13 | 4 continuation inside a consumed breakout's impulse | It aliases to the consumed lineage, so there is no new entitlement. A new lineage needs a new impulse after the cycle completes (renewed expansion). | `Engine._attach_continuation` |
| I14 | 5.2 accepted boundary | Boundaries accepted by a non-failed breakout lineage of the same direction are excluded from destinations and from the anchor-inside wait. | `Engine.accepted_boundaries` |
| I15 | Setup book semantics | Every actionable plan is submitted with no capacity limit. One order per instrument per bar applies, and an equivalent open position (same d, horizon, S, T) blocks. M0/M1/M2 share the fill. | `book.run` |
| I16 | Missing flat minute | Liquidate at the next observable open of the same session before the close; if there is none, the trade is *unresolved*. | `execution.deadline_index` |
| I17 | Fully missing bar | Inherited values are unchanged. The next bar carries `gap_before`, blocks decisions and excludes EMA knownness for the inherited 20-bar exclusion. | `perception.gap_before` |

## C. Not exercised by synthetic data (reported, not forced)
- **Emerging swing with an unassigned 1H supporting swing:** implemented, but observed 0 times. S2 confirms the leg low before a break is possible (`SPEC_AUDIT` P10).
- **M2-A recovery reset:** unreachable when the target is the exact near edge (P12).
- **Branch 4 on an initial crossing with opposing fast EMA:** not scriptable without an implausible bar. The branch acts mainly on reassessments and retests. The predicate is unit-tested with counterexamples.
- **Options policy (6):** out of scope; there is no premium simulation.

## D. Correction pass C1 (added; sections above unchanged)
The six authorized corrections and the 5m-stop conformance fix are implemented behind flags. With every flag off the engine reproduces 99bbdc3 exactly. See `CORRECTIONS.md`.

**Superseded by C1 when its flags are on (the text above stays as the v1.1 record):**
- the reassessment behaviour behind I-items on stale events and economic waits becoming pullback entries;
- branch 3 as a gate;
- the unknown-EMA block.

**Open for review:**

| Id | Topic | Section of `CORRECTIONS.md` |
|---|---|---|
| R-1 | Renewal is granted once per actionable event | §5 |
| R-2 | An equivalent open position (setup book) is not renewable | §5 |
| R-3 | Renewal is evaluated on the next completed bar only | §5 |
| R-W | Events occurring outside the decision window need a fresh event | §5 |
| (a) | Wide-zone retest stop | §4 |
| (b) | Preference between 5m and 15m stops | §4 |
| (c) | 5m alternative actionable close | §4 |
| (d) | The 1H EMA is a dead input | §4 |
| (e) | Same-bar crossing selection by significance | §4 |
| (f) | Post-fill continuation inside the same impulse (toggle off) | §4 |

## E. Final pass C2 (added)
- **R-W:** replaced by C2-1, window readiness (fresh events take precedence; continued acceptance at the window opening).
- **(a) Wide-zone retest stop:** implemented as C2-2, for the zone reclaim pathway only.
- **(e) Same-bar selection:** retained as C1 behaviour; all crossed references are preserved as aliases.

Still open: R-1, R-2, R-3, (b), (c), (d), (f). See `CORRECTIONS.md` §9.

## F. Historical evaluation preparation H0 (added; nothing above changed)
Protocol frozen in `hist/PROTOCOL.md` / `hist/protocol.json`; not executed. Open items carried into the evaluation, none resolved by a new rule:
- **H-1 runtime:** the reference inventory grows with history as specified, so runtime is about quadratic (~15–20 min per instrument-run at six years, 4 workers). Performance-only changes are verified result-identical to 3a21ff9.
- **H-2 reserved-session semantics:** entries are masked, but reserved bars remain context and open positions may traverse them (`holds_reserved_session` counted). A masked entry follows the existing cancel/renewal path.
- **H-3 no pre-2016 warm-up:** early-2016 context is thin (reported by year).
- **H-4 market-condition grouping:** predeclared, simple and causal; descriptive only.
- **H-5 synthetic-only verification:** the runner has not seen market data; the synthetic numbers carry no performance meaning.
- Still open from C1/C2: R-1, R-2, R-3, (b), (c), (d), (f).
