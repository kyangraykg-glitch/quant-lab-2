# Strategic reassessment after closing the B1 breakout line

**Date:** 2026-12-19.

**What this is:** an evidence review only. It draws on existing records: `docs/RESEARCH_FINDINGS_AUDIT.md` (Labs 1–6 and Strategy V1), `docs/PROJECT_STATUS.md` (V2_6, V3_D, V4), `research/asps/rule_attribution/REPORT.md`, `playbook_review/output/summary.md`, the ASPS cycles (capped entry, H1, H2, ASRM, Strategy A, MPO, APv1, revised breakout, SSS) and the B1 V2/V3/N/V4/D5/T reports.

**What this is not:** no new run, no new data access and no new rules.

**Owner decision recorded:**
- The INCONCLUSIVE verdict is accepted.
- The standalone transition opportunity and the B1 breakout development line are closed.
- B1 V3 (A0 × R3) is kept as a historical benchmark only. It will not be validated or optimised.

---

## Bottom line

**No remaining hypothesis is adequately supported by the existing evidence.**

Across roughly 600 counted tests and more than 20 frozen strategy evaluations on SPY/QQQ, no price-action, structure, area or EMA rule has shown a directional advantage that survives executable prices and costs with confidence. The few positive results trace back to three things:
- market drift;
- favourable overnight gaps, including targets that could never have been filled;
- trades that a realistic order could not buy.

**My recommendation: do not start a new strategy-construction cycle on this basis.**

If the objective is to be pursued further, the only defensible next step is *premise-first*: establish a directional advantage before writing any entry or management rule (§6). The one candidate premise that is materially different (§5) is not supported by the adjacent evidence, so I do not recommend pursuing it without the gate described in §6.

---

## 1. What has genuinely been established

**Market structure and significant areas carry almost no predictive information at a tradeable horizon.**
- Touches of levels and zones: Lab 5 A02/B02 effects of +0.014 ATR and −0.021R (negligible). Swing zones B01: −0.084R.
- Break of structure (BOS) is negative: A04 −0.49 ATR (n 65).
- 1H/4H structure with or against the trade direction, area strength, age and number of touches do not separate outcomes (playbook review, AUC 0.49–0.55).
- 60% of the detected "zones" are single-price lines, so "accepted" often just means two closes beyond a line.
- Structure *labels* lag price. In the transition cohort, the "bearish 1H structure" label sat on edges a median 9.9 ATR below the 30-session high, so the label described momentum recovering, not a reversal.

**Decision-time price action predicts the next few bars, not the excursion race.**
- Close location in the entry bar (AUC 0.76), approach speed and 5m/15m EMA alignment shift the rejected/accepted share by 20–55 points.
- Yet P(−1 ATR before +1 ATR) stays at 0.45–0.54 in every bin and for every trigger (T0–T3).
- Lab 6: adding 12 structure, displacement and EMA features to a trailing-return baseline gives ΔIC ≤ 0.009, with every confidence interval including 0.

**EMA momentum is a timing description, not an edge.**
- The 15m EMA transition leads 1H swing confirmation (A09, +23 points). This is a lead/lag between two summaries of the same move.
- EMA added to structure: AUC +0.049.
- EMA5/9 effects flipped sign between periods.
- The B1 entry carried five mandatory EMA dependencies. Restoring or removing them changed results by amounts inside noise.

**Direction and drift.**
- Long-side gains were mostly drift: random long entries with the same exits earned +0.09 to +0.12R (Lab 4).
- Shorts lost in every lab (−0.18 to −0.37R) and in B1 (F1/F2).
- Under executable prices, overnight holding earned *less* than passive drift: capped book +2.6R against +19.0R of drift.

**Execution decides the result.**
- The historical V2_6/V3_D/B1 edge (+89.7R setup book) fell to −20.1R under the corrected execution contract.
  - Unfillable favourable gap targets accounted for −71.6R.
  - The 2¢ immediate-or-cancel (IOC) limit order cancelled the trades that carried the edge: the cancelled orders were worth +75.7R historically with a 62–71% win rate, against +7.5R for the orders that filled.
- Costs are about 0.04 per share against structural risks of roughly $1–2, so they take 5–10% of R per trade intraday. That is the same size as every measured edge.

**High win rates came from the payoff shape, not from prediction.**
- 63% (V3_D, historical) and 69% (transition) came from early first targets plus drift and gap fills.
- At symmetric ±1 ATR the race is close to a coin flip from every tested trigger.

## 2. Strongest directional advantage, independent of management, gaps and costs

None is established. Ranked by the strength of evidence measured *before* management, gaps and costs:

