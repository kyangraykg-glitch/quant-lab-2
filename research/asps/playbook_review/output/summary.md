# ASPS playbook visual review: summary

**Data:** development data only, SPY, QQQ and IWM 2016–2021 (IWM downloaded for this review). Allocation committed first in 662f77c. Validation symbols and periods are sealed; 2025–2026 is untouched.

**What this is not:** there is no strategy, no thresholds were optimized, and there are no entries, stops, targets, R or P&L. "After" columns are price excursions in ATR, not trade results. Full tables are in `summary_tables.md`, the definitions in `data_dictionary.md`, and the rows in `interactions.csv` (`chart_no` links them to the charts).

## 1. Interactions and labels

There are 14,635 interactions with significant areas (strength ≥ 2), each entered after a close ≥ 0.5 ATR away.

| | n | Rejected | Accepted through | Chop |
|---|---|---|---|---|
| Long | 7,232 | 37% | 56% | 6% |
| Short | 7,403 | 32% | 65% | 4% |
| All | 14,635 | 34.5% | 60.4% | 5.1% |

Label shares are stable by symbol (rejected 33–35%) and by year (31–41%).

- **60% of the zones are single-price lines.** A zone holding one reference has zero width, so "inside the area" rarely lasts a bar. The median `bars_closing_inside` is 0 for every label.
- **"Accepted" therefore often means two closes beyond a line.** Zones with width have a slightly higher rejection share (38.6% vs 31.8%).

## 2. What separates rejected from accepted (AUC: 0.5 = no separation)

Measured at the entry bar's close (decision time):

| Feature | Rejected / accepted median | AUC | Reading |
|---|---|---|---|
| Entry-bar close location | 0.52 / 0.18 | **0.76** | Rejected share rises from 16% (close in the adverse quarter of the bar) to 71% (favourable quarter) |
| Approach speed (ATR per bar) | 0.13 / 0.29 | 0.36 (fast → accepted) | Rejected share falls from 49% (slowest quartile) to 22% (fastest) |
| 5m EMA aligned with the side | – | – | Rejected 51% vs 30% against |
| 15m EMA aligned with the side | – | – | Rejected 42% vs 31% against |
| Distance to the protected 1H swing | 3.7 / 2.6 ATR | 0.57 | Weak |

These do **not** separate (AUC 0.49–0.55, or shares within ±3 points):
- area strength, area age, prior touches, bars since away;
- 4H/1H structure with or against the side;
- router context (rejected 34–35% in trend, range and transition alike);
- area source mix (small cells aside).

Phase measures are known only after the interaction and are partly part of the label definition, so they are not decision features:
- **depth beyond the far edge:** rejected median 0.10 ATR, accepted 0.76 ATR (AUC 0.16);
- **phase length:** AUC 0.15.

## 3. Candidate trigger points

Excursions are measured from each trigger price. The "all" rows are the decision-relevant ones, because the label is unknown at the trigger.

| Trigger (all interactions) | Fires | Median delay from touch | Distance to extreme (natural invalidation) | P(−1 ATR before +1 ATR) | P(extreme broken before +1 ATR) | MFE / MAE, same session | MFE / MAE, 2 sessions |
|---|---|---|---|---|---|---|---|
| T0 touch close | 100% | 0 | 0.31 ATR | 0.51 | 0.73 | 1.27 / 1.32 | 2.82 / 2.83 |
| T1 close beyond the prior bar | 50% | 30 min | 1.41 ATR | 0.50 | 0.41 | 1.23 / 1.24 | 2.93 / 2.80 |
| T2 5m structure shift | 46% | 60 min | 1.76 ATR | 0.51 | 0.40 | 1.14 / 1.24 | 2.84 / 2.79 |
| T3 15m structure shift | 36% | 165 min | 2.70 ATR | 0.47 | 0.30 | 1.34 / 1.22 | 2.88 / 2.80 |

The trigger shapes differ. The excursion asymmetry from them barely does.

- **Earlier triggers sit closer to the extreme but break it more often.** T0 is 0.31 ATR from the extreme and goes beyond it before +1 ATR 73% of the time; T3 is 2.70 ATR from it and does so 30% of the time.
- **The premature rate is about 50% for T0, T1 and T2, and 47% for T3.** That is about what a coin flip gives.
- **Later triggers mostly filter out accepted interactions.** T3 fires on 7% of eventual acceptances and 78% of eventual rejections. Yet its premature rate among *rejected* interactions is still 46%.
- **The label separators don't change excursions.** Close location, approach speed and EMA alignment move the rejected share by 20–55 points, but leave T0/T1/T3 P(adverse first) at 0.45–0.54 across every bin (table `label_separators_vs_excursions`). The label mostly records the next few bars. It does not predict a ±1 ATR excursion race from a decision-time price.

## 4. Natural invalidation, TP1 and runner (T1 and T3, all interactions; p25/p50/p75 in ATR)

