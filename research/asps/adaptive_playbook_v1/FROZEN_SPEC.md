# Adaptive Playbook V1: frozen specification (initial controlled test)

Frozen 2026-12-10, before any new result was observed. It applies the owner rule resolutions U1–U17 to `AUDIT.md` (commit 956d52b). Binding parameters are in `freeze.json`; checksums are in `freeze.sha256`.

**Status of all thresholds:** frozen initial research definitions, not established predictive thresholds. One run, no sweeps, no variants.

Notation: everything is written for longs. Shorts use the identical code on side-normalised prices (N = price for longs, −price for shorts; highs and lows swap). ATR = 15m ATR(14, Wilder) at the latest completed 15m bar. "Completed" = bar end ≤ decision time τ. Buffer = 0.05 ATR.

## 0. Data, clock and session

- SPY, QQQ, IWM 2016-01-04 … 2021-12-31 development minutes (verified, `DATA_VERIFICATION.md`). The 18 file checksums are verified against `data_verification/REDOWNLOAD_GZ_SHA256SUMS` at the start of every run.
- Bars, context, zones, trendlines and swings come from the existing loader and engine (`playbook_review/load.py`, `engine_v2.context`), imported read-only.
- **New computation:** EMA5/9/20 on 1H and 4H bars, built with the same `_ema3` warm-up convention. A value is usable once its bar end ≤ τ.
- **Decision clock:** every completed 5m bar end τ. q = the latest completed 15m bar (end ≤ τ). Every feature uses bars completed by τ only.
- **Eligible decision:** the session at τ is unmasked (development period, not replay-reserved; inherited mask). τ is between 09:45 and 15:30 ET inclusive. τ is not inside the session's last 15m bar (early closes are exchange-relative).
- **Final two hours:** τ ≥ session close − 120 min.
- **Intraday liquidation:** the open of the minute at close − 5 min of the entry session, less $0.02. **Swing horizon:** the same minute in the session two sessions after the entry session (entry session + 2). Inherited from the execution contract.
- Positions may be managed during reserved sessions. New entries may not occur there.

## 1. Shared structure (inherited, unchanged)

- **1H/4H structure:** `st1h` and `st4h` (S2 zigzag), with the last confirmed swing levels `hi1h`, `lo1h`, `hi4h`, `lo4h`. The **protected 1H swing** of a long is `lo1h`.
- **15m swings:** 2-bar fractals, confirmed at the close of the 2nd bar after the extreme.
- **5m swings:** the same fractal rule on 5m bars (`lab5.structure.common.fractal_idx`).
- **Zones:** `engine_v2._zones` (strength ≥ 2 is significant).
- **1H trendlines:** `engine_v2._trendlines`.
- **Market-condition labels (descriptive only, U2):**
  - *expansion*: 1H structure in the side's direction and the 15m classifier aligned or established in that direction;
  - *correction*: 1H structure in the direction and 15m alignment not in the direction;
  - *resumption*: a correction label at q−1 followed by an expansion label at q;
  - *consolidation*: the 15m classifier reads consolidation;
  - *transition*: 1H neutral;
  - *deterioration*: the 15m classifier reads weakening in the side's direction.

  These labels are recorded only and are used in no rule.

## 2. Pathways: recognition, trigger, invalidation (15m recognition, 5m clock)

Every opportunity has a stable ID and lineage. A single fill per ID is allowed.

### B: breakout (primary)
- **Recognition** (inherited Family A): 15m bar k closes ≥ 0.15 ATR beyond the near edge of a significant zone of Z[k−1], or beyond the 1H trendline. The previous close was < 0.15 ATR beyond it. The same edge (within 0.25 ATR) broken again within 26 bars is a duplicate and opens no new opportunity.
  - **ID** = `sym|side|B|k|edge`. C shares it.
  - **The inherited both-against veto is removed (U17).** The flag `opposing_context` = (1H structure against and `al1h` against) is recorded and reported separately.