| Rank | Opportunity | What was measured | Why it is not enough |
|---|---|---|---|
| 1 | **Short-horizon continuation after a decisive breakout** | Cancelled immediate breakouts arrived +0.10R beyond the trigger, with a 71% historical win rate. The immediate breakout had the largest same-day value of any family (+16.8R), and it is the only family with positive in-session R under capped entry (+10.8R). In D5, A0's 15m follow-through confirmation separated 118 never-triggered opportunities that lost −62.9R. | The move largely happens *before* an executable entry. Paying up to 0.25ρ recovered +8.75R, but the best book was +0.033R per trade with a CI spanning zero, and 2016 was −11R. |
| 2 | Intraday excess return after transition-labelled breakouts | +0.53 ATR to session flat in development (CI +0.10 to +0.98); +0.39 ATR in reference (CI includes 0) | Halved out of sample; the 3-session excess return reversed sign (−0.76 ATR); a subset of rank 1 |
| 3 | Strategy A T3 timing | +0.127R against random bars of the same interaction | The random baseline is −0.070R, so this is relative only. The setup book was −0.020R. |
| 4 | Key-area sweeps (Lab 1) | +0.111 ATR against baseline in all 5 years | Negative after costs |

Everything else (retests, continuation pullbacks, area rejections and fades, BOS, EMA pullbacks, shorts) measured zero or negative before management.

## 3. Did the implementations represent the intended setups?

Partly. Four restrictions materially changed what was tested.

1. **The entry order worked against the setup.**
   - The corrected 2¢ IOC limit filled the breakouts that came back and cancelled the ones that ran. A trader buying a decisive breakout uses a marketable or stop order.
   - The capped entry fixed this only partly, and paying up worked for immediate breakouts but not for retests.
   - So the setup was tested fairly only in capped form, which gave about +0.03R.
2. **The geometry rules changed which breakouts qualified.**
   - The natural-risk minimum (close − stop > 1 ATR) forced trigger closes at least about 0.69 ATR beyond the edge, and alone rejected 54 of 451 A0 opportunities.
   - Removing it in D5 admitted worse trades (−21R), so the restriction was not hiding an edge.
3. **The areas were represented as lines.**
   - 60% of zones have zero width. A trader's "significant area" usually has width.
   - Zones with width rejected slightly more often (38.6% vs 31.8%), but no width-based variant ever showed an excursion advantage.
4. **The timeframe and stop scale did not match how the owner trades.**
   - The behavioural replay sampled a median stop of 6.0 ATR15 and a median target of 9.7 ATR15: a multi-session swing scale.
   - Every implementation since Lab 2 used intraday 15m triggers with stops of about 1–1.5 ATR15, where noise (P(adverse first) ≈ 0.5) and costs (5–10% of R) dominate.
   - However, rules fitted to the owner's replay decisions agreed with them less often than simply always waiting (balanced accuracy 0.29–0.38 against 0.45), so the owner's process has not been shown to be codifiable or profitable either.

**Conclusion.** The mechanical skeleton of the setups was represented faithfully, and the causality tests confirm it. The *scale* and the *entry order* were not representative. Correcting the entry order has been tested (capped entry, D5) and does not produce a confident edge. The scale mismatch has not been tested as a primary design (§5).

## 4. Concepts to retire permanently

> **Correction (owner review, 2026-12-19):** this section retires *implementations* (intraday, 15m-triggered, ~1–1.5 ATR15 stops), not the broader concepts at untested scales. See `REMAINING_DIRECTIONS_PROTOCOLS.md` §0.

Each has been tested enough, in several forms, that further variants would be optimisation.

| Concept | Evidence |
|---|---|
| Short side on SPY/QQQ | Negative in Labs 2–4, V1 and B1 F1/F2 |
| Level/area touch or rejection entries and fades (H1, H2, ASRM, MPO, Lab 5 touches) | Negligible or negative. H1/ASRM were infeasible (1 and 8 qualifying setups). MPO lost −0.17 to −0.20R with CIs entirely negative. |
| Trend-line bounce | Labs 3, 3b, 4: −0.15 to 0 over random |
| EMA-pullback / trend-continuation entries (V1-A, Family B, Strategy A, B1 Setup B) | Negative or zero in every book |
| Breakout retest as a separate opportunity | Historical +47.3R of which +44.0R was overnight. Negative in corrected and capped books, and chasing retests lost −12.1R. |
| BOS / CHoCH / SSS structure-break systems | BOS −0.49; SSS 815 trades at −0.129R, 0 of 6 years positive |
| Earlier or alternative entries on B1 breakouts (E5, A1, V4, D5) and B1 mechanics optimisation (R0–R3, N, C1) | All within noise or worse. D5 −21R; V4 +0.063R. |
| Context-label subsets of B1 (transition and others) | Transition was INCONCLUSIVE in reference; selected after the fact |
| Breakeven and trailing-stop management | D1 −56R, D2 −10R |
| Overnight / swing carry as a source of edge | At or below passive drift under executable prices |
| Fitting rules to the owner's replay behaviour | Agreement below the always-wait baseline |
| Parameter tuning | Overfit on random-walk data (Lab 1) |

