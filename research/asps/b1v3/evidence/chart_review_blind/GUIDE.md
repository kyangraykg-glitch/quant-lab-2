# Independent chart review: decision-time charts (blind set)

**For the independent reviewer.** This folder holds only what was visible at the decision time. It does not contain:
- outcomes;
- selection categories;
- whether a trade was taken;
- the answer key.

Please assess each chart from what it shows. Do not look up what happened next.

## What you are looking at
45 long breakout decisions on SPY and QQQ, 2016–2021 (15-minute decision bars). The examples come from a predetermined selection designed to span different situations. They are in a **random order** unrelated to date, result or selection reason.

Some examples were executed under the current rules and some were not: they come from different rule variants. The chart is the same in every case: what the plan would have been at that bar.

**The breakout rule (setup A, immediate breakout)**
1. A 15m bar closes at least 0.15 ATR above a significant horizontal area or a 1H trendline: the **breakout bar**.
2. The next eligible 15m bar (the **trigger bar**):
   - closes above the breakout bar's high **T**;
   - closes no more than 0.5 ATR above T;
   - meets the candle-quality checks.
3. Invalidation **I** = broken edge − 0.25 ATR; initial stop = I − 0.05 ATR.
4. Entry is a marketable limit just above the trigger close.
5. Targets:
   - **TP1** = 1R;
   - **TP2 / TP3** = the near edges of the next significant areas above, where they exist.
   - After a target fills, the remaining stop is raised to protective 15m / 5m structure when such structure exists.

## Chart layout (each PNG)
| Panel | Content |
|---|---|
| 4H, 1H | Completed bars only, display EMAs 5/9/20 |
| 15m | Engine EMAs 5/9/20, the projected 1H trendline, vertical marks at the **breakout** bar and the **trigger** bar (the last bar drawn) |
| 5m | Detail of the most recent completed bars |

**Bands** are the support/resistance area inventory at the decision bar:
- **orange** = significant (strength ≥ 2), labelled S‹strength› and its sources: 1h swing, 4h swing, PD = prior day high/low, PW = prior week;
- **grey** = other.

**Horizontal lines:** broken edge, T, I, initial stop, entry anchor, TP1–TP3.

**Footer:**
- instrument and decision time;
- area kind, strength and sources;
- 1H and 4H structure state;
- 15m EMA-classifier state ("unavailable" in 2016: the classifier needs 250 sessions of history);
- trigger close distance above the edge;
- close minus EMA20;
- planned risk in ATR and dollars;
- 15m bars between breakout and trigger.

`decision_info.csv` repeats these decision-time numbers for every example.

## Questions for each chart
Please fill `REVIEW_FORM.csv`, one row per example.

| Column | Answer |
|---|---|
| `boundary_type` | **range boundary** (the edge of a multi-session range or the controlling high), **internal level** (inside a larger range), **previously broken / reclaimed level** (price closed above it recently and came back), **trendline**, or **unclear** |
| `meaningful_structural_progression` | **yes** / **no** / **unclear**: does clearing this level change market structure (a new higher high, release from a range), or is it movement inside existing structure? |
| `entry_timing` | **early expansion** / **mid** / **extended** relative to the move, judged from the chart |
| `expected_quality` | **high** / **medium** / **low**: your judgement of this breakout's likelihood of following through **at the decision time** |
| `decision_time_evidence` | The visible features behind your judgement, e.g. overhead areas, prior rejections at the level, 1H/4H context, compression before the break, distance from the EMAs |
| `confidence` | **high** / **medium** / **low** |

## Overall questions (short written answers)
1. Can meaningful structural differences between breakouts be recognised **before entry** from these charts? Which ones?
2. Does entry tend to occur during early expansion or after excessive movement?
3. Does the breakout definition appear to separate directional expansion from temporary range movement?
4. Is structural location (range boundary vs internal, fresh vs previously violated level, area polarity) more informative than extra candle or EMA confirmation?

## Limitations to keep in mind
- Dates and price levels are visible, so a reviewer with knowledge of market history could recall what followed. Please judge from the chart alone.
- Some EMA readings (e.g. a close below EMA20) can hint that an example comes from a rule variant without the EMA gates. That is not a quality signal in itself.
- 45 examples are too few for statistical conclusions. The review is meant to generate and test hypotheses about recognition, not to set filters.
