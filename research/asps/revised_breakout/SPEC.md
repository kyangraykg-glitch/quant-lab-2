# ASPS Revised Immediate Breakout (B) — Frozen Deterministic Specification

Frozen 2026-12-10; amended by Revisions 2, 3 and 4 (below). Parameters are in `spec.json` (revision 4: `spec_rev4.sha256`; revision 3: `spec_rev3.sha256`; revision 2: `spec_rev2.sha256`; revision 1: `spec.sha256`). Authority: *ASPS — Final Approved Owner
Decisions and Implementation Authorization* (OD-1 … OD-14). Source audit: commit `6a69f0b`
(`research/asps/pre_implementation_contract_audit/AUDIT.md`). Code: `rb.py` (rules), `adapter.py` (read-only exposure of
inherited quantities), `run_rb.py` (runner, guarded and not run).

**Historical testing is not authorized.** Nothing in this package reads market data. `spec.json` has
`historical_testing_authorized: false`, and the runner refuses to start without both that flag and `--authorized-by`.

Conventions: one code path serves both sides through side-normalised prices (N = price for a long, −price for a short,
with highs and lows swapped). "Bar q" is the 15m bar that has just completed; decisions are made at its close τ = t15[q].
Every rule below has an R-id. `TRACEABILITY.md` maps each R-id to code lines and tests.

---

## Revision 4 (final approval; frozen for the historical evaluation)

Authority: *ASPS — Revision 3 Final Approval and Historical Testing Authorization* (baseline `14352d5`).
- `spec.json` revision 4 has `historical_testing_authorized: true`. Its record is `spec_rev4.sha256`.
- Earlier records (`spec.sha256`, `spec_rev2.sha256`, `spec_rev3.sha256`, `spec_rev3a.sha256`) are unchanged, and
  each is verified against its commit.
- No trading rule changed from revision 3.

### R4-A-R3-1 — owner decision (ambiguity closed)

If the latest 15m reference fails after the breakout, an older reference stays eligible pre-entry provided that:
1. it was causally established (confirmed at or before k) and is the leg origin (`L[ext] = min L[ext..k]`);
2. its original fixed protective boundary is intact (R3-STOP);
3. the lineage is not invalidated, expired or retest-transitioned — decisions exist only on bars ≤ `b_last`;
4. the plan independently passes economics and obstacles (`rb.evaluate`).

No existing position's stop is ever modified: stops are fixed at the fill.

The existing `rb.select_stop` already satisfies these conditions and is unchanged. The subgroup
`stop_latest_failed_after_break = true` is reported separately (`analyze_hist.py`, stop quality). Test:
`test_R4_STOP_a_r3_1_older_reference_after_latest_fails_post_break`.

### R4-RUN — historical runner safeguards

`run_rb.historical_preflight` runs before any market data is opened, and aborts on any failure.

**Authorization and output directory:**
- the authorization flag and `--authorized-by` are both present;
- `--historical`, `--dev` and `--cache` are all given;
- the output directory is new.

**Frozen inputs:**
- the spec matches the record named by `revision.record`;
- the frozen benchmark checksum and its 16 keys verify;
- the working tree is clean, and the implementation commit is recorded.

**Data preflight.** This is `assembly_check.preflight`:
- instruments SPY, QQQ and IWM;
- exactly the 18 files, with pinned checksums;
- a fresh cache;
- the reserved-session list present.

**After loading:**
- `verify_contexts` runs the assembly invariants on every context, including the authorized date bounds. Existing
  masks are kept, because the inherited loader is unchanged.
- `provenance.json` records the authorization, commit, spec checksum, input checksums, benchmark checksum and
  invariant results.
- `SHA256SUMS` lists every output file.
- The temporary cache is deleted in all cases (`finally`).

### R4-DD — drawdown labels (reporting only)

The drawdown measures are:
- realized drawdown;
- chronological minute-close marked drawdown;
- approximate adverse intraminute exposure, `approx_adverse_intraminute_drawdown`. This was previously called the
  "conservative bound". It is **not** a guaranteed worst case: exit-minute excursions and minutes without a print are
  not covered, and no intrabar ordering is invented;
- max-entry-risk-normalized versions of the same accounts.

### R4-CMP — comparisons

- **Comparison 1:** the frozen capped results, verified, plus the saved trade ledgers, read only (immediate-breakout
  subgroup `fam A / immediate`).
