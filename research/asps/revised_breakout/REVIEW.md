# Independent Review

## Revision 4 — post-test review (authorization §11)

The full review is in `HISTORICAL_EVALUATION.md`.

**Recurring problems, classified:**
- **Resolved:** sample size; the A-R3-1 rule question.
- **Partially resolved:** missing or invalid stops.
- **Recurring:**
  - negative gross edge;
  - low target attainment (8.6%) and deadline-dominated exits;
  - re-break churn (subsequent breakouts −0.167 R);
  - shorts;
  - the swing horizon in the portfolio;
  - tight stops;
  - deterioration in 2020–2021;
  - actual RR below 1 on 51% of fills.
- **Unverified:**
  - retest execution (not authorized);
  - rejection counterfactuals (none computed);
  - the older-reference-after-post-break-failure subgroup (no fills).

**Findings by type:**
- **Defects:** none found.
- **Statistical uncertainty:** the paired management differences include zero (intraday −0.013 [−0.029, +0.003]; swing +0.016 [−0.083, +0.106]).
- **Hypotheses:** recorded only. None is adopted.


## Revision 3 — final regression review (audit §14)

**Ground rules:**
- No historical data was run in this cycle, apart from the limited assembly check (structural invariants only). Every
  statement about performance is **empirically unverified**.
- Synthetic counts below come from seeded random worlds. They show only how the rules behave mechanically.

### Per material correction

**R3-STOP — reference activation and fixed buffer.**
- *Root problem.* Revision 2 judged every reference with `0.05·ATR[q]` at the decision bar. A reference breached at
  activation-time ATR could be revived by a later ATR expansion. A valid one could be rejected by a later
  contraction, which amounts to a retrospective buffer.
- *Supporting evidence.* OD-7 defines the stop as the swing price less a buffer. A protective level known at time t
  cannot depend on volatility measured later. The revision-1 C-6 review already required "intact since
  confirmation".
- *Contradictory evidence.* None. The buffer magnitude (0.05 ATR) is unchanged.
- *Prior attempts.* Revision 1 used the breakout-bar ATR; revision 2 used the decision-bar ATR.
- *Regressions.* Existing stop tests pass unchanged. In the synthetic worlds A is constant, so behaviour there is
  unchanged.
- *Simpler alternative.* Activation at the extreme bar was rejected: the swing is not known until confirmation, so
  that would be look-ahead.
- *Open.* Ambiguity A-R3-1 (DEFECTS.md) is reported, not resolved.

**R3-PROT — protected activation.**
- *Root problem.* The activation bar was included in the breach window, and its ATR was the decision bar's.
- *Change.* Checks now run only on bars after activation, with the buffer fixed at activation. The "breach before
  activation" case (`frm=9`, low at bar 8) is still accepted. A new test also covers a close below the level before
  activation.
- *Simpler alternative.* Requiring an uninterrupted history since the origin swing was rejected. It would treat
  pre-activation history as a breach, which the audit forbids.
- *Unchanged.* The intraday horizon still never uses the protected level.

**R3-LINEAGE — no chained predecessor blocking.**
- *Root problem.* Revision 2 blocked every successor of a filled lineage, permanently and across sessions. A
  genuinely new breakout days later, after the original position closed, was suppressed by history.
- *Supporting evidence.* The owner's standing instruction to evaluate every qualifying setup, with no setup-level
  frequency caps. The audit explicitly distinguishes the three cases.
- *Risk.* Re-entering a level that just failed — the historical "re-break churn" problem (C-9). It is contained,
  because a re-break cannot fill while the earlier position is still open, and it is measured: re-breaks,
  `attempt_distribution`, `net_R_by_attempt` and the `position_block` counts are reported.
- *Causality.* Whether a position is open at t is known at t. The truncation test shows identical block decisions.
- *Simpler alternative.* Keeping the 26-bar window was rejected: it reintroduces a time-based cap.

**R3-RETEST — retest precedence.**
- *Root problem.* A candle that completed a retest and closed beyond H[k] was decided as a B confirmation on the same
  candle, so one candle counted as both B and C.
- *Impact (synthetic).*
  - 59 of 76 lineages in the random worlds end by retest transition;
  - intraday setup-book fills fall from 18 (revision 2 evidence) to 9;
  - causality seeds 0 and 3 now have no decision bars.
  - The per-seed test therefore asserts recognition only. The 12-seed coverage test asserts that decisions,
    submissions and trades are all exercised.
- *Caveat.* Random walks retest more often than the inherited data may. The real frequency is unknown until
  authorized evaluation.
