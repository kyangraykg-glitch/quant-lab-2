# B1 V3 Phase 1: entries and stops (frozen before outcomes)

**Foundation:**
- Revised B1 V2 `63d31a7`;
- Stage 1 `98190e8`;
- corrected execution contract (`execution_foundation/contract.json`) with capped entry (`capped_entry`).

**Scope:**
- Setup A (breakout), long only;
- SPY and QQQ, 2016–2021 development data, reserved sessions masked.

**Unchanged in every arm:**
- original management: frozen `model.evaluate_exit` (stop, target, frozen 15m EMA opposing-alignment exit, deadline);
- +1R target construction (`limit + risk`);
- three-session holding period;
- portfolio rules: 1 per instrument, 2 total, one submission per instrument per 15 minutes, one fill per opportunity, stale-arm rule;
- costs: base $0.02, stressed $0.04 round trip.

Setup B is not re-run, because no Phase 1 change applies to it (§1.4).

## 1. Evidence review: existing ledgers only, before any Phase 1 outcome

Script: `p1_evidence.py`. Output: `evidence/phase1_review/`.

### 1.1 Breakout entry timing (V2 A setup book, 153 fills)

| Entry bar | n | Win | Net R/trade | Net R |
|---|---|---|---|---|
| First 15m bar after the breakout | 101 | 56.4% | +0.023 | +2.33 |
| Later 15m bars (2–9 bars) | 52 | 53.8% | −0.021 | −1.07 |

This agrees with the regression lesson that delayed entries did worse. V3 results also noted that entries delayed by the displacement wait did worse, and APv1 found its 5m triggers no better than its 15m alternative. None of these differences is significant.

### 1.2 Inherited breakout filters at recognition (outcome-blind)

Sample: 2,565 unmasked long immediate breakouts, of which 2,138 have an accepted breakout candle (body ≥ 0.3, upper-half close).

| Property | Share of accepted |
|---|---|
| 15m EMA5 > EMA9 at the breakout bar | 66.9% |
| Displacement (close − EMA20 ≥ 0.5·ATR15) at the breakout bar | 65.7% |
| 15m state "consolidation" | 9.9% |
| A 5m close above H[k] within the next three 5m bars | 52.8% |
| …also within the 0.5 ATR15 extension limit | 44.9% |
| …also with natural risk above 1 ATR15 | 37.0% |
| Pre-break 15m swing low exists | 82.4% |

**Not redundant.** The 15m EMA and displacement conditions each bind on about a third of breakouts.

**Conflict.** The original trigger-candle rule (close in the upper half) applies to the *15m* confirmation candle. That candle is incomplete at a 5m decision, so the rule cannot be evaluated there.

**Material interaction.** The original stop sits at the broken level − 0.30 ATR15. The breakout close lies a median 0.81 ATR15 above that stop, so the natural minimum of 1 ATR forces entries well above the level. Earlier 5m entries are rejected more often for this reason. This is measured (rejection counts and counterfactuals), not changed.

### 1.3 Stop-outs: structural classification (ex-post)

| Class | A, V2 setup (62 stop-outs) | B, Stage 1 M1 (18 stop-outs) |
|---|---|---|
| Genuine invalidation: target not regained before the deadline | 25 | 6 |
| Ordinary penetration: regained, with no 15m close below I first | 13 (median 0.21 ATR below stop) | 1 |
| Stop placement: regained after 15m closes below I while a deeper existing structure held | 18 (median 0.90 ATR below stop) | 0 |
| Premature entry: regained only after every known deeper reference broke | 6 | 11 |

The deeper structure is the pre-break 15m swing low for A, and the lower edge of a significant zone containing the correction extreme I for B.

**B (the 12 of 18 that regained the target)**
- 11 are premature entries: the correction low failed on a closing basis and the move resumed later from a lower low.
- 1 is an ordinary penetration.
- In none was the correction extreme inside a significant zone, so a zone-edge stop would change nothing.
- **Conclusion:** B's stop-outs are an entry-timing and recognition problem, not stop placement. No B stop revision is supported. A continuation recognition review is warranted, but is not implemented in this bounded cycle (§6).

**A: supporting-swing stop.** The pre-break swing low lies a median 3.3 ATR15 below the current stop at the stop-outs. That would put the stop a median 4.7 ATR15 below the fill, against the 2.5 ATR cap.
- Using it would reject most breakouts, or require removing the cap: two changes, and an artificial widening of the trade.
- APv1's pre-break swing stop (−0.002 R/trade vs −0.117 for its fallback) came with different targets and management.
- **Not adopted.**