- **Comparisons 2 and 3:** identical setup-book fills under benchmark and structural management, now with base, gross,
  hold and max-entry fields.
- **Portfolio under benchmark management:** `portfolio_benchmark_management`, reported with the caveat that capacity
  interactions differ, so its fills are not identical.

## Revision 3 (authoritative where it differs from Revision 2 and sections 1–12)

Authority: *ASPS — Final Independent Audit Corrections and Assembly Authorization* (baseline `1ff017e`). This is an
implementation-integrity revision. No approved rule is redesigned. No entry filter, indicator, stop-distance
restriction or management trigger is added. B is the only active pathway; A, C and D are observational.

Parameters: `spec.json` (revision 3, sha256 in `spec_rev3.sha256`). Earlier records are never overwritten:
`spec.sha256` (revision 1, verified against `aa47ea8`) and `spec_rev2.sha256` (revision 2, verified against
`1ff017e`). `spec.json` `revision.record` names the record that must match the current file. The assembly
authorization (§15) re-froze `spec.json` with `assembly_check_authorized: true` under `spec_rev3a.sha256`; the
revision-3 record `spec_rev3.sha256` is verified against `d355167`.

### R3-STOP — 15m reference lifecycle (§3)

**Activation convention.**
- A 15m supporting swing (extreme at bar `ext`) becomes a usable reference at the completed close of its fractal
  confirmation bar `c = ext + fractal_n` (`fractal_n = 2`). This is the first moment the swing is known.
- At activation the reference records:
  - `ref_id = "15m|ext|c"`;
  - `activation_ts = t15[c]`;
  - `activation_atr = ATR15[c]`;
  - the buffered price `stop = px − 0.05 · ATR15[c]`.
- The buffer is fixed for the life of the reference. It is never recomputed, widened, tightened or applied
  retrospectively.

**Failure modes.** Each one is permanent: no later ATR change can revive the reference.
- *Structural failure*: the first completed close strictly beyond the swing price on bars `ext+1 … q`.
- *Protective breach*: the first completed-bar extreme at or through the fixed buffered price on bars `c+1 … q`.
  Movement before activation is not a post-activation breach. Before activation the swing is not yet known, and the
  fractal definition already bounds bars `ext+1 … c`.
- Both events are recorded separately: `structural_failure_bar` and `protective_breach_bar`.

**Selection.**
1. Use the latest activated reference, if it is valid.
2. Otherwise use the most recent older reference that is the leg origin (`L[ext] = min L[ext..k]`) and is itself
   valid under the same rules.
3. Otherwise the stop is unassessable.

Every rejected reference is recorded in `stop_superseded` (rank, ref_id, status, failure bar).

**Ambiguity A-R3-1 (reported, no rule added).** The instruction says the fallback must not "bypass invalidation of
the original setup". It does not say whether a latest reference that fails *after* the break (bar > k) invalidates
the setup or only that reference. Lineage invalidation is already defined by the breakout level (R-REC). No new rule
is introduced: such a case is flagged `stop_latest_failed_after_break = true` on the plan and reported for an owner
decision.

### R3-PROT — protected 1H alternative (§4)

**Activation.** The level is activated at the 15m bar `a0` on which the adapter first exposes its id: the close of the
BOS bar on which `structure_pass` sets it. If an id is cleared and later re-established, the later exposure is a new
activation.

**Recorded and fixed at activation:**
- `ref_id = "1h_protected|id"`;
- `activation_ts`;
- `activation_atr = ATR15[a0]`;
- `stop = level − 0.05 · ATR15[a0]`.

**Separation of concerns:**
- historical validity is the adapter's genuineness (`prot_id ≥ 0`, `st1h` supports the trade);
- activation is `a0`;
- a subsequent breach is checked only on completed bars `a0+1 … q`.

**Breach tests.** A completed close strictly beyond the level, or a completed extreme at or through the fixed buffered
price. No intrabar ordering is assumed.

**Use.** Swing horizon only, and only when no valid 15m reference exists. It is never substituted after an economic
rejection of a valid 15m stop.

### R3-LINEAGE — filled-lineage protection (§5; supersedes R2-DUP "a filled lineage blocks its successors (chained)")

