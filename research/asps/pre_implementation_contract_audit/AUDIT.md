# ASPS pre-implementation contract audit (revised primary candidate)

This is a source-code and specification audit only. No strategy was implemented or run. There were no backtests or sweeps, and no reserved, sealed, 2022+ or holdout data was read. No frozen file was modified.

| | |
|---|---|
| Audited code | Adaptive Playbook V1 at results commit **6e8712a** (branch `claude/asps-adaptive-playbook-v1-febmms`) |
| Audited files | `adaptive_playbook_v1/{apv1.py, run_apv1.py, FROZEN_SPEC.md, freeze.json, test_apv1.py}`; the inherited `source/strategy/engine.py`, `engine_v2.py`, `rules_v2.yaml`, `source/lab5/events.py`, `lab5/ema/{spec,core}.py`; `execution_foundation/{model.py, contract.json}` |
| Evidence used | Only the saved APv1 ledgers, via `ledger_checks.py`, which reads them without simulating; output in `ledger_checks.log` |

Paths below are relative to `research/asps/`. Line numbers refer to 6e8712a.

## 1. Verdict on the ten previously identified issues

| # | Issue | Classification | Affects | Key evidence |
|---|---|---|---|---|
| 1 | Absent deterioration signal labelled as a deterioration exit | **Confirmed defect** | Reporting only | 97 of 288 portfolio "failed expansion" exits had no signal before the horizon end |
| 2 | Breakout 15m confirmations recorded as 5m triggers | **Specification mismatch** | Reporting, plus decisions through the score | 92 of 253 portfolio B fills were decided at a 15m close; all 253 are labelled `5m` |
| 3 | Failed-expansion state persists after favourable recovery | **Intentional design consequence** (frozen spec silent on reset); the code follows the spec | Decisions and P&L (exits) | `apv1.py:756-763` |
| 4 | Ordinary swings substituted for protected structure | **Specification mismatch** (spec-level substitution) | Decisions and P&L | `engine.py:56` keeps `last_low`; the true protected level is computed in `events.py:79` and discarded |
| 5 | Broken supporting swing replaced by the breakout-candle stop | **Intentional design consequence** (FROZEN_SPEC §3 fallback) | Decisions and P&L | `apv1.py:431-434` |
| 6 | Estimated-cost ceiling creates a minimum planned risk | **Intentional design consequence** of U11, conflicting with U10's intent | Decisions | ρ ≥ $0.80 per share is implied |
| 7 | Diagnostic score blocks qualification | **Intentional design consequence** (FROZEN_SPEC §5 thresholds); conflicts with the revised strategy | Decisions | `apv1.py:696`, `run_apv1.py:78,98` |
| 8 | EMA crossover events not recorded | **Confirmed absence**; not a defect under the frozen spec | Diagnostics (needed for the revised strategy) | no crossover code in APv1 or the engine |
| 9 | Planned-risk target differs from fill-based reward-to-risk | **Intentional design consequence** (spec §6 R accounting), with a disclosure gap | P&L measurement units and reporting | 42.7% of fills carry risk > ρ; stop exits reach −1.525R |
| 10 | MFE/MAE include movement after an opening-price exit | **Confirmed defect** | Reporting only | `apv1.py:855-857` |

No issue was an incorrect finding.

### 1.1 Absent deterioration signal labelled as deterioration (confirmed defect; reporting only)

`apv1.py:841-851`:
```python
def to_minute(t_sig):
    if t_sig is None:
        return end                                   # no signal -> horizon end
    ...
    return min(k, end)                               # late signal clipped to horizon end
cands = [(to_minute(t_det), "deterioration_failed_expansion"), (to_minute(t_pro), "deterioration_protected_break"),
         (end, "liquidation" if row["horizon"] == "intraday" else "horizon")]
mexit, mwhy = min(cands, key=lambda z: z[0])        # ties keep the FIRST element
...
if why == "market": why = mwhy
```

**The fault.** When no signal fires, or a signal maps to the horizon end, all three candidates equal `end`. `min` then returns the first candidate, so the exit is labelled `deterioration_failed_expansion`. The ledgers contain no `liquidation` or `horizon` labels at all.

**Expected behaviour.** An exit at the session liquidation minute or the swing horizon is labelled `liquidation` or `horizon`. A signal label is used only when that signal's minute is strictly earlier than `end`. Ties between two signals at the same minute get a fixed, documented order.

**Effect.**
- P&L is unaffected: the exit minute and price are identical, and run_exit uses `mexit` only as a minute.
- Every exit-reason diagnostic is wrong. The `REPORT.md` statements "79% left by the deterioration rule" and "142 of 342 deterioration exits had MFE ≥ 0.5R" are incorrect. Corrected portfolio values (`ledger_checks.log`):

