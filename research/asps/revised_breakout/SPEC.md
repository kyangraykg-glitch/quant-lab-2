# ASPS Revised Immediate Breakout (B) — Frozen Deterministic Specification

Frozen 2026-12-10. Parameters are in `spec.json` (sha256 in `spec.sha256`). Authority: *ASPS — Final Approved Owner
Decisions and Implementation Authorization* (OD-1 … OD-14). Source audit: commit `6a69f0b`
(`research/asps/pre_implementation_contract_audit/AUDIT.md`). Code: `rb.py` (rules), `adapter.py` (read-only exposure of
inherited quantities), `run_rb.py` (runner, guarded and not run).

**Historical testing is not authorized.** Nothing in this package reads market data. `spec.json` has
`historical_testing_authorized: false`, and the runner refuses to start without both that flag and `--authorized-by`.

Conventions: one code path serves both sides through side-normalised prices (N = price for a long, −price for a short,
with highs and lows swapped). "Bar q" is the 15m bar that has just completed; decisions are made at its close τ = t15[q].
Every rule below has an R-id. `TRACEABILITY.md` maps each R-id to code lines and tests.

---

## 1. Scope

| Pathway | Status |
|---|---|
| B immediate breakout | **active** (the only pathway that can trade) |
| C retest | observational only. Retest bars are recorded on each B opportunity (`retests`, `first_retest`); never executed |
| A continuation, D reversal | observational only. `adapter.observe_A_D` calls the frozen APv1 recogniser read-only; its output is never routed to a decision |

Diagnostic grades are kept (`diag_points`, `diag_grade`, components), but no threshold exists. Grades affect no gate,
size, priority, price or management (R-GRADE).

Mandatory qualification consists of six parts: recognition, completed confirmation, structural validity, stop
placement, economics and portfolio exposure. Nothing else qualifies or disqualifies a trade.

## 2. Recognition (OD-3, OD-5, OD-10) — `rb.recognize`

- **R-REC1 Levels.** At each 15m bar k ≥ 1 with finite ATR A[k], two kinds of level are candidates:
  - every significant zone (strength ≥ 2) in Z[k−1], the zones known before the breakout candle. Its edge is z1, the far
    side in normalised space (inherited `fam_a`);
  - the 1H trendline (R-TL).
- **R-REC2 Buffered previous-close crossing (OD-5, inherited).** A level is broken at k when:
  - C[k] − edge ≥ 0.15·A[k], and
  - C[k−1] − edge < 0.15·A[k].

  Equality conventions are inherited: `≥` on the break, `<` on the previous close.
- **R-TL Trendline at the prior bar (OD-3).**
  - v1 = `tl_proj[k]`: the line defined by the swings known at bar k−1, projected to bar k.
  - v0 = `tl_self[k−1]`: the same line at bar k−1.
  - A swing confirmed by the breakout candle cannot redefine the line.
  - Construction parameters are unchanged: min spacing 3, max projection 35, min distance 0.25·A (`adapter.trendline_prior`).
- **R-DUP Duplicate suppression (OD-10).** A newly broken level is a *duplicate* of an earlier recognised opportunity r
  when all of the following hold:
  - |edge − r.edge| ≤ 0.25·A[k];
  - k − r.k < 26;
  - r is still **standing**, meaning it was not invalidated before bar k.

  A vetoed opportunity counts as standing, which is the inherited behaviour.
  - Duplicates are recorded and never traded.
  - An equivalent earlier opportunity that *was* invalidated does not suppress. The new break is a new lineage with
    `rebreak_of` set to the earlier one. It must pass the full buffered crossing; the old lineage is never reactivated.
- **R-VETO Inherited combined restriction (OD-2).** If the 1H structure is against the trade (`st1h == −1`) *and* the lab5
  loose 1H EMA alignment is against it (`al1h == −1`) at k, the opportunity is recorded as vetoed. Either one alone
  does not veto.