## 5. Remaining concepts that are materially different

Only two are not variations of what failed.

**A. Scale change: multi-session swing structure with owner-scale structural stops (about 5–8 ATR15, roughly 1–2 daily ATR), long only.**
- *Why it is different:* every failure mechanism found so far is intraday-scale: costs at 5–10% of R, a ±1 ATR15 coin-flip race, stop noise and the adverse selection of limit fills. At swing scale, costs fall below about 1–2% of R, entry slippage becomes immaterial, and the setup matches the owner's demonstrated style.
- *The evidence against it is substantial:*
  - Lab 5 Ledger B (5-session outcomes at areas and with-trend events): net −0.10 to −0.37R, with MFE < MAE in every family.
  - B05 with-trend vs counter-trend at 5 sessions: +0.158R, inconclusive.
  - Lab 6 at 5 sessions: ΔIC +0.003. The baseline IC of 0.049 is trailing-return momentum, which is drift and trend, not structure.
  - Overnight carry did not beat drift.
  - Any long swing strategy on SPY/QQQ must beat buy-and-hold, which beat every configuration tested.
- *Verdict:* materially different, but **not supported**. The most likely outcome is a drift-capture strategy with no rule-specific edge.

**B. Executing decisive breakout momentum at market, intraday (rank 1 in §2).**
- *Why it might look different:* entry on the breakout bar at market, accepting slippage, with a same-session exit. It targets the one measured effect: the runaway breakouts the limit order missed.
- *Verdict:* **not materially different.** It is the immediate breakout again. The capped entry already paid up to 0.25ρ, and D5 entered earlier. The executable residual is about +0.03R. Retired with the B1 line.

## 6. The simplest practical approach, if the objective continues

The methodological lesson is that **we built mechanics before establishing direction.** Entries, stops, targets and runners were engineered around opportunities whose unconditional forward returns were never shown to beat matched controls. Management then converted noise and drift into apparent edges that disappeared under executable prices.

Any new strategy should therefore pass a **premise gate** before any rule is written:

1. **State one premise** in one sentence, with market context and direction. For example: "long SPY/QQQ after event E in context C".
2. **Measure forward returns only**, with no entries, stops or management, against matched unconditional controls (same instrument-year, same time of day, same horizon). Report them net of drift and with costs at the intended scale. The existing `b1t_eval.drift()` excess-return machinery already does this.
3. **Pass criteria fixed beforehand:** excess return ≥ 2× round-trip cost in ATR units, a confidence interval above zero, consistent sign in most years and in both instruments, and not concentrated in gaps.
4. **Only then** write the simplest executable rule set: one setup, an objective trigger, a marketable entry, a structural stop at the event extreme, one target. Evaluate it once on development data under the verified execution contract.
5. **Keep from the foundation:**
   - the execution contract and replay engine (`execution_foundation`, `b1v2.replay`);
   - the causality and reserved-session safeguards;
   - the area inventory and 1H/15m context as descriptive inputs;
   - setup-level and portfolio-level reporting;
   - the drift and gap decomposition.

   **Do not** carry over B1's EMA gate stack, the natural-risk minimum, R3 management, or the assumption that structure labels define direction.

The high-win-rate goal should then be pursued through the payoff shape (target closer than the stop) *only* once a positive premise exists. A win rate without a directional premise is a payoff choice, not an edge.

## 7. Recommendation

1. **No remaining hypothesis is adequately supported.** I recommend not starting a new strategy-construction or optimisation cycle on SPY/QQQ price action, structure, areas or EMAs.
2. **Strongest remaining direction:** scale change (§5A).
   - It is materially different from every failed attempt, because it removes the intraday cost, noise and fill-selection mechanisms that defeated them, and it matches the owner's own trading scale.
   - **The evidence does not justify pursuing it as a strategy.** Multi-session outcomes at areas and structure events were negative or inconclusive, and multi-session returns were indistinguishable from drift.
3. **If the owner wishes to continue the objective,** the only step I can defend is one premise-gate measurement (§6, steps 1–3) of the swing-scale premise on development data. It would involve no rules and no management, have one frozen pass/fail criterion, and close the program's price-action line if it fails. This would be a new historical measurement and needs separate approval.
4. **The alternative, equally defensible decision** is to conclude that this research program has not found an exploitable price-action edge in liquid index ETFs, and stop.

Awaiting the owner's decision. Nothing further has been started.