- *Simpler alternative.* Letting B decide first and then transitioning was rejected: the audit fixes the order.

**R3-ACCT — chronological accounting.**
- *Root problem.* Exit-order equity with per-trade MAE understates the loss of simultaneous positions. The new test
  shows 2.04 R approximate against 4.08 R chronological.
- *Retained.* The approximation stays, renamed, for continuity.
- *Limits.* Minute closes are not an intraminute maximum. The conservative bound is a bound, not a synchronised
  observation.
- *Synthetic runner.* The swing book shows chronological drawdown above realised drawdown (1.41 R vs 1.01 R).

**R3-BENCH.**
- *Root problem.* Keys could vanish silently, and the frozen file was not verified.
- *Change.* The checksum and keys are pinned in the frozen spec. Pooled cross-book pairs are replaced by per-book
  pairs with week-block intervals, because setup-book entries are not independent.

**R3-ASM.**
- *Root problem.* One vacuous check (F-12) and missing invariants.
- *Change.* Every invariant has a malformed-context test that must fail. Two blind spots and one dtype fragility found
  while writing them were fixed: D-R3-1 and D-R3-4.

### Recurring problems — status

| Problem | Status in revision 3 | Measured by |
|---|---|---|
| Look-ahead in levels, swings, EMA, trendline | No new source of look-ahead. The truncated-vs-extended tests pass for 12 seeds; the assembly check verifies fractal delay, trendline snapshot and EMA source on real contexts | `test_R_CAUSAL_*`, R3-ASM |
| Duplicate / chained fills | One fill per lineage; equivalent-position block; same-candle duplicates | `test_R_DUP_*` |
| Late entry risk | Unchanged rule (entry allowance 0.25ρ). Measured with `would_fill_under_former_c1_share` and `entry_risk_weight` (synthetic intraday 0.44 / portfolio 0.33 former-C1 share) | stats |
| Actual RR < 1 | Permitted by C1 and flagged. Synthetic share 0.56 intraday / 0.67 portfolio; synthetic only, no inference | `actual_RR_below_1_share` |
| Wide protected-1H stops | Swing only and only without a valid 15m stop. `stop_source` counts are reported; no protected-1H fills occurred in the synthetic run | `stop_source` |
| Profit giveback | Reported; never used by a rule | `giveback_before_target` |
| Incomplete horizons | Policy kept: a plan is `horizon_unavailable` when its horizon leaves the data or crosses a masked session. Exclusions are reported per book (synthetic swing: 35 masked-session, 15 beyond-data-end) | `horizon_exclusions` |
| Drawdown understated | Chronological account added | R3-ACCT |

**Review repetition.**
- The synthetic suite was re-run after each correction. Once all corrections and the fixes for D-R3-1 … D-R3-5 were
  in, the full synthetic suite (126 cases), the regression suite (64), `verify_frozen` and the synthetic runner were
  run on the final code (`evidence/rev3/`).
- No further defect was found in the final pass.

---

## Revision 2 — second-pass review of the correction cycle

**Ground rules:**
- No historical data was run, so every performance statement is **empirically unverified**.
- A passing synthetic test shows only that the code implements the written rule.

**Evidence base:** the revision-1 review below, which holds the APv1 ledger facts. They come from
`pre_implementation_contract_audit/AUDIT.md`, `adaptive_playbook_v1/REPORT.md` and the frozen capped benchmark.

**The twelve questions, per correction:**
1. Root problem?
2. Does prior research support or contradict it?
3. Does it duplicate another rule?
4. Does it recreate a historical problem?
5. Is it excessively restrictive?
6. Does it invite chasing or false signals?
7. Is the stop placement inappropriate?
8. Does it worsen another component?
9. Is a simpler implementation available?
10. Is it manually reproducible?
11. Is it automatable?
12. Does it contribute to profitability?

### R2-1 C1 amendment: flexible cap, actual RR < 1 permitted

