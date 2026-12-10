# interactions.csv: data dictionary

There is one row per interaction: 14,635 rows for SPY, QQQ and IWM, 2016–2021, long and short, in non-reserved sessions.

**Conventions**
- **ATR:** the 15m ATR at the interaction bar `k` (column `atr`), fixed for the interaction. Every `_atr` distance is in these units.
- **Sign:** distances are signed so that positive means in the side's favour. For a long, that is up from support; for a short, down from resistance.
- **Prices:** real prices (`area_lo`, `area_hi`, `Tn_price`, `Tn_extreme`).
- **Time:** `t` and `Tn_t` are UTC nanoseconds of the bar end; `*_et` columns are New York time.
- **When a column is known:**
  - **at k:** known at the close of the 15m bar that entered the area (decision time).
  - **phase:** known when the interaction phase ends (the first close back beyond the near edge, or the label's resolution, within the window).
  - **trigger:** known at that trigger's bar close.
  - **AFTER:** looks forward. Analysis only; never decision-time.

## Identity and area (at k)

| Column | Meaning |
|---|---|
| interaction_id | `symbol\|side\|t` |
| symbol, side, d | Instrument; long (+1) or short (−1) |
| k, t, timestamp_et, session, year | 15m bar index of the entry bar and its end time |
| area_lo, area_hi | Bounds of the existing zone (`Z[k−1]`, strength ≥ 2), frozen at `k`. Near edge = hi for a long and lo for a short; far edge = the other bound. |
| area_width_atr | (hi − lo)/ATR. 0 means a single-price zone (60% of rows). |
| area_strength | Zone strength (weights: 1H swing 1, 4H swing 2, PD 1, PW 2) |
| area_sources | References inside the zone at `k−1`: swing_1h/4h high or low, PDH, PDL, PWH, PWL |
| area_kinds | The zone's kind bitmask in words |
| area_age_oldest_sessions / _newest_sessions | Sessions since the oldest and newest swing reference in the zone was confirmed (blank when it holds PD/PW levels only) |
| n_areas_entered | Number of significant zones the entry bar reached. The row records the nearest one. |

## Context (at k)

| Column | Meaning |
|---|---|
| ctx_4h, ctx_1h, ctx_1h_ema | 4H and 1H structure state and the 1H EMA state (existing context) |
| ctx_router | strategy.engine router: trend, range or transition |
| ctx_{1h,4h}_{with,against}_side | Whether that state agrees with, or opposes, the interaction side |
| dist_protected_1h_swing_atr | Long: (close − last confirmed 1H swing low)/ATR. Short: (last 1H swing high − close)/ATR. |
| ema15_alignment, ema5m_alignment | EMA5/9/20 strictly ordered with the side ("with"), against it, or mixed. The 5m value is taken at the last 5m bar ending at or before `t`. |
| ema15_e20_slope_atr_per_bar | 15m EMA20 change over the last 4 bars per bar, in ATR, side-signed |

## Approach (at k)

| Column | Meaning |
|---|---|
| approach_speed_atr_per_bar | Side-signed move toward the area from close[k−4] to close[k], per bar, in ATR |
| bars_since_away | Bars since the last close ≥ 0.5 ATR beyond the near edge (the arming close) |
| prior_touches_30s | Earlier interactions with an overlapping area (0.25 ATR) in the previous 30 sessions |

## Interaction (at k, or phase as marked)

| Column | Known | Meaning |
|---|---|---|
| close_loc_entry_bar | at k | Close location in the entry bar's range, side-normalised (1 = closed at the favourable extreme) |
| depth_into_area_atr, depth_beyond_area_atr | phase | How deep the interaction extreme went into the area, and beyond its far edge |
| close_loc_phase_mean | phase | Mean close location over the phase bars |
| bars_closing_inside | phase | Bars from `k` before the first close outside the area on either side |
| phase_bars | phase | Number of phase bars |

## Behaviour label (AFTER)

The window runs from bar `k` to the last 15m bar of the following session.

| Column | Meaning |
|---|---|
| label | **rejected:** a close back beyond the near edge, then a bar reaching near edge + 1 ATR, with no close beyond the far edge before it. **accepted:** two consecutive 15m closes beyond the far edge. **chop:** neither. Whichever completes first decides. |
| label_bar_offset | Bars from `k` to the bar that resolved the label |

## Candidate triggers

Each trigger is searched from `k` to the window end, or to the acceptance bar if that comes first.

| Prefix | Trigger |
|---|---|
| T0_ | Close of the entry bar `k` (touch reference) |
| T1_ | First 15m close beyond the prior bar's high (long) or low (short) |
| T2_ | First 5m close beyond the latest confirmed 5m 2-bar fractal high (long) or low (short) whose extreme precedes the running 5m interaction extreme |
| T3_ | The same on 15m fractals (15m structure shift) |

Per trigger (trigger time):

| Column | Meaning |
|---|---|
| Tn_fired | Whether the trigger fired in the search span |
| Tn_time_et, Tn_t, Tn_price | When it fired, and the trigger price (that bar's close) |
| Tn_minutes_from_touch, Tn_minutes_from_extreme | Delay from the entry bar's close, and from the running interaction extreme |
| Tn_dist_from_extreme_atr | Trigger price to the interaction extreme (the natural invalidation distance) |
| Tn_extreme | The running extreme price at the trigger |
| Tn_dist_above_near_edge_atr | Trigger price beyond the area's near edge, side-signed |
| Tn_dist_nearest_15m_swing_atr | To the nearest confirmed 15m swing on the side's invalidation side, at or beyond the trigger price |
| Tn_dist_next_opposing_area_atr | To the near edge of the next significant zone in the side's favour (zones at the last completed 15m bar) |

Per trigger (AFTER, analysis only). Excursions are measured from the trigger price over one-minute bars after the trigger time; they are not trade results.

| Column | Meaning |
|---|---|
| Tn_after_mfe/mae_same_session_atr, Tn_after_min_to_mfe/mae_same_session | Excursions and time to them until the session end |
| …_2_sessions | The same through the end of the following session |
| Tn_after_min_to_fav_1atr, Tn_after_min_to_adv_1atr | Minutes to the first +1 ATR and −1 ATR excursion (2 sessions) |
| Tn_after_adverse_1atr_first | −1 ATR was reached before +1 ATR, or reached while +1 ATR never was ("premature"); false if neither happened |
| Tn_after_extreme_broken_before_fav_1atr | Price went beyond the interaction extreme before +1 ATR |
| Tn_after_reached_fav_1atr | +1 ATR was reached within 2 sessions |
| Tn_after_mfe_before_extreme_break_atr | Favourable excursion achieved before the extreme was broken |

## Charts

| Column | Meaning |
|---|---|
| chart_no | 1–40 for the stratified sample (seed 20261210); blank otherwise. Chart *n* in `review.pdf` and `charts/chart_nn_*.png` shows the row with `chart_no = n`. |
