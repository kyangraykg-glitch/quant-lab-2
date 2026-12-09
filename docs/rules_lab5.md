# Lab 5 rules: market structure and price action discovery

Status: **v1.0, approved by the owner on 2026-12-08** with every Q default except Q4, Q5, Q26, Q27 and
Q31, which the owner's review revised (Stage 0 revision 2; each marked in section 14). The new gaps
Q45 to Q49 opened by those revisions were approved as proposed (2026-12-08, with the Stage 1A
go-ahead). Source of truth:
`docs/lab5_proposal_rev2.md` (Revision 2, approved design). This file restates it as rules a
program can follow. Where the proposal is silent or ambiguous, the gap is marked **[Q#]** with a
proposed default and listed in section 14. The defaults were written before any Lab 5 data was
loaded, any detector was built or any outcome was computed; the owner confirms or changes them
before approval, and none changes after an outcome. Every number lives in `config/lab5.yaml`
(hashed with this file and `results/lab5_plan.md` in `results/rules_lab5.sha256`); the code holds
none.

Nothing has been run for Lab 5. No price data was downloaded or loaded, no swing or event detector
exists, no chart was drawn, no statistic was computed.

---

## 1. Scope, data and periods
- **Hypotheses:** H1, H2, H3, H4, H6, H8 (proposal, initial test matrix). H5, H7, H9 to H12 are
  deferred.
- **Instruments:** SPY and QQQ are the primary group (all tests). IWM and DIA are descriptive
  evidence only (intervals, no tests). Futures (NQ, MNQ, ES, MES, GC, MGC) are free-sample
  feasibility work only; no futures test exists in Lab 5.
- **Data [Q31]:** Alpaca SIP 1-minute bars, regular session only, **adjustment `split`** (split
  adjustment only, no dividend adjustment). Lab 5 is about price levels: dividend adjustment
  rescales every bar before each ex-dividend date (roughly 0.3% for SPY, several ATR15), which would
  put a swing or prior-day level formed before an ex-date at the wrong distance from the current
  price. Levels therefore use traded prices. Outcomes are price moves, not total return, so an
  ex-dividend price drop is part of the outcome, as it would be for a trader or an options buyer.
  Splits are still adjusted; none are expected in SPY, QQQ, IWM or DIA in 2016 to 2024, but the
  split check (raw against split-adjusted daily bars, Lab 4's split factor F) is kept and any split
  found is reported. **Labs 2 to 4 used adjustment `all`, so Lab 5 data must never be mixed with
  their caches**: Lab 5 has its own cache folder (`data/cache/lab5`). No purchase, account or sign-up. Keys only from `ALPACA_API_KEY` and
  `ALPACA_API_SECRET`, never printed or committed.
- **Development sample:** 2016-01-04 to 2024-12-31. Every Lab 5 data request must start on or
  after 2016-01-04 and end at or before **2024-12-31 16:00 ET**.
- **Lock:** `lab5/safety.py` refuses any request ending after 2024-12-31 16:00 ET unless the unlock
  flag is set, Lab 5's own frozen spec (`results/lab5_frozen_spec.yaml`, which must say
  `lab: "lab5"` and name the current Lab 5 rules hash) matches `results/lab5_frozen_spec.sha256`,
  and neither `results/lab5_ledger.json` nor `results/test_ledger.json` holds a run for that spec.
  It also refuses symbols other than SPY, QQQ, IWM and DIA and starts before 2016-01-04. No such
  spec exists, and none may be written in Lab 5 without a later, explicitly approved stage.
- **Data layers:**

| Layer | Dates | Use in Lab 5 |
| --- | --- | --- |
| Development | 2016-01-04 to 2024-12-31 | All Lab 5 tests and stability checks. Seen by earlier labs |
| Legacy holdout | 2025-01-01 to 2026-12-04 | Locked, not opened. Seen once through Lab 2 Setup A |
| Buffer | 2026-12-05 to 2026-12-31 | Unused embargo |
| P1, behavior confirmation | 2027-01-01 to the analysis date (section 12) | Does not exist yet; opened once |
| P2, strategy validation | After P1's data cut-off | Lab 6 only; does not exist yet |
| Pre-2016 history | Not bought | Deferred |

## 2. Conventions that apply to every rule
- **Bars.** Regular-session 5m, 15m, 1h and 4h bars built from 1-minute bars, anchored at 09:30 ET,
  never spanning two sessions (the 4h bars run 09:30 to 13:30 and 13:30 to 16:00; early-close
  sessions end with a shorter last bar). A bar is usable only after it closes. Bar construction
  reuses Lab 2's anchoring and calendar (XNYS, `America/New_York`).
- **Decision time t** is the close of a 15m bar. Every swing, level, trend state and covariate used
  at t is its value known at t.
- **Elapsed trading minutes** count regular-session minutes only; overnight and weekend time count
  zero.
- **Scale.** ATR15(t) = Wilder ATR(14) on 15m bars at the close of the 15m bar ending at t,
  computed continuously across sessions, as Labs 2 to 4 **[Q32]**. Every distance, buffer, tolerance and
  outcome is in ATR15(t) units, whatever the structure timeframe: the break buffer (0.15), the touch
  tolerance (0.25), the H8 leg minimum, every control distance and bin, the outcome scale and the
  economic value. For a swing confirmed at the close of a 1h or 4h bar, any such distance uses ATR15
  at the 15m close that coincides with that close. **The one exception is a structure definition's
  own thresholds (section 4):** they are measured in the ATR of the bars the definition runs on.
- **Definition thresholds [Q4] [Q36] [Q45].** A definition's significance thresholds (S2's k, S3's k,
  S6's leg size, and any size filter added in a v2 revision) are measured in ATR_tf = Wilder ATR(14)
  of the bars that definition runs on: ATR1h for major swings on 1h bars, ATR15 for internal swings
  on 15m bars, ATR5 on 5m bars and ATR4h on 4h bars, each taken at the close of the confirming bar.
  A 2 x ATR15 reversal is only about 1 x ATR1h, too small to make a 1h swing major; that is the
  reason for the rule (owner review, 2026-12-08).
- **Warm-up [Q29].** A definition forms no swing on a timeframe before that timeframe's ATR has 14
  bars. No event, control or chart decision time is taken before ATR15 has 14 bars and
  the structure definition has produced at least two major highs and two major lows (so the trend
  state can be read). Covariates that need more history (ATR percentile: 20 sessions; gap state:
  14 daily bars; the 200-day trend: 200 sessions) are missing until available; a missing exact
  covariate removes the event from that test and is counted in the attrition table.
- **Swing record.** Each swing has type (high or low), price, extreme time e, confirmation time c,
  timeframe and definition. A swing is known at t only if c <= t. **[Q5]** e is the timestamp
  of the **1-minute bar that contains the swing's extreme price**, inside the extreme bar (the bar
  of the structure timeframe that holds the extreme); if the extreme price prints in more than one
  minute of that bar, the first minute counts. c is the close of the bar whose close completes the
  definition's confirmation rule. Taking e as the extreme bar's close would understate the lag by up
  to one bar length (a 1h bar's high may print in its first minutes). This needs the 1-minute bars
  at Stage 1A, not now. **[Q49]** The extreme bar itself (bar-level ties to the first bar) is what
  the chart-review matching rule ("within 2 bars") and every price rule use; the minute only
  times the extreme.
- **Major and internal.** Major swings come from the 1h structure; internal swings from the 15m
  structure (S5 and S6 set this themselves; section 4, Q39). **[Q6]** An internal swing belongs to the current major leg if its extreme time is after
  the extreme time of the earlier of the last known major high and last known major low, and its
  price lies strictly between that major low and that major high. 4h swings are drawn on the chart
  review's context panel only; they enter no event.
- **Major trend state** at t (the default reading, "last two pivots"; the other two readings are
  in section 4): bullish if the last two known major highs are rising and the last two
  known major lows are rising; bearish if both pairs are falling; otherwise neutral **[Q7]**
  (rising and falling are strict; equal prices are neutral; fewer than two known highs or lows is
  neutral). Neutral-state events are logged and never tested.
- **Break.** A level is broken upward at the first 15m close >= level + 0.15 x ATR15(t), and
  downward at the first 15m close <= level - 0.15 x ATR15(t). A level can be broken once; after
  that it is a broken level (used only by H6).
- **Touch [Q9].** A resistance level L (a swing high, or a broken-down level acting from above) is
  touched by a 15m bar if the previous 15m close is below L, the bar's high is >= L - 0.25 x
  ATR15(t), and the bar is not a break. A support level is the mirror. A bar that both touches and
  breaks is a break only. **[Q10]** Only the first qualifying touch of a level counts for H2 and H3;
  a level stays live until it is broken.
- **Protected levels [Q8].** In a bullish state, when a 15m close breaks the last known major high
  upward (a BOS up), the protected low becomes the last known major swing low with extreme time
  before the break bar (the low that started the breaking leg). It stays the protected low until the
  next BOS up replaces it or it is broken downward (a CHoCH down). The protected high in a bearish
  state is the mirror. Before the first BOS in a state, there is no protected level.
- **One event in flight [Q17].** After an event of a given type (test key, for example H2-RES) on an
  instrument and definition at time t, further events of that type on that instrument and
  definition at times t' with t' - t < 60 elapsed trading minutes are ignored. Controls are not
  thinned, but a bar that is an event of a type is never a control for that type.
- **Session cut-off [Q16].** An event enters the primary test only if t + 60 elapsed trading
  minutes is at or before its session's close (15:00 ET on a normal day, 12:00 ET on a 13:00 early
  close). No outcome spans two sessions. Secondary horizons use the same rule with their own length,
  so the 180-minute interval holds only events at or before 13:00 ET.

