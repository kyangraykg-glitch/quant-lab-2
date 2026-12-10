# H2 structural recognition assessment (outcome-blind)

Sources:
- the frozen H2 evidence (`../evidence/feasibility`: ranges, interactions, charts);
- `diagnostics.json`, from `diagnostics.py`: decision-time swings, bars and features only.

No fills, exits, MFE/MAE or P&L were computed. H2 is accepted as a completed feasibility experiment and left unchanged.

**V** = verified from the evidence. **H** = hypothesis, not yet tested.

## 1. Why only 163 ranges
- **V.** The 1H S2 detector confirms 1.31 swings per session. A confirmation lags its extreme by a median 11 15m bars (≈ 2.75 h; p90 25).
- **V.** Four alternated swings span a median 87 bars (≈ 3.4 sessions; p10 46, p90 161). A range is first recognizable only after that span.
- **V.** Only 352 of 2,410 four-swing sets (15%) have both highs and lows equal within 25% of the width. Of the 245 "range" labels, 163 became ranges; the rest failed the one-active-range rule, the requirement of a swing after the last invalidation, or the close-inside rule.
- **V.** Once established, a range lives a median 24 bars (≈ 1 session). 52% end within one session. A median **75%** of each range's observed life had already passed before it was recognized (median 80 bars before establishment). Chart example 1 (SPY 2016-04-07) shows it: the box is recognized about 130 bars after its first swing, and the decision comes late in the box's life.
- **Conclusion (V):** the count is limited by the classifier's latency and symmetry, not by a lack of sideways price behavior.

## 2. Do the four-swing, equal-high/low, width and age requirements exclude recognizable consolidation?
- **V.** The width and age filters barely bind: 1 + 0 too narrow and 4 + 1 immature, across SPY and QQQ.
- **V.** The binding requirement is *four* swings with *both* sides equal. 1,338 sets (56%) have one side equal and the other drifting: a held floor with falling highs, or a capped ceiling with rising lows. Another 73 are contracting or expanding. 505 non-range sets (24.5%) miss by a small margin (one side ≤ 0.25 W, the other ≤ 0.40 W).
- **H.** A level that holds twice while the other side drifts is the structure a discretionary trader would treat as a defended area, so the symmetric box excludes recognizable defended levels. Whether those levels behave like range boundaries is untested.

## 3. Is "transition" the market or the classifier?
- **V.** "Transition" (≈ 1,411 labels) is a residual category. It is mostly the one-side-equal shapes above (1,338), plus contracting and expanding sets. It is not a distinct market condition the classifier detects positively.
- **H.** Much of it is ordinary structure (pullbacks, flags, triangles, defended levels) that a trader can read. The label reflects the classifier's four-point taxonomy more than the market.

## 4. Is the 1H timeframe doing too much?
- **V.** In H2, 1H swings define *everything*: context (structure label), location (boundaries), the stop (boundary low) and the target (midpoint). Only the rejection uses 15m bars. The 1H swing cadence (≈ 3.4 sessions per four swings, ≈ 2.75 h confirmation lag) is slower than the same-session trade horizon.
- **H.** 1H/4H structure suits *context* (permitted direction, state, which areas matter). Location and invalidation need a faster structure that matches the trade horizon.

## 5. Can existing 15m/5m features support local recognition?
- **V. Available, causal and unused by H2:**
  - 15m internal swings: 4,080 SPY swings, ≈ 2.7 per session;
  - 15m 2-bar fractals (`fh/fl`, confirmed 2 bars after the extreme);
  - the 15m EMA classifier (`st15`, `dir15`, `al15`);
  - 5m EMAs.
- **V.** At the 60 ready decisions:
  - the latest 15m fractal low formed a median 6 bars earlier, and lies a median **0.14 ATR** from the interaction's probe low (p10 −1.09, p90 3.14);
  - 15m alignment is still bearish in 51 of 60, so the decision comes after a decline;
  - 1H/4H states are mixed (bearish 1H in 21 of 60).
- **H.** The 15m fractal/internal swing at the probe is a usable local invalidation point. A 15m structure shift (a close above the latest 15m lower high) is a usable confirmation, and it is faster and more local than "close above the band top".

