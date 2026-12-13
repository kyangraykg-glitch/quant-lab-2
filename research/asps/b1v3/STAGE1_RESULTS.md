# Revised B1 V3 Stage 1: paired continuation management results

**Frozen spec:** `STAGE1_SPEC.md`, `stage1_spec.json`, `spec.sha256`, committed and pushed in `1361925` before any outcome was computed.
**Code:** `stage1.py`, `test_stage1.py`.
**Evidence:** `evidence/stage1/`, listed in `SHA256SUMS`.

**Scope:**
- the identical 40 Revised B1 V2 Setup B fills;
- SPY and QQQ, 2016–2021 development data, reserved masks preserved;
- long-only;
- one run.

No entry, stop, target or size changed. No strategy is promoted. Stage 2 and later are not run.

## 1. Implementation verification

| Check | Result |
|---|---|
| Input fills: content sha256 matches `stage1_spec.json` (`c024e728…`) | pass |
| **Validation gate:** M0 reproduces V2 `xi`, `exit`, `why`, R and net R exactly for all 40 | pass |
| Exit function | frozen `execution_foundation/model.evaluate_exit`, unchanged; only the `al15` copy differs |
| 1H tracker | `sss_v1/sss/structure.track`, unchanged |
| Tracker prefix invariance (bullish protection per bar, 3 cuts × 2 instruments) | 6 / 6 pass |
| Synthetic tests (`test_stage1.py`) | 4 / 4 pass. Covered: invalidation needs a strict close-through, so a close exactly at the level is not invalidation; no protection gives no signal; 1H/15m signal alignment (a misaligned time raises); no mutation of frozen arrays |
| Non-EMA trades identical under M1 (23 / 40) | pass |
| Credentials | not used; run under `env -i` |
| Restricted or reserved data | not accessed |

## 2. Results (stressed costs unless stated)

| Metric | M0 original | M1 stop / target / deadline | M2 + 1H protected invalidation |
|---|---|---|---|
| Trades | 40 | 40 | 40 |
| Win rate | 37.5% | 55.0% | 55.0% |
| Break-even win rate | 43.3% | 55.0% | 55.0% |
| Expectancy, gross | +0.012 | +0.096 | +0.096 |
| Expectancy, stressed (week-block CI) | −0.084 [−0.354, +0.193] | −0.0005 [−0.334, +0.323] | identical to M1 |
| Profit factor | 0.78 | 1.00 | 1.00 |
| Net R | −3.35 | −0.02 | −0.02 |
| Average winner / loser | +0.81 / −0.62 | +0.93 / −1.13 | identical to M1 |
| Exits | EMA 17, stop 10, target 9, target gap 4 | stop 17, stop gap 1, target 17, target gap 5 | identical to M1 |
| Deadline exits | 0 | 0 | 0 |
| Median / mean hold (minutes) | 39 / 373 | 142.5 / 696 | identical to M1 |
| Same-session trades (n, net R) | 34, −8.81 | 28, −9.13 | identical to M1 |
| Overnight trades (n, net R) | 6, +5.46 | 12, +9.11 | identical to M1 |
| Overnight gap R | +8.21 | +10.19 | identical to M1 |
| Median MFE / MAE (R, own window) | 0.24 / 0.43 | 0.86 / 0.83 | identical to M1 |
| MFE < 0.25 R | 21 | 11 | 11 |
| Longest losing streak | 8 | 4 | 4 |
| Realized max drawdown | 10.80 R | 11.06 R | identical to M1 |
| Longest underwater (realized), not recovered | 2,038 days | 1,739 days | identical to M1 |
| Marked max drawdown | 11.60 R | 11.77 R | identical to M1 |
| Max concurrent positions | 1 | 2 | 2 |
| Same-instrument overlap | 0 | 0 | 0 |
| By instrument | SPY −0.95, QQQ −2.40 | SPY +4.26, QQQ −4.28 | identical to M1 |
| By year (2016–2021) | +1.8, −3.6, −0.9, −1.7, −3.3, +4.4 | +2.9, −4.4, −2.0, −0.4, −1.7, +5.6 | identical to M1 |