| Case | Treatment |
|---|---|
| Duplicate recognition: an equivalent level broken while an equivalent lifecycle is active, including the same candle | `duplicate` (unchanged R2-DUP); never decided |
| Re-break of an equivalent level (\|edge diff\| ≤ 0.25 ATR15[k]) while a position from an earlier lineage of that level is open at the decision time (`fill ≤ t < exit`) | decision row `position_block` / `equivalent_position_open`, with the blocking lineage; per bar, nothing is consumed |
| New breakout after the earlier lineage terminated and its position closed | evaluated on its own merits |

- One fill per lineage, portfolio exposure limits and active-equivalent suppression are unchanged.
- The unconditional chained predecessor block is removed. `predecessor` remains as provenance only.
- Status is decided with the information available at the decision timestamp: whether a position is open at `t` is
  known at `t`.
- Setup books and the portfolio keep separate position records.

### R3-RETEST — retest precedence (§6)

- A completed retest candle ends B eligibility before any decision on that candle: `b_last = retest bar − 1`.
- The retest candle is a C observation (`retest_obs`: bar, time, low, close, `closes_beyond_T`), including when it
  closes beyond the breakout extreme.
- C is never executed. Every C observation after the first retest is kept.

### R3-OBST — obstacle, destination and minor-level reporting (§7; no new filter)

| Field | Meaning | Used by a rule |
|---|---|---|
| `obstacle`, `obstacle_strength`, `obstacle_bits`, `obstacle_room_R` | the nearest significant (strength ≥ 2) zone between close and T, from all sources | yes (unchanged rejection) |
| `destination`, `destination_bits`, `room_R` | the nearest horizon-eligible significant zone ahead (intraday: 1H/PD sources; swing: all sources) | cap only (R2-CAP) |
| `minor_level_diag` | the nearest ordinary confirmed 15m fractal high between close and T | no (diagnostic) |

- A distant 4H destination never justifies an intraday trade, because 4H-only zones are not intraday destinations.
- A mixed zone's bits are the OR of its sources. Eligibility is decided per source bit.

### R3-ACCT — portfolio accounting (§8)

**Drawdown measures.**
- *Realized drawdown*: closed-trade equity in exit order.
- *Chronological minute-marked drawdown* (`portfolio_equity`):
  - every position is marked at the close of each minute it is held, from its actual fill to its actual exit;
  - equity = realised plus unrealised across all simultaneous positions, with stress round-trip costs throughout;
  - an instrument without a print in a minute carries its previous mark;
  - it is **not** an exact intraminute maximum.
- *Conservative bound*: each open position's own minute low is applied at once at each minute end. This is a bound;
  the lows are not assumed to be synchronised.
- `approx_exit_order_mae_drawdown_R` (formerly `marked_drawdown_R`) is kept only as a labelled approximation that does
  not combine simultaneous positions.

**Units.**
- Planned R (P&L / ρ).
- Max-entry-risk units (P&L / (cap − stop)).
- `entry_risk_weight = (fill − stop) / (cap − stop)`.

**Exposure.** Maximum simultaneous positions, planned R, actual risk in planned R, and entry-risk weight.

**Adverse gaps.** Stop-gap exits are reported separately (count, sum, worst).

### R3-EXC — excursions (§9)

- Target exit: the guaranteed MFE is T + trade-through (0.01), and nothing after the exit is included. The exit
  minute's low bounds the MAE from above only.
- Opening-price exits are exact over minutes `e … x−1` plus the exit open; later movement in the exit minute is
  excluded.
- Intrabar stop exits: the exit minute's high bounds the MFE from above only.
- All bounds are labelled lo/hi.

### R3-DIAG — unsuccessful-opportunity diagnostics (§10)

Every gate, temporary rejection, position block, spacing or capacity block, and cancellation row carries:
- ids, recognition and decision timestamps;
- stop source, rule, `ref_id`, activation time and ATR, buffered price;
- anchor, target, cap and binding component;
- obstacle and room; risk and maximum entry risk;
- planned RR and RR at the cap; cost qualification;
- candle fields, EMA record and horizon eligibility;
- attempt state, reason and arrival price for submitted orders.

Unavailable fields are `None` (`rb.decision_record`, `DIAG_PLAN`, `DIAG_DECISION`). The runner writes
`unsuccessful_<book>.csv.gz`.

### R3-BENCH — frozen benchmark (§11)

