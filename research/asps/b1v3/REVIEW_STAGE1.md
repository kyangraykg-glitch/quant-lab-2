# Revised B1 V3: source-level review, research review and pre-implementation audit (before Stage 1 outcomes)

This review follows the owner directive "Revised B1 V3 – Consolidated Strategy Development Directive" (2026-12-13), §17 items 1–4. The foundation is Revised B1 V2, commit `63d31a7`.

No V3 outcome had been computed when this file was written. It uses only the existing V2 ledgers and earlier, already-published evidence.

## 1. Source-level review: directive items against the current implementation

| Directive item | Current V2 implementation (frozen) | Status / what a revision touches |
|---|---|---|
| 4H context / 1H trend | A: frozen `engine_v2.fam_a` qualification (1H state, 4H not against). B: `decide_b` checks `st1h == bullish`, `al1h != −1` and `st4h != bearish` at each decision. | B's 4H bearish veto blocked 152 crossings, and `al1h` blocks are also recorded. Review belongs to Stage 4; not changed now. |
| 15m breakout recognition (0.15 ATR buffer, body ≥ 0.3, close location > 0.5) | `fam_a` rows + `reconcile.FLAGS` A2 (break bar body ≥ 0.3, `close_loc` > 0.5), applied in `model.confirmed` | Preserved; Stage 2 keeps it. |
| Entry confirmation | A: **15m** trigger on bar q = j + 1 (`engine_v2._trigger(..., "15m")`): close > T, 5/9 EMA momentum (`_mom`), extension ≤ 0.5·ATR15, A1 (trigger `close_loc` > 0.5), EMA20 displacement (`engine_v3` change). B: 5m fresh break of a meaningful internal swing. | Stage 2 replaces A's 15m trigger with a 5m close above the breakout-bar high. `_trigger` already has a `"5m"` method (frozen B1 option), which scans 5m closes inside bar q above **T**. That is not the directive's "above the breakout-candle high", so it is not reusable as is. Conflicts to resolve before Stage 2 are listed in §4. |
| Stops | Both setups: `price_plan` stop = I − 0.05·ATR15. A: I = frozen structural stop (`engine_v3` `structural_stop`). B: I = correction extreme. Min (close − stop) > 1·ATR15 and ≥ max(0.4·ATR, $0.20); max ρ ≤ 2.5·ATR15. | Stage 3. Sizing is already risk-normalized: every result is in R of ρ. |
| Management | `model.evaluate_exit`: stop and target (+0.01 trade-through, gap-capped), **first opposing 15m EMA alignment (`al15 == −1`) after the fill → exit at the next minute's open − $0.02**, deadline 5 minutes before the 3rd session's close | **Stage 1** (this document) |
| One submission per instrument per 15 minutes | `model.replay` `repeated[sym]`, 15 minutes | It matters for 5m entry timing: a cancelled or duplicate 5m decision would suppress the next two 5m decisions. Review belongs to Stage 2; not changed. |
| Holding deadline | 3 sessions (`swing_sessions`) | Preserved in Stage 1. |
| Long only | V2 is long only. | Preserved. |

## 2. Relevant earlier research (management)

| Earlier result | Source | Relevance to Stage 1 |
|---|---|---|
| Break-even at 0.5 R: −56.2 R; structural trailing: −10.3 R (matched) | `rule_attribution/REPORT.md` D1, D2 | Not part of Stage 1. No break-even or trailing is added. |
| 50% partial + runner vs full exit on identical entries: +7.11 R; positive in direction, insufficient in size | same | Belongs to Stage 5 (runner), not Stage 1. |
| APv1 primary management (failed-expansion and 15m "protected-break" exits) was worse than the simple +1R / 15m-EMA control (−0.093 vs −0.034, CI [−0.120, −0.011]) | `adaptive_playbook_v1/REPORT.md`; `pre_implementation_contract_audit/AUDIT.md` | More active exits hurt. The APv1 "protected break" was an **ordinary 15m fractal** (−0.315 R, n = 54), and its 1H swing exit used `lo1h` (the last swing), **not** protected structure. The audit flagged this as a specification-level substitution (finding 4). Stage 1's M2 uses true protected structure instead. |
| SSS H3: M0 / M1 / M2 management variants are nearly identical (−0.1345 / −0.1345 / −0.1328) | `sss_v1/hist/H3_RESULTS.md` | Management changes did not rescue a weak entry. The same risk applies here: B's gross expectancy is only +0.012 R. |
| V2: 17 of 40 B exits were EMA exits, median hold 10 minutes, 15 of them entered with `al15 == −1` | `b1v2/REPORT.md` §5 | This is the defect Stage 1 tests. |

## 3. Stage 1 pre-implementation critical audit (directive §15 questions)