**Paired comparisons** (week-block bootstrap: 35 entry weeks, 2,000 resamples, seed 7)

| Comparison | Δ net R | Δ per trade | 95% CI | Trades better / worse |
|---|---|---|---|---|
| M1 − M0 | +3.33 | +0.083 | [−5.75, +12.30] | 9 / 8 |
| M2 − M0 | +3.33 | +0.083 | [−5.75, +12.30] | 9 / 8 |
| M2 − M1 | 0.00 | 0.000 | [0, 0] | 0 / 0 |

**Frozen interpretation**
- Removing the 15m EMA exit is **directionally supported**: Δ > 0, but the CI includes 0.
- M2 and M1 are **indistinguishable**. They are identical on every trade, so the simpler M1 is an equally supported alternative.

Charts:
- `evidence/stage1/charts/equity_M0_M1_M2.png` (the M2 line sits exactly on top of M1);
- 17 reconciliation charts, `charts/ema_exit_*.png`, showing 5m bars, fill, stop, target, the 1H bullish protected level, and the exits of all three models.

## 3. Why M2 equals M1: the 1H thesis exit never fired

- All 40 entries had an intact bullish 1H protected reference at entry. It sat **below the stop** in every case: median 8.3, minimum 1.16, maximum 27.4 ATR (15m ATR) below it.
- A 1H close below that level must first trade through the stop. So under the current stop, the +1R target and the 3-session deadline, the 1H protected invalidation cannot pre-empt any exit.
- The protected level comes from the k = 2.0 ATR 1H S2 major swings that both B1 and SSS use.
- **This is not evidence for or against 1H thesis management.** The current trade geometry simply never exercised it.
- It becomes relevant only if a position can outlive its original stop region, such as a runner beyond +1R (Stage 5), or if stops are placed differently (Stage 3).
- Whether thesis management should use this distant 1H protected low or a nearer 1H structure is an **unresolved decision**. It is recorded in §6, not chosen here.

## 4. Reconciliation of the 17 EMA-exited trades

Ledger: `evidence/stage1/ema_reconciliation.csv`.

**Outcomes of the 17 without the EMA exit (M1 = M2)**

| Outcome | Trades |
|---|---|
| Target | 8 |
| Target gap | 1 |
| Stop | 7 |
| Stop gap | 1 |
| Deadline | 0 |

**Net R of the 17:** −4.35 under M0; −1.02 under M1 and M2.

**Where the gain comes from**
- All of Δ +3.33 R comes from these 17 trades; the other 23 are identical.
- The 6 trades M1 held **overnight** account for Δ +4.97 R, with +1.98 R of raw gaps.
- The 11 that stayed **same-session** were Δ **−1.64 R** worse than under M0: they converted small EMA exits into full stops.
- The improvement therefore depends on overnight holding. Overnight holding is within B1's 3-session contract, but it is the pattern the historical regression review flagged ("overnight gap assumptions inflated results"). With 6 trades it is not robust.

**Confirmation of the V2 finding**
- 15 of the 17 were entered with opposing 15m alignment (al15 = −1). Under M0 they were exited after 5–15 minutes, median MFE 0.16 R.
- Without the exit, the median MFE of the 17 rises to 0.93 R.

## 5. Other diagnostics

**Stop-outs that later regained the target (ex-post path, not actionable)**
- Of the 18 M1 stop-outs, 12 traded through the original target price within the original deadline window.
- This is consistent with the stop sitting inside normal noise. It is evidence for the Stage 3 stop review, not a result.

**Win rate vs payoff.** The win rate rose 37.5% → 55%, but the average loss nearly doubled (−0.62 → −1.13). The break-even win rate rose to match, so the result is essentially zero.

**Drawdown**
- Not improved in depth: 10.8 → 11.1 R realized.
- Duration is shorter but still about 4.8 years, not recovered.

**Instrument split flips sign** (SPY +4.3, QQQ −4.3). There is no stability evidence.