- **R-LIFE Lifecycle.** The window is bars j = k+1 … k+16. Walking j in order:
  - **invalidation:** C[j] − edge ≤ −0.15·A[j]; walking stops;
  - **retest:** L[j] ≤ edge + 0.25·A[j] and C[j] > edge; recorded, and walking continues.

  The B decision range ends at:
  - the first retest bar, if there is one (`retest_transition`);
  - otherwise the bar before invalidation;
  - otherwise k+16 (expired; capped at the last bar).

## 3. Confirmation and decision clock (OD-6) — `rb.evaluate`

- **R-CONF1.** A decision is evaluated at each bar q in k+1 … b_last. Confirmation requires C[q] > H[k], strictly. When a
  bar does not confirm, the opportunity stays developing.
- **R-CONF2 Retest transition.** The first retest bar j can itself confirm, because it is evaluated with the pre-j
  immediate state, as in the inherited rows. After j, B has ended.
- **R-CONF3 B1 safeguards** (inherited `model.confirmed`, `pa.candle`):
  - breakout candle body (C−O)/range ≥ 0.3;
  - breakout candle close location (C−L)/range > 0.5;
  - confirmation candle close location > 0.5;
  - a zero range gives body 0 and location 0.5, so it fails.
- **R-CLOCK.**
  - The ET minute of t15[q] lies in [09:45, 15:30], inclusive.
  - q is not the last 15m bar of its session.
- **R-MASK.** The breakout bar k, the row bar q−1 and q must all be unmasked (inherited `model.confirmed`). Reserved
  sessions are never traded.
- There is no 5m entry authority and no further confirmation once the mandatory requirements pass. The first passing
  bar is submitted.

## 4. Stop (OD-7) — `rb.select_stop`

- **R-STOP1 Candidates.** Supporting 15m fractals (S0 rule, n = 2) that are:
  - confirmed at or before k (conf ≤ k);
  - with the extreme in [k−26, k−1].

  They are ordered by extreme bar, latest first.
- **R-STOP2 Intact.** For every bar b from extreme+1 to q:
  - C[b] ≥ swing low. A completed close strictly through the swing is structural failure; a wick is not.
  - L[b] > swing low − 0.05·A[q]. If the buffered stop was breached between formation and qualification, the swing is
    rejected.
- **R-STOP3 Deterministic selection.**
  1. If the latest candidate is intact, use it.
  2. Otherwise use the most recent older candidate that is intact **and** is the origin of the leg that produced the
     breakout, meaning L[i] ≤ min L[i … k] (no lower low between it and the breakout bar). This is the stated
     relationship by which an older swing "genuinely supports the breakout thesis".
  3. Otherwise the plan is *unassessable*.
- **R-STOP4.**
  - Stop = swing low − 0.05·A[q].
  - There is no breakout-candle fallback.
  - The stop is never widened or tightened.
  - Selection is independent of economics: there is no search to make a trade qualify.
- The same stop serves both horizons. OD-1's protected-1H invalidation is a separate exit, not a stop.

## 5. Plan, economics, obstacles and cap (OD-8, OD-9, OD-12) — `rb.plan`

- **R-PLAN1.** With close = C[q]:
  - anchor A = close + $0.02;
  - ρ = A − stop;
  - T = A + ρ (fixed 1R);
  - mirrored for shorts by normalisation.
- **R-PLAN2 Economics.** The estimate is $0.08 per share, and est/ρ ≤ 0.10 (tolerance 1e-12). This is equivalent to
  **ρ ≥ $0.80**, which is disclosed here as required.
- **R-PLAN3 Obstacles (OD-8, OD-9).**
  - The trade is rejected if any significant zone in Z[q] has its near edge z0 strictly between close and T.
  - z0 = T passes.
  - A zone containing the close (z0 ≤ close) is ignored.
  - This is the inherited `price_plan` convention, applied to both horizons.
  - Ordinary 15m and 5m fractals are not inputs to the plan.
  - With no obstacle, 1R is permitted and no destination is invented.