- `spec.json` `benchmark` pins:
  - `../capped_entry/evidence/run/results.json`;
  - sha256 `ee0b24bf…83e3`, unchanged since `5894182`;
  - the 16 required keys.
- `run_rb.load_benchmark` aborts the run on a checksum mismatch or a missing key. The results are reported verbatim,
  with the accounting differences disclosed.
- Identical-fill management comparisons are computed per setup book (not pooled and not portfolio):
  - overall, and by instrument, direction and horizon;
  - with a week-block bootstrap (fill ISO week; whole weeks resampled with replacement; 2000 reps; seed 20261210;
    percentile 95%).
- Setup-book entries can overlap in time, so they are not independent. No causal attribution to individual rules.

### R3-ASM — assembly checks (§12, `assembly_check.ctx_checks`)

**Preflight**, before any market data is opened:
- instrument scope SPY/QQQ/IWM;
- the development directory holds exactly the 18 files for 2016–2021;
- the cache is fresh, because `playbook_review.load` would otherwise unpickle an unverified cache;
- the reserved-session list is present;
- the checksums match `REDOWNLOAD_GZ_SHA256SUMS`.

**Assertions:**
- liquidation per own session: the deadline index lies in that session, it is the first minute ≥ close − 5 min, and
  the offset is the approved 5; shortened sessions are counted and checked;
- session mappings and membership, including minutes and bars after the previous session's close;
- strict timestamp ordering on every timeframe; OHLC on 15m, minutes and the management timeframes; ATR > 0;
- exact fractal delay (`conf = ext + fractal_n`) and fractal price;
- protected level: origin type and price, origin confirmed by bar end, origin extreme before the activation bar,
  activation on a BOS bar, constant level within an id run;
- prior-bar trendline snapshot ≤ t15[k−1];
- EMA: completed canonical source candle, alignment with the engine's al1h, event consistency, unique crossovers;
- zone form; mask constant within a session and false outside it; `sess_ok`;
- authorized date bounds on every timeframe (2016-01-01 ≤ t < 2022-01-01 UTC).

Malformed synthetic contexts must fail (`test_R3_ASM_*`). The run stops at the first failing context.

## Revision 2 (authoritative where it differs from sections 1–12)

Authority: *ASPS — Independent Review Corrections and Final Pre-Test Verification* (baseline `aa47ea8`). Parameters:
`spec.json` (revision 2, sha256 in `spec_rev2.sha256`; the revision-1 record `spec.sha256` is kept unchanged and is
verified against the revision-1 file at `aa47ea8`). Historical testing and the development-data assembly check are
both **not authorized** (`historical_testing_authorized: false`, `assembly_check_authorized: false`).

Rules below carry R2-ids and supersede the revision-1 text they name. Everything not named is unchanged.

### R2-CAP — C1 amendment (supersedes "C1", R-PLAN cap and the cap row of §11)

- **Unchanged:** the target T = A + 1·ρ (fixed planned 1R), the stop, the obstacle rule, economics, one-minute
  latency, adverse entry slippage, cancellation when the arrival open + slippage exceeds the cap, target conventions.
- **Cap** = min(close + 0.25ρ, (D + stop)/2), where D is the nearest applicable significant destination of the
  **horizon's own plan** (intraday: 1H/PD sources; swing: all sources). With no destination the ceiling is omitted
  (open space). The mandatory (T + stop)/2 ceiling is removed.
- Because any significant zone with close < z0 < T is an obstacle (temporary rejection), a plan that passes always has
  D ≥ T, so the destination ceiling is ≥ (T + stop)/2 = A and binds only when D < T + 0.5ρ − (anchor − close)
  (approximately).
- **Recorded per plan / trade:** planned RR (= 1), actual RR (T − fill)/(fill − stop), RR at the cap, max entry risk
  (cap − stop), actual risk (fill − stop), `cap_binding` (`entry_allowance` | `destination`), `former_c1_cap` = A and
  `would_fill_under_former_c1` (diagnostic only). Actual RR < 1 is permitted and flagged (`actual_RR_below_1`).
- Target and stop never move after a fill; the stop is never widened.

### R2-HZN — independent horizon plans (supersedes R-BOOK1, R-BOOK2, R-PF1 "same plan")