## 6. Critical audit after Stage 1 (directive §15)

1. **Problem addressed.** Premature 15m EMA exits on continuation trades: confirmed mechanically and removed in M1 and M2.
2. **Root cause or symptom.** The EMA exit caused premature exits, but it is **not** the root cause of B's weakness. Without it, B is still break-even before costs matter (−0.0005 R stressed).
3. **Evidence for.** Δ +3.33 R; 9 of 17 changed trades improved; the median MFE of the formerly EMA-exited trades rose from 0.16 to 0.93 R.
4. **Evidence against.**
   - The CI includes 0, with n = 40.
   - The whole gain comes from 6 overnight holds; same-session conversions lost.
   - Average loss and stop count both increased.
   - Drawdown depth is not improved.
5. **Tried before?** APv1 replaced this exit with more active exits and was worse. Stage 1 removes it and adds no active exit (M2 inert). The results are consistent with the earlier conclusion that management cannot rescue a weak entry.
6. **Why the earlier attempts failed.** They added exits on ordinary 15m swings. Here the only added exit is too distant to act.
7. **Redundant requirements.** **M2 is redundant under the current geometry:** it adds complexity with zero effect.
8. **Recreates a resolved problem?** Partially: reliance on overnight holding returns. Break-even and trailing were not reintroduced.
9. **Worsens another characteristic?** Stop frequency is up (10 → 18), average loss is larger, and maximum concurrency rises 1 → 2. Drawdown depth is slightly worse.
10. **Simpler alternative.** M1, which is equal to M2.
11. **Manual reproducibility.** Improved: stop, target and deadline only.
12. **Governing objective.** Stage 1 isolates management only. B remains far from the stated aims of expectancy ≥ +0.30 R and PF ≥ 1.75. The drawdown aim of ≤ 15 R is met, but only on 40 trades.

**Recurring problems**

| Problem | Classification after Stage 1 |
|---|---|
| Premature 15m EMA exits on B | **resolved** (removed; mechanism confirmed) |
| B continuation not positive | **recurring** (−0.0005 R stressed) |
| Results reliant on overnight gaps | **recurring** (the gain comes entirely from overnight holds) |
| Long drawdown duration | **recurring** (1,739 days, not recovered) |
| Break-even or trailing hurting | **resolved by exclusion** (none used) |
| Complexity without benefit | **recurring** (M2 adds a rule with no effect) |
| Effectiveness of 1H thesis management | **unverified** (never triggered) |
| Stop placement or stop widening | **unverified** (Stage 3; ex-post 12 of 18 stop-outs regained the target) |
| Removing confirmation or delaying entries | **unverified** (Stage 2) |
| More trades did not help | not applicable (identical fills) |

## 7. Decisions for the reviewer

1. **Accept removing the 15m EMA exit for Setup B** as directionally supported but not statistically supported. Whether this result is enough to carry it into later stages is the reviewer's decision.
2. **M2 or M1 as the carried-forward B management.** They are identical here. M2 is proposed by the directive; M1 is simpler.
3. **Reference for 1H thesis invalidation** (relevant to the Stage 5 runner):
   - the k = 2.0 1H protected low used here is below every stop, so it is ineffective;
   - choosing a nearer 1H structure would be a new definition, so it is not chosen here;
   - options: keep it (inert unless the runner outlives the stop region), or specify an alternative in the Stage 5 spec, frozen before outcomes.
4. **Overnight exposure.** Whether the B1 3-session contract stays the holding contract for comparisons, given that the gain depends on overnight holds. The directive says to preserve it in isolated comparisons, and that was done.

## 8. Recommended next action

1. Stop here for independent review, as the directive requires.
2. If approved, Stage 2 (5m breakout entry for Setup A and the March 2016 – December 2021 breakout drawdown investigation) is next in the staged plan in `REVIEW_STAGE1.md`. Its unresolved items (a)–(f) must be decided and frozen first.
3. Stage 1 does not justify claiming B is viable. The evidence points to B's recognition (Stage 4) and stop placement (Stage 3) as the places where its edge question lies, not management.