**A: breakout-candle stop (adopted).** The low of the breakout candle k is the price structure that produced the breakout. With the 0.05 ATR buffer:
- it lies below the current broken-level stop in 64.5% of accepted breakouts, by a median of 0.14 ATR15 (quartile 0.43);
- that matches the depth of the observed ordinary penetrations (median 0.21 ATR), so it addresses them structurally;
- no fitted threshold is involved;
- this revision is **adopted as S1** (§2.2).

This evidence comes from the same development data, so S1's later result is in-sample and is reported as such.

### 1.4 Not changed (reviewed)

**Stop buffer 0.05 ATR15**
- There is no structural basis for another value.
- A larger buffer fitted to penetration depths would be a tuned threshold.

**Natural minimum: risk > 1 ATR15**
- Rule attribution classed its evidence as neutral or insufficient.
- It is kept, so that entry and stop effects stay isolated. Its rejections are counted and counterfactually measured.

**Maximum 2.5 ATR15** is kept.

**Setup B**
- Stop unchanged.
- Recognition unchanged in Phase 1.
- Management stays as the Stage 1 provisional M1. It is not re-run.

## 2. Exact rules

### 2.1 Entry E5: revised 5m entry for Setup A

**Opportunity.** Any frozen `engine_v2.fam_a` long opportunity whose first row is `(k, T = H[k], I = edge − 0.25·ATR15[k], "immediate")`. Recognition is unchanged:
- significant zone or 1H trendline;
- 0.15 ATR break buffer;
- the previous close is not already beyond the level;
- 26-bar same-level duplicates removed;
- the 1H structure-and-EMA-against veto.

**Breakout acceptance (preserved).**
- Breakout candle k: body ≥ 0.3 of its range, close in the upper half.
- The masks on bar k and on bar k + 1 must both be allowed.

**Decision window.** The three 5m bars that end inside the next 15m bar, end ∈ (t15[k], t15[k + 1]], are scanned in order. The decision is the first such bar b whose completed close satisfies all of:
1. `C5[b] > T`: strictly above the breakout-candle high;
2. `C5[b] − T ≤ 0.5·ATR15[c]` (inherited extension limit);
3. `EMA5_15m[c] > EMA9_15m[c]` (inherited 15m momentum);
4. `C5[b] − EMA20_15m[c] ≥ 0.5·ATR15[c]`, and `st15[c] ≠ "consolidation"` (inherited displacement, measured from the trigger close as in the original).

Here c is the last completed 15m bar at the 5m close (c = k for the first two 5m bars, and c = k + 1 for the third, which ends with it).

A bar failing 1–4 does not end the opportunity: the next 5m bar is tried, as in the frozen B1 5m method. If none of the three qualifies, **no entry** occurs. Later 15m bars are not used.

**Not required**
- The 15m trigger-candle upper-half close: that candle is incomplete at a 5m decision.
- Any 5m candle-quality or 5m EMA condition: the owner asked for no unnecessary confirmation.

The 5m close location is recorded as a diagnostic.

**Intent values**
- t = the 5m bar end;
- trigger_close = C5[b];
- atr = ATR15[c];
- zones = those known at c;
- j = k, jd = c;
- arm_atr = ATR15[k];
- session = session of bar k + 1;
- last_bar = whether bar k + 1 is the session's last 15m bar.

These intents go to the same `b1v2.replay` as the original. It applies:
- the decision window 09:45–15:30;
- the capped plan (natural minimum > 1 ATR, cap 2.5 ATR, significant opposing area inside 1R, cap = close + 0.25ρ);
- the 1-minute latency;
- portfolio, duplicate and stale-arm rules.

### 2.2 Stop S1: breakout-candle structural stop for Setup A

- **Structural reference:** I′ = min(I, L[k]), where I = edge − 0.25·ATR15[k] (the original) and L[k] is the breakout candle's low.
- **Stop:** I′ − 0.05·ATR15, the frozen buffer applied by the frozen plan.
- **Never tighter** than the original structural reference.
- The +1R target follows the new risk.
- The minimum, maximum and room checks are unchanged and are applied to the new risk.
- Sizing is in R, so financial risk is constant.
- The stop is never moved after entry.