- Each horizon builds its own plan: anchor, stop, risk, target, destination, cap, obstacle check and exposure.
- **Intraday stop:** the 15m swing stop only (latest intact, else the most recent intact older leg origin). Never a 1H
  stop. No valid 15m stop → `stop_unassessable`.
- **Swing:** requires the swing thesis (1H structure with the trade and a genuine protected 1H level below the close).
  Stop: the 15m stop if valid; **only if no valid 15m stop exists**, the protected 1H level − 0.05·ATR15, accepted only
  if causally established (genuine id at q), supporting the thesis (`st1h == +1`), intact (no completed 15m close below
  the level since its activation bar), its buffered price not breached by any low since activation, and below the
  close. Otherwise `stop_unassessable`. The 1H alternative is never used because a valid 15m stop failed economics,
  and there is no stop search.
- 4H context is diagnostic only. The significant-zone threshold stays 2; ordinary fractals are diagnostic.
- **Horizon availability (R2-HZN-AV):** the full horizon (1 session intraday, 3 swing, counted from the decision
  session) must exist in the data and lie entirely in unmasked sessions at decision time; otherwise the plan is gated
  `horizon_unavailable` (`beyond_data_end` / `masked_session_in_horizon`). No order is placed, so no horizon is ever
  shortened, censored or managed with reserved minutes. Such decisions are reported in the rejection ledger.
- **Portfolio priority:** intraday first before the final two hours, swing first inside them; if the preferred horizon
  is not `ok`, the other is used when it is. One plan and at most one fill per lineage; no conversion or widening.

### R2-REARM — rearming (supersedes R-BOOK3 and the rearming row of §11; benchmark rearming unchanged)

- Temporary rejections (`stop_not_below_close`, `economics_cost_gt_0p10R`, `significant_obstacle_inside_1R`) and
  cancellations do not consume the lineage. Every completed 15m bar of an active lifecycle is re-evaluated from scratch
  (confirmation reference H[k], 16-bar window, B1 safeguards, stop validity, economics, cap). Capacity and the 15-minute
  submission spacing still apply in the portfolio.
- At most one order per lineage per decision bar; no maximum attempt count. A fill consumes the lineage.
- Logged per order: `attempt`, `previous_rejection`, `previous_cancellation`, `change_close`, `change_stop`,
  `change_target`, `change_cap`. Decision categories: `gate`, `temporary_rejection`, `cancellation`, `capacity_block`,
  `submission_spacing`, `filled`, `lifecycle_end` (`structural_invalidation`, `expiration`, `retest_transition`,
  `masked_boundary`), `recognition` (`duplicate`, `vetoed`, `predecessor_filled`).

### R2-DUP — duplicates (supersedes the duplicate text of §2 and R-BOOK4)

- An equivalent breakout (level within 0.25·ATR, within 26 bars) is a duplicate only while an earlier equivalent
  lifecycle is genuinely active at the recognition bar, judged from events at bars ≤ k: k_prev ≤ k ≤ b_last_prev, where
  b_last is the last bar on which that lineage can decide. Equivalent levels broken by the same candle are one breakout.
- Vetoed, invalidated, expired, retest-transitioned and masked-ended lineages do not suppress. A new lineage records
  `predecessor` and `predecessor_end`. Old lineages are never reactivated.
- Filled-lineage protection: a lineage whose predecessor filled (or was itself protected) in the same book is
  `predecessor_filled` (chained).

### R2-MASK — masked and reserved sessions

- Recognition requires bars k and k−1 unmasked. A lifecycle ends at its first masked bar (`masked_boundary`) without
  reading that bar's prices. Masked bars never decide, never submit, and supply no execution or management
  observation (R2-HZN-AV). Session closes, early closes and the session list come from the exchange calendar.

### R2-GRADE — APv1 diagnostic grade restored (supersedes the grade text of §1)

`apv1_grade` reproduces `apv1.score` for pathway B using `apv1._cat`, `apv1.candle`, `apv1.grade_of` and `apv1.P_SC`
read-only. Mapping to the revised setup:

| APv1 observation | Revised mapping | Note |
|---|---|---|
| ctx o1 / o2 / strong | st1h with, or neutral with st4h with / 1H or 4H EMA5 > EMA9 / st1h and st4h with | EMA momentum from the canonical adapter (exclusion applied); APv1 used `engine_v2._ema3` without the exclusion window — documented difference |
| str o1 / o2 / strong | level strength ≥ 3 or trendline / latest pre-break 15m swing intact (15m lows after it above it) / strength ≥ 3 | 15m lows over the same span as APv1's 5m lows |
| pa o1 / o2 / strong | break candle body ≥ 0.3 and loc ≥ 0.5 / adverse wick ≤ 1/3 / body ≥ 0.6 | unchanged |
| ent strong / o1 / o2 | completed 15m confirmation candle loc ≥ 0.5 and anchor − H[k] ≤ 0.25ρ / any close beyond the level in k+1..q / q − k ≤ 4 | the trigger candle is the 15m confirmation candle |
| eco o1 / o2 / strong | room to the horizon's destination ≥ 1.25R / anchor − H[k] ≤ 0.25 ATR / room ≥ 1.5R and cost ≤ 0.05R | **unmappable when no destination exists**: recorded in `apv1_missing`, never invented |

The six revised diagnostics are kept as `diag6_*`. Neither score affects eligibility, size, priority, cap, target, stop
or management; `grade_of(total, mandatory_ok)` uses the plan's status only to report F.

### R2-EMA — EMA observations

lab5 conventions (valid bars, calendar restart, 100-bar warm-up, 20-bar invalid-bar exclusion). Per 15m bar and
timeframe: availability, source candle end, persistent loose and broad alignment, previous broad alignment (transition),
momentum sign, the source candle's crossover and its timestamp, `new_event` (true only on the first 15m bar on which
that source candle is visible, so one HTF crossover is counted once), and the most recent crossover. `adapter.build_ctx`
compares the engine's `cx["al1h"]` with the canonical adapter's loose 1H alignment and raises, naming the first
differing bar, before either can be used for the veto. No new gate.

### R2-DET — deterioration (supersedes R-DET)

The latest confirmed favourable swing F is tracked separately from the **frozen reference of an active warning**. A
warning (bar trades ≥ F and closes < F) freezes ref = F. A later pivot updates F but cannot redefine the warning. The
warning is recovered only by a completed close strictly beyond the frozen ref; afterwards a new warning may form.
Warning and recovery prices and timestamps are recorded; only bars completed by the exit minute are read. Never an
exit. Exits remain exactly stop, target, protected 1H invalidation and deadline; benchmark management is unchanged.

### R2-REP — reporting edge cases (supersedes R-EXC)

- **Excursions** are reported as bounds from the fill to the exit only: `mfe_R_lo/hi`, `mae_R_lo/hi`,
  `excursion_exact`. Open-priced exits are exact. For an intrabar stop exit the exit minute's high is unordered, so it
  enters only the upper MFE bound; for a target exit the exit minute's low enters only the upper MAE bound.
- **Scheduled signals:** `scheduled_signal` (protected 1H invalidation or benchmark al15) is recorded only if its source
  candle completed at or before the actual exit, with `executed` true only when it caused the exit; `exit_cause` is
  the actual cause.
- **Risk:** planned-R (`net_R_stress`, `net_R_base`), actual-risk R, max-entry-risk R (`net_exposure_R`). Every
  position weighs 1 planned R (`risk_weight_R`); the swing quantity 2 is recorded only. Simultaneous exposure and
  adverse-gap losses (`stop_gap`) are reported.

### R2-RUN — runner

`run_rb.py --synthetic OUT` runs the complete pipeline on `synthetic.py` worlds; `--historical` is refused unless the
spec is re-frozen with authorization and `--authorized-by` is given. Outputs: opportunity, decision, rejection,
order, cancellation and trade ledgers per book (setup intraday, setup swing, portfolio); C retest and A/D observations;
the frozen capped benchmark results verbatim with sha256; identical-fill benchmark-vs-structural comparisons (setup
books, separate from the portfolio); `summary.json`; `REPORT.md`. Statistics and their definitions are in
`run_rb.stats`/`REPORT.md`: count, win rate, gross/net expectancy, PF, average win/loss, total R, realized drawdown
(closed-trade equity in exit order), marked drawdown (also applying each trade's upper MAE bound before its exit,
overlaps not netted), losing streak, holding time, costs, exit reasons, decision categories, actual-RR distribution,
excursion medians, repeated submissions, by instrument / direction / year / horizon, week-block bootstrap 95% interval
(2000 reps, seed 20261210), max-entry-risk-normalised results. No causal claims. `main()` returns 0.