## 3. Confirmation lag and move before usable
Recorded for every swing and level under every definition (at its default, and at its v2 value if revised), with no outcome
involved:
- **Lag** = c minus e in elapsed regular-session minutes, with e the minute of the extreme (Q5).
  **Bar-close lag** (c minus the close of the extreme bar, elapsed regular-session minutes) is
  recorded as a secondary column.
- **Move before usable** = (swing price - close at c) / ATR15(c) for a swing high, and (close at c -
  swing price) / ATR15(c) for a swing low, so a positive value is the part of the reversal already
  gone before the level could be used. **[Q46]** ATR15 keeps it comparable across timeframes and
  definitions; the same move in ATR_tf(c) of the swing's own timeframe is a secondary column.
- **Delay curve:** for every event family, the outcome of section 6 measured from the close of the
  1st, 2nd and 3rd 15m bar after t (same horizon, ATR15(t) as the scale, same session cut-off on the
  shifted window) **[Q33]**. Descriptive only.

## 4. The seven structure definitions, S0 to S6
Source **[Q1], resolved**: **proposal Revision 1, the version the owner reviewed and approved** (rows quoted from the
owner's Stage 0 revision prompt, 2026-12-08; Revision 1 itself is not in the repository). The
"Definition" column is Revision 1's text verbatim; the "Rule" column is how the code applies it.
Every swing is confirmed only after its confirming bars close; nothing uses a swing before its
confirmation time c. Where the rows leave a detail open, it is marked [Q#] (Q1, Q2, Q36 to Q44).

| ID | Definition (Revision 1, verbatim) | Rule (swing high; a swing low is the mirror) | Parameters to compare (v2 only) | Stage 1A default |
| --- | --- | --- | --- | --- |
| S0 | Baseline: N-bar fractal pivot; the last two pivots set the trend | Bar i's high is strictly above the highs of the N bars before it and at least as high as the N bars after it (ties go to the first bar), as Lab 2's `find_pivots`. c = close of bar i + N | N = 3 (Labs 2 to 4) | N = 3 |
| S1 | N-bar fractal at larger scales | The S0 rule with a larger N; c = close of bar i + N **[Q43]** | N = 5, 8, 13 (N = 3 is S0) | N = 5 |
| S2 | ATR zigzag: a swing is confirmed once price reverses by k ATR from the running extreme | Track the running highest high since the last confirmed swing low. It is confirmed as a swing high at the close of the first later bar whose low is <= running high - k x ATR_tf, the ATR(14) of the bars the definition runs on at that bar's close (ATR1h for 1h swings, ATR15 for 15m swings) **[Q4]**. The extreme is the bar holding the running high | k = 1, 2, 3 | k = 2 |
| S3 | Prominence: a pivot counts only if it stands out by at least k ATR from the highest and lowest points within a window | An N = 3 fractal pivot high at bar i (S0 rule, c = close of bar i + 3) counts only if its high minus the lowest low among the W bars before bar i and the bars from i up to c is >= k x ATR_tf(c), the ATR(14) of the bars the definition runs on **[Q36]** | k = 1, 2; window W = 20 or 50 bars | k = 1, W = 20 |
| S4 | Rank by lookback: a high or low is significant if it is the extreme of the last L bars (Donchian style) | An N = 3 fractal pivot high at bar i (S0 rule, c = close of bar i + 3) counts only if its high is the highest high of the L bars ending at bar i (bar i and the L - 1 bars before it) **[Q37]** | L = 20, 50, 100 | L = 50 |
| S5 | Nested structure: major = 1h or 4h pivots, internal = 15m or 5m pivots inside the current major leg | Major swings are N = 3 fractal pivots on the pair's higher timeframe; internal swings are N = 3 fractal pivots on its lower timeframe that lie inside the current major leg (section 2) **[Q41]** | Pairs 4h/1h, 1h/15m, 15m/5m | 1h/15m |
| S6 | Leg-size rank: a swing is major if its leg is in the top quartile of the last 60 days of legs by size or duration | Base swings are N = 3 fractal pivots on 15m bars **[Q38]**. A swing's leg runs from the previous opposite base swing to it. At c the swing is major if its leg's size (in ATR_tf(c) of the base bars, so ATR15) ranks at or above the quartile threshold among all base legs completed (c inside) the previous 60 sessions **[Q40]**; the other base swings are internal when inside the current major leg | Quartile 3 or 4; size or duration | Top quartile (4), by size |

- **Major and internal for the other definitions [Q39].** S0 to S4 are not nested. For them, major
  swings are the definition applied on 1h bars, and internal swings are the definition applied on
  15m bars that lie inside the current major leg (section 2). S5 sets the pair itself; S6 ranks its
  own 15m base swings. 4h swings of every definition are drawn on the chart-review context panel.
- **Alternation.** Swings alternate high, low, high; when a rule would produce two highs in a row,
  the higher replaces the earlier one at the second's confirmation time (the mirror for lows) and
  the replacement is logged with both times.
- **Trend state, three pre-registered readings** (Revision 1). Each is computed for every
  definition; **default: last two pivots [Q42]**.
  1. *Last two pivots* (S0 style): section 2.
  2. *Last three pivots*: bullish if the last three known major highs and the last three known major
     lows are each strictly rising; bearish if both are strictly falling; otherwise neutral.
  3. *Dominant leg*: compare the last completed up leg (major low to the following major high) and
     the last completed down leg (major high to the following major low) by size in ATR15(t) units;
     bullish if the up leg is larger, bearish if the down leg is larger, neutral if equal or if
     either leg is missing.
- **Protected levels** are not a separate definition. They come from whichever definition is in
  use: the swing low that started the leg which last broke the previous major high (protected
  low), and the mirror (section 2, Q8).
- **Stage 1A compares all seven definitions at their defaults only [Q2].** Grid values are used
  only if a definition is revised once (v2) after the chart review, checked on a new set of 12
  charts; every revision is logged. **[Q44]** The v2 grid value is chosen by the owner from the
  chart-review disagreements (late, missed, extra, wrong rank), never from outcomes.
- **[Q3]** At gate G1 the owner picks, for each hypothesis, one primary definition and two
  robustness definitions (each at its default, or at its v2 value if revised), and the trend
  reading. They may differ between hypotheses. No definition, value, reading or threshold is chosen
  on outcomes.

## 5. The six event families
For every family: decision time t is a 15m close; d is +1 (up) or -1 (down); events in a neutral
major state are logged, not tested; the one-event-in-flight and session cut-off rules apply; all
levels are swings known at t under the definition in use. **[Q11]** A "significant swing level" in
H2 and H6 is a major (1h) swing under that definition.

### H1. Major versus internal structure
- **Event H1-UP:** the break upward of a known, unbroken major swing high. d = +1.
- **Event H1-DN:** the break downward of a known, unbroken major swing low. d = -1.
- **Control:** matched breaks of internal swing levels in the same direction (section 7).
- **[Q12]** A BOS up in a bullish state is both an H1-UP event and an H4-BOSU event. The overlap is
  allowed and disclosed; the tests stay separate.

### H2. Significant swings
- **Event H2-RES:** the first touch (section 2) of a known, unbroken major swing high at least 8
  15m bars after its confirmation c. d = -1 (away from the level).
- **Event H2-SUP:** the mirror on a major swing low. d = +1.
- **Control:** placebo level touches (section 7).

### H3. Protected highs and lows
- **Event H3-PL:** in a bullish state, the first touch of the current protected low. d = +1 (the
  trend resumes).
- **Event H3-PH:** in a bearish state, the first touch of the current protected high. d = -1.
- **Control:** matched touches of non-protected swing lows (highs for H3-PH) inside the same major
  leg (section 7).

### H4. Breaks of structure and change of character
- **H4-BOSU:** in a bullish state, the break upward of the last known major high. d = +1.
- **H4-BOSD:** in a bearish state, the break downward of the last known major low. d = -1.
- **H4-CHD:** in a bullish state, the break downward of the protected low. d = -1.
- **H4-CHU:** in a bearish state, the break upward of the protected high. d = +1.
- **Control:** near-misses (section 7).

### H6. Broken level retests
- **Event H6-UP:** after a major swing high is broken upward at time b, the first 15m bar after b
  whose low is <= L + 0.25 x ATR15 (touch from the break side), within 24 15m bars after b and
  before the close of b's session. d = +1. Failed retests, where the bar closes back below L, are
  included.
- **Event H6-DN:** the mirror after a major swing low is broken downward. d = -1.
- **Control:** level-free pullbacks (section 7).

### H8. Trend continuation
- **Leg [Q15].** In a bullish state, the advancing leg runs from the protected low (or, before any
  BOS, the last known major low) to the highest 15m high since that low's extreme time (the leg
  extreme X). Leg size = X - leg low, in ATR15(t) units.
- **Event H8-UP:** the first 15m close at which leg size >= 3 x ATR15(t), (X - close) / (X - leg
  low) >= 0.25, and the protected low has not been broken. d = +1 (continuation). At most one event
  per leg extreme: a new extreme X re-arms the rule.
- **Event H8-DN:** the mirror in a bearish state. d = -1.
- **Control:** matched trend-state times with no correction (section 7).

## 6. Outcome, predictive effect and economic value
- **Outcome** for an event or control at t with direction d and horizon h (elapsed trading
  minutes):

  O(h) = d x (P(t + h) - P(t)) / ATR15(t)

  where P is the 15m close. On regular 15m bars, h = 15, 30, 60, 180 is the close of the 1st, 2nd,
  4th and 12th 15m bar after t. **Primary horizon h = 60** for every Tier 1 and Tier 2 test.
  15, 30 and 180 minutes are secondary (intervals only, no tests).
- **Predictive effect** for event i with matched controls j = 1..20: Delta_i = O_i(60) - mean_j
  O_ij(60). Delta = mean over events of Delta_i. Costs are not subtracted (controls face the same
  costs).
- **Economic value [Q26]:** V = mean over events of [O_i(60) - the event's round-trip cost in ATR15
  units], reported at the base cost and at twice the base cost (= the stress cost); the gate needs
  the second to stay positive. Formulas and units:

**Cost formulas, with units [Q26] [Q24]** (owner review, 2026-12-08; `lab5/costs.py`):

| Quantity | Formula | Units |
| --- | --- | --- |
| Cost per side, base case | 1 cent | cents per real share per side |
| Cost per side, stress case | 2 cents | cents per real share per side |
| Round-trip base cost | 2 sides x 1 cent = 2 cents | cents per real share |
| Round-trip stress cost | 2 sides x 2 cents = 4 cents | cents per real share |
| Cost of one event in ATR15 units | round-trip cents / (F x ATR15(t) in cents) | ATR15 (unitless ratio) |
| delta (power gate, Q24) | 2 x the mean stress round-trip cost in ATR15 units over the Stage 2 events | ATR15 |
| V (economic value) | mean over events of [O_i(60) - round-trip base cost of event i in ATR15] | ATR15 |
| V at twice the cost (the 2x check) | mean over events of [O_i(60) - 2 x round-trip base cost of event i in ATR15] = the stress round trip | ATR15 |

F is the split factor at the trade time (Lab 4 Q1; 1 unless a split is found). Outcomes are stored
gross. Each figure applies exactly one named cost schedule, once, to the gross outcome: V uses the
base round trip, and the 2x check (which must stay positive) uses twice the base round trip instead
(A2; never V minus a second cost). "Twice the cost" is twice the base case, which equals the stress case (4 cents
round trip); it is not twice the stress case. Worked example: price 400, ATR15(t) = 0.60 dollars =
60 cents, F = 1: stress round trip = 4 / 60 = 0.0667 ATR15; base round trip = 2 / 60 = 0.0333 ATR15.
The price itself does not enter the cost (costs are per share, not a percentage).
- **Reverse sign:** if Delta is significantly negative, the finding is reported as reverse-sign and
  the economic gate uses -d.
- If an event and its controls face different costs, matching on time of day removes it; any
  remaining gap is reported separately.

## 7. Controls and causal matching
**General rules (every hypothesis)**
- Every control has its own decision time t' (a 15m close), with all covariates, levels and trend
  state measured at t' from closed bars and swings with c <= t'. Nothing after the control bar is
  used: no outcome, no later confirmation, no later range.
- **Exact matching** on instrument, 30-minute time-of-day bucket of t, weekday, year, major trend
  state and gap state at the open.
- **Coarsened matching** on the trailing ATR percentile (bins of 20 percentile points), the distance
  to the nearest known unbroken major swing level (bins of 0.25 ATR15), and the hypothesis-specific
  covariates below.
- **[Q18] Covariate definitions.** ATR percentile = the rank of ATR15(t) among the ATR15 values at
  every 15m close of the previous 20 sessions. Gap state = up, down or none: the session's opening
  gap (first regular-session open minus the previous regular-session close) compared with 0.5 x
  ATRd, ATRd = Wilder ATR(14) on daily bars built from regular-session minutes, known at the
  previous close (as Lab 4's earnings-gap proxy).
- **20 controls per event**, drawn with replacement from the event's matching cell with the
  matching seed. **[Q19]** An event whose cell holds no control is dropped from the test and counted
  in the attrition table.
- **Balance:** every covariate (continuous covariates as used before coarsening, and each level of
  the categorical ones **[Q20]**) must have a standardized mean difference below 0.1 between events
  and their weighted controls. Otherwise the test is reported as "not testable: controls not
  balanced". The tolerance is never loosened.
- **Pools:** the control pool for a test is drawn from the same instrument and the development
  sample, under the same definition as the event. A bar that is an event of the test's type is never
  in its pool.

| Test | Primary control pool (each control at its own t') | Hypothesis-specific matched covariates |
| --- | --- | --- |
| H1 | Breaks of internal swing levels (section 2 break rule) in the same direction | Break size beyond the level (close minus level, bins of 0.05 ATR15); move over the prior 60 elapsed minutes in direction d (bins of 0.5 ATR15) |
| H2 | Touches of placebo levels. For each real level L first touched at t, two placebo levels L +/- 0.75 x ATR15(t), each kept only if no swing known at t lies within 0.25 x ATR15(t) of it. A placebo becomes live at the real level's c; its first touch (same touch rule, same approach side, at least 8 15m bars after c, before it is broken) is a control. Placebos never look at later prices | Age (15m bars since c, bins with edges 8, 16, 32, 64); approach side (exact) |
| H3 | First touches of non-protected internal or major swing lows (highs for H3-PH) inside the same major leg, in the same state | Age (bins as H2); distance from the leg extreme (bins of 0.25 ATR15) |
| H4 **[Q13]** | Near-misses: 15m closes in [L - 0.15 x ATR15, L) for an upward level (the mirror downward), where L is, at t', the current level of the same kind (last major high in a bullish state for BOSU; protected low in a bullish state for CHD; and so on) and is still unbroken. Closes in [L, L + 0.15 x ATR15) are neither events nor controls. A same-level subset is reported descriptively | As general |
| H6 **[Q14]** | Level-free pullbacks: 15m bars t' within 24 bars after any 15m close that made a new 24-bar high (low for H6-DN) in the same state, at which the pullback depth (that high minus the bar's low, ATR15 units) is within 0.25 ATR15 of the event's depth (post-break extreme minus retest low), and the bar's low is more than 0.5 ATR15 from every known swing level (broken or not). The first such bar per extreme is used | Depth (exact within the tolerance) |
| H8 | 15m closes in the same state, with an advancing leg of at least 3 ATR15 and a correction under 25% of the leg, the protected level intact | Distance from the leg extreme in ATR15 (bins of 0.25) |

- **Permutation null [Q35]** (Stage 1B calibration and Max-T): event dates are shuffled within
  year x weekday blocks, intraday time kept; each shuffled event takes the outcome and covariates of
  its new date and time; controls are redrawn by the same matching rule. 1,000 shuffles for the
  calibration (seed in config); a test's false-positive rate must be near its nominal level.

## 8. Statistics
- **Statistic.** t = Delta / SE(Delta), SE clustered by trading date. **[Q34]** In pooled tests, SPY and QQQ
  events on the same date are one cluster.
- **p-value [Q21].** Two-sided, from a week-block bootstrap of the studentized statistic: resample
  whole calendar weeks (both instruments together in pooled tests) with replacement, 10,000
  resamples, seed in config; t* = (Delta* - Delta) / SE*; p = share of |t*| >= |t|. Controls stay
  attached to their events.
- **Tier 1 (family-wise 5%).** Family P (14 pooled tests): alpha 0.035, Holm within the family.
  Family I (28 single-instrument tests): alpha 0.015, Holm within the family. Bonferroni across the
  two families bounds the Tier 1 family-wise error at 5%.
- **Tier 2 (exploratory).** Benjamini-Yekutieli at false discovery rate 10% over all 42 Tier 2
  tests. Passing results are labelled "exploratory" and stay so.
- **Regime interaction [Q22].** For each pooled test: Delta(200-day up) - Delta(200-day down), where
  the 200-day state at t is up if the previous session's regular-session close is above the simple
  average of the last 200 regular-session closes ending that session, else down. Alpaca's SPY and
  QQQ history starts 2016-01-04, so events before the 201st session have no state and are excluded
  from these 14 tests only (attrition reported). SE and p-value by the same clustering and bootstrap.
- **Max-T.** Only when a report names a "best of the three definitions" for a hypothesis and
  direction: the permutation Max-T p-value from the largest absolute studentized statistic across
  the three definitions, under the date-shuffle null, 10,000 shuffles **[Q30]**. It never promotes a
  Tier 2 result.
- **Earlier tests.** The 480 counted tests of Labs 1 to 4 are not added to Lab 5's correction
  (owner default). They stay in the running ledger (564 after Lab 5). Overlapping ideas are flagged
  as repeats: H4 (Lab 1 Track R break of structure and change of character) and **[Q28]** H6 (Lab 1
  Track R breakout-retest and Lab 1's retest variants). Stricter alternative, **not selected**: add
  Lab 1's 22 Track R tests to family P (denominator 36).

## 9. Power gate (Stage 2, before the freeze; counts and blind variances only)
- **Target effect.** delta = 2 x the measured stress-case round-trip cost. **[Q24]** Measured as 2 x
  the mean, over all SPY and QQQ events counted at Stage 2 under the primary definitions, of the
  event's stress round-trip cost in ATR15 units, 4 cents / (F x ATR15(t) in cents) (section 6 cost
  table). Planning value 0.15 ATR15.
- **Design effect.** DEFF = 1 + (m - 1) x rho, m = average events per trading date (SPY and QQQ on a
  date are one cluster), rho = intraclass correlation of O(60) within dates, both measured on the
  control pool without event labels. Planning value 1.3.
- **sigma [Q23]:** the SD of O(60) over the control pool x sqrt(1 + 1/20) (event minus the mean of
  20 controls). Planning value 1.5 ATR15.
- **Gate.** A Tier 1 test is confirmatory only if N_eff = N / DEFF gives 80% two-sided power to
  detect delta at its per-test level: N >= DEFF x ((z(1 - a/2) + z(0.80)) x sigma / delta)^2, with
  a = 0.035 / 14 (family P) or 0.015 / 28 (family I). **[Q23]** The per-test level uses the Stage 0
  family sizes, not the shrunk ones. Failing tests become estimation-only before the freeze, and the
  Holm denominators shrink to the confirmatory tests left.
- Planning check: pooled about 1,900 events, single-instrument about 2,400.

## 10. Stability and labels
- **Yearly stability [Q25].** Delta is estimated separately for each year 2018 to 2024 with the same
  fixed rules (2016 and 2017 reported descriptively). A year with at least 30 events is eligible. A
  finding needs the same sign as the full-sample Delta in at least ceil(2/3 x eligible years).
  Revision 1's "seven expanding windows" are read as these seven yearly estimates.
- **Labels:** estimation-only (no conclusion); not testable: controls not balanced; supported in the
  development sample (Tier 1 pass, yearly stability, economic gate); exploratory (Tier 2 pass);
  prospectively confirmed (P1); strategy-validated (Lab 6 on P2). An underpowered or
  estimation-only result is never described as "no edge" or "no effect".

## 11. Stage 1 chart review
- **Sample [Q27].** 24 decision times at 15m closes between 10:30 and 14:30 ET, drawn with the
  config seed from 2016 to 2024, in three strata by the vote of the seven definitions at their
  defaults under the default trend reading: **10 bullish** (at least 4 of 7 read bullish), **10
  bearish** (at least 4 of 7 read bearish) and **4 with no majority** (neither bullish nor bearish
  reaches 4 of 7; neutral readings count for neither). At least 2 per year where possible,
  alternating SPY and QQQ. The rule uses only the states at t. The no-majority stratum keeps the
  hard cases in the review (owner review, 2026-12-08).
- **Reporting [Q47].** The 4 no-majority charts are reported separately from the 20 clear ones. The
  pass thresholds are evaluated on the 20 clear charts; the 4 no-majority charts are reported with
  the same metrics beside them, descriptively. A v2 revision set of 12 charts **[Q48]** is drawn the
  same way: 5 bullish, 5 bearish, 2 no-majority.
- **Charts.** Truncated at t: 4h panel (30 bars), 1h panel (60 bars), 15m panel (last three
  sessions), 5m panel (last session). Calendar date hidden; no bar after t exists in the file.
- **Order.** The owner marks blank charts first (major and internal swings, recognition times,
  trend state, protected level, key levels, breaks and their times). Algorithm overlays (all seven
  definitions, swings with c <= t) are drawn only after all 24 are returned.
- **Matching.** A swing matches if same type, extreme within 2 bars of the structure timeframe and
  within 0.25 ATR15. Recorded per definition (at its default) and timeframe: recall, precision, owner
  recognition lag against algorithm lag, move before usable, agreement on trend state, protected
  level and breaks; trend-state agreement is recorded for each of the three readings. Disagreement types: late, missed, extra, wrong rank, wrong trend state, level
  off by more than 0.25 ATR15.
- **Pass thresholds, approved by the owner (2026-12-08):** major-swing recall >= 70% and precision >=
  70%, trend-state agreement >= 75%, protected-level agreement >= 60%. A definition whose median lag
  is more than twice the owner's recognition lag is flagged "late" (no pass mark on lag).

- **Stage 1A build details (Q50 to Q62).** Data: the split check compares raw and split-adjusted
  daily closes (Q50). Detectors: same-confirmation ordering (Q51), S2's zigzag mechanics (Q52), S3
  and S4 windows (Q53), S5 equal to S0 at its default (Q54), S6 legs and window (Q55), e as the
  start of the extreme minute (Q56). State: protected levels and break markers (Q57). Charts,
  selection, form and scoring: Q58 to Q61. Causality test: Q62.

- **Amendment A1 (Q63), approved by the owner and effective 2026-12-08.**
  1. The Stage 1A blind review was not completed as specified: 13 of the 24 charts were annotated
     in a different format (levels, trendlines, trade marks), not on the form.
  2. The 24-chart pass thresholds above (70% recall and precision, 75% trend state, 60% protected
     level) are not applied to the 13 charts and are not changed. They stay on record, unused.
  3. `answer_key.json`, `key_charts.pdf` and `selection_detail.json` stay closed, with their
     SHA-256 on record. Opening them needs a separate approved amendment.
  4. The 13 annotated charts are a qualitative discovery dataset: retrospective, exposed to
     hindsight, not evidence of profitability, never used to tune a parameter.
  5. Detector validation is replaced by the owner's by-eye notes on overlays (no thresholds) and
     by the sequential replay. No later report may call S0 to S6 validated;
     `stage1a_detector_hashes` stay provisional. The ledger records `stage1a_review_status:
     incomplete_superseded`, and `scripts/lab5_chartreview_score.py` refuses to run unless a later
     amendment re-enables it.

- **Owner decisions on proposal Revision 3 (2026-12-08).** Revision 3 is the roadmap, subject to
  these decisions (the Revision 3 text itself is not in this repository):
  1. Replay comes before any new detector development; Stage 1B may continue.
  2. Official replay: 20 episodes of three sessions in four strata (trending, ranging,
     high-volatility, ambiguous), plus two separate practice episodes, excluded from the official
     sample and from all confirmatory research.
  3. 144 inferential tests is a maximum ceiling, not a target; tests are chosen for relevance,
     power and economic significance. The current 84-test list is unchanged until the Stage 2
     freeze.
  4. Which four original hypotheses are removed is decided after the replay and before the Stage 2
     freeze.
  5. Stopping criteria are approved conditionally; raw decision agreement is never the sole
     stopping criterion (rule elicitation, Part 5 of the A1 prompt: agreement against baselines,
     long and short accuracy, enter / wait / skip separately with precision, recall and balanced
     accuracy, and agreement on levels, anchors, entries, stops and targets, on held-out episodes
     only). A component that cannot be reproduced as a whole may still proceed through its own
     pre-registered gate.
  6. The 2025 to 2026 legacy holdout stays locked. It is described as locked and seen once (Lab 2
     Setup A), never as untouched.
  7. Confirmatory family-wise error: 5% combined across two ledgers, proposed 4% intraday (Ledger
     A) and 1% multi-session (Ledger B), subject to a power analysis and owner approval before any
     outcome is examined. Inside Ledger A the pooled / single-instrument Holm split scales
     proportionally (2.8% and 1.2%). The 10% exploratory false-discovery control is separate. A
     sufficiently powered family is not stopped because unrelated families are underpowered.
     Every inferential comparison counts, including replay-derived hypotheses (Q64).
  8. Replay discovery data are excluded from confirmatory research, with the lookback and outcome
     windows that overlap them (5 sessions before and after each drawn episode).
  9. Multi-session research is not restricted to countertrend corrections; replay findings decide
     which families get the swing budget. Positions still open at an episode's or window's end are
     `unresolved`, never wins or losses.
  10. ETF findings are not evidence of futures or options profitability. Futures (NQ / MNQ first)
      stay on the roadmap; data availability is investigated from public documentation, with no
      purchase and no account.
  11. Discretionary practice and journaling are separate from formal paper trading of a frozen
      strategy. Live evaluation of a rules-based strategy needs its paper-trading criteria and the
      pre-registered forward confirmation (the P1 analysis date, section 12), so not before early
      2028.

## 12. Prospective layers
- **P1 analysis date:** the first month-end on or after 2027-12-31 at which each supported test's
  forward events reach the count for 80% power at half its development-sample effect; if not
  reached by 2029-12-31, the test is analysed then and labelled underpowered. Before that date the
  only permitted look is an event count, never outcomes or prices.
- **P2** is Lab 6's strategy-validation holdout, after P1's data cut-off.
- Nothing is scheduled. A monthly hashed snapshot needs a scheduled task and the owner's approval
  in January 2027.

## 13. Costs and futures
- ETFs: 1 cent per real share per side (base) and 2 cents (stress; sets delta and the economic
  gate), Lab 4's per-real-share basis.
- Futures: cost per side = commission + slippage ticks x tick value; slippage 1 tick (base) and 2
  (stress). **Commission is blank (`null`) until the owner supplies a broker fee schedule.** Contract
  specifications must be checked against exchange sheets before use (MNQ first). No futures test.
- Options are not modelled.

## 14. Open questions for the owner (defaults apply unless changed)
| # | Gap in the proposal | Proposed default |
| --- | --- | --- |
| Q1 | S1, S3, S4, S6 not defined in Revision 2 | **Resolved by the owner (2026-12-08):** Revision 1's seven definitions, section 4 |
| Q2 | Grid points against "at most three definitions" | **Resolved by the owner (2026-12-08):** Stage 1A compares the seven defaults only; grid values only in a v2 revision |
| Q3 | Robustness definitions global or per hypothesis | Per hypothesis, chosen at G1 with the primary and the trend reading |
| Q4 | S2 reversal measured on closes or extremes; ATR unit | **Revised by owner review (2026-12-08).** Old default: bar low (high) of the structure timeframe against ATR15 at that bar's close. New default: bar low (high) of the structure timeframe against ATR_tf, the Wilder ATR(14) of the bars the definition runs on (ATR1h for 1h, ATR15 for 15m, ATR5 for 5m), at that bar's close |
| Q5 | Extreme time e and lag units | **Revised by owner review (2026-12-08).** Old default: e = close of the extreme bar; lag in elapsed regular-session minutes. New default: e = the timestamp of the 1-minute bar that contains the swing's extreme price, inside the extreme bar, ties to the first minute; lag = c minus e in elapsed regular-session minutes; the bar-close-based lag is a secondary column |
| Q6 | "Strictly inside the current major leg"; role of 4h | Time after the leg's start and price strictly between the last major low and high; 4h is chart context only |
| Q7 | Equal highs or lows; too few swings | Neutral |
| Q8 | Which low "started the leg" | Last known major low with extreme before the BOS bar; kept until the next BOS or a CHoCH |
| Q9 | Touch approach side and touch-versus-break | Previous close on the acting side; a bar that breaks is a break, not a touch |
| Q10 | Repeat touches | First qualifying touch per level only; a level lives until broken |
| Q11 | "Significant swing level" (H2, H6) | A major (1h) swing under the definition in use |
| Q12 | H1-UP and H4-BOSU share events | Allowed and disclosed; separate tests |
| Q13 | H4 near-miss "same level" | Same level kind and state at t', unbroken; closes in [L, L + 0.15) excluded; literal same-level subset descriptive |
| Q14 | H6 level-free pullback construction | Section 7 table: within 24 bars of a new 24-bar extreme, depth within 0.25 ATR15, low more than 0.5 ATR15 from any known level. **Recorded by owner review (2026-12-08), default unchanged:** the control is not required to follow a break; it answers whether touching the broken level matters compared with an ordinary pullback of the same depth (plan disclosure D6) |
| Q15 | H8 leg start and repeat events | Leg from the protected (or last major) low to the running extreme; one event per extreme |
| Q16 | Session cut-off and secondary horizons | Window must end by the close (early closes included); each horizon uses its own window |
| Q17 | One-event-in-flight scope; controls | Per test key, instrument and definition; controls not thinned; event bars excluded from their own pool |
| Q18 | ATR percentile, gap state | Rank among the last 20 sessions' 15m ATR15 values; gap vs 0.5 x ATRd(14) known at the previous close |
| Q19 | Events with no control in their cell | Dropped and counted in attrition |
| Q20 | SMD on categorical covariates | Per level indicator (exact matching makes them zero) |
| Q21 | Bootstrap details | Week blocks, both instruments together, studentized, controls stay attached |
| Q22 | 200-day trend definition and warm-up | Previous close above its 200-session SMA of regular-session closes; events before the 201st session excluded from regime tests only |
| Q23 | sigma for the power gate; per-test level after shrinking | Control-pool SD x sqrt(1 + 1/20); Stage 0 family sizes |
| Q24 | How delta is measured | 2 x the mean stress round-trip cost in ATR15 units, 4 cents / (F x ATR15(t) in cents), over Stage 2 SPY and QQQ events (primary definitions). Units written out with the revised Q26; value unchanged |
| Q25 | Years and "enough events" for stability | 2018 to 2024, at least 30 events per year, ceil(2/3) rule |
| Q26 | Economic value cost per event | **Revised by owner review (2026-12-08): units stated explicitly.** Old default: 2c / (F x ATR15(t)) per event; gate at the stress cost. New default: cost per side 1 cent (base) or 2 cents (stress) per real share; round trip 2 x 1 = 2 cents (base) and 2 x 2 = 4 cents (stress) per real share; one event's cost in ATR15 = round-trip cents / (F x ATR15(t) in cents), F the split factor at the trade time; V subtracts the round-trip cost once, and the 2x check subtracts twice the base round trip (= the stress round trip), which must stay positive; delta (Q24) = 2 x the mean stress round-trip cost in ATR15. Example: ATR15 = 0.60, F = 1: stress 0.0667, base 0.0333 ATR15 |
| Q27 | Trend state for drawing chart times | **Revised by owner review (2026-12-08).** Old default: 12 bullish and 12 bearish by the majority (4 of 7) of the default definitions; no majority, redraw. New default: 10 bullish, 10 bearish (4 of 7 majority) and 4 with no majority (neither side reaches 4 of 7); fixed seed, at least 2 per year where possible, 10:30 to 14:30 ET, alternating SPY and QQQ, date hidden, truncated at t, as before |
| Q28 | Which tests are repeats of earlier labs | H4 (proposal) and H6 (Lab 1 breakout-retest and retests) |
| Q29 | Warm-up and missing covariates | Section 2 warm-up; missing exact covariate drops the event from that test, counted |
| Q30 | Max-T resamples | 10,000 date shuffles, seed in config |
| Q31 | Price adjustment | **Revised by owner review (2026-12-08).** Old default: `all` (splits and dividends), as Labs 2 to 4. New default: `split` only (levels at traded prices; outcomes are price moves; split check kept; never mixed with Labs 2 to 4 caches) |
| Q32 | ATR across sessions | Continuous Wilder ATR over 15m bars, as Labs 2 to 4 |
| Q33 | Delay-curve scale and window | ATR15(t), same horizon, shifted window must end by the close |
| Q34 | Pooled clusters | SPY and QQQ on the same date form one cluster (stated in the proposal; recorded for the code) |
| Q35 | Permutation-null details and count | Shuffle dates within year x weekday, keep time, redraw controls; 1,000 shuffles |
| Q36 | S3: how prominence is measured causally; ATR unit | **Revised by owner review (2026-12-08).** Old default: pivot price minus the extreme opposite point (lowest low for a high) among the W bars before the pivot and the bars from the pivot up to its confirmation, in ATR15 at c; base pivots N = 3 fractals. New default: the same measure in ATR_tf at c, the ATR(14) of the bars the definition runs on (ATR1h for major swings on 1h bars, ATR15 for internal swings on 15m bars) |
| Q37 | S4: confirmation rule | N = 3 fractal confirmation plus the lookback rank (highest of the L bars ending at the pivot bar), so nothing is used before c |
| Q38 | S6: base swings | N = 3 fractal swings on 15m bars |
| Q39 | Major and internal for non-nested definitions (S0 to S4) | Major = the definition on 1h bars; internal = on 15m bars inside the current major leg |
| Q40 | S6 details: units, window, quartile | Size = leg price range in ATR_tf at c of the base bars (ATR15 for the 15m base; wording aligned with the revised Q4 and Q36, value unchanged); duration = elapsed trading minutes from extreme to extreme; window = base legs whose c falls in the previous 60 sessions; "top quartile" = at or above the 75th percentile (quartile 4), quartile 3 = at or above the 50th; major legs need at least 20 legs in the window, otherwise no major swing is formed (warm-up) |
| Q41 | S5: pivot rule on each timeframe; pairs other than 1h/15m | N = 3 fractals on both timeframes; 4h/1h and 15m/5m used only in a v2 revision; the event rules keep the decision time at 15m closes whatever the pair |
| Q42 | Trend readings: which one the tests use; exact rules for "last three" and "dominant leg" | All three scored in the chart review; the owner picks one per hypothesis at G1 (default: last two pivots); rules in section 4 |
| Q43 | S1: same fractal rule as S0, ties | Identical to S0 except N; ties go to the first bar |
| Q44 | How a v2 grid value is chosen | By the owner from the chart-review disagreement types, never from outcomes; logged and checked on 12 new charts |
| Q45 | ATR on 1h, 4h and 5m bars (new with the revised Q4 and Q36) | Wilder ATR(14) on the session-anchored bars of that timeframe, continuous across sessions (true range uses the previous bar's close across the overnight gap, as ATR15); the shorter last 4h bar and early-close bars enter as they are; no swing on a timeframe before its ATR has 14 bars |
| Q46 | Units of move before usable, the dominant-leg trend reading and chart-review matching (new with the revised Q4 and Q36) | Stay in ATR15 (they are measurements, not definition thresholds); move before usable also gets an ATR_tf column |
| Q47 | Which charts the pass thresholds use, once a no-majority stratum exists (new with the revised Q27) | The 20 clear charts; the 4 no-majority charts are reported separately with the same metrics, descriptively |
| Q48 | Strata of a v2 revision set of 12 charts (new with the revised Q27) | 5 bullish, 5 bearish, 2 no-majority, same drawing rule |
| Q49 | Which time the chart-review matching and price rules use once e is a minute (new with the revised Q5) | The extreme bar (bar-level ties to the first bar); the minute is used only to time the extreme for the lag |
| Q50 | Split check tolerance (Stage 1A) | A session whose raw over split-adjusted daily close differs from 1 by more than 0.001 is reported as a split; none is expected |
| Q51 | Order of swings confirmed at the same bar close (Stage 1A) | Earlier extreme first; if the same bar is both a high and a low pivot, the high first |
| Q52 | S2 zigzag mechanics (Stage 1A) | Tracking starts at the first bar with its ATR; the bar that sets a running extreme cannot confirm it (the order of a bar's high and low is unknown); before the first swing both extremes are tracked and, if both reverse on one bar, the older extreme is confirmed first; after a swing, the new running extreme is taken from the bars after the confirmed extreme through the confirming bar; equal prices keep the first bar |
| Q53 | S3 and S4 windows (Stage 1A) | Both need a full window (S3: W bars before the pivot; S4: the L - 1 bars before it); S4's pivot must be strictly above (below) those bars |
| Q54 | S5 at its default is the same computation as S0 (Stage 1A finding) | Both stay, as the rules define them, and each counts as one of the 7 votes. Reported. S3 at its default (k = 1, W = 20) also keeps nearly every S0 pivot, so three of the seven votes nearly always agree |
| Q55 | S6 legs and window (Stage 1A) | Legs are read from the alternated base sequence as known at each c; the window holds the legs confirmed earlier within the 60 sessions ending with c's session; the threshold is the linear-interpolation percentile (75th for quartile 4); major swings are alternated like any other; internal swings are the non-major base swings |
| Q56 | Which instant of the extreme minute e is (Stage 1A) | The minute's start time (Alpaca's bar timestamp) |
| Q57 | Protected levels and break markers in the code (Stage 1A) | Walked over 15m closes with the major swings known at each close; a major level breaks once, in any state (a break in a neutral state uses the level up); BOS only in the matching state; on a BOS the protected level is the last known opposite major swing whose extreme is before the BOS bar; it is cleared when broken (CHoCH) or when the state changes away from the one it was set in |
| Q58 | Chart content (Stage 1A) | Four panels: 4h (30 bars), 1h (60 bars), 15m (the session of t and the two before), 5m (the session of t); only completed bars (a forming 1h or 4h bar is not drawn); prices as traded on a price grid; symbol and dates not shown; the prior session's regular-session high and low (PDH, PDL) on every panel; bar numbers 0 = last closed bar, labelled every 5 bars |
| Q59 | Chart selection procedure (Stage 1A) | Candidates are 15m closes from 10:30 to 14:30 ET with 30 closed 4h bars, 60 closed 1h bars and ATR15; the stratum is the 4-of-7 vote of the default trend reading at t; 24 slots alternate SPY and QQQ; years = each year twice plus 6 extra years drawn without replacement, shuffled; strata 10 / 10 / 4 shuffled; one uniform draw per slot from its (symbol, year, stratum) cell, one chart per session per symbol; an empty cell falls back to the same symbol and stratum in any year (logged). All draws from one generator with the config seed |
| Q60 | Form fields beyond the Stage 1A prompt's list (Stage 1A) | Optional recognition bar per swing (`H-12@-9`), which the rules' recognition-lag comparison needs; optional latest break (`BOS up 15m-3`), which the rules' break agreement needs. 1h-panel swings are scored against the major swings, 15m-panel swings against the definition's 15m swings |
| Q61 | Scoring details (Stage 1A) | A mark matches a swing of the same type whose extreme minute lies in a panel bar within 2 bars of the marked bar, with price within 0.25 ATR15(t) of the marked bar's high (low); one-to-one, closest first; windows = swings whose extreme lies on the displayed panel; trend agreement on the default reading (the other two readings reported); protected agreement = both none, or same type and matching; owner lag = regular-session minutes from the marked bar's extreme minute to the close of the recognition bar; late flag on the 1h swings that have a recognition mark; break agreement descriptive |
| Q62 | Causality test design (Stage 1A) | Cut the 1-minute data at t (minutes closed by t), rebuild every bar and ATR, rerun the detector; the raw swings, the alternated lists and the trend and protected state at t must equal the full-data results with c <= t; t = 200 random 15m closes per symbol, seed in config |
| Q63 | Amendment A1: the Stage 1A blind review was not completed as specified (owner, 2026-12-08) | Pass thresholds kept on record, unused; sealed files stay closed; the 13 annotated charts are qualitative discovery only; S0 to S6 never called validated; detector hashes provisional; the chart-review scorer refuses to run |
| Q64 | How replay-derived hypotheses fit the inferential budget (new with Revision 3) | Every replay-derived hypothesis is an inferential test inside the 144 ceiling and inside its own ledger's Holm family (A or B); its slot is listed before the Stage 2 freeze. Revision 3 allows four but reserves budget for one: the default is that up to four may be listed, each displacing one slot from the ceiling, so the ceiling is never exceeded; a fifth needs a new plan |
| Q65 | Multi-session first-passage window (Stage 1B, Revision 3) | Up to 5 sessions counting the entry session; ends at the 5th session's last regular minute; a position still open then is `unresolved` |
| Q66 | Gap and entry-bar handling in outcome functions (Stage 1B, Revision 3) | Entry at a 1-minute open; the entry bar's range counts for stop and target; any later bar (including a new session's first bar) that opens beyond a level fills at its open; both touched in one bar: stop first, flagged ambiguous |
| Q67 | Replay history and early starts (replay protocol) | 31 history sessions before each episode (enough for 60 4h, 150 1h, 300 15m, 400 5m bars); a start needs 31 earlier sessions in the cache; the volatility percentile uses up to 250 trailing values, at least 20 |
| Q68 | Window of the replay strata (replay protocol) | Efficiency ratio and 20-session change both over the 20 daily changes ending at the close before the start (21 closes); daily bars from regular-session minutes; Wilder ATR(14) |
| Q69 | Are the history sessions shown before an episode reserved for discovery (replay protocol) | No: the reservation is each episode plus 5 sessions either side, as the owner specified; the history is seen only as completed bars. The fraction if history were reserved too is reported for the owner's decision |
| Q70 | Practice episodes and the held-out split (replay protocol) | Practice episodes from any stratum, drawn last from their own seed stream; the 20 official episodes are split by a fourth stream into fitting and held-out halves, 3 / 2 alternately within each stratum, recorded by id before any rule is fitted |
| Q71 | Where an advance halts on a stop or target fill (replay tool) | The fill is simulated at its 1-minute bar; the clock stops at the close of the 5m bar holding it, so the panels still show completed 5m bars only |
| Q72 | Exit ordered at the episode's last checkpoint (replay tool) | It cannot fill inside the episode (no later 1-minute open): the position is recorded `unresolved` with `exit_order_unfilled`; an exit at an earlier session's last bar fills at the next session's first open, gap-aware |
| Q73 | Volume and the scale factor in the replay (replay tool) | Volume is not shown or stored (it could identify the instrument and era); the scale factor is stored in each episode file for the analysis but never displayed |
| Q74 | Simple direction baseline for rule elicitation (Part 5) | At each checkpoint, enter in the direction of the 1h close change over the last 3 completed 1h bars when it is non-zero, else wait. Scored at the enter / wait / skip level. Alongside majority class (from the fitting half), always wait and always skip. Part 5 refuses to run until the ledger's replay entry has official_replay_completed true |
| Q75 | Ids and fields of the delivered official episodes (official build) | Neutral ids E01..E20 assigned by a permutation from seed stream 4; the E-to-manifest map is SEALED in results/lab5_replay_official_map.json. The scale factor and price note are removed from the delivered files (the scale reveals the real price level, so the instrument and era); they stay in data/replay/ and the sealed manifest. This deviates from protocol section 6, which lists the scale factor in the episode file |
| Q76 | Early-close sessions in the official episodes (official build) | Kept as they are: the session open and close minutes are needed for the checkpoints and the session-close halt. A shortened session is a weak date clue; it is reported, not hidden |
| Q77 | Split build without network (official build) | dist_split/replay.html holds code only; it reads episodes_official.json through a file picker (no fetch, CSP connect-src 'none'), checks its SHA-256 against the value built into the page, then starts the same UI. The UI and engine code are byte-identical to the approved page; the build only relabels official episodes ("Episode" in place of "Practice") and, for the split build, wraps the UI in a start function |
| Q78 | Practice logs in the agreement analysis (official build) | Practice P1 and P2 stay in the official build as warm-ups labelled Practice; a log of kind practice is excluded from the agreement analysis and listed as excluded. An E-id log is mapped to its manifest id through the sealed map before the held-out split is applied |
| Q79 | Which replay logs the behavioural analysis uses before rules are frozen (official replay) | The comprehensive behavioural analysis that informs rule development uses the 10 fitting-half episodes only. Candidate rules and the agreement script's inputs are frozen and hashed before the held-out half is read. The 10 held-out logs are then used once, for the pre-registered agreement evaluation. A descriptive summary of all 20 may follow, and cannot change the frozen rules. The owner is not told which episodes are held out |
| Q80 | Receiving official logs (official replay) | Each submitted log must pass the hash chain and an exact re-run through the approved engine. A later log for the same episode must contain every stored record unchanged, in order, or it is refused. Replies to a submission report integrity, completeness and progress only: no fills, prices, outcomes, totals or suggestions until all 20 episodes are complete |
| Q81 | Rule elicitation and the held-out evaluation (owner, 2026-12-08) | (1) Behaviour is discovered and candidate rules developed from the 10 fitting episodes only. (2) All candidate rules, definitions, parameters and the agreement criteria are frozen and hashed before any held-out log is read. (3) The frozen rules are evaluated on the 10 held-out episodes once. (4) If agreement is insufficient, the reasons are documented; rules are not modified and retested on the same held-out episodes. (5) If the fitting episodes do not represent the owner's style well enough, new independent discovery episodes are proposed (a new draw, with its own exclusion); held-out episodes are never used for development. (6) Behavioural agreement is reported separately from profitability: reproducing the owner's decisions is not evidence of an edge. (7) Trade and no-trade decisions are both evaluated: direction, market context, key levels, trendlines, entry timing, stops, targets, holding periods and trade management. (8) Uncertainty and sample-size limits are reported with every figure (10 episodes per half). No research or strategy development starts until all 20 episodes are complete and the owner approves it separately |
| Q82 | At-price entries and play to end (owner request, 2026-12-09; replay tool) | The owner asked that, once an entry area, stop and target are set, the episode plays to its end without manual advancing. Added to the engine: (a) an at-price entry, a buy or sell limit or stop at the owner's price (its type follows the side of the price against the last visible close), waiting in the queue until a 1-minute bar trades through it; a bar opening beyond the price fills at its open and then counts as for a market fill; a fill inside the bar is at the price, and on that bar the stop counts and the target does not (conservative); the stop and target must sit on their own side of the entry price; (b) `cancel`, which removes an unfilled entry order with a reason; (c) `autoplay` (Play to end), which reveals the rest of the episode; every checkpoint reached is recorded as `auto_checkpoint`, not as an owner decision, and the position is managed only by its stop and target. An order never reached is recorded at the end as `entry_order_unfilled`. Market orders, their records and every earlier log are unchanged (the stored logs replay to their exact head). The UI also refuses a market ticket whose stop or target is on the wrong side of the current price (defect D4). This deviates from protocol section 7 (market orders only; a decision at every checkpoint); the frozen protocol file is not edited. Analysis consequence: after Play to end there are no checkpoint-by-checkpoint holding or management decisions; `auto_checkpoint` records are not owner decisions and are reported apart |

## 16. Amendment A2 (owner directive, 2026-12-09)
Supersedes section 5's test list, section 8's Tier 1 budget and every conflicting addendum text. The
84-test list stays on record as retired or merged (lab5/allocation.py `RETIRED`). Values: config `a2:`.

**16.1 Research focus.** H1 significant levels (family A: 1h and 4h swing levels, merged into zones;
family B: previous-day and previous-week highs and lows), H2 context as a conditioning variable,
H3 structural transitions and entry timing. EMA is supporting, at most 3 base tests; trendlines
deferred.

**16.2 Allocation and budget.** Ledger A (intraday, 60-minute outcome) 10 base tests, 42 inferential
tests; Ledger B (multi-session, 5-session first passage) 8 base tests, 35; total 77 of the 144
ceiling. Support and resistance are pooled, direction-normalised, in one test per level family (the
power gate showed separate tests could not reach their event requirement); the split is descriptive. Each ledger 2.5% family-wise error, split P 1.75% / I 0.75%, Holm within family; Tier 2
(robustness and regime) Benjamini-Yekutieli at 10%. The table is generated by lab5/allocation.py. One
reserved base test per ledger for a replay-derived hypothesis. No slot moves between ledgers.

**16.3 Detectors.** S0 to S6 are not validated. Slots fixed without outcomes: primary S2 (ATR zigzag,
significance in ATR units), robust1 S0, robust2 S1. Status per component is recorded separately:
implemented and causal; frozen (hashed); behavioural agreement; statistical value (only from the
outcome run).

**16.4 Level events.** A live swing level is a major (1h) or context (4h) swing of the primary
definition confirmed within 20 sessions and at least 8 15m bars before t; swings within 0.25 ATR15
merge into a zone (mean price, touch count). Reference levels: previous regular-session day and week
high and low. Event: the first 15m close whose bar comes within 0.25 ATR15 of the level from the
acting side, with the previous close beyond it (support from above, d = +1; resistance from below,
d = -1). Controls: placebo levels 0.75 ATR15 away and 0.25 ATR15 clear of any live level, touched
the same way. A bar that opens beyond the level (gap through) is not a touch: flagged, excluded from
primary tests, counted. Matching: exact cells on instrument, 30-minute time-of-day bucket, 2-year band
(year balance checked by SMD), 1h state, gap state and 20-point ATR percentile bin, 20 controls per event with replacement
(lab5/matching.py); unmatched events are counted, not tested; balance is reported by SMD.

**16.5 Outcomes.** Ledger A: O(60) as section 6. Ledger B: entry at the next 1m open; invalidation
0.25 ATR15 beyond the level; target the nearest opposing live level at least 1R away (1R if none,
flagged; the 1:1 floor is a provisional risk constraint); first passage over 5 sessions counting the
entry session (Q65): gaps fill at the open, a 1m bar touching both is a stop and flagged ambiguous
(excluded from the primary analysis, counted); a touch bar closing beyond the level (on the far side)
gives no Ledger B entry (counted), so risk is at least the 0.25 ATR15 buffer; an open position at the end is right-censored, marked
at the last close and flagged. 1 and 3 sessions are descriptive. MFE, MAE, delay, target room and
frequency are descriptive. Costs: section 6, once.

**16.6 Context (H2).** 1h and 4h structure state (bullish, bearish, neutral = consolidation),
with-trend / counter-trend relative to d, developing reversal (a 1h CHoCH within 4 1h bars),
external level (the current major leg's extreme) vs internal, EMA state. Context conditions the
level tests; the only confirmatory context tests are A08 and B07.

**16.7 Transitions and timing (H3).** Transition feature: a 15m internal break (first close beyond the
last S0 15m swing high or low, in direction d) within 4 15m bars after the touch; the model decision
time t1 is the close of the 4th bar (S2's 15m swings are too sparse: 3% of touches). Models M0 level only, M1 + transition, M2 + EMA, M3 both: ridge, penalty
chosen by inner CV inside each training fold; expanding chronological walk-forward, test years 2019
to 2024, 5 sessions purged; policy: trade when the predicted gross outcome exceeds the stress round
trip, chosen inside the training fold. Confirmatory: M1-M0 (A09, B08), M2-M0 (A10, Q9). M3 and
aggressive-vs-confirmed entry comparisons are descriptive. Leave-one-year-out is descriptive only.
Test: one permutation test (labels shuffled within day blocks and structure strata, refit each
time); interval from a session-cluster bootstrap.

**16.8 EMA.** Periods 5, 9, 20 on closed 4h, 1h, 15m bars. Loose (primary, asymmetric): bullish 5
above both 9 and 20; bearish 20 above both 5 and 9. Strict 5 > 9 > 20 and 20 > 9 > 5 (budgeted
comparison through Tier 2 only where a test has one; otherwise descriptive). k = 2 primary, 3
comparison. Constants: warm-up 100 bars, slope lookback 5, crossing window 20 with at least 3
crossings, compression and flat-slope thresholds at the trailing 250-session 25th percentile,
established 10 bars (descriptive only), transition window 5 bars, hysteresis 2 bars. Precedence:
warm-up, consolidation, initial transition, weakening, established, confirmed alignment,
unclassified. Four timestamps: raw crossover, initial transition, confirmed alignment, established.
Q4: risk difference, margin 0.05, window 4 completed 1h bars (crossing sessions; overnight is not a
bar). Q5: AUC change, margin 0.03 (classification convention, not profitability); unresolved kept
and reported; ambiguous excluded from the primary run. Missing session: warm-up restarts. Invalid
bar (under 50% of its minutes): no update, next 20 bars out of primary tests; partial bars flagged.
Percentile history unavailable: state unavailable, never shortened or backfilled. Implementation
conventions: lab5/ema/spec.py.

**16.9 Verdicts (first match wins).** Failed gate; meaningful harm (interval upper end <= -M);
supported (positive pass, lower end >= +M); detectable below margin (positive pass, lower end < +M);
negligible (interval inside (-M, +M)); inconclusive (anything else; a negative pass above -M is
flagged reverse-sign). Margins: Delta tests, 2 x the mean stress round trip (section 9 delta); model
tests, one stress round trip per event; Q4 0.05; Q5 0.03 AUC. Bullish and bearish always reported
separately.

**16.10 Before any outcome.** Synthetic null checks of the bootstrap and permutation (size within 2
Monte Carlo SE of 0.05), event counts and power per test, and the frozen spec (results/
lab5_stage2_spec.json) with its hash. The outcome guard stays closed until the owner approves the
pre-outcome gate.

**16.11 Run conventions (fixed before the lock opened, 2026-12-09).** Confirmatory: the 6 tests that
passed the gate; Holm within each ledger's pooled family over its 3 confirmatory tests at 1.75%;
verdict intervals at 1.75% / 3 (the Bonferroni bound); every other figure is an estimate with a 95%
interval. Bootstrap blocks: 1 calendar week for Ledger A and Q4, 2 calendar weeks for Ledger B (a
5-session window can cross a week boundary); SPY and QQQ events of the same week share a block.
Ledger B reprices risk, R and costs from the actual fill (first 1m open after the decision); a fill
already beyond the stop or target is not taken (counted). Q4 controls: non-transition 15m closes
matched on instrument, time-of-day bucket, 2-year band and ATR bin, each evaluated in its event's
direction. Models (estimation only): Ledger A from t1 within the session; Ledger B from t1 with the
event's stop and target. Runner: scripts/lab5_a2_run.py, lab5/analysis_a2.py, hashed into the
guard spec.

## 15. Revision history
| Version | Date | Change | Outcomes seen? |
| --- | --- | --- | --- |
| v1.0 | 2026-12-08 | First draft from Revision 2, with Q1 to Q35 | No. No Lab 5 data loaded, no detector, no chart, no statistic |
| v1.0, Stage 0 revision 1 | 2026-12-08 | Owner: section 4 replaced with Revision 1's seven definitions (S1, S3, S4, S6 replace the draft's proposals; S2's grid becomes k = 1, 2, 3; S5's draft 15m-break confirmation removed, S5 is now plain nested pivots; S0 unchanged except wording); three trend readings added; Stage 1A at defaults only (Q1, Q2 resolved); new gaps Q36 to Q44. Still awaiting approval | No. Nothing run |
| v1.0, Stage 0 revision 2 | 2026-12-08 | Owner approved rules v1.0, the plan, the pass thresholds and every Q default except five, revised: Q31 adjustment `split` only; Q4 and Q36 definition thresholds in the ATR of the definition's own bars; Q27 chart strata 10 / 10 / 4 no-majority; Q5 extreme time = the minute of the extreme; Q26 cost formulas with units. Q14 recorded (unchanged). New gaps Q45 to Q49 | No. Nothing run |
| v1.0, Stage 1A go-ahead | 2026-12-08 | Owner approved rules v1.0, the plan, the pass thresholds and Q45 to Q49 as proposed, and gave the Stage 1A go-ahead. No rule changed | No. Nothing run |
| v1.0, Stage 1A build | 2026-12-08 | Gaps found while building Stage 1A, with defaults: Q50 to Q62 (no earlier rule changed). Detectors run at their defaults; no outcome computed | No. Only detector output and lags |
| v1.0, Amendment A1 | 2026-12-08 | Owner: Amendment A1 (Q63) and the Revision 3 decisions recorded (section 11); Q64 added. No earlier rule text changed; the pass thresholds stay on record, unused | No. No outcome computed; sealed files not opened |
| v1.0, Stage 1B continuation | 2026-12-08 | Q65 and Q66 (multi-session outcome mechanics) and the replay-exclusion buffer added; ledger allocations recorded as proposed. Functions tested on synthetic data only | No. Outcome functions refuse real data before the freeze |
| v1.0, replay protocol | 2026-12-08 | docs/lab5_replay_protocol.md frozen and hashed (results/lab5_replay_protocol.sha256); config `replay:` block; Q67 to Q70 | No. Protocol written before the sampler ran |
| v1.0, replay tool R1 | 2026-12-08 | Q71 to Q73 (replay tool mechanics) | No. Practice episodes only in the tool |
| v1.0, Part 5 agreement | 2026-12-08 | Q74 (baselines, run gate) | No. Tested on synthetic logs only |
| v1.0, official build | 2026-12-08 | Q75 to Q78 (delivered official replay; interface approved by the owner) | No. Official episodes delivered; replay not started |
| v1.0, official replay | 2026-12-08 | G-R2 passed; owner approval to begin; Q79, Q80 | No. Log receipt and checks only |
| v1.0, D1 fix | 2026-12-08 | Q81 (rule-elicitation requirements); D1 fix approved: Start fresh disabled for official episodes with saved progress | No. Tool fix only (UI), engine, episodes, order and split unchanged |
| v1.0, play to end | 2026-12-09 | Q82 (owner request): at-price entries, cancel, play to end; D4 side checks in the UI | No. Engine and UI changed; episodes, order and split unchanged; stored logs replay exactly |
| v1.0, Amendment A2 | 2026-12-09 | Section 16 (owner directive): allocation 101 tests, ledgers 2.5% / 2.5%, H1 to H3 focus, detector slots, EMA spec; H1 to H8 test list retired or merged; cost wording (section 6) clarified, no formula changed | No. No outcome computed |