- **R-PLAN4 Destination (diagnostic; room only).** The destination is the nearest significant zone near edge above the
  close:
  - intraday uses only zones with a 1H-swing or previous-day source bit;
  - swing uses all significant zones.

  `room_R` = (destination − A)/ρ. The destination is never the target. Distant 4H-only zones cannot justify an intraday
  trade, although they still act as obstacles (R-PLAN3).
- **R-PLAN5 Cap.** cap = min of:
  - close + 0.25ρ (the entry allowance);
  - (T + stop)/2 (actual RR ≥ 1);
  - (destination_swing + stop)/2 (the structural-destination ceiling; ∞ when there is none).

  Then max_entry_risk = cap − stop.
- **R-PLAN6 (recorded only).** The flags natural > 1 ATR, floor (0.4 ATR / $0.20) and cap 2.5 ATR are recorded and gate
  nothing. Stops are never widened.

### C1 — material consequence of OD-9 (flagged for owner confirmation before historical testing)

With the fixed 1R target, (T + stop)/2 = (A + ρ + stop)/2 = A exactly.

- The cap therefore always equals the anchor, close + $0.02, whenever ρ > $0.08, which every economic plan satisfies.
- The 0.25ρ entry allowance can never bind, and the destination ceiling, being ≥ (T+stop)/2 whenever the obstacle check
  passes, cannot either.
- With the $0.02 entry slippage, a fill occurs only when the arrival minute opens at or below the decision close. This is
  the corrected zero-tolerance entry.
- Max permissible entry risk = ρ, and actual RR ≥ 1 on every fill.

OD-9 says both "preserve the controlled entry allowance" and "final cap ≤ (T+stop)/2". These cannot both have effect.
The specification implements the rule literally: the cap is the minimum of all three, so the RR ≥ 1 rule governs and
the allowance is inert.

Tests `test_R_PLAN_cap_equals_anchor_C1` and `test_R_PLAN_actual_rr_ge_1_for_any_fill_at_or_under_cap` fix this
behaviour. No decision is reopened. This is a stated consequence the owner should confirm before historical testing,
because it determines how many breakouts can fill.

## 6. Horizons, books and portfolio (OD-11) — `rb.horizon_status`, `rb.setup_book`, `rb.portfolio`

- **R-BOOK1 Shared plan, independent books.** Intraday and swing use the same stop, target, cap and economics. Each
  has its own setup book, and every lineage is evaluated in both with no capacity or frequency cap.
- **R-BOOK2 Swing thesis.** The swing plan requires, at q:
  - 1H structure with the trade (`st1h == +1`);
  - an established genuine protected 1H level protecting the trade, below the close;
  - all common mandatory checks.

  Late entry alone is never sufficient. With no protected structure, the intraday plan stays eligible.
- **R-BOOK3 Gate order and rearming** (inherited `model.replay` order):
  1. **Gates** (not consuming): masked, unconfirmed, clock, B1 safeguards, stop unassessable, swing thesis.
  2. **Stale arm.** A later decision is stale if both its T and its stop point are within 0.1·A[q−1] of a consumed
     pair.
  3. **Plan rejection** (stop not below close, economics, obstacle) consumes the (T = H[k], stop point) pair.
  4. **Submission** consumes the pair.

  A cancelled order is therefore followed only by a materially different stop point.
- **R-BOOK4.** One fill per lineage per book. A re-break lineage whose predecessor filled in the same book is
  suppressed (`predecessor_filled`). This implements "after an unfilled opportunity was invalidated".
- **R-PF1 Selection.** Candidate decisions from all instruments and sides are processed chronologically, sorted by (τ,
  instrument, lineage id). For each:
  - priority = **intraday** before the final two hours of the actual session, **swing** inside them;
  - the first horizon that is not gated is chosen.

  The same plan applies to both horizons, so plan rejection applies to both. One plan per lineage. The horizon is fixed
  before submission: there is no conversion between horizons and no stop change.
- **R-PF2 Capacity.** At most 1 position per instrument and 2 in total. A position occupies its instrument until its exit
  minute. A capacity block does not consume the arm.
