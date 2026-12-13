# Revised B1 V2: mandatory pre-run technical review

**Date:** 2026-12-13.

**Written:** before any Setup B decision, Setup B outcome or new historical result was computed.

**Scope:** this review covers section 4 of the authorization. It compares the redesigned continuation against existing implementations, resolves deterministic definitions and documents every implementation decision. The machine-readable record is `spec.json`, and the prose specification is `FROZEN_SPEC.md`.

No material ambiguity or source discrepancy was found that prevents faithful implementation. Section 6 lists the decisions I made where the authorization leaves a detail open, each with its rationale, so the independent review can see exactly what was chosen.

## 1. Setup A: verified against the frozen B1 source

Setup A is the original B1 immediate breakout under the existing corrected capped-entry contract. It is not a re-implementation. Its intents are exactly the frozen `execution_foundation/model.py::confirmed()` rows with `fam == "A"` and `setup_note == "immediate"`. They are planned by the frozen `capped_entry/capped.py::capped_plan` and executed by the frozen replay semantics.

Every threshold was read from the source rather than from reconstructed descriptions:

| Requirement (authorization §2) | Frozen source | Value |
|---|---|---|
| 4H/1H context qualification | `rules_v2.yaml` families.A.reject; `engine_v2.fam_a` | Rejected when 1h structure is bearish **and** the 1h EMA alignment is −1. Grade A (4h not against) is recorded only. |
| Significant horizontal areas | `rules_v2.yaml` areas; `engine_v2._zones` | 1h/4h swings, PDH/PDL and PWH/PWL with weights 1/2/1/2; merge 0.25 ATR15; keep 6 per side; significant ≥ 2 |
| Qualifying trendlines | `engine_v2._trendlines` | 1h swings: spacing ≥ 3 1h bars, projection ≤ 35, distance from swing ≥ 0.25 ATR |
| 15m breakout | `engine_v2.fam_a` | Close beyond the edge by ≥ 0.15 ATR15, with the previous close not beyond. Same edge within 0.25 ATR in 26 bars = duplicate. Window 16 bars. |
| Breakout candle body and close (A2) | `model.confirmed`; `master_engine` A2 | Break bar body ≥ 0.3 of range and close location > 0.5 |
| Confirmation candle favourable close (A1) | `model.confirmed`; `master_engine` A1 | Trigger bar close location > 0.5 |
| 5/9/20 EMA qualification | `engine_v2._trigger` | 15m EMA5 > EMA9, EMA warm |
| EMA20 displacement | `rules_v3.yaml` displacement; `engine_v3.chk_displacement` | (close − EMA20) ≥ 0.5 ATR15 |
| Consolidation avoidance | same | 15m classifier state ≠ consolidation |
| Entry extension | `engine_v2._trigger`; `rules_v2` max_extension_atr | close − T ≤ 0.5 ATR15 |
| Immediate T and I | `engine_v2.fam_a` | T = break bar high; I = edge − 0.25 ATR15 |
| Structural stop and risk | `model.price_plan` (B1 flag, structural_stop) | stop = I − 0.05 ATR15. Reject if close − stop ≤ ATR15 or < max(0.4 ATR15, $0.20). Reject if ρ > 2.5 ATR15. Never widened. |
| Target room | `model.price_plan` | Reject if a significant zone edge above the close is less than ρ above the anchor |
| +1R target | `model.price_plan` | target = anchor + ρ |
| Management and holding | `model.evaluate_exit` | Stop, conservative target, gaps, 15m opposing-alignment exit at the next open, 3-session horizon |
| One filled entry per opportunity | `model.replay` `entered` | Yes |
| Capped entry | `capped.capped_plan` | cap = close + 0.25ρ |

**Contract adaptation (pre-existing, not new).** B1's historical natural-risk rule used the next-open fill: `(fill − (I − 0.05A)) ≤ A` rejects. The corrected contract evaluates it at the decision close (`close − stop ≤ ATR`), because the fill is not known at decision time. Setup A inherits the corrected form unchanged.

**Interaction note.** Setup A excludes retests and original Family B. The 15-minute per-instrument submission window and the stale-arm rule therefore act only among immediate-breakout intents. Saved capped-entry ledgers were produced with all three families present, so a small number of their immediate rows can differ for that reason alone. `check_setup_a.py` attributes every such difference.

## 2. Source-level comparison of continuation implementations