| Q | Answer |
|---|---|
| 1 | Under the fixed 1R target, (T+stop)/2 equals the anchor. Revision 1's cap therefore admitted only arrivals at or below the decision close, so a strong confirmation that gapped up was always missed (revision-1 C1) |
| 2 | Supports: the frozen capped benchmark (`capped_entry_025R`) used a 0.25R entry allowance, and this restores the same scale. Contradicts: APv1 showed that fills worse than planned degrade realised R (42.7% of APv1 fills risked more than ρ). Accepting fills up to close + 0.25ρ brings that risk back, though bounded and recorded |
| 3 | No. The destination ceiling is now a distinct, sometimes binding constraint. It binds only when D lies in roughly [T, T + 0.5ρ], because a destination below T is an obstacle |
| 4 | Partly. The worst case is a fill at the cap with actual RR = (T − cap)/(cap − stop) ≈ 0.6. Win rate must exceed about 1/(1 + RR_at_cap) on such fills. `actual_RR_below_1`, `RR_at_cap` and `would_fill_under_former_c1` make it measurable |
| 5 | No. It is less restrictive than revision 1 |
| 6 | The cap is fixed before submission and an arrival above it cancels: no chasing within a decision. Chasing across decisions is reviewed under R2-3 |
| 7 | The stop is unchanged and never moved |
| 8 | Capacity is used more often (more fills), so other lineages may meet capacity blocks |
| 9 | No: one `min()` over at most two ceilings |
| 10, 11 | Yes, yes |
| 12 | It raises the fill rate on strong confirmations, at a cost of RR on the filled excess. The net effect is **empirically unverified** |

### R2-2 Independent horizon plans; the swing 1H alternative stop

| Q | Answer |
|---|---|
| 1 | Revision 1 shared one plan (one destination, one cap) between horizons, although their destinations differ (OD-8). A swing setup without a valid 15m stop was unassessable even with a genuine protected 1H level |
| 2 | Supports: OD-1 already makes the protected 1H level the swing thesis and the exit reference, so a stop just beyond it is consistent with that thesis. Contradicts: nothing direct; APv1 never used it |
| 3 | The 1H stop and the protected-invalidation exit sit at nearly the same level, 0.05·ATR15 apart, so for such swing trades the stop usually triggers first or at about the same time. This is noted, not removed (both are mandated) |
| 4 | No. The fallback is not a candle fallback (revision-1 audit issue), only a genuine BOS level |
| 5 | Swing is still gated by the thesis and by horizon availability |
| 6 | No |
| 7 | **Risk:** the protected level can be far below, giving a wide stop and small R per point. Economics passes more easily with a wide stop, so the only bound on width is the recorded 2.5·ATR flag (`flag_cap`). Classified *empirically unverified* |
| 8 | Different caps per horizon can make the portfolio's fallback horizon fill at a different price than the preferred one would have. Logged by `horizon` and `priority` |
| 9 | No |
| 10, 11 | Yes: the BOS level and its activation bar are chart-readable; deterministic |
| 12 | It adds swing opportunities that the 15m-only rule could not assess. Net effect unknown |

**Nuance found in this review.** Re-evaluation (R2-3) can move a swing plan from a 15m stop to the 1H alternative on a
later bar. This happens only if the 15m swing becomes structurally invalid (a close through it, or a buffered breach),
never because economics failed. `change_stop` and `stop_source` record it per attempt. Tested in
`test_R_STOP_no_substitution_after_economic_rejection_then_rearm`, where economics fails and the stop is not
substituted.

### R2-3 Rearming without consumption

| Q | Answer |
|---|---|
| 1 | Revision-1 `stale()` consumed the (T, stop) pair on a plan rejection or a cancellation. One unlucky bar, such as an obstacle that later cleared or an arrival above the cap, ended the opportunity |
| 2 | Supports: OD-6 defines a 16-bar window of valid decisions. Contradicts: the inherited `model.replay` consumption (kept for the benchmark) was designed against repeated same-price orders |
| 3 | No; the 15-minute spacing and capacity remain portfolio-level limits |
| 4 | **Risk of late entries and chasing:** each bar re-anchors on its own close, so a runaway move can produce successive orders at higher prices up to k+16. Bounded by: confirmation still beyond H[k]; the obstacle and economics checks on the new plan; the per-bar cap. Logged by `attempt` and `change_close` |
| 5 | No |
| 6 | See 4. It may also re-enter after an adverse wick that left the breakout intact, which is by design |
| 7 | The stop is re-derived on each bar from the same pre-break candidates; it can only stay or move to an older swing (wider) when the latest one fails |
| 8 | More submissions mean more capacity pressure in the portfolio |
| 9 | It is already simpler than `stale()` |
| 10, 11 | Yes, yes |
| 12 | It recovers fills lost to transient rejections. Whether late re-entries are profitable is **empirically unverified**; `attempt_distribution` and results by attempt number are reported |

### R2-4 Duplicate suppression only while genuinely active