| Corrected exit | n | Mean net R |
|---|---|---|
| Genuine failed expansion | 191 | −0.025 |
| Protected break | 54 | −0.315 |
| Liquidation | 95 | **+0.168** |
| Horizon | 2 | +0.418 |
| Stop / stop gap | 68 | about −1.02 |
| Target | 21 | +1.545 |

  Deterioration exits are 245, or 56.8% of trades, and 99 of them had MFE ≥ 0.5R (with MFE still affected by issue 10).

These errata belong in the APv1 record. `REPORT.md` was not edited, pending owner instruction.

### 1.2 Breakout 15m confirmations recorded as 5m triggers (specification mismatch; decision-affecting through the score)

`apv1.py:309-313`:
```python
if tau < fr_t:                                          # immediate status
    T = S["H"][o["k"]]
    # a 15m close beyond T is also the 5m close at the same tau: recorded as the 5m trigger
    if S["C5"][b] > T:
        _emit(P, S, o, b, tau, q, "B", T, "5m", rows)
```

**What the spec requires.** FROZEN_SPEC.md:49: the 15m alternative "is recorded as the 15m trigger only if no 5m trigger qualified first".

**What the code does.** It never emits `15m` for B.

**Decision effect.**
- `score()` picks the trigger candle by the label (`apv1.py:494-497`): 5m label → 5m bar, else the 15m bar.
- For B, the entry strength observation `ent_s_fav_close_ext_0.25rho` (`apv1.py:629-630`) therefore read the 5m bar instead of the completed 15m bar.
- That can move the B score by 1 point, against a B threshold of 9, and so change qualification and fills. The size of this was not quantified, because doing so would require a re-run.

**Reporting effect.** `by_trigger` shows B as 100% 5m.

**Relation to the revised strategy.** The deeper gap is that APv1 B has no "subsequent 15m confirmation" at all. Its entry authority is any completed 5m close above H[k].

### 1.3 Failed-expansion persistence (intentional consequence of the frozen spec)

`apv1.py:751-763`:
- `failed` is set once (`failed is None` guard, line 756) and never cleared.
- A new favourable fractal (line 754-755) updates `F_px` but not `failed`.
- After the first failed expansion, any later MTF close below the latest confirmed MTF support fractal exits, even after price has closed above F and made new highs.

FROZEN_SPEC.md §7 ("Exit A: after a failed expansion, a completed MTF close below …") defines no reset, so the code is faithful.

**Expected behaviour under the revised candidate.** Deterioration is observation only, so it no longer drives exits. The observation state still needs an explicit reset rule (owner decision OD-4); otherwise deterioration labels will over-report.

### 1.4 Ordinary swings substituted for protected structure (specification mismatch at spec level; decision-affecting)

- **What `lo1h` is.** `engine.py:56` exposes `lo1h = tl1["last_low"]`, the latest *confirmed alternated 1H swing low* (`events.py:51-53`), whatever the 1H state.
- **The genuine protected level exists but is discarded.** `events.py:72-79` sets `prot` at each BOS in the trend direction: the most recent opposite swing whose extreme precedes the BOS bar. It is cleared when the state leaves the trend (`events.py:54-55`) and consumed by a CHoCH (a 15m close ≤ prot − 0.15 ATR15, `events.py:60-63`). `engine.context` drops `prot_price` (only `last_high`/`last_low` are copied).
- **Where APv1 uses `lo1h` as if it were protected:**
  - swing stop (`apv1.py:441-442`);
  - swing horizon eligibility M6 (`apv1.py:457-459`);
  - the swing protected-break exit (`apv1.py:779-788`, a 1H close < `lo1h`, no buffer);
  - A invalidation (`apv1.py:194`).
- **Intraday "protected break" is an ordinary fractal.** It is any 2-bar 15m fractal low (`apv1.py:771-778`), with no significance test.
- **The spec made the substitution.** FROZEN_SPEC.md:22 states "The protected 1H swing of a long is `lo1h`", so the code matches the spec, but the spec substituted the last swing for the protected level.
- **Size of the divergence** (how often `lo1h` ≠ prot): unverified. It needs a read-only comparison test (T-MS-3).

### 1.5 Broken supporting swing → breakout-candle stop (intentional design consequence)

`apv1.py:407-434`:
- `_prebreak_swing` returns only the *latest* confirmed 15m fractal low within 26 bars before k.
- It is "intact" only if no 5m low from the bar after the swing through τ is ≤ it (line 416).
- If that swing is broken or absent, the stop becomes `L[k]`, the breakout candle's low (line 434). An older intact swing is never considered.

This matches FROZEN_SPEC.md:100.