---

## 1. Scope

| Pathway | Status |
|---|---|
| B immediate breakout | **active** (the only pathway that can trade) |
| C retest | observational only. Retest bars are recorded on each B opportunity (`retests`, `first_retest`); never executed |
| A continuation, D reversal | observational only. `adapter.observe_A_D` calls the frozen APv1 recogniser read-only; its output is never routed to a decision |

[Amended by R2-GRADE] Diagnostic grades are kept (`diag_points`, `diag_grade`, components), but no threshold exists. Grades affect no gate,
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

### C1 — material consequence of OD-9 [revision 1; superseded by R2-CAP]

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

- [Superseded by R2-HZN] **R-BOOK1 Shared plan, independent books.** Intraday and swing use the same stop, target, cap and economics. Each
  has its own setup book, and every lineage is evaluated in both with no capacity or frequency cap.
- [Amended by R2-HZN] **R-BOOK2 Swing thesis.** The swing plan requires, at q:
  - 1H structure with the trade (`st1h == +1`);
  - an established genuine protected 1H level protecting the trade, below the close;
  - all common mandatory checks.

  Late entry alone is never sufficient. With no protected structure, the intraday plan stays eligible.
- [Superseded by R2-REARM] **R-BOOK3 Gate order and rearming** (inherited `model.replay` order):
  1. **Gates** (not consuming): masked, unconfirmed, clock, B1 safeguards, stop unassessable, swing thesis.
  2. **Stale arm.** A later decision is stale if both its T and its stop point are within 0.1·A[q−1] of a consumed
     pair.
  3. **Plan rejection** (stop not below close, economics, obstacle) consumes the (T = H[k], stop point) pair.
  4. **Submission** consumes the pair.

  A cancelled order is therefore followed only by a materially different stop point.
- [Amended by R2-DUP] **R-BOOK4.** One fill per lineage per book. A re-break lineage whose predecessor filled in the same book is
  suppressed (`predecessor_filled`). This implements "after an unfilled opportunity was invalidated".
- [Amended by R2-HZN] **R-PF1 Selection.** Candidate decisions from all instruments and sides are processed chronologically, sorted by (τ,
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
- [Superseded by R2-DET] **R-DET Deterioration (OD-4)** is diagnostic only. It is logged on 5m bars for intraday and 15m bars for swing, from
  the fill to the actual exit:
  - a favourable pivot F formed after the fill;
  - a failed-expansion warning when a bar trades ≥ F and closes < F;
  - the warning resets when a completed bar closes > F;
  - a supporting break is logged while a warning is active.

  No deterioration event can exit.
- **R-LBL Exit labels** (fixes audit issue 1): `stop`, `stop_gap`, `target`, `target_gap_capped`,
  `protected_1h_invalidation`, `deadline`, `fill_beyond_stop_unwind`. A deadline is never labelled as deterioration.
  Benchmark management uses `ema_al15_exit`.
- [Superseded by R2-REP] **R-EXC Excursions** (fixes audit issue 10). MFE and MAE use only minutes from the fill to the exit:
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
| Entry rearming [superseded by R2-REARM] | R-BOOK3: (T, I) consumption on plan rejection and submission; 0.1·A[q−1] | `model.replay` `used[key]`, `rearm_change_atr` |
| Protected persistence and update order | `structure_pass` updates prot on 15m closes (BOS sets, CHoCH or leaving the trend clears); R-PROT persists the last genuine level and reads it before each 1H candle | `lab5/events.py:22-98`, OD-1 |
| Max-entry-risk sizing | Exposure R uses cap − stop; with C1 this equals ρ | OD-12 |
| Target, cap and cost | T = A + ρ fixed; cap = min(three ceilings) = A (C1); costs as in §9 | OD-9, OD-12, contract.json |

## 12. Remaining items (not reopening decisions)

- **C1** was resolved by the owner's C1 amendment (R2-CAP).
- **A1 (minor, resolved by convention):** when the 15-minute submission-duplicate rule is applied to both sides, it is
  keyed by instrument and direction (R-PF3).
- **A2 (minor, resolved by convention):** a protected reference established only after entry also governs the OD-1
  exit (R-PROT starts at q and takes the latest genuine level). This is the latest genuine protected level, and it
  never moves the stop.