| Q | Answer |
|---|---|
| 1 | Revision 1 suppressed an equivalent breakout for 26 bars after any earlier one, including expired, vetoed or retest-transitioned lineages, so genuine new breakouts were lost |
| 2 | Supports: OD-10 (a re-break after an unfilled invalidation is new) |
| 3 | No. Filled-lineage protection is separate and chained |
| 4 | **Defect found in pass 1 (D-R2-1):** the first revision-2 rule (k_prev < k) let two equivalent levels broken by the same candle become two lineages, which could fill twice. That is the inherited same-candle duplicate problem. Fixed (k_prev ≤ k), and tested by `test_R_DUP_multiple_nearby_levels` |
| 5 | No |
| 6 | More lineages around a contested level mean more false-breakout attempts. Each needs its own confirmation, and a filled predecessor blocks the chain |
| 7, 8 | n/a; no effect on other components |
| 9 | No |
| 10, 11 | Yes, yes |
| 12 | Recovers valid re-breaks; unverified |

### R2-5 APv1 grade restored / R2-6 EMA observation record

| Q | Answer |
|---|---|
| 1 | Revision 1 replaced the APv1 grade with new diagnostics, so the revised setups could not be compared with the APv1 grade evidence. HTF crossovers were also counted repeatedly on every 15m bar |
| 2 | Supports the comparability requirement |
| 3 | `diag6_*` and the APv1 grade overlap in some inputs (structure, strength). Both are diagnostic only |
| 4 | No, because no grade affects any rule (`test_R_GRADE_independent`) |
| 5, 6, 7 | n/a (diagnostic only) |
| 8 | No. The al1h-vs-canonical check can stop an authorized run at assembly. That is intended: a difference must be identified before use |
| 9 | No |
| 10, 11 | Yes. Unmappable observations (rr without a destination) are recorded as missing, never invented |
| 12 | None directly: diagnostic |

### R2-7 Deterioration frozen reference / R2-8 reporting edge cases / R2-9 runner

| Q | Answer |
|---|---|
| 1 | Revision 1 let a new pivot redefine an active warning; the protected-signal record could contain a post-exit signal; excursions were point values that hid unordered intrabar extremes; incomplete horizons were not policy-defined; there was no complete runner |
| 2 | Supports the misleading-statistics findings of the audit (errata) |
| 3 | No |
| 4 | **Defect found in pass 1 (D-R2-2):** `scheduled_signal` recorded a protected-1H signal whose candle completed after a stop exit, which is post-exit information. Fixed, and tested by `test_R_EXIT_scheduled_signal_is_not_the_exit_cause` |
| 5 | The horizon policy gates decisions whose full horizon is not in the data or touches a reserved session. That is a restriction, but it is the only option that neither shortens nor censors a horizon or reads masked minutes. Its frequency is reported |
| 6, 7 | n/a |
| 8 | No. The exits are unchanged |
| 9 | No |
| 10, 11 | Yes, yes |
| 12 | Reporting only: prevents misleading statistics |

### Problem-list classification (revision 2)

| Problem | Status | Basis |
|---|---|---|
| Excessive restrictions | **Partially addressed** | C1 cap relaxed (R2-CAP); rearming (R2-3); 1H alternative stop (R2-2); duplicates narrowed (R2-4). The swing thesis, ρ ≥ $0.80 and the horizon-availability policy remain |
| Missed winners | **Partially addressed** | Gap-up confirmations within 0.25ρ now fill; above that they still cancel. A cancellation no longer ends the lineage |
| Late entries | **Recurring (risk)** | Re-anchoring rearms up to k+16 (R2-3); measured by `attempt` and `change_close` |
| Premature entries | Implementation-resolved | Completed 15m confirmation only; no 5m authority |
| False breakouts | Partially addressed | Confirmation, B1 safeguards, veto. More lineages may form at contested levels (R2-4) |
| LTF noise | Implementation-resolved | No LTF entry or exit authority; deterioration diagnostic |
| Tight stops | Implementation-resolved | Structural swings only; never tightened |
| Wide stops | **Empirically unverified** | The 1H alternative can be wide; only recorded flags bound it |
| Premature exits | Implementation-resolved (rules) | Four exits only |
| Profit giveback | **Recurring (risk)** | No protection below 1R (OD-14) |
| Weak directional advantage | Empirically unverified | No run |
| Redundant parameters | Partially addressed | The entry allowance and destination ceiling now both bind (R2-CAP). The stop and the protected exit nearly coincide for 1H-alternative swing trades (R2-2 Q3) |
| Unnecessary complexity | Partially addressed | Diagnostics grew (APv1 grade plus diag6 plus the EMA record), all inert |
| Misleading statistics | Implementation-resolved | Bounds, scheduled signal vs cause, 1R weighting, setup/portfolio separation, defined drawdowns, horizon policy |
| Unrealistic execution | Implementation-resolved | Corrected contract; at most one order per lineage per bar; masked sessions never execute |
| Inconsistent profitability | Empirically unverified | No run; week-block intervals prepared |