**Consequence.** The fallback places the stop on a candle rather than structure, typically tighter. The fallback stop cell was −0.117R (n = 56) against −0.002R (n = 238) for the swing cell (REPORT §4); this is not causal. Under "genuine structural stops" the fallback is a decision for the owner (OD-7).

### 1.6 Cost ceiling as an effective minimum risk (intentional consequence of U11; conflicts with U10)

`apv1.py:452-454`:
```python
est = EST_COST / rho          # EST_COST = 0.08
m5 = est <= 0.10 and ceiling > close
```

**Effect.**
- M5 implies **ρ ≥ $0.80 per share**, a dollar floor that is independent of ATR. FROZEN_SPEC.md:144 says "there is no risk floor".
- `flag_floor` is true for 100% of fills.
- It eliminated most A and D candidates: 1,502 A and 362 D opportunities were economics-rejected, though their counterfactuals were negative.

The cost cap is an owner rule (U11), so this is a consequence to re-decide, not a code defect (OD-12).

### 1.7 Score blocks qualification (intentional under the frozen spec; contrary to the revised candidate)

- `apv1.py:696`: `qualified = mand and tot >= P_SC["thresholds"][pw]`.
- Only qualified rows enter books and the portfolio (`run_apv1.py:78,98`).
- The horizon choice also prefers qualified plans (`apv1.py:698-703`).
- `run_apv1.checks` asserts the threshold (`run_apv1.py:512`), so that check must change in the revised build.

The revised candidate makes grades diagnostic only.

### 1.8 No EMA crossover events (confirmed absence; not a defect under the frozen spec)

