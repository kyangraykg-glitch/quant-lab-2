# ASPS multi-strategy system, Step 1: strategy choice and Strategy A pre-registration

Registered 2026-12-10, before any Strategy A count or outcome. `freeze.json` is binding. There is one configuration.

## Choice: Strategy A (directional continuation), and why

The evidence is the committed playbook review (`research/asps/playbook_review/output/`: interactions.csv, summary.md, summary_tables.md, review.pdf). Its excursions are not trade results. They are still the only committed evidence that separates the three candidates.

| Candidate | What the review shows | Verdict |
|---|---|---|
| A: continuation (with-trend pullback into an area, joined on the 15m structure shift T3) | The premature rate is P(−1 ATR before +1 ATR) after T3. For with-trend interactions (router trend, 1H in the side's direction) it is 0.433 long (n = 494 fired) and 0.445 short (n = 494). These are the lowest non-trivial cells on **both** sides. Range context is worst on both sides (long 0.474, short 0.544; table `T3_by_side_and_context`). The short with-trend cell beats the coin flip against the 2016–2021 upward drift, which argues the effect is not drift alone. T3's extreme is broken before +1 ATR 25–31% of the time in trend, vs 73% for the touch close. | **Best supported** |
| B: breakout and acceptance | 60% of interactions are "accepted through", but the review measured no excursions after acceptance: the trigger search stops there. There is no committed evidence of follow-through. | Not supported (unmeasured) |
| C: structural reversal / rejection | The rejection label is predictable (entry-bar close location AUC 0.76) but does not change the ±1 ATR race from any trigger (0.45–0.54 in every bin, table `label_separators_vs_excursions`). Range context, the natural home of fades, is worst. | Contradicted |

Contradicting evidence for A, stated before testing:
- Every earlier continuation test was negative.
- The best long cell varies by year (long trend T3: 0.34–0.51, table `long_trend_T3_by_year_symbol`).
- The review looked at many cells, so there is a multiple-comparisons risk.
- The T3 invalidation is far: a median 2.7 ATR, against 1.29 ATR to the next opposing area. TP1 is therefore about 0.5R, and the runner carries the payoff.
- A 47% premature rate is a small edge in excursion terms and may not survive costs and fills.

## Frozen rules (summary; exact text in `freeze.json`)

- **Interaction:** exactly the review's definition, both sides. It is reproduced by `strategy_a.recognize`, and the feasibility audit checks the identity against `interactions.csv`.
- **Context at k:** router trend, with st1h in the side's direction.
- **Trigger T3:** the first 15m close beyond the latest confirmed 15m fractal pivot preceding the running extreme. The search runs until acceptance (two closes beyond the far edge) or the end of the next session.
- **Readiness:** eligible session, not the last bar, 09:45–15:30 ET.
- **Stop:** the extreme − 0.05 ATR (never widened).
- **Minimum risk and cost:** reject if close − stop < max(0.4 ATR, $0.20), or if 0.04/ρ ≥ 10%. There is no maximum risk.
- **Exits:**
  - **TP1 (50%):** the near edge of the nearest significant zone beyond the close. It is required.
  - **Runner (50%):** the nearest structural level beyond the TP1 zone (significant zone, 1H/4H swing, previous-day/previous-week extreme). Otherwise it has no target.
- **Entry:** cap = close + min(0.25ρ, 0.25 × (TP1 − anchor)). Cancel if open + 0.02 > cap; otherwise fill at open + 0.02, one minute after the decision.
- **Management:** both legs use the fixed stop and are flat at the flat bar of the session after entry. Stop-first ordering, adverse gaps, conservative target fills, no breakeven and no trailing.
- **Sizing and R:** planned R on ρ; R = 0.5 R1 + 0.5 R2; stressed cost 0.04 per share.
- **Portfolio:** existing duplicate window, 1 position per symbol and 2 in total. The setup book has no capacity limit.

## Evaluation (Step 2)

1. **Feasibility, outcome-blind** (`feasibility.py`). It produces:
   - attrition;
   - qualified counts by symbol, side and year;
   - plan geometry;
   - a consistency check against the review's interactions and T3 times;
   - time-masked charts.

   Proceed only with ≥ 150 distinct qualified decisions, ≥ 30 per symbol, and full consistency. Prefix invariance is checked by `check_prefix_a.py`.
2. **One standalone test** (`run_a.py`):
   - the setup book, plus the chronological portfolio, which decides;
   - the gates in `freeze.json`;
   - matched random entries from the same interaction;
   - management controls on the same fills (all at TP1 vs all runner);
   - per-symbol, per-year and per-side tables;
   - win rate, average win and loss, break-even win rate, expectancy, PF, drawdowns, and the partial vs runner contribution.
3. **If it fails:** report and stop for review. No variants and no second strategy.
