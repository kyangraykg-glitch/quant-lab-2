# Independent Review of Material Corrections (authorization §7)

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