What APv1 has (states only):
- `htf()` (`apv1.py:104-111`) returns 1H/4H *states*: momentum = e5 > e9, and bear-loose = e20 > e5 and e20 > e9.
- `al15` (`engine.py:43-44`) and `al1h` (`engine.py:45-54`, taken from the lab5 classifier's `alignment` column) are states.
- No 5/9 or 20/5 crossover event or timestamp is computed or stored.

What exists elsewhere:
- The inherited lab5 classifier defines triggers in `lab5/ema/spec.py:12-14`: bullish = e5 > e9 becomes true; bearish = e20 > e5 becomes true. The raw timestamp is the trigger-bar close.
- That classifier uses triggers internally ("transition" state) but does not output them.

Unverified concern: 1H EMAs are computed twice, with possibly different exclusion handling.
- `htf` uses `_ema3` on 1H bars, with no invalid-bar exclusion.
- `al1h` uses the classifier, which zeroes alignment during warm-up and `excluded_primary`.
- Test T-EMA-4 should prove they agree.

### 1.9 Planned versus fill-based reward-to-risk (intentional; disclosure gap)

The planning formulas (`apv1.py:445-453`):
- anchor = close + $0.02;
- ρ = anchor − stop;
- RR = (target − anchor)/ρ;
- ceiling = min(close + 0.25ρ, (target + stop)/2).

R = (exit − fill)/ρ (`apv1.py:853`), so the unit is *planned* risk.

Ledger facts:
- Fill-based RR is always ≥ 1.000. The ceiling guarantees this, as intended.
- 42.7% of portfolio fills carried actual risk above ρ (up to 1.233ρ). Stop exits therefore lose up to −1.525R, including gaps.
- The CTRL_UNCHANGED/CTRL_PARTIAL "+1R" target is anchor + ρ (`apv1.py:866,868`), not fill + actual risk.

This is consistent with spec §6, but reports should state both planned-R and actual-risk-R (OD-12).

### 1.10 MFE/MAE window includes the exit minute (confirmed defect; reporting only)

`apv1.py:855-857`:
```python
hi, lo = mN["high"][e:x + 1], mN["low"][e:x + 1]
```

**The fault.** For exits at a minute open (deterioration, liquidation, horizon, stop gap, target gap), the whole range of minute x occurs *after* the exit. This covers 345 of 431 portfolio trades. Under the stop-first convention, the same applies to the 65 intrabar stop exits.

**Expected behaviour.**
- For open-price exits, MFE/MAE use minutes e … x−1, plus the open of x.
- For intrabar stop exits under stop-first, the exit minute contributes only its low through the stop and none of its high.

**Effect.** MFE/MAE are not used in decisions, so this affects reporting only. MFE is overstated by an unquantified amount; quantifying it needs minute data.

### 1.11 Additional findings from this audit

| # | Finding | Classification | Affects |
|---|---|---|---|
| N1 | `REPORT.md` exit-reason table, §4 management bullets and §5 Q11 rely on the issue-1 labels | Reporting erratum | Reporting |
| N2 | The A and C 5m pivot must start "after" the bar start (FROZEN_SPEC.md:58,73), but the code accepts `v >= start5` (`apv1.py:274-275`), i.e. at or after | Specification mismatch (equality) | Decisions (rare) |
| N3 | The breakout trendline value `tl[k]` (`apv1.py:147-148`) comes from swings confirmed at or before the close of bar k itself (`engine_v2.py:106`). A swing confirmed by the breakout bar could shape the line, so the line is not strictly "known before breakout" | Unverified concern | Decisions |
| N4 | Duplicate-break suppression (`apv1.py:151-154`) also suppresses a re-break within 26 bars of an *invalidated* lineage | Intentional (inherited) | Decisions / missed opportunities |
| N5 | 15m fractal highs from the last 26 bars are destinations (`apv1.py:387-396`); the inherited benchmark uses zones only (`engine_v2.target_for`, `model.price_plan`). This is the main reason M4 bound: outcome-blind median B RR was 0.13 | Design consequence | Decisions / missed opportunities |
| N6 | `test_apv1.py` (8 tests) covers none of issues 1, 2, 3 or 10 | Test gap | Verification |

## 2. Source-to-strategy correspondence (revised primary candidate)

| Revised element | Existing source | Status |
|---|---|---|
| 4H context | `st4h`, `hi4h`/`lo4h` (`engine.py:57`, S2 zigzag); 4H EMA via `apv1._ema_tf`/`htf` | Reusable |
| 1H directional structure | `st1h` (`engine.py:56`, `last_two_pivots`, `events.py:49-53`) | Reusable |
| 1H protected swing | `prot_type/prot_price/prot_id` (`events.py:72-83`), dropped at `engine.py:56` | **Needs a read-only adapter** (OD-1) |
| 1H EMA momentum | `htf` e5 > e9 (`apv1.py:104-111`); `al1h` loose alignment (`engine.py:54`) | Reusable; definition is an owner decision (OD-2) |
| EMA crossovers | lab5 trigger definition (`lab5/ema/spec.py:12-14`), not output | **New event extraction** (OD-2) |
| Significant boundaries known before breakout | `engine_v2._zones` Z[k−1] (strength ≥ 2); `_trendlines` | Zones reusable; trendline timing is OD-3 |
| Completed 15m breakout | `apv1.recognize` B (`apv1.py:138-171`) | Reusable; crossing rule is OD-5 |
| Subsequent 15m confirmation | None. The closest is the score term `ent_o1_acceptance` (`apv1.py:637`) | **New rule** (OD-6) |
| 5m observation only | 5m is currently the decision clock and trigger (`apv1.py:306-313`) and intraday management (`apv1.py:837`) | **Remove authority** |
| 1m corrected execution | `model.arrival`, `contract.json`, `apv1.run_exit` | Reusable unchanged |
| Diagnostic grades, no threshold | `score`, `grade_of` | Reuse; remove the threshold (`apv1.py:696`, `run_apv1.py:512`) |
| Genuine structural stops | `_stop_point` (`apv1.py:423-434`); swing `lo1h` | **Owner decision** (OD-7, OD-1) |
| Controlled entry pricing | ceiling (`apv1.py:453`), IOC (`model.arrival`) | Reusable |
| Structural reward qualification | `_destinations` + M4 (`apv1.py:375-404, 450`) | **Owner decision** (OD-8, OD-9) |
| Deterioration as observation | `det_signal` (`apv1.py:743-764`) currently exits | Reuse as a logged signal; reset rule OD-4 |
| Protected 1H invalidation exit | CHoCH events in `X["ev1"]` (`events.py:60-63`) | Reusable; confirmation timeframe OD-1 |
| Independent stops, targets, deadlines | `run_exit` (`apv1.py:800-818`), session/horizon end (`apv1.py:831-833`) | Reusable; label fix (issue 1) |
| Inherited benchmark | `execution_foundation/`, `capped_entry/` | Unchanged; must be reproduced exactly |

## 3. Ambiguities and proposed deterministic definitions

Every proposal below is grounded in existing code. **None is adopted without owner approval.** Where the evidence does not favour one option, the options are listed without a preference.

**A1. Protected 1H swing: selection and update** (OD-1)
- **Current:** `lo1h`, the last confirmed 1H swing low.
- **Proposed:**
  - The protected level is `events.structure_pass`'s `prot`: set at each 1H BOS in the trade direction to the latest opposite alternated swing whose extreme precedes the BOS bar.
  - It is replaced only at the next BOS, cleared when `st1h` leaves the direction, and consumed by a CHoCH.
  - Exposed read-only by re-calling `structure_pass` with the engine's exact arguments, asserting `last_low == cx.lo1h` on every bar.
  - With no protected level, the trade has no swing eligibility.
- **Owner choices:**
  - the confirmation rule for the invalidation exit: (a) the inherited CHoCH, a 15m close ≤ prot − 0.15 ATR15; or (b) a completed 1H close below prot;
  - whether a trend-direction state without a BOS yet admits trades.

**A2. EMA alignment and crossover** (OD-2)
- **Inherited definitions:**
  - EMA α = 2/(n+1), seeded at restart, updated on valid bars (`lab5/ema/spec.py:3-7`);
  - loose bull = e5 > e9 and e5 > e20; loose bear = e20 > e5 and e20 > e9 (asymmetric);
  - momentum (APv1) = e5 > e9.
- **Proposed crossover events** (`spec.py:12-14`):
  - bullish = e5 > e9 false at bar i−1 and true at bar i; bearish = e20 > e5 likewise;
  - stamped at bar i's end and usable at τ ≥ end;
  - strict inequalities, so equality is "not above";
  - none during warm-up or exclusion, or on the first bar after a restart.
- **Owner choices:** which relation defines "1H EMA momentum" (state e5 > e9, loose alignment, or a crossover within N bars), and whether 1H uses the `_ema3` series or the classifier.

**A3. Zones and trendlines** (OD-3)
- **Zones** (`engine_v2._zones`, `rules_v2.yaml:21-28`):
  - sources: 1H swings (weight 1, live 30 sessions), 4H swings (2, 60 sessions), PDH/PDL (1), PWH/PWL (2);
  - levels merge within 0.25 ATR15; strength = summed weights; significant when strength ≥ 2;
  - the 6 nearest per side are kept, by midpoint against the bar close;
  - a lone 1H swing or lone PDH is therefore **not** significant.
- **Trendline:** the last two alternated falling 1H highs, ≥ 3 1H bars apart, projected ≤ 35 1H bars, and ≥ 0.25 ATR from the last swing price.
- **Proposed** "known before breakout": Z[k−1] (as now) and the trendline snapshot available at t[k−1], projected to bar k.
- **Owner choice:** that change, versus the current `tl[k]`.

**A4. Previous-close crossing** (OD-5)
- **Current:** C[k] − edge ≥ 0.15·A[k] and C[k−1] − edge < 0.15·A[k]. The previous close may already be above the edge by less than the buffer.
- **Options:** (a) current; (b) C[k−1] ≤ edge (a true cross from below).

**A5. Candle-body safeguards**
- **Current:** `candle()` body = (C − O)/range, signed and side-normalised; a range ≤ 0 makes it unavailable. A PA O1 is the one absolute-dollar measure.
- **Proposed:** every body safeguard is signed and side-normalised unless the owner names magnitude explicitly; a zero-range candle is "unavailable", never a pass.

**A6. Equality conventions.** The current operators below should be retained unless the owner changes them, and each gets a test (T-EQ):

| Test | Operator |
|---|---|
| Breakout distance | ≥ 0.15 ATR |
| Previous close | < |
| Invalidation | ≤ −0.15 ATR |
| Retest | low ≤ edge + 0.25 ATR and close > edge |
| Duplicate | \|Δ\| ≤ 0.25 ATR, k − k′ < 26 |
| Re-arm | \|ΔT\| > 0.1 ATR or \|Δstop\| > 0.1 ATR |
| Stop vs close | stop < close |
| RR | ≥ 1 |
| Estimated cost | ≤ 0.10 |
| Ceiling | > close |
| Fill | ≤ ceiling |
| Target | high ≥ target + $0.01 |
| Stop | low ≤ stop |
| Gap | open ≤ stop / open ≥ target + $0.01 |
| Pivot start | ≥ bar start (spec says "after": N2) |
| BOS / CHoCH | inclusive (`events.py:60,73`) |
| EMA relations | strict |
| Window ET | inclusive |
| Final two hours | τ ≥ close − 120 min |
| Portfolio exposure | `exit_t > t` |
| Duplicate window | < 15 min |

**A7. Structural stop and broken swing** (OD-7)
- **Current:** the latest pre-break 15m fractal, else the breakout candle; "broken" = any 5m low ≤ the swing.
- **Options:**
  - (a) current;
  - (b) the latest *intact* confirmed pre-break 15m fractal low within 26 bars, searching older ones; if none, unassessable (no candle fallback);
  - (c) the protected 1H swing (A1).
- **Owner choice:** "broken" = a 5m low through the level (current), or a completed 15m close through it.

**A8. Destination selection** (OD-8)
- **Current:** the nearest strictly above the decision close among:
  - significant zone near edges (intraday: only zones with a 1H-swing or PD source);
  - `hi1h`, PDH (swing adds `hi4h` and PWH);
  - 15m fractal highs from the last 26 bars;
  - for C, the previous breakout extreme.
- **Options:** (a) current; (b) the inherited benchmark set (significant zones only, `engine_v2.target_for`), excluding ordinary 15m fractals.

**A9. Structural destination vs planned 1R target** (OD-9). The inherited benchmark uses target = limit + 1R and rejects if a significant zone lies inside 1R (`model.price_plan`, `execution_foundation/model.py:43-58`). APv1 uses target = nearest destination with RR ≥ 1.
- **Options:**
  - (a) APv1;
  - (b) a fixed 1R target with structural room (no significant obstacle inside 1R);
  - (c) target = nearest significant destination, capped at a stated R, with room ≥ 1R.

  No preference is stated.

**A10. Expiry, re-arming and lineage** (OD-6, OD-10)
- **Current:**
  - window k+1 … k+16; invalidation by a close ≤ edge − 0.15 ATR;
  - duplicates suppressed for 26 bars, including after invalidation (N4);
  - (T, stop) consumption with > 0.1 ATR re-arm;
  - one fill per ID; B and C share an ID.
- **Proposed for the 15m confirmation:**
  - confirmation = a completed 15m bar j ∈ k+1 … k+N closing beyond the confirmation level;
  - the owner sets the level (H[k] or the edge), N, and whether a failed confirmation expires the lineage or leaves it developing.

**A11. Intraday vs swing eligibility** (OD-11)
- **Current:** both plans are evaluated, one is selected by U8 priority and executed, and the other is recorded only.
- **Options:** (a) current; (b) both plans as independent setup-book entries (`ID|intraday`, `ID|swing`), with the portfolio picking by the U8 rule.
- The owner's standing requirement to evaluate every qualifying setup at setup level, recorded in project memory, favours (b) at setup level only.

**A12. Cost accounting and planned vs actual risk** (OD-12)
- **Current:**
  - $0.08 per share estimate used only in M5 and the economic score;
  - P&L = fill and exit slippage embedded in prices, minus a $0.04 stressed fee/ρ;
  - R and sizing in planned ρ.
- **Proposed:** keep that, and also report actual-risk-R, (exit − fill)/(fill − stop), beside planned-R.
- **Owner choice:** keep M5 as a dollar cost cap (implied ρ ≥ $0.80), restate it relative to ATR, or drop it.

## 4. Owner decisions required before implementation

| ID | Decision | Options grounded in code |
|---|---|---|
| OD-1 | Protected 1H swing and invalidation confirmation | prot (BOS origin) vs `lo1h`; CHoCH 15m close with 0.15 ATR buffer vs 1H close; behaviour with no BOS yet |
| OD-2 | "1H EMA momentum" and crossover use | e5 > e9 state / loose alignment / crossover within N bars; which 1H EMA series |
| OD-3 | Trendline "known before breakout" | `tl[k]` (current) vs snapshot at k−1 projected |
| OD-4 | Deterioration observation reset | none (current) vs reset on a completed MTF close above F |
| OD-5 | Previous-close crossing | current buffered vs C[k−1] ≤ edge |
| OD-6 | Subsequent 15m confirmation | level (H[k] / edge), window N, behaviour on failure |
| OD-7 | Structural stop and broken-swing rule | §3 A7 (a)/(b)/(c); 5m low vs 15m close as "broken" |
| OD-8 | Destination candidate set | current (includes 15m fractals) vs significant zones only |
| OD-9 | Destination vs 1R target | §3 A9 (a)/(b)/(c) |
| OD-10 | Duplicate suppression after invalidation | keep (inherited) vs allow a re-break of an invalidated lineage |
| OD-11 | Intraday and swing evaluation | U8 single plan vs independent setup-book entries |
| OD-12 | Cost cap and R reporting | keep dollar M5 / ATR-relative / drop; report actual-risk-R |
| OD-13 | Swing holding deadline | inherited 3 sessions (entry + 2) unchanged? |
| OD-14 | Profit target vs observation-only deterioration | Whether an independent target is mandatory for both horizons (giveback control, §8) |

## 5. Strategy-to-code traceability matrix (revised candidate)

| Req | Rule | Code to reuse (read-only) | New or changed code | Tests |
|---|---|---|---|---|
| R1 | 4H context recorded | `cx.st4h`, `htf(e4h)` | none | T-MS-1, T-EMA-1 |
| R2 | 1H direction | `cx.st1h` | none | T-MS-1 |
| R3 | 1H protected swing | `events.structure_pass` | adapter exposing prot (OD-1) | T-MS-2, T-MS-3 |
| R4 | 1H EMA momentum and crossovers | `_ema3`, `lab5/ema/spec` | crossover extractor (OD-2) | T-EMA-1 … 4 |
| R5 | Significant boundaries before breakout | `_zones` Z[k−1], `_trendlines` | trendline timing (OD-3) | T-LV-1 … 3 |
| R6 | Completed 15m breakout | `recognize` B | crossing rule (OD-5) | T-RC-1, T-EQ |
| R7 | Subsequent 15m confirmation | none | new rule (OD-6) | T-RC-2, T-RC-3 |
| R8 | 5m observation only | `fractal_idx`, `det_signal` (as logger) | remove 5m triggers and exits | T-RC-4, T-MG-3 |
| R9 | Diagnostic grades, no threshold | `score`, `grade_of` | drop `apv1.py:696` threshold and `run_apv1.py:512` assert | T-QL-2 |
| R10 | Genuine structural stops | `_stop_point`, `_prebreak_swing` | OD-7 | T-QL-3, T-QL-4 |
| R11 | Controlled entry pricing | ceiling, `model.arrival` | none | T-EX-1 … 3 (existing `test_ceiling_formula_preserves_rr`) |
| R12 | Structural reward qualification | `_destinations`, M4 | OD-8, OD-9 | T-QL-5, T-QL-6 |
| R13 | Deterioration observation | `det_signal` | logging only; reset (OD-4) | T-MG-3, T-MG-4 |
| R14 | Protected 1H invalidation exit | `X["ev1"]` CHoCH | exit at the next minute open − $0.02 | T-MG-5 |
| R15 | Independent stop, target, deadline | `run_exit`, horizon end | exit-label fix (issue 1) | T-MG-1, T-MG-2, existing exit tests |
| R16 | 1m corrected execution | `contract.json`, `run_exit` | none | existing 8 tests |
| R17 | Reporting | `metrics`, `table`, `full_report` | MFE window (issue 10); trigger label (issue 2); actual-risk-R (OD-12) | T-RP-1 … 4 |
| R18 | Causality | `_emit` assertion, prefix check | extend the prefix check to new fields | T-CA-1 … 3 |
| R19 | Setup book vs portfolio | `setup_book`, `portfolio` | OD-11 | T-PF-1 … 3 |

## 6. Synthetic acceptance-test plan

The tests use hand-built bar arrays with known answers. Each listed test is required before any historical run.

**Market structure**
- T-MS-1: a zigzag of HH/HL gives `st1h` bullish; LH/LL bearish; mixed neutral (`last_two_pivots`).
- T-MS-2: a protected level is set at a BOS, unchanged by a new higher low, replaced at the next BOS, cleared on a state change, and consumed by a CHoCH (inclusive at exactly prot − 0.15 ATR).
- T-MS-3: the adapter reproduces `cx.lo1h`/`hi1h` exactly on real development bars (read-only identity check, not a backtest), and reports the share of bars where prot ≠ `lo1h`.

**EMA**
- T-EMA-1: hand-computed EMA5/9/20 with a restart and warm-up.
- T-EMA-2: the crossover fires only on the bar where the relation turns true, never during warm-up, exclusion or the first bar after a restart.
- T-EMA-3: equality (e5 == e9) is "not above".
- T-EMA-4: 1H `_ema3` agrees with the classifier's EMAs (or the divergence is documented).

**Levels**
- T-LV-1: zone merge, strength sum and significance (lone 1H swing = 1, not significant).
- T-LV-2: a zone born at its confirmation bar is absent at k−1 when confirmed at k.
- T-LV-3: a trendline swing confirmed at bar k's close is excluded under OD-3(b).

**Recognition**
- T-RC-1: breakout distance and previous-close rule at the boundaries (each equality case).
- T-RC-2: confirmation on the N-th bar is accepted; N+1 expires.
- T-RC-3: an invalidation before confirmation ends the lineage.
- T-RC-4: no 5m bar can create, trigger or exit a trade.

**Qualification**
- T-QL-1: each mandatory requirement fails alone.
- T-QL-2: a low-score plan with all mandatory requirements passing is executed (no threshold).
- T-QL-3: a broken pre-break swing follows the OD-7 rule.
- T-QL-4: stop = structure − 0.05 ATR, never widened or tightened.
- T-QL-5: destination choice with nearer ordinary and significant obstacles.
- T-QL-6: the RR boundary at exactly 1.0.

**Execution**
- T-EX-1: arrival at τ + 1 min, IOC at open + $0.02 ≤ ceiling.
- T-EX-2: a missing arrival minute cancels.
- T-EX-3: the short mirror (existing tests retained).

**Management**
- T-MG-1: no signal → exit labelled liquidation or horizon (issue 1 regression).
- T-MG-2: two signals in the same minute get a deterministic label order.
- T-MG-3: deterioration logged but no exit.
- T-MG-4: the reset rule per OD-4.
- T-MG-5: protected invalidation exits at the next minute open − $0.02, and not before the confirming close.

**Reporting**
- T-RP-1: MFE/MAE exclude the post-exit range for open exits and the high of a stop-first exit minute.
- T-RP-2: trigger labels (15m confirmation recorded as 15m).
- T-RP-3: planned-R and actual-risk-R both reported; −1.25R + gap case.
- T-RP-4: exit-reason totals reconcile with the trade count.

**Causality**
- T-CA-1: every decision field uses bars with end ≤ τ (the extended `_emit` assertion).
- T-CA-2: prefix invariance at a mid-sample cut covers new fields: protected level, crossovers, confirmations.
- T-CA-3: shuffling post-τ bars leaves the decision rows unchanged.

**Portfolio**
- T-PF-1: 1 per instrument and 2 total.
- T-PF-2: the 15-minute duplicate window.
- T-PF-3: the setup book is unaffected by portfolio blocks.

## 7. Regression-preservation plan

1. **Isolate the new code.** It goes in a new directory. `engine.py`, `engine_v2.py`, `events.py`, `lab5/*`, `execution_foundation/*`, `capped_entry/*` and all of `adaptive_playbook_v1/` stay byte-unchanged. A test asserts their sha256 against the recorded values (`freeze.sha256`, the contract sha f792241…, `evidence/SHA256SUMS`).
2. **Reproduce the benchmarks.** Before any new result, reproduce the corrected and capped-entry benchmarks exactly, as in `adaptive_playbook_v1/evidence/verification/benchmark_reproduction.log`.
3. **Reproduce APv1 as a reference.** Re-running `run_apv1.py` at 6e8712a must reproduce `evidence/SHA256SUMS` content. The issue 1 and 10 fixes live only in the new code. APv1 errata are documented, never applied by editing historical outputs.
4. **Retain the existing tests.** The 8 APv1 tests carry over unchanged where the contract is unchanged (exit precedence, gaps, trade-through, short mirror, ceiling).
5. **Freeze the new specification** with checksums before any outcome, as with fc1e8a2.

## 8. Assessment against recurring historical problems

| Problem | Evidence so far | Risk from the revised candidate or its corrections |
|---|---|---|
| Missed opportunities | M4 to the nearest obstacle (median B RR 0.13 outcome-blind), the M5 dollar floor and score thresholds removed most candidates; rejected counterfactuals were net negative | Removing the threshold (R9) adds trades the score could not discriminate anyway. A 15m confirmation (R7) removes immediate entries. OD-8/9 decide most of the admitted volume |
| Premature entries | The 5m trigger was worse than the 15m alternative (portfolio −0.101 vs −0.072; C −0.166 vs +0.074, small n) | R7/R8 address this directly |
| Late entries | — | A later confirmation increases distance from structure: larger ρ, lower RR and more ceiling cancellations (49 portfolio cancels already). It must be measured, not assumed |
| Tight stops | ρ ≤ 1 ATR cells were the worst (−0.55R); the candle fallback was −0.117R | OD-7(b)/(c) widen stops, which raises RR failures against a fixed destination set (OD-8/9 interact) |
| Premature exits | Genuine failed-expansion exits −0.025R; protected-break (ordinary 15m fractal) −0.315R; the simple +1R control beat primary management | R13/R14 remove both exit types. The remaining exits are the stop, target, protected 1H CHoCH and deadline |
| Profit giveback | Only 5% reached the destination; liquidation exits averaged +0.168R | With deterioration observation-only, giveback rises unless a target (OD-14) and the deadline bind |
| Weak directional advantage | Gross −0.071R; mean MFE 0.54R (overstated, issue 10); context entered only through the score, which did not separate outcomes (score–net correlation ≈ 0) | No proposed change creates edge by itself. Context remains diagnostic unless the owner makes it mandatory |
| Unnecessary restrictions | Score thresholds and the $0.80 floor | R9 and OD-12 remove or re-decide them. Avoid replacing them with new gates (instruction) |
| Misleading performance | Issues 1, 2, 9 and 10; the REPORT errata (N1) | Fixed in the new reporting (R17) and tested (T-RP-1 … 4) |

## 9. Readiness verdict

**Not ready to implement.**

- **Blocking:** owner decisions OD-1, OD-6, OD-7, OD-8 and OD-9. These define the protected level, the confirmation, the stop and the target. Without them the revised candidate is not deterministic.
- **Required, but not blocking the decisions:** OD-2 through OD-5 and OD-10 through OD-14.
- **In-scope fixes for the new build:** confirmed defects 1 and 10, and specification mismatches 2 and 4 (with N2). None of them requires changing the frozen APv1 or benchmark code.

Once the decisions are recorded, implementation can proceed in this order:
1. adapter and tests;
2. specification freeze;
3. benchmark and APv1 reproduction;
4. the single authorised run.

Stopped here, pending owner decisions.