| Element | Original B1 continuation (Family B) | V3_D continuation | APv1 Setup A continuation | **Revised B1 V2 Setup B** |
|---|---|---|---|---|
| Source | `engine_v2.fam_b` + V3 changes + master B1 flag, run through `model.confirmed`/`replay` | `engine_v2.fam_b` + V3 changes (no A1/A2/B1) | `adaptive_playbook_v1/apv1.py` recognize (A) + decisions | `b1v2/b1v2.py` (new) |
| Direction | Long (cells B_long) | Long | Long and short | **Long** |
| 1H trend | `st1h` bullish and `al1h` ≠ −1 at confirmation c0. Invalidated when `st1h` changes. | Same | Same | Same at c0. **Also required at every decision** (latest completed 15m bar). |
| 4H context | Grade A only (`st4h` bullish) | Grade only | Score only (O1, S) | **Gate at decision: `st4h` ≠ bearish** (not required to be bullish) |
| Leg extreme | Confirmed 15m 2-bar fractal high, highest of 26 bars | Same | Same | Same (`X["frac"]`) |
| Impulse meaningfulness | None beyond the 26-bar high | None | Score O1: P0 − fractal low ≥ 1.5 ATR (points, not a gate) | **Structural advancement gate:** P0 above the latest 15m fractal high confirmed by the impulse origin. Size recorded only. |
| Correction depth | 0.75 ≤ depth ≤ 6 ATR (min arms; > 6 invalidates) | Same | Min removed; > 6 ATR invalidates | **No depth limits.** Recorded only. |
| Momentum-loss requirement | Required (alignment lost or `weakening`) | Same | Removed | **Not required.** Recorded only. |
| Support-area requirement | Correction low within 0.35 ATR of a zone | Same | Removed (score only) | **Not required.** Zone, trendline and swing support at the correction extreme recorded. |
| Thesis invalidation | 1h swing low broken; `st1h` changes; depth > 6 | Same | Same | 1h swing low broken; `st1h` changes; **full impulse retracement (low ≤ impulse origin low)**. Price breaks are checked on every completed 5m bar. |
| Window | i0 + 30 bars | Same | Same | Same |
| Completion | 15m close > P0 | Same | Same | Same, plus supersession by a newer identified leg on the same instrument |
| Entry timeframe | 15m close | 15m close | 5m (primary) or 15m alternative | **5m close only** |
| Trigger reference T | Highest high since the correction-extreme bar (post-low high), rearmed each bar | Same | Latest confirmed 5m fractal high before the running correction extreme, **any size** | **Latest confirmed 5m fractal high before the correction extreme whose height above that extreme is ≥ 0.5 ATR15** (meaningful internal lower high) |
| Trigger condition | Close > T, 15m EMA5 > EMA9, extension ≤ 0.5 ATR, displacement ≥ 0.5 ATR15 from EMA20, not consolidation; B1 adds natural risk > ATR | Same, without the B1 flag | Close > T (no crossing requirement) plus mandatory tests and a 12-point additive score threshold | **Fresh crossing** (previous 5m close ≤ T) and extension ≤ 0.5 ATR15. No EMA, displacement, candle or score gates; these are recorded only. |
| Stop | I = correction extreme; stop = I − 0.05 ATR; floor/cap rules | Same; floor rule rejects | 5m/15m correction extreme − 0.05 ATR; no floor, no cap | **15m correction extreme (through the decision 5m bar) − 0.05 ATR15**; frozen floor, natural-risk and cap rules reject. Never widened, and 5m swings are never used. |
| Target | +1R (corrected) / zone (historical) | +1R (M_B) | Structural destination (nearest of zones, 1h/4h highs, fractals, P0) | **+1R**, with target room checked against significant zones **and the previous impulse high P0** |
| Entry price | Corrected contract; capped cap = close + 0.25ρ | Historical next-open | Capped ceiling min(close + 0.25ρ, midpoint) | **Capped contract (close + 0.25ρ)** |
| Management | 15m opposing-alignment exit, 3 sessions, +1R | Same (M_B) | Structural deterioration rules, horizons | **Frozen B1 management** (same as Setup A). No break-even or trailing. |
| Evidence | Setup 52 / net −0.033R (historical). Corrected portfolio 19 / −0.270R. Capped portfolio 25 / −0.072R. | Setup 59 / −0.016R | 74 fills / −0.208R. 5m trigger −0.217 (52) vs 15m −0.187 (22). | (to be measured) |

### APv1's unsuccessful 5m entry: what is different here

APv1 (`apv1.decisions`, pathway A; `pivot_before`) used the latest confirmed 5m fractal high before the running correction extreme, regardless of size.

In a staircase correction, that pivot is very often a one-bar wiggle a few cents above the low. Its break is lower-timeframe noise, not a recovery. The APv1 report found:
- 5m triggers did worse than the 15m alternative;
- mean MFE was 0.54R, and 60% of trades never reached 0.5R;
- grades did not order outcomes.

Revised B1 V2 differs in four deliberate ways:
1. **Minimum structural significance.** The reference must stand at least 0.5 ATR15 above the correction extreme.
2. **Fresh crossing.** A close that is merely above an old reference does not trigger.
3. **No additive grading.** There is no 12-point threshold, and no mandatory candle or economic tests beyond the frozen contract.
4. **Inherited +1R and management.** It keeps B1's +1R target and management instead of structural destinations with deterioration exits. APv1 found its own primary management worse than the inherited +1R control on identical fills.