1. **Problem.** The inherited 15m opposing-EMA exit closes continuation trades within minutes, because entry inside a correction often coincides with opposing 15m alignment.
2. **Root cause or symptom.** A root cause of *premature exits* for B: two frozen rules interact mechanically. It is **not** shown to be the root cause of B's negative expectancy. Gross expectancy is +0.012 R, and the bullish-alignment entries lost through stops.
3. **Evidence for the change.** 15 of 16 entries with opposing alignment were EMA-exited, with median MFE 0.16 R and 88% within 30 minutes. Chart `B_time_or_ema_exit_SPY_20190204_1015` shows price reaching the target zone after the exit.
4. **Evidence against.** EMA exits cost −0.256 R per trade, less than a stop (−1.10). Removing them converts some small losses into full stops. 9 of the 17 bullish-alignment entries were stopped. APv1's "remove the alignment exit" management (primary) was worse than the control.
5. **Tried before?** APv1 replaced the 15m EMA exit with failed-expansion plus ordinary-swing exits, which was worse. SSS M0–M2 varied management with negligible effect.
6. **Why the earlier attempts failed.** APv1 added *more* active exits on ordinary swings, not fewer. SSS management could not compensate for a negative entry.
7. **Redundant requirements.** M1 removes an exit and adds nothing. M2 adds one exit: an audited primitive on 1H.
8. **Could it recreate a resolved problem?** It could recreate profit giveback and longer holding with more overnight exposure. These are measured.
9. **Could it worsen another characteristic?** Stop frequency, drawdown and capacity occupancy. All are measured.
10. **Simpler alternative.** M1 (stop, target and deadline only) *is* the simplest. M2 is kept because the directive proposes thesis-based 1H management.
11. **Manual reproducibility.** Improved. "Exit at stop, target, deadline, or a 1H close below the protected 1H low" is easier to follow than tracking 15m alignment.
12. **Governing objective.** It isolates whether premature exits explain part of B's weakness. It cannot by itself show a positive edge: n = 40 is small, and the result is attributable only.

**Implementation defects vs hypotheses.** No implementation defect is known in V2's B exits: the exit is the frozen rule, verified identical to the frozen engine. The EMA-exit interaction is a confirmed *design* finding. "Removing it improves B" is a hypothesis, tested by Stage 1.

## 4. Unresolved material decisions for later stages (reported, not resolved)

Each is documented here, before any component is implemented, as directive §16 requires.

**Stage 2: 5m breakout entry**
- (a) The window after the breakout bar within which a 5m close above the breakout-bar high may confirm. The original 15m method allows exactly one bar, q = j + 1.
- (b) Whether the frozen extension limit (≤ 0.5·ATR15 above T) is measured from T or from the breakout-bar high.
- (c) How 15m EMA momentum (`_mom` at q) and EMA20 displacement are evaluated at a 5m decision, using the last completed 15m bar.
- (d) The A1 favorable-close purpose at 5m: is the 5m close above the bar high itself the favorable close?
- (e) The 15-minute one-submission rule.
- (f) Whether a retest after the breakout bar ends the opportunity.

**Stage 3: structural stops**
- The definition of the "supporting 15m structure responsible for the breakout".
- The zone-edge rule for continuation stops. SSS has a precedent: `retest_stop_zone_edge`, `sss_v1/CORRECTIONS.md`.
- The buffer: needs an evidence-based measurement design before any value is chosen.

**Stage 4: continuation recognition**
- A coherent-leg definition to replace the 26-bar argmin/argmax.
- The 4H bearish veto and the `al1h` restriction.
- The reference threshold.
- P0 as a target obstacle.

**Stage 5: two-target runner** (owner instruction "Two-Target Profit Management and Runner", folded into this plan)
- R0 (full position at +1R) vs R1 (50% at TP1 = +1R, 50% runner to a structural TP2), on identical entries and risk.
- The deterministic TP2 selection: the next significant opposing zone or prior swing high / impulse extreme beyond TP1, known at the decision.
- "No credible TP2" falls back to a single target.
- Runner exits: TP2, original stop, confirmed 1H protected invalidation (the Stage 1 M2 primitive, if retained), deadline.
- No break-even or trailing.
- Per-portion cost accounting, and conservative ordering of TP1 and TP2 within one minute.
- Must be frozen before Stage 5 runs.

**Cross-stage**
- The drawdown-duration acceptance threshold. It is to be proposed before Stage 6.
- The breakout drawdown investigation (directive §11) uses existing V2 ledgers. It is scheduled with Stage 2, because entry quality is its main suspect.
- The definitions of independent intraday and swing horizons.

## 5. Staged plan (directive §13)

| Stage | Comparison | Status |
|---|---|---|
| 1 | B management M0 / M1 / M2 on the identical 40 fills | **Frozen in `STAGE1_SPEC.md`; executed in this step** |
| 2 | A entry: 15m confirmation vs 5m confirmation (stops, management and targets controlled); plus the drawdown investigation | Needs decisions 2a–2f |
| 3 | Original vs structural stop (entry and management controlled; plus an original-absolute-target diagnostic) | Needs stop-structure and buffer decisions |
| 4 | Continuation recognition review → targeted revision only if supported | Evidence review first |
| 5 | R0 vs R1 two-target runner (identical entries and risk) | Needs a frozen TP2 rule |
| 6 | Combined V3 with only the supported revisions, setup and portfolio | Last |

Each stage is frozen before it runs and stops for independent review.