**Diagnostic S1·T0 (not a candidate).** The S1 stop with the target fixed at the arm's original-stop target price, `limit₀ + risk₀`. This is the directive's "original absolute target" diagnostic.

### 2.3 Arms (setup book and portfolio book each)

| Arm | Entry | Stop | Role |
|---|---|---|---|
| A0 | original 15m (frozen `intents_a`) | original | benchmark; must reproduce V2 A exactly (setup 153, portfolio 146) |
| A0f | original 15m, decisions on bar k + 1 only | original | diagnostic: separates the timing window from the timeframe |
| E5 | 5m | original | entry change alone |
| S1 | original 15m | S1 | stop change alone |
| E5S1 | 5m | S1 | combined |
| S1T0, E5S1T0 | as named | S1 | absolute-target diagnostics |

## 3. Measurements

**Per arm and book**
- Trades; win rate; gross, base and stressed expectancy; profit factor; net R; average win and loss; friction R.
- Realized and marked drawdown, depth and duration; longest losing streak; week-block CI.
- Exits; target attainment; holding time; same-session vs overnight; gap R.
- Median MFE and MAE; MFE < 0.25 R.
- By year and by instrument.

**Entry quality**
- Entry price above T in ATR15 and in R.
- Minutes from the breakout-bar close to the fill.

**Funnel.** Rejection and cancellation reasons.

**Missed and new trades** (setup book, matched by opportunity id against A0)
- Both filled: entry price difference in ATR15, timing difference in minutes, ΔR.
- A0-only: count, winners, net R, and the arm's reason for not entering.
- Arm-only: count, winners, net R.

**Counterfactuals** of decisions rejected for natural minimum, cap or room, using the frozen `b1v2.counterfactual`: fill at the arrival open + $0.02, frozen exit. These measure missed winners and are diagnostic only.

**Stop-outs.** The §1.3 classification for each arm: premature entries, ordinary penetrations, stop placement, genuine invalidation.

## 4. Comparison criteria (fixed in advance)

**Primary comparison.** Portfolio book, stressed. Δ = arm net R − baseline net R, with a 95% week-block bootstrap CI: the difference of weekly sums over the union of entry weeks, 2,000 resamples, seed 7.

**Pairs**
- E5 vs A0;
- S1 vs A0;
- E5S1 vs E5;
- E5S1 vs S1;
- E5S1 vs A0;
- A0f vs A0 (diagnostic).

**Classification**
- **Supported:** Δ > 0 with CI lower bound > 0, **and** stressed expectancy per trade ≥ the baseline's.
- **Directionally supported:** Δ > 0, CI includes 0, **and** stressed expectancy per trade ≥ the baseline's.
- **Not supported:** otherwise. More trades alone do not qualify a change.

**Phase 1 priorities**, reported alongside but not part of the classification: win rate, MFE and MAE, target attainment, missed winners and premature entries.

**Carrying forward.** A change is recommended for Phase 2 only if it is at least directionally supported in the portfolio book and not "not supported" in the setup book. The combined E5S1 is recommended only if it is at least directionally supported against each single-change arm that is itself carried forward.

**No promotion.** Phase 2 and later are not run.

## 5. Verification before results are read

1. A0 reproduces the V2 A setup and portfolio ledgers exactly: instrument, opp, t, e, xi, fill, exit, why and R.
2. E5 causality:
   - every decision time is ≤ t15[k + 1] and > t15[k];
   - the decision uses only 5m bars ending at or before t and 15m values of bars ending at or before t;
   - prefix test: intents built on data truncated after the decision bar equal the full-data intents, on a sample of decisions.
3. S1: stop ≤ the original stop on every matched opportunity; never moved.
4. Synthetic tests of the E5 trigger (strict close above T, the three-bar window, extension, failed EMA or displacement continuing to the next bar, no fourth bar) and of S1 (min, never tighter).

## 6. Not done in Phase 1 (documented)

**Continuation recognition revision.** 11 of the 18 B stop-outs were premature entries, an entry-quality problem. The cause, and a non-arbitrary correction-completion rule, need a design decision. Correction completion could mean, for example, the correction's 15m structure confirming a higher low before the 5m trigger, which would be a new definition. This is reported for review, not invented here.

**Breakout drawdown investigation.** Long underwater periods are reported per arm; a full attribution is not attempted.

**Phase 2 items:** 1H thesis management, two-target runner, four-session holding.