### Review repetition

**Pass 1** (code reading against each amendment, plus the new mandatory tests) found:
- **D-R2-1:** same-candle equivalent levels escaped suppression.
- **D-R2-2:** a post-exit scheduled signal could be recorded.
- **D-R2-3:** the runner's historical path imported `lab2` instead of `lab5`.
- **D-R2-4:** the first synthetic runner evidence did not exercise stops, targets, cancellations or rejections.

All were fixed (`DEFECTS.md`).

**Pass 2** repeated the full suite, the causality checks, the regression suite and `verify_frozen` after the fixes. It
also re-read:
- the cap algebra (destination ≥ T after the obstacle check);
- the lifecycle `b_last` semantics for each end reason;
- the attempt log;
- the portfolio's horizon fallback and spacing order;
- the masking of recognition, lifecycle, decisions and execution.

It found no further defects. The remaining items are the risks classified above.

---

## Revision 1


**Ground rules for this review:**
- No historical data was run, so every performance statement is **empirically unverified**.
- A passing synthetic test shows only that the code implements the written rule. It never shows that a performance
  problem is solved.

**Evidence base:**
- `research/asps/pre_implementation_contract_audit/AUDIT.md` and `ledger_checks.log`, from the APv1 ledgers at `6e8712a`;
- `research/asps/adaptive_playbook_v1/REPORT.md`;
- the frozen capped / corrected benchmarks.

**The twelve questions:**
1. What problem does it solve?
2. Why should it solve it?
3. What evidence supports it?
4. What evidence contradicts it?
5. Was a similar correction tried before?
6. Does it duplicate another rule?
7. Could it be excessively restrictive?
8. Could it recreate a previous problem?
9. Could it worsen another component?
10. Is it manually reproducible?
11. Is it deterministically automatable?
12. Does it serve the profitability objective?

## C-1 Genuine protected 1H structure (OD-1)

| Q | Answer |
|---|---|
| 1 | APv1 used the last 1H swing low (`lo1h`) as "protected structure" (audit 1.4). Swing eligibility and the swing exit were tied to ordinary swings, which can sit just under price |
| 2 | The protected low is set only at a confirmed BOS (`structure_pass`), so it marks the level whose loss changes the 1H trend reading. That is the stated thesis of a swing trade |
| 3 | The audit traced that `structure_pass` already computes it (`events.py:79`) and the engine discards it. The APv1 ledger shows protected-break exits at −0.315R mean on 54 trades, using the substitute level |
| 4 | No direct evidence either way. The genuine level is usually further away than `lo1h`, so invalidation exits will be rarer and later. That can hold losers longer (the stop still bounds them) |
| 5 | Yes. APv1 tried a protected-break exit with the substitute level; this corrects the level, not the idea |
| 6 | It overlaps the protective stop in purpose but not in level: the stop is a 15m swing − 0.05 ATR, the reference is a 1H BOS low. Both are required by OD-1/OD-14 and are independent |
| 7 | For swing entries, yes: requiring an established protected level excludes swing plans in fresh or neutral structure. Intraday is unaffected |
| 8 | If the reference were read after a 15m CHoCH, the exit would silently disappear (the APv1 failure mode in another form). This is prevented by persistence and pre-candle reading (`test_R_EXIT_reference_persists_after_15m_choch`) |
| 9 | Fewer early exits means more deadline and stop exits. The effect on expectancy is unknown |
| 10 | Yes: mark BOS events on a 1H chart; the protected low is the last opposite swing before the break bar |
| 11 | Yes: `adapter.protected_series`, `rb.protected_exit_minute` |
| 12 | Only if trend-structure loss is informative. **Empirically unverified** |

## C-2 EMA observations; inherited combined veto (OD-2)