What is the same as APv1: 5m fractal pivots (S0 rule, n = 2), the requirement that the pivot lies after the leg extreme and before the correction extreme, the correction-extreme stop with a 0.05 ATR buffer, and the capped entry. The minimum-size rule and the crossing requirement are therefore the controlled differences in the entry mechanism.

## 3. Deterministic definitions (Setup B)

All times refer to bar ends. q is the latest completed 15m bar at decision time τ; b is the decision 5m bar (end τ).

| Concept | Definition |
|---|---|
| Trend | At τ: `st1h[q]` = bullish, `al1h[q]` ≠ −1, `st4h[q]` ≠ bearish. These are the frozen S2 structure and Lab 5 EMA states known at the close of q. |
| Impulse | Leg extreme i0 = confirmed 15m fractal high, the highest high of bars i0−26…i0, confirmed at c0 = i0+2. Origin o = first bar holding the lowest low of i0−26…i0, with o < i0. Structural advancement: P0 is above the latest 15m fractal high confirmed at or before o. |
| Correction | The decline after P0. The P0 5m bar `p_bar` is the last 5m bar in i0 with high = P0. The extreme cl(τ) is the lowest low of completed 5m bars after `p_bar` through b. `ext_b` is the latest 5m bar printing it. |
| Meaningful 5m recovery reference | Confirmed 5m fractal highs v with `p_bar` < v < `ext_b`, v + 2 ≤ b and H5[v] < P0, whose height H5[v] − cl ≥ 0.5 ATR15[q]. Take the latest such v. |
| Trigger | C5[b] > T = H5[v], C5[b−1] ≤ T and C5[b] − T ≤ 0.5 ATR15[q] |
| Stop placement | stop = cl − 0.05 ATR15[q]. The correction extreme of the 15m correction is measured through the decision 5m bar, using only completed bars. |
| Invalidation | Price: a completed 5m low after `p_bar` ≤ the impulse origin low or ≤ `lo1h[q]`. Structure: `st1h` ≠ bullish at a completed 15m close. Each blocks that decision and all later ones. |
| Expiration | Decisions only while τ ≤ t15[i0+30] |
| Completion | A completed 15m close above P0, or supersession by a newer identified leg on the same instrument |
| Opportunity identity | `B+1:<i0>` per instrument. One filled entry. Rearm requires T or I to move > 0.1 ATR15 from every consumed pair (frozen). |

## 4. Reused primitives

| Primitive | Source (unchanged) |
|---|---|
| 15m bars, ATR, zones, 1h trendlines, 15m fractals, S2 1h/4h structure, Lab 5 EMA states | `strategy/engine_v2.context`, `strategy/engine.context` |
| 5m bars | `lab5.data.build_bars` (same call as the context) |
| 5m fractals | `lab5.structure.common.fractal_idx` (S0 rule) |
| Allowed mask and reserved sessions | `scripts.strategy_v2.allowed_mask` + `reconcile.prepare` final-session exclusion |
| Setup A intents | `model.confirmed` |
| Plan, cap, arrival, exit | `model.price_plan`, `capped.capped_plan`, `model.arrival`, `model.evaluate_exit` |
| Replay, arbitration and rearm | `model.replay`, copied once into `b1v2.replay` to accept external intents and a per-pathway plan. A test asserts byte-identical trades and order ledgers against the frozen `capped.replay_capped` with the same intents. |
| Metrics, week-block CI, equity, drawdown | `scripts.strategy_v2.metrics`, `execution_foundation/run.summarize`/`equity`/`episodes` |
| Job isolation, atomic publication, completion seals, hash-chained attempt log, fixed hash seed | Patterns from `sss_v1/sss/hist_jobs.py` (H2/H3), re-implemented compactly in `run_b1v2.py`. Memory scheduling is unnecessary: one context build takes 24 s and 0.7 GB. |

## 5. Combined configuration: cross-pathway arbitration

I preserve the frozen framework unchanged; no new arbitration rule is introduced:

- **Ordering.** Intents of both pathways are merged and sorted by (decision time, family priority, instrument, opportunity id). Setup B takes the frozen Family B position (`duplicate_priority` = B, A, C, D). At identical decision times, which only happen when a 5m close coincides with a 15m close, continuation is processed before breakout. This is the existing ordering, not a preference introduced here.
- **Submission window.** The 15-minute per-instrument submission window is shared across pathways. A submission by either pathway makes the other pathway's submissions on that instrument in the next 15 minutes `submission_duplicate`.
- **Capacity.** Capacity (1 per instrument, 2 in total) is first come, first served in time order.