- **R-PF3 Submission duplicate (inherited `duplicate_minutes` 15).** One submission per instrument and direction within
  15 minutes, including cancelled orders. The rules text says "same instrument and direction", while the inherited code
  is long-only and keyed by instrument; the rules text is used for two sides.
- Quantities are recorded only: intraday 1, swing 2. Equal risk is used for R.

## 7. Execution (inherited corrected behaviour) — `rb.submit`, `rb.run_exit`

- **R-EXE1 Entry.**
  - The order arrives at the minute starting τ + 1 min (one-minute latency; `model.arrival`).
  - It fills at that minute's open + $0.02 only if this is ≤ cap. Otherwise it is cancelled; the order is never
    backfilled from the minute's range.
  - The arrival must be in the decision's session and before the flat minute.
- **R-EXE2 Exit precedence per minute,** with stop activation from the fill minute:
  1. stop gap: open ≤ stop after the entry minute; fills at open − $0.02;
  2. target gap: open ≥ T + $0.01; fills at T (conservative cap);
  3. scheduled market exit at that minute's open − $0.02;
  4. deadline at its open − $0.02;
  5. stop: low ≤ stop, filled at stop − $0.02 (stop-first in the same minute);
  6. target: high ≥ T + $0.01 after the entry minute, filled at T.

  A fill at or below the stop unwinds at the next open.

## 8. Management (OD-1, OD-4, OD-13, OD-14) — `rb.manage`

- **R-EXIT1 Authorized automatic exits only:**
  1. protective stop;
  2. executable 1R target;
  3. confirmed adverse protected-1H invalidation;
  4. holding deadline.

  There is no breakeven, trailing, runner, partial or momentum exit.
- **R-EXIT2 Deadline (OD-13).**
  - Intraday: the flat minute of the entry session.
  - Swing: the flat minute of the 3rd trading session including the entry session.
  - The flat minute is the actual exchange close − 5 minutes, so early closes are honoured; the session list is the
    exchange calendar.
- **R-PROT Protected 1H invalidation (OD-1).** The reference series begins at the decision bar q:
  - ref[q] = protecting level at q;
  - for each later 15m bar, ref = its protecting level if one exists, otherwise the previous reference (persistence).

  For each 1H candle that ends after the fill and no later than the deadline minute:
  - its reference is ref at the last 15m bar ending at or before max(candle start, t15[q]). This is the reference
    applicable *before* the invalidating candle, so a CHoCH detected on an earlier 15m close inside or before the
    candle, which clears the adapter's level, cannot erase it.
  - If the candle's completed close is strictly below the reference, the position exits at the minute starting at
    candle end + 1 min, labelled `protected_1h_invalidation`.
  - Equality does not exit.
  - A scheduled exit falling at or beyond the deadline is labelled `deadline`.
  - The exit applies to both horizons whenever a reference exists.
- **R-DET Deterioration (OD-4)** is diagnostic only. It is logged on 5m bars for intraday and 15m bars for swing, from
  the fill to the actual exit:
  - a favourable pivot F formed after the fill;
  - a failed-expansion warning when a bar trades ≥ F and closes < F;
  - the warning resets when a completed bar closes > F;
  - a supporting break is logged while a warning is active.

  No deterioration event can exit.
- **R-LBL Exit labels** (fixes audit issue 1): `stop`, `stop_gap`, `target`, `target_gap_capped`,
  `protected_1h_invalidation`, `deadline`, `fill_beyond_stop_unwind`. A deadline is never labelled as deterioration.
  Benchmark management uses `ema_al15_exit`.
