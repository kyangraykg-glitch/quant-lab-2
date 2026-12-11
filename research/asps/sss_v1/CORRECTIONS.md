# SSS v1.1 — correction pass C1 (bounded correction and verification)

Base: commit 99bbdc3 (SSS v1.1). Its code paths, `output/` evidence and checksum records are preserved unchanged. Every correction sits behind a flag in `config/sss_v1.json → corrections`. With every flag false the engine reproduces 99bbdc3 byte-for-byte: all 512 ledger checksums in `output/SHA256SUMS` match, and `test_corrections.py::test_v11_reproduction_byte_identical` checks this.

Scope limits observed:
- synthetic worlds only;
- no historical backtest, optimisation or new research experiment;
- no restricted data and no sealed material;
- `historical_evaluation_authorized` remains **false**.

The architecture, the four setup pathways, the contextual interpretation, structural risk and the execution model are unchanged.

New evidence is in `output_c1/` (see §8). The figures below are synthetic decision mechanics. They are **not** performance evidence: the worlds are scripted or random-walk and carry no edge.

## 1. Specification changes (frozen C1 configuration)

| Flag | Item | Change | Source |
|---|---|---|---|
| `authorization` | 1, 2 | Separates four things:<br>• **Persistent thesis:** the lineage (active / consumed / failed / ended; unchanged, no time expiry).<br>• **Opportunity history:** events and ledgers.<br>• **Actionable event:** new pathway development, a context resolution, or a readiness renewal.<br>• **Authorization:** one record per actionable event, with id `lineage\|kind\|event\|t` and status open → deferred / submitted → used_filled or closed_*.<br>The v1.1 `reassess_changed_plan` path, where a stale event was re-evaluated whenever its plan fingerprint changed, is disabled. A lineage keeps its thesis across sessions but must produce fresh development to be authorized again. | `engine.py` `_new_auth` 873, `_close_auth` 884, `_renewal` 890, `_actionable` (auth creation, deferral resolution, renewal), `_decide` 783 (economics), `notify` 848 |
| `authorization` | 2 | **Economics or plan rejection** (no viable plan) closes the authorization (`closed_rejected_economics`, `closed_rejected_plan_unavailable`). It never comes back from a price or plan change alone.<br>**Execution cancellation** (IOC cancel, capacity block, not selected for the instrument's one order per bar) sets `renewal_pending`. On the **next completed bar** a new authorization (`readiness_renewal`) is granted only if:<br>• the decision is inside the window;<br>• the lineage is active (thesis intact);<br>• there is no unresolved local conflict;<br>• the close is strictly beyond the event's reference (continued readiness).<br>Economics are then evaluated afresh. If they fail, the renewal is consumed. No additional structural breakout is required. | `_renewal` 890, `notify` |
| `warning_episodes` | 3 | Exhaustion and compression warnings use the same pattern definitions, but each is tied to its interaction episode and the directional leg that approached the boundary:<br>• only the latest episode carries authority;<br>• an episode loses that authority when it is **resolved** (a close beyond its extreme), **failed** (a close below the approach leg's supporting 15m swing) or **superseded**;<br>• a branch-4 deferral whose leg fails is voided.<br>Inactive episodes are kept as `warning_history` in the decision ledger. No numerical lookback was added. | `_warning_episode` 665, deferral void 581 |
| `branch3_removed` | 4 | Branch 3 is no longer a gate. The `contested_close_inside` event and the contested state remain; a decision taken while contested carries `contested_observed`. | `_decide` 735 |
| `ema_unknown_no_veto` | 5 | Unknown EMA no longer blocks (it was branch 4 block); the decision records `warning_ema = unknown_no_veto`. Opposing known EMA still defers (branch 4 wait). Data-quality safeguards are unchanged: missing bars (`gap_before`), coverage and the decision window. No EMA alignment requirement was added. | `_decide` 746 |
| `stop_5m_fallback` | conformance (spec 5.1) | Spec 5.1 allows a "15m **or 5m** supporting extreme directly linked to the actionable event". v1.1 used only 15m and waited with `intraday_stop_unavailable`.<br>Now, when the breakout leg has no confirmed intact 15m supporting swing, the latest intact confirmed 5m supporting swing inside the same leg is used. An older one is used only if it is the actual leg origin; candles unrelated to the leg are never used. 15m is still preferred. | `_stop_5m` 172 |
| `primary_variant.management = "M1"` | 6 | M1 is the initial primary management variant: the portfolio-book default is now `cfg.primary_variant.management`. The setup book still reports M0, M1 and M2 on identical fills. No exit rule was added or changed. | `book.py` 55 |
| `proposal_continuation_after_fill_same_impulse` (**false**) | review (f) | Proposal only; see §4(f). | `_attach_continuation` 447 |

Recorded implementation choices (reported for review, §5):
- R-1: renewal is granted once per actionable event;
- R-2: an equivalent open position in the setup book (`duplicate_blocked`) is not renewable;
- R-3: a renewal is evaluated only on the bar immediately after the cancellation;
- R-4: the readiness test is a strict close beyond the event's reference.

## 2. Unreachable management predicates (item 6)

| Predicate | Why unreachable | Status |
|---|---|---|
| M2-A recovery reset | When the target is the exact near edge, any close beyond it is a trade-through. The target fills first and the trade ends (SPEC_AUDIT P12). | Not separately implemented. The M2-B reset is implemented and tested. |
| M1 on an emerging, unassigned 1H reference | Under S2 (2-ATR reversal) 1H swings, the leg low is confirmed before a break is possible (P10). | Implemented (`Engine.emerging_unassigned` 93, `execution.m1_trigger`). It occurred 0 times under v1.1 and 0 under C1: no `emerging_unassigned_entries` count appears in either `review_metrics*.json`. |

## 3. Attribution (synthetic; setup book; 13 scenarios × long and mirror, plus 5 random worlds)

Counts are separated as follows:
- **ED:** entry decisions;
- **SO:** submitted orders (filled + cancelled at arrival);
- **F:** fills;
- **L_fill:** unique lineages with a fill;
- **L_ed:** unique lineages with an entry decision.

The **vs v1.1** columns compare against the all-off run on identical worlds. Source: `output_c1/attribution.json` and `attribution_differences.csv.gz` (one row per changed decision).

| Configuration | Interp. | ED | SO | F | L_ed | L_fill | Fills added / removed vs v1.1 | Filled lineages added / removed | Plan waits for missing stop |
|---|---|---|---|---|---|---|---|---|---|
| v1.1 (all off) | contextual | 245 | 195 | 193 | 218 | 193 | — | — | 83 |
| | baseline | 294 | 208 | 206 | 233 | 206 | — | — | 114 |
| only authorization | contextual | 203 | 171 | 170 | 193 | 170 | +7 / −30 | +3 / −26 | 83 |
| | baseline | 229 | 175 | 174 | 202 | 174 | +10 / −42 | +3 / −35 | 109 |
| only warning_episodes | contextual | 258 | 202 | 200 | 225 | 200 | +16 / −9 | +8 / −1 | 95 |
| | baseline | — unchanged (branch 4 is contextual only) | | | | | 0 / 0 | | |
| only branch3_removed | both | unchanged | | | | | 0 / 0 | 0 / 0 | |
| only ema_unknown_no_veto | contextual | 245 | 195 | 193 | 218 | 193 | +10 / −10 (same lineages, earlier bar) | 0 / 0 | |
| only stop_5m_fallback | contextual | 250 | 201 | 199 | 222 | 199 | +16 / −10 | +6 / −0 | **3** |
| | baseline | 296 | 213 | 211 | 236 | 211 | +22 / −17 | +5 / −0 | **9** |
| proposal (f) only | contextual | 247 | 197 | 195 | 220 | 195 | +2 / 0 | +2 / 0 | |
| **C1 (frozen)** | contextual | **217** | **178** | **177** | 201 | **177** | +31 / −47 | +10 / −26 | 4 |
| | baseline | **233** | **178** | **177** | 205 | **177** | +21 / −50 | +5 / −34 | 5 |

**C1 entry decisions by event (contextual):**

| Event | Entry decisions |
|---|---|
| retest_reclaim | 100 |
| initial_crossing | 71 |
| renewed_expansion | 22 |
| opposing_swing_break | 13 |
| acceptance | 6 |
| readiness_renewal | 4 |
| context_resolved_branch2 | 1 |

There are no `reassess_changed_plan` entries.

**C1 entry decisions that did not fill (contextual):**

| Outcome | Count |
|---|---|
| Not selected (one order per instrument per bar) | 24 |
| Equivalent open position (setup book) | 15 |
| Cancelled at arrival | 1 |

**What the authorization correction removed.** Each contextual fill that v1.1 had and that authorization alone removed was classified by its v1.1 triggering event:

| v1.1 triggering event | Removed fills | Note |
|---|---|---|
| `reassess_changed_plan` | 25 | A stale event re-tried once price or the stop moved. |
| `context_resolved_*` on a deferral that began from a reassessment | 2 | |
| Fresh-event fills | 3 | Path displacement by other fills: `random_3` bar 387; `random_7` bars 476 and 488 (same-bar selection, then an equivalent open position). |

For the stale removals, the bars between the last fresh event and the removed fill have median 4 and maximum 21.

Under the full C1 configuration, 15 fresh-event fills of v1.1 do not recur at the same bar:
- 12 belong to lineages that fill at another bar under C1, mostly earlier, e.g. after the unknown-EMA veto is lifted;
- 3 are displaced: `random_7` bars 476 and 488, and `random_9` bar 189 (an equivalent open position).

**Breakout stop distance (intraday, contextual).** The median rose from 1.80 to 3.06 ATR15 (n 103 → 82). This is consistent with the removed stale entries being ones that became economic only after price had moved back toward the stop. That is a composition change, not a change in stop geometry.

## 4. Focused implementation review

**(a) Retest stops.**
- **Source:** `engine._plan` → `stop = min(retest_ext, L[j])`, the observed retest-episode extreme, with invalidation `failed_crossing_close_below_adverse_edge`.
- **Finding.** The retest touch condition `L ≤ u` puts the stop at or beyond the boundary's favourable edge. For point zones, 68 of the 73 C1 contextual retest entries, the stop is at or below the level, which is genuine entry invalidation.
- **Counterexample.** For wide zones (5 of 73 entries) the stop can sit **inside** the zone, above the adverse edge: 3 C1 entries, all filled (4 under v1.1). Yet the thesis is invalidated only by a close below the adverse edge. Packet `09_retest_stop_wide_zone`: `multi_zone_one_bar`, bar 192, stop 99.98 inside 99.95–100.00. A probe into the zone that does not close below 99.95 stops the trade while the thesis stands.
- **Proposal (strategy choice, not implemented):** stop = `min(retest_ext, zone adverse edge)`. It affects only wide zones.
- **Median retest stop:** 0.34 ATR15 (C1) vs 0.39 ATR15 (v1.1, same measurement). Per instruction, no change was made because of the small ATR distance.

**(b) Waiting for confirmed supporting swings.**
- **Source:** `breakout_stop` 142 (15m), `_stop_5m` 172.
- **Finding.** v1.1 waited on 83 contextual and 114 baseline decisions with `stop_unavailable`, because a fast breakout leg had no confirmed 15m swing. The spec explicitly allows a 5m supporting extreme, so the 5m fallback was implemented as a conformance fix. It cuts these waits to 3 and 9 (attribution `only:stop_5m_fallback`) and adds 6 and 5 filled lineages. Example: packet `06_5m_supporting_stop`.
- **Counterexample.** `test_15m_stop_preferred_when_available`: the 15m swing is still used when it exists.
- **Open choice.** Whether 5m should be preferred when it is closer to the event. Not implemented: it would systematically tighten stops.

**(c) 5m refinement of entry timing.**
- **Finding.** Not implemented, and not measurable on these worlds: the synthetic generator scripts the minute path inside each candle, so any intrabar 5m timing would be an artifact of the generator.
- **Proposal for review.** Within an *already authorized* retest or continuation opportunity, allow the actionable close to be a completed 5m close beyond the event reference. Treat it as an alternative trigger, never as an extra confirmation: the 15m close remains sufficient. The stop and economics stay those of the same plan.
- **Risk.** This would make lower-timeframe noise a direct entry source, so it should be evaluated empirically before adoption. Empirically unverified.

**(d) Multi-timeframe EMA.**
- **Source:** `config perception.ema_timeframes = ["15m", "1h"]`. `perception.build` computes both; the engine reads only `M.ema["15m"]` (engine 48).
- **Finding.** The 1H EMA is a **dead input**: computed, never used. The 15m EMA has one distinct purpose, deciding whether a warning at the boundary is opposed by short-term momentum (branch 4).
- **Proposal.** Either drop the 1H EMA from `ema_timeframes`, or log it descriptively as context. Giving it decision authority would be a new strategy choice. Not changed.

**(e) Simultaneous boundary crossings.**
- **Source:** `_recognize_breakouts`, `new.sort(key=(-u, id))` at 341. The lineage is keyed to the boundary with the highest crossed edge, i.e. nearest the close. The others become `crossing_same_bar_alias`.
- **Measured.** There were 15 same-bar aliases per interpretation. Chosen > alias pairs:

  | Chosen | Alias | Count |
  |---|---|---|
  | rejection_then_advance | strength | 7 |
  | rejection_then_advance | rejection_then_advance | 3 |
  | rejection_then_advance | trendline | 2 |
  | strength | rejection_then_advance | 2 |
  | strength | trendline | 1 |

  So in 7 of 15 cases a lone level nearest the close outranked an inherited-strength zone. Example: packet `08_same_bar_crossings` (`multi_zone_one_bar`, bar 190).
- **Consequence.** The lineage's boundary determines the stop leg, the retest zone and the failure edge.
- **Proposal (strategy choice):** choose by significance class (protected > strength > rejection_then_advance > trendline), then by nearest edge. Not implemented: the spec does not rank them.

**(f) Consumed lineages and new continuations.**
- **Source:** `_attach_continuation` 436–458. A continuation inside the impulse that contains a breakout crossing is aliased to that breakout lineage, including one that is already consumed (D6, 99bbdc3).
- **Finding.** This follows the traced rule "new lineage only after failure or a new impulse": the same impulse is not new. The rule therefore does **not** suppress genuinely new continuations. A new impulse after the cycle completes (`renewed_expansion`) still opens a new lineage and trades (C1 has 22 `renewed_expansion` entries; `m2b_recovery_reset` bar 13).
- **Counterexample of the opposite reading:** toggle `proposal_continuation_after_fill_same_impulse`. It would add 2 fills per interpretation, e.g. `correction_conflict_recovery` bar k0+18 (packet `10_post_fill_same_impulse`).
- **Status.** Kept as v1.1 and reported as a choice.

**(g) Emerging swing reference.**
- **Finding.** It was not reached in either configuration. It is necessary only under swing definitions that confirm lows later than S2 does.
- **Status.** Kept, documented as unreachable (§2). No change.

**(h) Branch value after the corrections.** Paired contextual vs baseline on the shared recognition stream, five random worlds (`output_c1/comparison.json` vs `output/comparison.json`):

| | v1.1 | C1 |
|---|---|---|
| Fills, contextual / baseline | 83 / 100 | 71 / 77 |
| Contextual-only / baseline-only fills | 21 / 38 | 4 / 10 |
| Lineages with a branch-2 difference | 43 | 5 |
| Lineages with a branch-4 difference (opposing EMA) | 71 | 6 |
| Lineages with a branch-4 difference (unknown EMA) | 25 | 0 (removed) |
| Lineages with a branch-3 difference | 4 (no entry effect) | 0 (removed) |
| Branch-2 waits | 1027 | 30 |
| Branch-4 waits | 900 | 42 |

- Most of v1.1's contextual-vs-baseline divergence was produced by stale-event reassessments repeatedly passing through branches 2 and 4.
- With authorizations tied to events, branches 2 and 4 remain reachable and distinct (`test_active_episode_still_warns`), but their incremental effect on entries is small: 14 fill-level differences in 5 worlds.
- Whether that effect improves decisions cannot be established synthetically. **Empirically unverified.**

## 5. Strategy choices reported for review (not adopted unless marked)

| Id | Choice | Current | Evidence |
|---|---|---|---|
| R-1 | Renewals per actionable event | once (a renewed authorization that fails to execute closes) | `test_renewal_granted_once_per_actionable_event` |
| R-2 | Setup-book equivalent position | closes the authorization (the opportunity is already represented) | `intermediate_vs_strong` bar 7 |
| R-3 | Renewal observation | the next completed bar only; a missing bar, or a bar outside the window, ends it | `_renewal` |
| R-W | Events occurring outside the decision window | observed; the authorization closes. The next fresh event is required. | packet `07_window_open_stale_event`: v1.1 entered at 468/471 from an event observed at 466/467; C1 waits until bar 476 (later entry). A possible alternative is to treat the window-open bar as a completed readiness observation, as for an execution cancellation. |
| (a) | Retest stop at `min(retest extreme, adverse edge)` for wide zones | not adopted | §4(a) |
| (b) | Prefer a nearer 5m swing over 15m | not adopted | §4(b) |
| (c) | 5m close as an alternative actionable close inside an authorized opportunity | not adopted | §4(c) |
| (d) | 1H EMA: remove or keep as descriptive context | unchanged (dead input) | §4(d) |
| (e) | Same-bar crossing selection by significance class | not adopted | §4(e) |
| (f) | New continuation lineage for a post-fill correction in the same impulse | not adopted (toggle exists) | §4(f) |

## 6. Recurring historical problems — classification

| Problem | C1 status | Basis |
|---|---|---|
| Excessive restrictions | **Partially resolved** | Branch 3 gate removed; the unknown-EMA veto removed; stale warnings lose authority; missing-stop waits fall from 83/114 to 4/5. Waits for economics remain, by design. |
| Missed winners | **Empirically unverified** | 26 contextual filled lineages from stale re-entries are no longer traded and 10 are added. Outcomes cannot be judged on synthetic data. |
| Late entries | **Partially resolved / recurring** | Renewals recover IOC-cancelled breakouts on the next bar; the 5m stop removes waiting for a 15m swing. R-W can delay entries after events outside the window. |
| Premature entries | **Mechanically resolved (stale)** | No entries from re-evaluated stale events; every entry has a fresh, unique authorization (`test_authorizations_unique_and_never_reused`). |
| False signals | **Empirically unverified** | Recognition is unchanged. |
| Lower-timeframe noise | **Mechanically resolved (no new exposure)** | 5m is used only for a stop reference in a leg that lacks a 15m swing; 5m entry refinement was not adopted. |
| Inappropriate stops | **Partially resolved** | The spec-conformant 5m stop replaces "no stop". The wide-zone retest stop is reported (a). Stop geometry was not otherwise changed. |
| Premature exits | **Empirically unverified** | M1 is designated primary; no exit rule changed. |
| Profit giveback | **Empirically unverified** | As above. |
| Weak directional advantage | **Recurring / empirically unverified** | Synthetic worlds have no edge; no claim. |
| Redundant confirmations | **Mechanically resolved (branch 3, EMA unknown)** | Branch 3 had no entry effect and was removed; an extra structural break is not required for renewal. |
| Unnecessary complexity | **Partially resolved** | The v1.1 reassessment fingerprint machinery is bypassed. Authorization states add bookkeeping, but every decision now traces to one event. The 1H EMA is a dead input (d). |
| Unrealistic execution | **Mechanically resolved (unchanged contract)** | The frozen arrival model is unchanged; cancellation and renewal use the same execution path; execution tests pass. |
| Inappropriate swing selection | **Partially resolved** | The 5m leg-swing fallback is implemented. Same-bar boundary selection (e) and the wide-zone retest (a) are open. |
| Stale evidence | **Mechanically resolved** | Warnings tied to episodes and legs (`test_failed_approach_leg_removes_warning_authority`); older episodes kept as history. |
| Stale authorization | **Mechanically resolved** | Unique per-event authorizations; economics rejection consumes; renewal only after a completed ready observation (`test_execution_cancel_renews…`, `test_economics_rejection_consumes…`). |

## 7. Critical audit of this pass

1. **The fill count fell** from 193 to 177 (contextual) and from 206 to 177 (baseline). Most of the drop is stale re-entries, which the instruction targets, plus some displacement (§3). Whether the removed entries were winners is unknown, because there is no historical evaluation. The removed and added fills are listed row by row in `attribution_differences.csv.gz` for review.
2. **Contextual and baseline now fill the same number** of trades (177). Combined with §4(h), this means the contextual layer's effect is now small, and it should be judged empirically before any claim of value.
3. **Renewal is narrow** (R-1, R-3, R-4). A broader rule, e.g. renewal on any later bar while ready, would re-create time-unbounded re-entry. The narrow version follows "following a completed observation".
4. **Interaction effects are not additive.** Example: authorization combined with EMA unknown (fixed during this pass by treating a branch-4 block as a deferral, `_decide`).
5. **The D6 revert was considered and not made.** The traced spec rule supports the v1.1 alias, so the opposite reading is a proposal (f), not a conformance fix.
6. **`verify_frozen.py` still reports its by-design isolation FAIL** (files outside `revised_breakout/`). Every frozen manifest is mismatch=0 (`verification/verify_frozen_c1.log`).
7. **Gaps G1 (typed objects declared but not instantiated) and U1–U6 from `UNRESOLVED.md` are unchanged.**

## 8. Evidence, tests and checksums

```
python -m pytest -q tests                       # 104 passed (84 existing, 2 of them re-pinned to v1.1; 20 new)
python -m sss.run --out output_c1               # C1 ledgers, comparison.json, charts
python -m sss.attribution --out output_c1       # attribution.json, attribution_differences.csv.gz
python -m sss.review_metrics --out output_c1    # review_metrics.json, review_items.csv.gz
python -m sss.packet --out output_c1/packet     # focused chart packet (10 two-panel figures)
(cd output_c1 && sha256sum -c SHA256SUMS)
sha256sum -c SHA256SUMS_C1                      # package files after this pass (SHA256SUMS = 99bbdc3, kept)
```

- **Re-pinned tests:** two v1.1 tests encoded the reassessment behaviour and now run under the all-off configuration (`CFG11`) as regression pins of 99bbdc3:
  - `test_paired_comparison_shared_stream`;
  - `test_local_conflict_waits_then_resolves_on_same_actionable_close`.

  `test_consumed_breakout_impulse…` is unchanged in its assertion and runs under C1.
- **`output_c1/review_metrics_v1.1.json`:** the same measurements under the all-off configuration.
- **Logs:** `verification/sss_tests_c1.log`, `regression_64_c1.log` (64 passed), `revised_breakout_tests_c1.log` (133 passed), `verify_frozen_c1.log`.

## 9. Final bounded pass C2 (reviewer clarifications)

Sections 1–8 remain the record of C1 (commit b24f3b9). C1 is kept as a reproducible comparison: with the two C2 flags false, every C1 ledger in `output_c1/` is reproduced byte-for-byte. This is checked by a full runner comparison and by `test_c1_reproduction_byte_identical`. The new evidence is in `output_c2/`; `output_c1/` and its checksums are unchanged.

**How to read the numbers.** Synthetic verification establishes mechanics only. Fewer trades, wider stops or more (or fewer) contextual decision differences are **not** evidence of improvement, and nothing below claims profitability.

### 9.1 Changes

| Flag | Clarification | Change | Source |
|---|---|---|---|
| `window_readiness` | 1 | **Pending:** an actionable event observed outside the decision window no longer closes its authorization. It becomes `window_pending` (event `authorization_awaits_window`).<br>**Precedence:** a fresh pathway event (retest reclaim, recovery, renewed expansion, acceptance and so on) always takes precedence and supersedes the pending authorization. Readiness is measured against the latest pending event, never against an earlier original reference.<br>**Window opening:** at the first in-window completed bar without a fresh event, the pending authorization is renewed as `window_readiness` when acceptance continues. That requires a close strictly beyond the pending event's reference, an active (intact) lineage and no unresolved local conflict. Economics are then evaluated afresh, and a rejection consumes it as before.<br>**Not ready:** otherwise it closes (`window_not_ready`), and later development (a retest reclaim or recovery) authorizes normally. Uninterrupted expansion is never required.<br>**Unchanged:** the cancellation renewal (R-1, R-3) uses the same readiness test, and fresh events supersede it in the same way. | `engine.step` (observe path), `_window_readiness`, `_new_auth` |
| `retest_stop_zone_edge` | 2 | Applies only to the zone-dependent reclaim pathway: `retest`, a frozen `zone` boundary, intraday horizon. When the observed retest extreme lies inside the zone, the raw stop is the zone's adverse edge, the level whose close-through invalidates the thesis.<br>The protective buffer (`stop_buffer_atr15`) is applied once, in `plan.make_plan`. Position risk, destination choice, cap and execution economics are all recomputed from the corrected stop by the same `make_plan` path.<br>Not changed:<br>• point zones, protected levels and trendlines;<br>• continuation, reversal and breakout stops;<br>• the 1H swing stops;<br>• the structural origin (still the retest extreme). | `engine._plan` (retest branch) |
| — | 3 | Same-bar crossing selection: **C1 behaviour retained.** Every crossed reference stays preserved, as `L.aliases` and as `crossing_same_bar_alias` events with their significance. No deterministic, causal and structurally justified alternative was demonstrated, so §4(e) stays a reported observation, not a defect. | `_recognize_breakouts` |

### 9.2 Attribution against C1

Setup book, same worlds as §3. Source: `output_c2/attribution.json` and `attribution_differences.csv.gz`.

| Configuration | Interp. | ED | SO | F | L_ed | L_fill | Fills added / removed vs C1 | Filled lineages added / removed |
|---|---|---|---|---|---|---|---|---|
| C1 | contextual | 217 | 178 | 177 | 201 | 177 | — | — |
| | baseline | 233 | 178 | 177 | 205 | 177 | — | — |
| C1 + window_readiness | contextual | 218 | 180 | 179 | 202 | 179 | +3 / −1 | +2 / 0 |
| | baseline | 234 | 180 | 179 | 206 | 179 | +3 / −1 | +2 / 0 |
| C1 + retest_stop_zone_edge | both | unchanged | | | | | 0 / 0 (plans change, see 9.3) | 0 / 0 |
| **C2 (frozen)** | contextual | **218** | **180** | **179** | 202 | **179** | +3 / −1 | +2 / 0 |
| | baseline | **234** | **180** | **179** | 206 | **179** | +3 / −1 | +2 / 0 |

### 9.3 Effect of each change

**Window readiness:**
- 39 `window_readiness` evaluations per interpretation: 1 entry decision and 38 economics rejections. The rejections consume the authorization, the same final state as C1.
- The one removed fill is the same lineage filling 7 bars earlier: `random_7` T03d618a45f98, now authorized at bar 468 and filled at 469 through the cancellation renewal, instead of bar 476. Two reversal fills that C1 displaced (bars 476 and 488) recur.
- Precedence example: `random_7` bar 468, lineage Z426780eff865. Its pending initial-crossing authorization is superseded by a fresh `retest_reclaim`, which enters.
- Not-ready example: `random_7` bar 234. The authorization closes, and the lineage later enters and fills on a fresh `renewed_expansion` (bar 309).
- Packet: `output_c2/packet/11_window_readiness.png`, `12_window_fresh_event_precedence.png`.

**Zone reclaim stop:**
- Changed 3 entries per interpretation, all wide zones, e.g. `multi_zone_one_bar` bar 192: stop 99.98 → 99.93 = floor_tick(99.95 − buffer). Worst net R:R moved 1.021 → 1.000 and the cap 100.40 → 100.38. All remained viable and filled.
- Stops inside the zone fell from 3 to 0. The median intraday retest stop stays 0.34 ATR15, because point zones dominate.
- No other plan changed (`test_zone_stop_correction_touches_only_wide_zone_reclaims`).
- Packet: `output_c2/packet/13_zone_reclaim_stop.png`.

**Regression check (clarification 5).**
- Neither change removed an executable opportunity. Window readiness changes one lineage's entry bar and adds two fills; the stop change alters only the three plans.
- No restriction was added. Both are adopted in the frozen configuration.
- Paired contextual vs baseline across the five random worlds: 4 / 10 fill differences, unchanged from C1. Fills are 73 / 79, against 71 / 77 in C1.

### 9.4 Tests and logs

- **Added to `tests/test_corrections.py`:**
  - `test_window_readiness_continued_acceptance_authorizes`;
  - `test_window_fresh_pathway_event_takes_precedence`;
  - `test_window_not_ready_closes_and_later_development_still_trades`;
  - `test_zone_reclaim_stop_at_adverse_edge_buffer_once_and_economics_recomputed`;
  - `test_zone_stop_correction_touches_only_wide_zone_reclaims`;
  - `test_c1_reproduction_byte_identical` (×2).
- **Logs:** `verification/*_c2.log`.
- **Checksums:** `SHA256SUMS_C2` and `output_c2/SHA256SUMS`. `SHA256SUMS`, `SHA256SUMS_C1`, `output/` and `output_c1/` are unchanged.

**Open for review (unchanged):** R-1, R-2, R-3, and items (b), (c), (d), (f). Item (a) is implemented as C2-2; item (e) is retained as C1 behaviour (9.1); R-W is replaced by C2-1.

Historical evaluation remains unauthorized. This pass stops here for historical-evaluation preparation.