- **Window:** 15m bars k+1 … k+16.
- **Invalidation:** a 15m close back through the edge by ≥ 0.15 ATR ends the lineage.
- **Immediate status** ends at the first 15m bar j > k with a retest interaction: low within 0.25 ATR of the edge and close beyond the edge. It also ends on invalidation or expiry. Proximity alone does not end it (U9).
- **5m trigger:** a completed 5m close beyond the break candle's high H[k], after bar k closed.
- **15m alternative:** a completed 15m close beyond H[k]. It coincides with a 5m close beyond H[k] at the same τ, so it is recorded as the 15m trigger only if no 5m trigger qualified first.
- **T** = H[k].
- No EMA, displacement, consolidation, A1/A2 or 0.5 ATR extension gate (U4).

### C: retest (same lineage as B)
- **Recognition:** after the break, a 15m bar j in k+1 … k+16 has its low within 0.25 ATR of the edge and closes beyond the edge (inherited).
  - The arm updates at every such bar: T_15 = that bar's high.
  - The retest extreme = the lowest low from the first retest bar through q.
- **Invalidation and window:** as B.
- **5m trigger:** a completed 5m close beyond the high of the latest confirmed 5m fractal pivot high whose extreme precedes the running retest extreme (inherited T2 logic). The pivot's extreme bar starts after the break bar's start.
- **15m alternative:** a completed 15m close beyond T_15 armed at the previous 15m bar.
- A missed or cancelled B attempt becomes C only through this recognition event.

### A: continuation
- **Recognition** (inherited Family B leg):
  - A confirmed 15m fractal high P0 at bar i0 that is the highest high of bars i0−26 … i0.
  - At its confirmation bar c0: 1H structure in the direction and `al1h` not against (the inherited prevailing thesis).
  - **ID** = `sym|side|A|i0`.
- **Correction** = the lowest low since i0 (correction extreme, bar icl).
- **Removed (U3):** the minimum depth 0.75 ATR, the momentum-loss requirement and the area-proximity requirement.
- **Lifecycle:**
  - window: 15m bars up to i0 + 30;
  - completed (terminal) on a 15m close beyond P0;
  - invalidated if 1H structure leaves the direction, if the correction extreme breaks `lo1h`, or if depth > 6 ATR (retained safeguard; its terminations are counted).
- **5m trigger:** a completed 5m close beyond the latest confirmed 5m fractal pivot high whose extreme precedes the running correction extreme. The pivot's extreme bar starts after bar i0's start.
- **15m alternative:** a completed 15m close beyond T_15 = max(high[icl … q−1]), with q−1 ≥ icl.

### D: reversal (exploratory; never in the integrated portfolio)
- **Prevailing bearish control at 15m bar j:**
  - h = the latest 15m fractal high confirmed by j, with h2 the confirmed fractal high before it, and high[h] < high[h2] (a lower high: the protected lower high PLH = high[h]);
  - the lowest low after h (leg extreme X) is below the latest confirmed fractal low formed before h (a lower low).