Every A fill present in configuration A but absent in C is reported as displaced, with the blocking state and the blocking continuation trade.

## 6. Implementation decisions not explicitly specified (documented, decided before any outcome)

| # | Decision | Rationale | Alternative not taken |
|---|---|---|---|
| D1 | 4H gate = `st4h` ≠ bearish | "Broader directional context" without a fresh-structure requirement. Mirrors B1's existing "4h not against". The least restrictive reading. | Require 4H bullish (more restrictive; B1 used it only as a grade) |
| D2 | 1H trend and `al1h` re-checked at each decision | The 1H must establish the prevailing trend when the entry is taken, not only at identification. Uses existing states. | Check at identification only (B1) |
| D3 | Impulse meaningfulness = structural advancement (higher high over the last swing high known when the impulse began), no size threshold | The authorization defines meaningfulness "through actual structural advancement". A size threshold would be a new tuned parameter. | ATR size minimum (APv1 used 1.5 ATR as a score point) |
| D4 | Support, resistance and trendlines are identified and recorded, not required | §3 lists them under "Identify". The authorization forbids redundant mandatory confirmations, and "excessive restrictions" is an audit item. B1's mandatory area touch produced 52 setup trades. | Mandatory correction-at-support (B1) |
| D5 | Thesis preserved = no full impulse retracement, 1H swing low intact, 1H structure bullish | These are structural invalidations that keep the impulse's directional thesis, with no depth band (the 0.75–6 ATR rule is not restored) | A retracement-percentage limit (new parameter) |
| D6 | Meaningful 5m reference: height ≥ 0.5 ATR15 above the correction extreme, latest qualifying pivot | Excludes APv1's minor-wiggle references. 0.5 ATR15 is B1's existing scale for a material 15m price distance (max extension and displacement). It was chosen a priori and is not tuned on outcomes. | Any pivot (APv1); fraction of correction depth (new parameter); 15m-only pivots (would remove most early recoveries) |
| D7 | The trigger requires a fresh crossing | "A completed 5m candle *breaking*" the reference. A close that is merely above an old reference is a stale authorization (audit item). | Close above T (V2 style) |
| D8 | Keep B1's 0.5 ATR15 extension limit on the trigger close | This is the original B1 5m entry method's anti-chase limit (`_trigger`, method 5m), not a confirmation | Drop it (the cap alone limits the fill) |
| D9 | The frozen `price_plan` applies unchanged to Setup B (natural risk > ATR15, floor, 2.5 ATR cap, zone-in-1R) | The shared execution foundation is the "existing risk-normalized capped-entry contract". The authorization's B risk items (buffer, no widening) are already its behaviour. | A separate risk model for B (would change the contract) |
| D10 | Previous impulse high inside the planned 1R rejects, like a significant zone | "Evaluate available target room, including the previous impulse high", in parallel with Setup A's target-room qualification | Record only |
| D11 | Price invalidation checked at 5m granularity; structural states at 15m closes | Information available at the decision time is used; a 5m decision after a break of the thesis level is not "valid" | 15m-close-only invalidation |
| D12 | Supersession by a newer identified leg on the same instrument | Keeps one active continuation thesis per instrument and the most recent impulse as its identity | Overlapping lifecycles |
| D13 | Arbitration as in section 5 (frozen) | "Preserve the existing deterministic arbitration framework where compatible" | Give breakout priority (a new rule) |
| D14 | Assessment operationalization: incremental value classes and the "material degradation" threshold in `spec.json` | Fixed before results so the conclusion is not post hoc. No promotion is made by this evaluation. | Judge after seeing results |

## 7. Causality and verification plan (before historical evaluation)

1. **Synthetic tests** (`test_b1v2.py`):
   - reference selection, minimum size, crossing, extension;
   - stop at the correction extreme and invalidation by origin and 1H swing low;
   - completion, expiry, supersession;
   - the P0 target-room rejection;
   - prefix invariance: decisions computed on truncated data equal those on full data up to the truncation;
   - lifecycle: one fill per opportunity, rearm, no decision in reserved or last bars;
   - execution: fill at the next minute, cancel above the cap, no fill outside the session.
2. **Replay identity.** `b1v2.replay` with Setup A intents equals the frozen `capped.replay_capped` with the same intents (substituted `confirmed`). This is byte-identical trade and order frames, both books.
3. **Setup A reproduction** (`check_setup_a.py`, development data):
   - Setup A intents equal the frozen `confirmed()` immediate rows exactly;
   - every immediate trade of the saved capped-entry setup and portfolio ledgers is either reproduced exactly or explained by a cross-family interaction (named per row);
   - only identity results are printed, no performance.
4. **Regression.** The existing capped-entry and execution-foundation tests, plus the SSS suite (unchanged code), still pass. Frozen files are hash-checked.
5. Then the single historical evaluation of the three configurations.