| Q | Answer |
|---|---|
| 1 | APv1 recorded no crossovers (audit 1.8). Its EMA usage mixed sources |
| 2 | A single canonical source (the lab5 classifier conventions) makes the veto and the diagnostics consistent and reproducible |
| 3 | `test_R_EMA_loose_alignment_matches_classifier`: the derived loose alignment equals `classify` on 1,000+ synthetic bars |
| 4 | None on profitability. The observations are diagnostic and gate nothing except the inherited veto |
| 5 | The veto is inherited unchanged from `fam_a`. The observations are new records, not rules |
| 6 | No. The veto requires both structure and EMA against; the observations are records only |
| 7 | The veto only removes breakouts against both 1H structure and 1H EMA, which is the inherited restriction |
| 8 | No: there is no fresh-cross, LTF or all-timeframe requirement, so the over-filtering of earlier variants is not re-introduced |
| 9 | No |
| 10 | Yes: EMA 5/9/20 on completed 1H/4H candles |
| 11 | Yes: `adapter.ema_obs` |
| 12 | Neutral by design: it gives information for later analysis |

## C-3 Prior-bar trendline (OD-3)

| Q | Answer |
|---|---|
| 1 | A swing confirmed by the breakout bar could reshape the line it was "breaking" (audit N3) |
| 2 | Using the line known at k−1 removes same-bar construction |
| 3 | The code reading in audit N3, `engine_v2.py:106` |
| 4 | None |
| 5 | No |
| 6 | No |
| 7 | Slightly: some trendline breaks that existed only with the reshaped line disappear |
| 8 | No |
| 9 | No |
| 10 | Yes |
| 11 | Yes: `adapter.trendline_prior` |
| 12 | Removes a causality risk; the profit effect is unknown |

## C-4 Deterioration as diagnostic, with reset (OD-4)

| Q | Answer |
|---|---|
| 1 | APv1 exited on failed expansion and never reset the warning (audit 1.3). Corrected, 245/431 trades (56.8%) left by deterioration, 99 of them after MFE ≥ 0.5R |
| 2 | Making it diagnostic removes the exit authority that cut trades. The reset makes the diagnostic itself meaningful |
| 3 | APv1 primary management was worse than the simple +1R control (setup A/B/C CI [−0.120, −0.011], REPORT §4) |
| 4 | MFE was overstated (excursion defect), so "cut winners" is not proven. Nor is the claim that no-exit is better |
| 5 | Yes: APv1 was the attempt. This reverses its exit authority |
| 6 | No |
| 7 | No (it removes a rule) |
| 8 | Risk: profit giveback recurs, because there is no protection between entry and 1R except the stop, the 1H invalidation and the deadline |
| 9 | More trades reach the deadline. Intraday deadline exits were the best non-target group in APv1 (+0.168R, n = 95) |
| 10 | Yes |
| 11 | Yes: `rb.det_log` |
| 12 | Plausible from the APv1 control comparison. **Empirically unverified** |

## C-5 15m confirmation strictly beyond H[k], 16-bar window (OD-6)

| Q | Answer |
|---|---|
| 1 | APv1 B entered on any 5m close above H[k], with no completed 15m confirmation, and mislabelled 15m decisions (audit 1.2) |
| 2 | A subsequent completed 15m close beyond the breakout extreme is direct evidence of follow-through, at the decision timeframe |
| 3 | APv1 REPORT §4: in the portfolio, the 15m alternative performed better than the 5m trigger (−0.072 vs −0.101). The samples are small and the label defect applies |
| 4 | The confirmed entry is later and higher: more slippage from the breakout and less room. False breakouts can still confirm |
| 5 | The inherited benchmark (`model.confirmed`) uses exactly this trigger; APv1 departed from it |
| 6 | It overlaps the B1 candle safeguards, but they test candle quality while this tests follow-through |
| 7 | Possible: fast moves that never close beyond H[k] on a later 15m bar are missed |
| 8 | Late entries (a recurring problem) are possible, bounded by the 16-bar window and the zero-tolerance cap (C1) |
| 9 | With the C1 cap, a confirmation followed by an opening gap above the close cancels |
| 10 | Yes |
| 11 | Yes |
| 12 | Unknown. It restores the benchmark's entry authority |

## C-6 Stop at an intact pre-break 15m swing, no fallback (OD-7)

| Q | Answer |
|---|---|
| 1 | APv1 fell back to the breakout-candle extreme when the swing broke (audit 1.5), giving tight, non-structural stops |
| 2 | A stop below the swing that launched the breakout is structural. Without a valid swing there is no structural thesis, so no trade |
| 3 | Audit 1.5 and the APv1 stop-source table |
| 4 | Structural stops are wider. With the fixed 1R target, wider stops mean a more distant target, so target hits may be rarer (APv1: only 5% of trades reached the destination) |
| 5 | Yes: APv1's swing + fallback. The fallback is removed |
| 6 | No |
| 7 | Yes: breakouts with no intact pre-break swing within 26 bars are unassessable |
| 8 | The tight-stop problem is addressed; excessively wide stops could recur. There is no cap other than economics (no widening/tightening is allowed; the 2.5 ATR flag is recorded only) |
| 9 | Interacts with C-8: wider ρ means a wider 1R target, which interacts with obstacles |
| 10 | Yes: the selection order is stated (R-STOP3) |
| 11 | Yes: `rb.select_stop` |
| 12 | Unknown. It removes the non-structural stop |