| Measure | T1 | T3 |
|---|---|---|
| Trigger to interaction extreme (natural invalidation) | 1.03 / 1.41 / 1.94 | 1.76 / 2.70 / 3.94 |
| Nearest confirmed 15m swing behind the trigger | 0.02 / 0.07 / 0.21 | 0.02 / 0.07 / 0.24 |
| Next opposing significant area (TP1 candidate) | 0.54 / 1.29 / 2.79 | 0.54 / 1.29 / 2.70 |
| Same-session MFE | 0.55 / 1.23 / 2.37 | 0.60 / 1.34 / 2.52 |
| MFE before the extreme is broken | 0.44 / 1.43 / 4.02 | 0.69 / 2.12 / 4.64 |
| 2-session MFE (runner scale) | 1.22 / 2.93 / 5.11 | 1.33 / 2.88 / 5.30 |

- **The nearest 15m swing is not the invalidation.** It is usually a minor swing just under the trigger, at a median 0.07 ATR. The structural invalidation is the interaction extreme, 1.4 ATR (T1) to 2.7 ATR (T3) away.
- **The next opposing area is about as far as the invalidation.** At a median 1.29 ATR, TP1 at that area is roughly 0.9R from T1 and 0.5R from T3, before costs.
- **The runner's excursion is matched by its adverse excursion.** Median 2-session MFE (about 2.9 ATR) is matched by MAE (about 2.8 ATR).
- **Where rejected interactions put their extremes.** Median 0.10 ATR beyond the far edge (p90 0.50). Accepted ones go a median 0.76 ATR beyond (p90 2.47).

## 5. Contradictory evidence, small cells and limitations

- **Side asymmetry follows the 2016–2021 drift.** Longs have MFE2 3.13 vs MAE2 2.70 from T0; shorts 2.48 vs 2.96. T3 premature: long 0.45, short 0.49.
- **The best-looking cell is unstable.** Long, router trend, T3 has P(premature) 0.425 (n = 1,061 fired). By year it ranges from 0.34 to 0.51 (2017 0.51, 2019 0.50); by symbol IWM 0.38, QQQ 0.45, SPY 0.44. It was found by looking at many cells (a multiple-comparisons risk), and the 2016–2021 long drift alone lowers long premature rates.
- **Context does not help on its own.** Trend vs range vs transition changes the rejected share by under 2 points. For T3, short in range is worst (0.54) and long in trend is best (0.43); both are consistent with drift.
- **Small cells:**
  - Chop is only 745 rows. Its excursion profile (T0 P(+1 ATR) = 1.00) is an artefact of the label definition: chop is mostly a single far-side close that then recovered.
  - Area-source subgroups with n < 150 (swing_4h+PD+PW, swing_4h+PW, PD+PW) are noise.
- **Definitional caveats:**
  - The label and the triggers use the same bars. Conditioning trigger outcomes on the label is look-ahead and is shown for description only.
  - The T-trigger search stops at acceptance, which inflates firing rates on rejected interactions by construction.
  - ATR is the 15m ATR at the entry bar. ±1 ATR excursions over 2 sessions are reached about 79% of the time from any price, so they are a coarse yardstick.
  - Overlapping interactions (nearby areas, re-entries after re-arming) are not independent.
  - 60% of the "areas" are single prices.
- **What these numbers are not.** They are excursions, not trade results. There are no costs, fills, sizing or exits, and they say nothing about profitability.

## 6. Candidate rules (unvalidated hypotheses, each tied to the evidence above)

- **H1. Thin-line areas are a different object.** Treat single-price zones as levels (accept or reject on a close) and only multi-reference zones with width > 0 as areas. *Evidence:* 60% of zones are zero-width, and the rejected share is 31.8% vs 38.6%. *Weak.*
- **H2. Use entry-bar close location and approach speed to classify the interaction, not to time an entry.** A slow approach and an entry bar closing in its favourable half mark likely rejections. *Evidence:* AUC 0.76 and 0.36. *Contradiction:* neither changes the ±1 ATR excursion race from any trigger (§3). *Status:* descriptive only.
- **H3. A 15m structure shift (T3) trades distance for fewer failures.** Prefer T3 over earlier triggers only if the invalidation is taken at the interaction extreme. *Evidence:* extreme broken before +1 ATR 30% (T3) vs 41% (T1) vs 73% (T0); premature 0.47 vs 0.50. *Cost:* a median 2.7 ATR to the invalidation against 1.3 ATR to the next opposing area.
- **H4. Long-side trend pullbacks with T3 are the only cell with premature rates below 0.45.** *Evidence:* 0.425 pooled. *Contradiction:* unstable by year (0.34–0.51), likely drift-driven, and found by searching cells. *It needs the sealed validation set before any weight is put on it.*
- **H5. TP1 at the next opposing significant area; no runner beyond 2 sessions without new evidence.** *Evidence:* the next opposing area sits at a median 1.29 ATR, close to the same-session MFE median (1.2–1.3 ATR). 2-session MFE and MAE are roughly symmetric (~2.9 / 2.8 ATR).
- **H6. Natural invalidation sits just beyond the far edge, not at the nearest 15m swing.** *Evidence:* rejected extremes are a median 0.10 ATR beyond the far edge (p90 0.50); the nearest 15m swing is 0.07 ATR behind the trigger, so it is noise.

All six are unvalidated. None has been tested as a strategy, and none should be tuned on this data.