- **R-EXC Excursions** (fixes audit issue 10). MFE and MAE use only minutes from the fill to the exit:
  - full ranges of minutes e … x−1;
  - for an open-priced exit, the exit minute's open;
  - for a stop exit, the stop price only (the minute's high is excluded, because order is unknown and the stop is first);
  - for a target exit, the target only (the minute's low is excluded).

## 9. Accounting (OD-12) — `rb.manage`

The following are recorded per trade:
- planned risk ρ, max permissible entry risk (cap − stop), actual fill risk (fill − stop);
- planned RR, and actual RR = (T − fill)/(fill − stop);
- gross R = (exit − fill)/ρ;
- net R (stress) = (exit − fill − $0.04)/ρ, and net R (base) with $0.02;
- net actual-risk R = (exit − fill − $0.04)/(fill − stop);
- net exposure R = (exit − fill − $0.04)/(cap − stop);
- MFE and MAE in R, hold minutes, deterioration events.

Slippage ($0.02 entry and $0.02 market/stop exit) is embedded in prices and charged once. The round-trip commission is
deducted once. The $0.08 figure is used only for the economics gate. Benchmark accounting is untouched.

## 10. Comparisons (prepared, not run) — `rb.same_entry_comparison`, `run_rb.py`

1. The unchanged capped immediate-breakout benchmark (`research/asps/capped_entry`), reported from its frozen evidence
   as is.
2. Revised entries with **benchmark management**: the identical fill, stop, target and horizon, with the inherited
   `evaluate_exit` rule set (stop, target, first completed 15m bar after the fill with adverse loose `al15` exiting at
   the next minute's open, deadline).
3. The identical revised fills with **structural management** (§8).

Same-entry results are kept separate from capacity-aware portfolio results.

## 11. Source-derived reconciliation (authorization §8)

| Item | Convention | Source |
|---|---|---|
| B1 candle body | (C − O)/(H − L) in normalised prices; zero range → body 0, location 0.5 | `strategy/pa.py:19-28`, `model.confirmed` |
| Threshold equality | break `≥ 0.15A`; previous close `< 0.15A`; invalidation `≤ −0.15A`; duplicate `≤ 0.25A`; retest touch `≤ edge + 0.25A`, close `> edge`; confirmation `>` H[k]; candle `≥ 0.3`, `> 0.5`; stop intact `C ≥ low`, `L > low − buf`; obstacle `<` T; economics `≤ 0.10`; protected exit `<` ref; stop touch `low ≤ stop`; target `high ≥ T + 0.01` | `engine_v2.fam_a`, `model.price_plan`, `model.evaluate_exit`, OD text |
| Older-swing selection | R-STOP3: latest intact, else the most recent intact leg origin, else unassessable | OD-7 (relationship documented here) |
| Horizon zone eligibility | Obstacles: all significant zones, both horizons. Destination (room): intraday 1H/PD bits; swing all | OD-8, OD-9, `apv1._destinations` bit usage |
| Retest observation and lineage | Retests recorded through the window; B ends after the first retest bar (which can still confirm); C never executes | `fam_a` rows, `model.confirmed` (q = j+1) |
| Entry rearming | R-BOOK3: (T, I) consumption on plan rejection and submission; 0.1·A[q−1] | `model.replay` `used[key]`, `rearm_change_atr` |
| Protected persistence and update order | `structure_pass` updates prot on 15m closes (BOS sets, CHoCH or leaving the trend clears); R-PROT persists the last genuine level and reads it before each 1H candle | `lab5/events.py:22-98`, OD-1 |
| Max-entry-risk sizing | Exposure R uses cap − stop; with C1 this equals ρ | OD-12 |
| Target, cap and cost | T = A + ρ fixed; cap = min(three ceilings) = A (C1); costs as in §9 | OD-9, OD-12, contract.json |

## 12. Remaining items (not reopening decisions)

- **C1** (above) is a consequence of the literal rule. It needs the owner's confirmation before historical testing.
- **A1 (minor, resolved by convention):** when the 15-minute submission-duplicate rule is applied to both sides, it is
  keyed by instrument and direction (R-PF3).
- **A2 (minor, resolved by convention):** a protected reference established only after entry also governs the OD-1
  exit (R-PROT starts at q and takes the latest genuine level). This is the latest genuine protected level, and it
  never moves the stop.