## C-7 Significant zones as the only obstacles (OD-8)

| Q | Answer |
|---|---|
| 1 | APv1 counted ordinary 15m fractal highs as destinations, collapsing room (median B RR 0.13; audit N5) |
| 2 | Only significant inherited zones are economic obstacles; this is the inherited `price_plan` convention |
| 3 | Audit N5, `model.price_plan` |
| 4 | Ignoring nearby fractal resistance may admit trades that stall |
| 5 | The inherited benchmark uses zones only; APv1 departed from it |
| 6 | No |
| 7 | Less restrictive than APv1 |
| 8 | No |
| 9 | More qualifying trades, so more exposure to C-5/C-6 behaviour |
| 10 | Yes |
| 11 | Yes |
| 12 | Unknown |

## C-8 Fixed 1R target; cap keeping actual RR ≥ 1 (OD-9), and C1

| Q | Answer |
|---|---|
| 1 | APv1 aimed at structural destinations (median planned RR 1.56) but reached them in only 5% of trades. Its R was in planned units while 42.7% of fills risked more than ρ |
| 2 | A fixed 1R target is reachable more often. The RR ≥ 1 cap makes every fill risk at most ρ |
| 3 | The inherited benchmark uses 1R; APv1's low target-hit rate |
| 4 | C1: the cap equals the anchor, so the 0.25ρ allowance is inert and only entries with the arrival open ≤ the decision close fill. This may cause **missed winners** (strong breakouts gapping up) |
| 5 | The zero-tolerance entry was the corrected benchmark convention; the capped benchmark relaxed it. This returns to zero tolerance |
| 6 | The destination ceiling is dominated by (T+stop)/2 (redundant parameter, kept as ordered) |
| 7 | **Yes, potentially excessive:** the fill rate is bounded by how often the next minute opens at or below the close |
| 8 | Could recreate the corrected benchmark's low fill count |
| 9 | Fewer fills mean less capacity contention |
| 10 | Yes |
| 11 | Yes |
| 12 | Win rate improves only if 1R is reached more often than the stop. **Empirically unverified**. Flagged for owner confirmation |

## C-9 Re-break after invalidation (OD-10)

| Q | Answer |
|---|---|
| 1 | Inherited suppression blocked genuine new breakouts within 26 bars of an invalidated lineage (audit N4) |
| 2 | An invalidated breakout is finished; a new buffered cross is a new event |
| 3 | Audit N4 |
| 4 | Re-breaks of a level that already failed may fail more often |
| 5 | No |
| 6 | No |
| 7 | No (it relaxes a rule) |
| 8 | Repeated false breakouts at one level could be traded repeatedly. This is bounded by one fill per lineage, no re-break after a filled predecessor, and the full recognition requirement |
| 9 | More signals mean more capacity contention |
| 10 | Yes |
| 11 | Yes |
| 12 | Unknown. Re-breaks are recorded separately for evaluation |

## C-10 Independent intraday / swing books and one plan per lineage (OD-11)

| Q | Answer |
|---|---|
| 1 | APv1 mixed horizons and allowed implicit late-entry swing selection |
| 2 | Separate books give clean setup-level evaluation. Portfolio priority is deterministic by time of day |
| 3 | Owner requirement: evaluate every setup and report setup and portfolio levels separately |
| 4 | None |
| 5 | APv1 had both horizons; this separates their evaluation and fixes the priority |
| 6 | No |
| 7 | The swing thesis requirement is restrictive by design (C-1) |
| 8 | No |
| 9 | No |
| 10 | Yes |
| 11 | Yes |
| 12 | Enables measurement; it is not itself a profit rule |

## C-11 Economics and accounting (OD-12)

| Q | Answer |
|---|---|
| 1 | The $0.08/0.10R gate implies ρ ≥ $0.80 (audit 1.6), and R units hid the actual risk |
| 2 | Disclosure plus fill-based fields make risk visible. Exposure R uses the maximum permissible entry risk |
| 3 | The APv1 ledger: 42.7% risk > ρ |
| 4 | The ρ ≥ $0.80 floor excludes small-range breakouts, which is an unexamined restriction on IWM in particular |
| 5 | Kept provisionally, as decided |
| 6 | No |
| 7 | Possibly (the $0.80 floor) |
| 8 | No |
| 9 | No |
| 10 | Yes |
| 11 | Yes |
| 12 | It improves the honesty of statistics; it is not a profit rule |

