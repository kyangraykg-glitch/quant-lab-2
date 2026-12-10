# H2 pre-registration: structure-first range recognition (bullish range fade)

Registered on 2026-12-10, before any H2 count, tabulation or outcome.
- `freeze.json` is the machine-readable copy. `h2.py` is the implementation; both hashes are recorded in the feasibility output.
- One definition. No sweeps.
- H1 stays closed and unchanged.

Scope this cycle: recognition and an **outcome-blind** feasibility audit on SPY/QQQ 2016–2021. **There is no profitability backtest.**

## Recognition order (all at completed 15m bars; a 1H swing is known only after its confirmation time)
1. **Structure.** Take the latest four confirmed, alternated 1H swings: the S2 detector, with the same alternation as the existing structure pass. That gives two highs and two lows.
   - U = max(highs), Lb = min(lows), W = U − Lb, tol = 0.25 W.
2. **Label.** Evaluated only when the swing set changes. No later relabelling.

   | Label | Rule |
   |---|---|
   | trend_up / trend_down | Both the highs and the lows step beyond tol in the same direction |
   | transition | Otherwise, when the highs or the lows are not equal |
   | correction_in_trend | Equal highs and lows, but 4H structure trending with the 1H EMA alignment in the same direction |
   | range_too_narrow | W < 3 ATR |
   | range_immature | First-to-last swing extremes span < 26 15m bars (one RTH session) |
   | **range** | Equal highs, equal lows, not a correction, W ≥ 3 ATR, span ≥ 26 bars |

3. **Establishment** happens at the confirming bar, under these conditions:
   - the label is range and no range is already active;
   - at least one swing was confirmed after the previous range was invalidated;
   - Lb < close < U.

   The boundaries are frozen at establishment.
   - **Bands:**
     - lower band = [Lb − 0.25 ATR, higher low + 0.25 ATR];
     - upper band = [lower high − 0.25 ATR, U + 0.25 ATR];
     - midpoint = (Lb + U)/2.
   - **Significance:** a boundary is significant if a strength ≥ 2 zone intersects its band at establishment.
4. **Invalidation.** Any one of these ends the range:
   - the newest or extended swing lies outside [Lb − 0.25 ATR, U + 0.25 ATR];
   - a 15m close is beyond either boundary by more than 0.25 ATR;
   - 30 sessions have passed.
5. **Boundary interaction (lower).** A bar's low reaches the lower band top while the side is "ready".
   - The side is ready only after a close at least 0.25 W above Lb: at establishment, or after the previous episode.
   - One episode runs at a time.
   - The probe is the lowest low of the episode.
   - The upper side is mirrored.
6. **Rejection and recovery.** Within the start bar plus the next 8 bars, the first completed 15m bar must:
   - close above the lower band top;
   - close above its open;
   - close in the upper half of its range.

   Otherwise the episode expires. The upper side is mirrored and recognition-only.
7. **Readiness** at the rejection bar:
   - an eligible session;
   - a significant boundary;
   - 09:45–15:30 ET;
   - not the last bar;
   - decision + 1 minute ≤ session exit − 60 minutes.
8. **Plan** (H1 economics, preserved):
   - stop = min(Lb, probe) − 0.05 ATR;
   - ρ = close + 0.02 − stop;
   - existing floor and 2.5 ATR cap;
   - 0.04/ρ < 10%;
   - target = min(nearest significant zone above the band, midpoint);
   - target − anchor ≥ 0.5ρ.

Identity: one decision per interaction. Ids are `instrument|R:bar:Lb-U` for a range and `…|L<n>` for a lower opportunity.

## Execution (frozen for the later test; not run in this cycle)
The H1 engine applies unchanged:
- the generic frozen replay;
- same-session exit;
- no EMA exit;
- the corrected contract, costs, sizing on ρ, arbitration and capacity.

Allowance: the H1 frozen rule is inherited verbatim. Cancel if open + 0.02 > close + 0.25·(target − anchor).
- The directive calls this the "0.25R capped entry". H1's frozen form is kept so that recognition is the only change.
- This is flagged for review before any profitability test.

## Feasibility audit and verification (outcome-blind)
The audit (`feasibility.py`) reports:
- ranges by instrument and year;
- structure labels;
- lower and upper interactions;
- rejections;
- qualified opportunities;
- attrition;
- range duration and width;
- invalidation distance;
- target room;
- cost relative to ρ.

It also checks boundary against interior: the probe position within the range, the significant zone in the band at decision, and the latest 1H low against the boundary.

Six charts are selected deterministically: the first qualified opportunity per ETF in 2016, 2018 and 2020. Each draws bars only up to the decision.

Verification:
- `test_h2.py`: hand-built ranges for each label, the establishment bar, interaction, rejection, invalidation and the plan.
- `check_prefix_h2.py`: prefix invariance.
- The regression suites.

No arrival price, fill, exit, MFE, MAE or P&L is computed.