## 6. Why are the structural stops wide?
- **V.** For ready decisions, ρ has a median of 2.46 ATR (cap failures: 3.16). It decomposes into:

  | Component | Median (ATR) | Cap failures (ATR) |
  |---|---|---|
  | Boundary (lowest low) to band top | 1.74 | 2.15 |
  | Band top to decision close | 0.60 | 0.73 |
  | Probe undercut of the boundary | 0.00 (p90 0.003) | – |

- **V.** The probe never goes below the boundary. It tests the *higher* of the two lows: the probe sits a median 0.10 W above Lb, while the band is 21% of W, or 1.66 ATR. The stop sits under the *older, lower* low, about 1 ATR below where price actually turned. The probe-to-close distance is only 1.14 ATR.
- **V.** Cap failures occur in wider boxes (9.6 vs 7.2 ATR).
- **Conclusion (V):** the width comes mainly from **boundary construction** (min of two unequal lows plus a band), and secondarily from the recovery-close requirement. Confirmation latency in bars is not the cause, and neither is genuinely wide local invalidation.

## 7. Is rejection recognized promptly enough?
- **V.** In bars, yes: the rejection comes on the probe bar or the next one in 39 of 60 cases (median 1 bar; max 5).
- **V.** In price, no: the recovery condition requires a close above the band top, which is itself a median 1.74 ATR above the boundary. The decision close sits a median 0.29 of W into the range, leaving a median 1.72 ATR (**0.69 R**) to the midpoint. 12 decisions failed the 0.5R minimum, and 10% of cap failures had no room at all.
- **Conclusion (V):** target room is consumed by *where* rejection is confirmed (band geometry), not by *when*.

## Proposed recognition direction (one; not implemented or run)

### Area-first, context-gated local structure shift
A single bullish recognition pathway, adaptive across market states, that reads in the trader's order:

1. **Context (1H/4H, existing).** The router state and the 4H/1H structure set the permitted direction and the role of the area:
   - range → the lower boundary area;
   - bullish trend → a pullback area at or above the latest protected 1H higher low;
   - transition → only stronger areas.

   Context never supplies the entry geometry.
2. **Location (significant areas, existing).** A strength ≥ 2 zone that contains a confirmed structural reference *below price*: a 1H/4H swing low, PDL or PWL (zone source bits). No four-swing symmetry is required. A defended level qualifies whether or not the opposite side is flat.
3. **Interaction (15m).** Price trades into the area after being at least a fixed distance away from it.
4. **Local rejection and structure shift (15m, existing internal swings and fractals).**
   - A 15m swing low confirms inside or just below the area. That low is the **local invalidation**.
   - A completed 15m close above the most recent 15m lower high (a local change of character) confirms the rejection.
   - No requirement for a close above a wide band top.
5. **Plan.**
   - stop = local 15m swing low − existing buffer;
   - target = nearest opposing significant area or 1H structure (range midpoint when the context is range);
   - 0.5R minimum, cost < 10% of ρ;
   - the intended 0.25ρ capped entry;
   - same-session exit, existing costs and capacity.

### Structural rationale, tied to the findings
- **Invalidation at the level whose break proves the idea wrong.** The evidence shows price turns at the probe, a median 0.10 W above the older boundary low. The 15m fractal low sits within a median 0.14 ATR of that probe. A stop under the local swing low replaces the 1.74 ATR of band construction that drives the cap failures (§6).
- **Confirmation where the turn is visible.** A 15m structure shift confirms near the turn rather than at a band top 1.7 ATR above the boundary, which preserves target room (§7).
- **Availability from structure that exists, not from textbook symmetry.** Defended levels occur in the 56% of four-swing sets that are one-side-equal, and in trend pullbacks, not only in the 15% that are symmetric boxes (§2, §3). Context, not pattern shape, decides direction (§4).
- **Interpretable and replicable by hand.** Every element is an existing causal feature:
  - router state;
  - 1H/4H structure;
  - zone strength and source bits;
  - 15m swings and fractals;
  - completed-bar closes.

**Hypotheses that the direction depends on, and that a future outcome-blind feasibility audit must check first:**
- that 15m local structure gives stable invalidation points (not noise-level stops: the existing 0.4 ATR / $0.20 floor still applies);
- that the opportunity count reaches the required sample;
- that context gating keeps entries out of strong opposing trends.

Profitability remains untested. The direction would need its own pre-registration (one definition, using the intended capped-entry contract) and an outcome-blind feasibility audit before any profitability run.