- **Significant location:** X is within 0.25 ATR (at X's bar) of a significant zone of Z at that bar (inside or within 0.25 ATR of its edges), or of `lo1h`, `lo4h`, PDL or PWL.
- **Shift:** 15m bar s closes above PLH, with the previous close ≤ PLH.
  - **ID** = `sym|side|D|s|PLH`.
  - Window: decisions at 5m closes τ with t(s) ≤ τ ≤ t(s+12) (inherited Family C window of 12 bars; erratum E1).
  - Invalidated by a 15m close below X.
- **5m trigger:** a completed 5m close beyond the high of the latest confirmed 5m fractal pivot high whose extreme bar starts at or after the start of bar s (post-shift internal pivot).
- **15m alternative:** a completed 15m close beyond PLH at a bar after s (acceptance).
- Either suffices (U5).

### Re-arming and duplicates
- A qualification failure leaves the opportunity *developing*; it is reassessed at the next 5m close (U9).
- A **submitted** order (filled or cancelled) consumes its (T, structural stop point) pair. A later attempt on the same ID needs T or the stop point to differ by > 0.1 ATR from every consumed pair (inherited).
- A fill ends the ID.

## 3. Plans: stops, destinations, horizons

Anchor = decision close + $0.02 (cost-adjusted entry anchor). ρ = anchor − stop.

**Intraday stop (U6):**
- A: correction extreme.
- B: the latest confirmed 15m fractal low formed before bar k (confirmed ≤ k, within 26 bars) if no low since then has broken it. Otherwise (none, or broken) the low of the breakout candle (fallback).
- C: retest extreme.
- D: X.

**Swing stop (U6):** the protected 1H swing `lo1h` at q (the level whose break invalidates the 1H directional thesis).

All stops use the 0.05 ATR buffer, are fixed before submission, and record their source and timeframe. They are never widened or tightened.

**Destinations (U7):** the nearest candidate strictly above the decision close.
- **Intraday candidates:**
  - near edges of significant zones containing a 1H-swing or prior-day source;
  - `hi1h`, PDH;
  - confirmed 15m fractal highs whose extremes lie in the last 26 15m bars;
  - the pathway extreme: A = P0 (previous impulse extreme); C = the previous breakout extreme, i.e. the highest high from bar k to the bar before the first retest bar (erratum E2); B has none.
- **Swing candidates:** all intraday candidates, plus every significant zone near edge, `hi4h` and PWH.
- 5m pivots are trigger structure, not destinations.
- No candidate means the opportunity is unassessable. This is reported separately as an all-time-high/low exclusion when price is beyond every recorded high/low.

**Horizon eligibility (M6):**
- **Intraday:** the intraday stop and destination exist.
- **Swing:** all of:
  - 1H structure in the direction (the supporting 1H thesis, with no confirmed 1H failure);
  - `lo1h` < decision close (valid 15m/1H invalidation);
  - a swing destination exists;
  - RR ≥ 1.

Opposing 4H context or EMA momentum affects score only.

**Selection (U8):**
- Before the final two hours: the intraday plan if it qualifies (all mandatory requirements + score ≥ threshold), else the swing plan if it qualifies.
- In the final two hours: swing first, else intraday.
- Both plans are recorded.

## 4. Mandatory requirements (all six; failure = grade F)

| | Requirement | Test |
|---|---|---|
| M1 | Valid recognized setup | Opportunity alive (inside window, not invalidated or completed), recognition conditions met. |
| M2 | Completed trigger | §2 5m trigger or 15m alternative at τ. |
| M3 | Valid structural stop | Stop source exists; stop < decision close. |
| M4 | Sufficient structural reward | Destination exists; RR = (target − anchor)/ρ ≥ 1. |
| M5 | Acceptable risk and cost | Estimated cost / ρ ≤ 0.10, where estimated cost = $0.04 stressed round-trip fee + $0.02 entry slippage + $0.02 adverse market-exit slippage = **$0.08 per share**. The entry ceiling (§6) must exceed the decision close. |
| M6 | Valid horizon | §3 eligibility for the evaluated plan; eligible decision time (§0). |

There is no risk floor or cap (U10). The inherited filters are recorded as flags only:
- natural risk > 1 ATR;
- risk ≥ max(0.4 ATR, $0.20);
- risk ≤ 2.5 ATR.

## 5. Scoring (U1 as amended; 0–3 per category, max 15)

Points per category:
- neither observation = 0;
- one = 1;
- both = 2;
- both + strength = 3.

Unavailable inputs give no point and are counted as missing.

Candle terms:
- body = (C − O)·d / range (signed, direction-normalised);
- favourable half = close location ≥ 0.5 in the side's direction;
- adverse wick = (H − max(O, C)) / range for longs.

The "trigger candle" is the 5m bar (5m trigger) or the 15m bar (15m trigger) closing at τ.

**Momentum terms:**
- 1H momentum = 1H EMA5 > EMA9;
- 4H momentum = 4H EMA5 > EMA9.

**Extension:** ext = anchor − T.

| Category | A continuation | B breakout | C retest | D reversal |
|---|---|---|---|---|
| **Context O1** | 4H structure bullish | 1H bullish, or 1H neutral and 4H bullish | as B | X at a zone of strength ≥ 3 or within 0.25 ATR of `lo1h`/`lo4h` |
| **Context O2** | 1H momentum or `al1h` = +1 | 1H or 4H momentum | as B | 1H or 4H momentum (15m crossover alone never counts) |
| **Context S** | 1H **and** 4H momentum | 1H **and** 4H bullish | as B | `al1h` ≠ −1 **and** 4H not bearish loose-aligned (EMA20 above EMA5 and EMA9) |
| **Structure O1** | Impulse P0 − (latest confirmed 15m fractal low before i0) ≥ 1.5 ATR | Boundary strength ≥ 3, or a 1H trendline | Break candle: body ≥ 0.3 and favourable half (A2) | Shift close ≥ 0.15 ATR beyond PLH |
| **Structure O2** | Correction extreme within 0.35 ATR of a significant zone, `lo1h`, `lo4h`, or a confirmed 15m fractal low formed in i0−26 … i0 | A confirmed pre-break 15m fractal low (§3, B) exists and is intact at τ | Retest extreme stays above that pre-break swing low | A confirmed 15m fractal low after X, above X (new higher low) |
| **Structure S** | Correction extreme within 0.35 ATR of a significant zone (holding above `lo1h` is guaranteed by M1) | Boundary strength ≥ 3 (and swing intact) | Retest extreme ≤ edge (it tested the original area); recovery and no invalidation are guaranteed by M1 | X within 0.25 ATR of `lo1h`, `lo4h`, PDL or PWL (structural extreme) |
| **Price action O1** | Mean \|body\| (in $) of correction bars (i0+1 … q) < that of impulse bars (fractal low … i0) | Break candle body ≥ 0.3 and favourable half | Mean true range of retest bars (after the post-break high bar through q) ≤ mean true range of the breakout leg (pre-break swing bar … post-break high bar) | 15m classifier "weakening" with dir = −d on some bar from X's bar to q |
| **Price action O2** | Trigger candle body ≥ 0.5 and favourable half | Break candle adverse wick ≤ 1/3 | Latest retest bar closes beyond the edge in its favourable half | A 15m bar after X with range ≥ 1 ATR and body ≥ 0.5 |
| **Price action S** | Trigger candle body ≥ 0.6 and favourable half | Break candle body ≥ 0.6 and favourable half | Trigger candle body ≥ 0.6 and favourable half | A post-X bar with range ≥ 1 ATR, body ≥ 0.6 and favourable half |
| **Entry O1** | Trigger close in its favourable half | Acceptance: a completed 15m bar after k closed beyond the edge (the break bar never counts) | Trigger close in its favourable half | ≥ 2 consecutive completed 15m closes beyond PLH (the shift bar counts as the first) |
| **Entry O2** | ≤ 12 15m bars from icl to q | ≤ 4 15m bars from k to τ | ≤ 12 15m bars from the retest extreme's bar to q | ≤ 8 15m bars from s to τ |
| **Entry S** | Trigger close favourable half and ext ≤ 0.25ρ | same | same | same |
| **Economic O1** | RR ≥ 1.25 | same | same | same |
| **Economic O2** | ext ≤ 0.25 ATR | same | same | same |
| **Economic S** | RR ≥ 1.5 and $0.08/ρ ≤ 0.05 | same | same | same |

Elapsed 15m bars from bar x to τ = the number of completed 15m bars after x.

**Grades:**

| Score | Grade |
|---|---|
| 14–15 | A+ |
| 12–13 | A |
| 10–11 | B+ |
| 9 | B |
| 6–8 | C |
| 0–5 | D |
| any score, a mandatory requirement failed | F |

**Pathway thresholds:** A 10, B 9, C 10, D 12. There is no minimum observation count.

Scores are computed per plan, because the economic and entry terms depend on the plan's stop and target.

**Known overlaps (disclosed, owner-approved):**
- A: the trigger-candle favourable half appears in price-action O2 and entry O1.
- D: context O1 and structure S both use HTF swing proximity.
- A: the entry O2 / B: the economic O2 timing and extension definitions are as approved.

## 6. Order and execution (corrected contract, unchanged, plus the owner-clarified cap)

- **Submission:** at τ. Arrival is the minute starting at τ + 1 min (one-minute latency). A single IOC-like attempt: fill = arrival open + $0.02 if fill ≤ ceiling; otherwise cancel. A missing arrival minute, or one outside the session, cancels.
- **Ceiling** = min(close + 0.25ρ, (target + stop)/2). The second term keeps realised reward ≥ realised risk.
- **Better fills:** kept; stop and target unchanged. A fill at or beyond the stop unwinds at the next open − $0.02.
- **Exit precedence in each minute k ≥ entry minute e:**
  1. adverse open gap through the stop (k > e) → open − $0.02;
  2. favourable open through target + $0.01 (k > e) → target (no gap credit);
  3. scheduled market exit at this minute (deterioration, liquidation, horizon) → open − $0.02;
  4. low ≤ stop → stop − $0.02;
  5. high ≥ target + $0.01 (k > e) → target.

  Stop-first applies when the intrabar order is unknown. The stop is active in the entry minute; the target is not.
- **R accounting:**
  - gross R = (exit − fill)/ρ, so entry and exit slippage are embedded once;
  - net = gross − fee/ρ, with fee = $0.02 (base) or $0.04 (stressed) per share round trip;
  - the qualification estimate ($0.08) is used only for M5 and the economic strength, never subtracted from P&L.
- **Sizing:** 1R planned per position. The intended options quantity (intraday 1, swing 2) is recorded only (U16).

## 7. Management (primary underlying test, U12/U13)

A full position exits at the first of: target, stop, deterioration exit, liquidation (intraday) or horizon (swing).

**Deterioration** uses the management timeframe (MTF): 5m for intraday, 15m for swing. MTF swings are fractals confirmed at a completed MTF bar. Only bars that complete after the fill minute are evaluated.

1. **Favourable extreme F:** the latest confirmed MTF fractal high whose extreme bar starts at or after the fill minute.
2. **Failed expansion:** a completed MTF bar, after F's confirmation, with high ≥ F and close < F. This is logged.
3. **Exit A:** after a failed expansion, a completed MTF close below the latest confirmed MTF fractal low (as known at that close).
4. **Exit B (independent):**
   - intraday: a completed 15m close below the latest confirmed 15m fractal low (as known before that bar);
   - swing: a completed 1H close below `lo1h` as known at that 1H close.

A deterioration exit is a market exit at the open of the minute starting at bar end + 1 min, less $0.02.

**Runner states** (Hold / Monitor / Protect / Exit) are logged at each MTF close and drive no exit:
- Hold: no failed expansion, close above the latest MTF fractal low;
- Monitor: close below the 5m/15m EMA9 without a failed expansion;
- Protect: failed expansion logged;
- Exit: an exit fired.

Losing intraday trades are never converted to swings. The horizon is fixed at submission.

**Management comparisons on identical fills (setup book; diagnostics only):**
- **CTRL_UNCHANGED:** the inherited M_B management. Target = fill-anchor + 1R (anchor + ρ), stop, exit on a completed 15m close with bearish loose alignment (EMA20 above EMA5 and EMA9) at the next minute's open − $0.02, and the horizon (intraday: same session; swing: 3 sessions).
- **CTRL_PARTIAL_1R:** 50% at anchor + 1R; the remaining 50% under the primary management. Labelled "underlying 1R partial control — not equivalent to the +30% options premium policy".

## 8. Books, portfolio, priority

- **Setup books:** each pathway alone (A, B, C, D), and the integrated A/B/C book.
  - Every qualifying decision is evaluated with no capacity limit and no frequency cap.
  - Lineage rules (one fill per ID, consumption) apply.
  - In the B-alone and C-alone books, the other pathway's rows of the shared lineage are ignored.
- **Portfolio (A/B/C):**
  - chronological;
  - 1 open position per instrument (either side) and 2 in total;
  - the inherited 15-minute duplicate window per instrument and direction;
  - the priority B → C → A applies only among decisions at the same τ, then instrument and ID.

  A capacity or duplicate block does not consume the arm. No decision is delayed in anticipation of another.
- **D** is reported only as a setup book (exploratory).
- **Long and short** are reported separately. Shorts are discovery diagnostics: no borrow cost or availability model.

## 9. Missed-opportunity attribution (U14)

- **Unit:** the opportunity ID; one counterfactual per ID, taken from its first decision.
- **Opportunity outcome classes:**
  - executed;
  - score-rejected (mandatory pass, score < threshold at every decision);
  - economics-rejected (M4/M5 failed with a defined stop and target);
  - cancelled (submitted, never filled);
  - capacity-blocked (portfolio);
  - unassessable (no stop or destination; ATH/ATL reported separately);
  - never triggered;
  - invalidated or expired.
- **Executable counterfactual:** the first rejected decision's plan, simulated with the identical execution and management. If it cancels, it is not an executable missed winner.
- **Uncapped diagnostic:** for cap-cancelled orders, fill = arrival open + $0.02. Reported separately and never combined with executable missed winners.
- **Winner** = stressed net R > 0.
- **Reported:**
  - captured and missed winners, avoided non-winners;
  - outcomes by failed requirement and observation, by grade and by pathway;
  - B→C recovered lineages;
  - execution-caused misses (cap cancellations).
- **Comparison with the corrected benchmark** (SPY/QQQ long): B1 Family A ↔ B/C lineage on the same (instrument, break bar, edge); Family B ↔ A on the same leg bar. Reported: matched, additional winners, additional losers, displaced, incremental net R.
  - The historical 54/102 (V2_6 → V3_D) is context only.
  - Differences are not presented as causal effects of individual rules.

## 10. Reporting and credibility criteria (U15)

**Tables** by pathway, grade, instrument, direction, year and horizon:
- counts: opportunities, submitted, fills, cancels;
- results: win rate, gross / base-net / stressed-net expectancy, PF, total net R, average winner and loser;
- risk: maximum realised drawdown (plus RTH-close-marked drawdown for books), longest losing streak, MFE/MAE;
- trade detail: exit reasons, holding minutes, costs, overnight contribution;
- uncertainty: week-block bootstrap 95% CI (`lab5.stats_a2.block_bootstrap_t`, 2,000 reps, fixed seed).

**Credibility criteria**, evaluated per pathway setup book and for the A/B/C portfolio, on stressed net R:
- ≥ 150 fills;
- ≥ 30 fills per instrument;
- expectancy > 0;
- week-block lower 95% bound > 0;
- PF ≥ 1.2;
- realised drawdown ≤ 15R;
- ≥ 4 of 6 years positive;
- positive on each instrument.

An insufficient sample is inconclusive. The original targets (win rate 65–75%+, +0.30R, PF 1.75–2.0+, drawdown < 15R) are reported as targets.

## 11. Verification
- Prefix invariance (truncated vs full data).
- Causal timestamp assertions for every decision feature.
- Unit tests:
  - grades, with no observation-count filter;
  - cap formula, cost accounting and exit precedence;
  - short mirror.
- Ledger assertions:
  - one fill per ID;
  - fill = τ + 1 min;
  - fill ≤ ceiling;
  - stop < anchor < target;
  - intraday exits in the entry session, swing exits ≤ entry session + 2;
  - portfolio limits.
- Benchmark reproduction: corrected 201 / −21.2866R and capped entry, exact.
- The data checksum check.
- No reserved or sealed file read.

## Errata (before any result was observed)

- **E1 (2026-12-10, pre-run):** §2 D originally allowed "decisions inside bar s's own 5m closes". The shift is recognised only when 15m bar s completes, so such decisions would precede recognition. The window starts at bar s's close. No result had been produced when this was corrected.
- **E2 (2026-12-10, pre-run):** §3 listed "B/C = the highest high since bar k" as a destination. For B, that is the trigger bar's own running high, a degenerate target at or just above the decision close. The owner specification gives B no breakout-extreme destination ("nearest meaningful opposing structural area"); C uses the "previous breakout extreme". It was corrected to match the owner text. It was found from outcome-blind plan-geometry counts (RR medians), before any order was simulated or any outcome observed.
- **Freeze record:** the original freeze is commit fc1e8a2 (`FROZEN_SPEC.md` sha256 da1c5a42…, `freeze.json` be31a2bf…). Errata E1–E2 re-hash `FROZEN_SPEC.md` only. `freeze.json` is unchanged. The binding hashes are in `freeze.sha256` at the commit preceding the single run.