## C-12 / C-13 Deadlines and the closed exit set (OD-13, OD-14)

| Q | Answer |
|---|---|
| 1 | APv1 had many exit mechanisms and mislabelled deadlines |
| 2 | Four exits only (stop, target, 1H invalidation, deadline) on the actual exchange calendar |
| 3 | Intraday deadline exits were positive in APv1 (+0.168R, n = 95, corrected labels) |
| 4 | No protection of open profit below 1R (profit giveback) |
| 5 | The inherited benchmark used stop / target / EMA / horizon. The EMA exit is now only in comparison 2 |
| 6 | No |
| 7 | No |
| 8 | Profit giveback could recur |
| 9 | No |
| 10 | Yes |
| 11 | Yes |
| 12 | Unknown. Comparison 2 vs 3 isolates it |

## C-14 Grade thresholds removed (§3)

| Q | Answer |
|---|---|
| 1 | APv1 scores blocked qualification (audit 1.7) |
| 2 | Qualification is the mandatory structure only; grades are kept for analysis |
| 3 | APv1 REPORT §2: grades above F were not ordered by outcome; score–net R correlation 0.002 |
| 4 | None |
| 5 | Reverses APv1 |
| 6 | No |
| 7 | No (it relaxes) |
| 8 | No |
| 9 | More trades |
| 10 | Yes |
| 11 | Yes (`test_R_GRADE_independent`) |
| 12 | Unknown |

## C-15 Exit labels and excursions (§4)

Problems 1 and 2: misleading statistics (97 misclassified exits; 345 contaminated excursions). Evidence: the ledger
checks. The fix is a deterministic labelling and window rule, tested. It serves the profitability objective only by
making the evaluation honest. No contrary evidence.

## C-16 Reserved-session mask on k, q−1 and q (defect D-1 found in this review)

This restores the inherited `model.confirmed` condition, which the first draft omitted. Without it, reserved
validation sessions could have produced decisions on a future authorized run. It is tested
(`test_R_MASK_reserved_sessions_never_traded`). It is not a strategy change.

---

## Recurring-problem classification

| Problem | Status | Basis |
|---|---|---|
| Excessive restrictions | **Recurring (risk)** | C1 zero-tolerance cap; ρ ≥ $0.80; swing thesis; no stop fallback. All are owner-decided; their combined fill rate is unknown |
| Missed winners | **Recurring (risk)** | Gap-up confirmations cancel under C1 |
| Late entries | Partially addressed | Strict 15m confirmation within 16 bars. Entry is still after the breakout bar by design |
| Premature entries | Addressed | No 5m authority; a completed 15m follow-through close is required |
| False breakouts | Partially addressed | Confirmation, B1 safeguards and the combined veto. Re-breaks are allowed and recorded |
| LTF noise | Addressed | No 5m/LTF entry or exit authority; deterioration is diagnostic |
| Tight stops | Addressed | Structural swing only; no candle fallback |
| Excessively wide stops | Empirically unverified | No cap other than economics (owner: no widening/tightening). The 2.5 ATR flag is recorded |
| Premature exits | Addressed (rules) | Deterioration cannot exit; only four exits |
| Profit giveback | **Recurring (risk)** | No protection below 1R by design (OD-14) |
| Weak directional advantage | Empirically unverified | No historical run |
| Redundant parameters | Partially addressed | The entry allowance and destination ceiling are inert under C1 (documented) |
| Unnecessary complexity | Partially addressed | Grades and pathways A/C/D are observational only; one active pathway |
| Misleading statistics | Addressed | Labels, excursions, planned and actual risk fields, setup/portfolio separation, errata |
| Unrealistic execution | Addressed | The inherited corrected contract: latency, cap, stop-first, conservative gaps, no duplicate costs |
| Inconsistent profitability | Empirically unverified | No historical run |

## Review repetition

**First pass** found:
- **D-1:** decisions ignored the reserved-session mask on k and q−1.
- **D-2:** the setup book listed `no_horizon` results as trades.

Both were fixed and tested (DEFECTS.md).

**Second pass**, after the fixes, re-checked:
- gate order against `model.replay`;
- causality of every read;
- the precedence table;
- the cap algebra;
- the portfolio ordering;
- the adapter's normalisation.

It found no further code defects. The remaining issues are the recorded risks above and C1.
