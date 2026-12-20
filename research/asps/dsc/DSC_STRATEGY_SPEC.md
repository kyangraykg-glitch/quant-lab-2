# DSC: Daily-Structure Session Continuation — strategy specification (for review)

Prepared on 2026-12-20, following the owner's approval of the direction for exact specification, with corrections 1–4. It covers SPY and QQQ, in both directions, on an intraday basis.

**Status.** Not frozen, not implemented, no data accessed, no outcome computed. Historical evaluation waits for approval. HTC-A and its paper observation are unchanged.

## 0. Hypotheses, not established advantages (correction 1)

DSC tests one combined hypothesis: an intraday pullback that recovers in the direction of both the daily structure and the opening session move tends to continue to the next unreached daily reference level within the session.

- Daily structure and opening momentum are supporting hypotheses. Neither has been independently validated as a predictive advantage.
- HTC's results are evidence for daily structure only inside HTC's own rules.
- Opening momentum rests on outside literature that has not been tested here.
- Their contribution will be measured descriptively (§9). They are not assumed.

## 1. Data and bars

| Item | Definition |
|---|---|
| Instruments | SPY, QQQ |
| Prices | Executable raw SIP prices. For SPY/QQQ, split-adjusted equals raw. |
| Session | Regular hours, XNYS calendar: 09:30–16:00 ET, or 09:30–13:00 on early-close days. |
| Bars | 1m (execution); 15m and 30m anchored at 09:30; daily = regular-session OHLC. |
| ATR_d | Wilder ATR(14) on daily bars, as of the prior session (d−1). |
| ATR15 | Wilder ATR(14) on 15m bars, continuous across sessions, as of the trigger bar. |
| Fractals | 2/2 on daily bars, confirmed when bar i+2 closes (HTC definition). 1/1 on 15m bars: high > the previous bar's high and ≥ the next bar's high (lows mirrored), confirmed when bar i+1 closes. |

## 2. Daily context, fixed at the prior close

This reuses HTC's D1 and C2 definitions, plus their exact mirror. It is evaluated once per session on daily bars up to d−1.

**Bullish:**
- H is the highest daily high since the latest confirmed daily swing high, inclusive.
- PL is the latest confirmed daily swing low before H's session; PL0 is the one before it.
- SH_prev is the latest confirmed daily swing high before PL.
- **D1:** PL > PL0 and H > SH_prev.
- **C2:** no daily close below PL from H's session through d−1.

**Bearish (mirror):**
- Lo is the lowest daily low since the latest confirmed daily swing low, inclusive.
- PH is the latest confirmed daily swing high before Lo's session; PH0 is the one before it.
- SL_prev is the latest confirmed daily swing low before PH.
- **D1:** PH < PH0 and Lo < SL_prev.
- **C2:** no daily close above PH from Lo's session through d−1.

If the day is neither bullish nor bearish, DSC does not trade it.

## 3. Opening session momentum, fixed at 10:00

- The opening range is the first 30m bar (09:30–10:00): ORH, ORL, ORM = (ORH + ORL) / 2.
- r_open = close(09:30–10:00 bar) / prior regular close − 1.
- **Bullish session:** daily context is bullish, r_open > 0 and the 10:00 close is above ORM.
- **Bearish session:** the mirror (daily context bearish, r_open < 0, 10:00 close below ORM).
- Otherwise, no trade that session.

## 4. Pullback, recovery and entry (15m)

Bullish rules are shown; bearish rules are the exact mirror (highs ↔ lows, above ↔ below).

| Step | Rule |
|---|---|
| Impulse high IH | The highest session high (from 09:30) at the time of evaluation. |
| Pullback low PB | The lowest 15m low after IH's bar, up to the evaluation bar. |
| Recovery level K | The latest confirmed 15m swing high formed after IH's bar, with high < IH. |
| Recovery confirmation (trigger) | A 15m bar closes above K, its close is below IH, and PB > ORL (the pullback held the opening range). |
| Minimum pullback | IH − PB ≥ 0.20 × ATR_d, so that the pullback is distinct from noise. |
| Trigger window | Trigger bar closes between 10:15 and 14:30 (11:30 on early-close days). |
| Opening-range invalidation | Once any 15m low trades below ORL, no further bullish triggers that session. |
| Entry | Market order at the next 1m open + $0.02 slippage. Cancelled if that open is ≥ the target or ≤ the stop. |
| Initial stop (structural invalidation) | PB − 0.10 × ATR15 |
| Risk band | 0.15 ≤ (fill − stop) / ATR_d ≤ 0.60, checked at the fill. Below the band, costs dominate; above it, the stop is not intraday-scale. |

## 5. Target: daily reference, minimum room and intraday reachability (correction 2)

**Daily references (bullish).**
- Candidates are the prior-day high (PDH) and every confirmed daily swing high in the last 60 sessions.
- Only levels strictly above the session high at trigger time count, i.e. not yet reached today.
- **Target T** is the nearest such level.

The following conditions are checked at the fill. If any fails, there is no trade. The setup never switches to a farther level.

- **Room:** T − fill ≥ 1.5 × (fill − stop).
- **Intraday reachability:** if T were reached, the day's range would be max(T, session high) − session low ≤ 1.0 × ATR_d. In words, the target lies within one typical full-day range of today's extremes.
- **Time reachability:** the target needs a move of (T − fill) ≤ 0.60 × ATR_d, which caps it at a move the remaining session can plausibly make. It also prevents early-afternoon entries from targeting full-day moves.

The bearish case mirrors this with the prior-day low (PDL), daily swing lows and the session low.

## 6. Management and exits (correction 4)

- **Position.** Full position. No partial exit, no automatic breakeven, no mechanical trailing.
- **Structural stop adjustment.** The stop moves only when both of these hold:
  - a 15m swing low forms after entry (1/1, confirmed);
  - a later 15m close is above the highest high between entry and that low.

  The new stop is that low − 0.10 × ATR15. It never moves down. An ordinary correction that has not been followed by a new closing high therefore does not move the stop. This is HTC's confirmed-higher-low logic at 15m.
- **Exits, first to occur:**
  1. stop (stop-first if a 1m bar touches both stop and target; gap-through fills at the 1m open);
  2. target limit at T (needs a $0.01 trade-through);
  3. time exit at the 15:55 1m open (12:55 on early-close days).
- **Costs.** Frozen execution contract: stressed round trip $0.04 (base $0.02), $0.02 slippage on market entries, stops and time exits; limits fill at the limit.

## 7. Opportunities and positions (correction 3)

- **Distinct opportunity.** An opportunity is identified by (instrument, session, direction, IH bar). It can trigger at most once.
- **Consumption.** Once it triggers, the opportunity is consumed, whether the trade enters, is cancelled at the fill, or later wins or loses.
- **New opportunity.** A new opportunity in the same direction requires a new session extreme beyond IH (a new impulse), followed by a new pullback and recovery. A failed setup is never re-entered.
- **One position per instrument.** Triggers that occur while a DSC position is open in that instrument are recorded as `position_open` and consume their opportunity.
- **No daily cap.** There is no other cap and no daily trade limit.
- **Risk sizing.** Every trade risks 1R. Opposite directions in one session are possible only if both contexts were met, which cannot happen because the daily context is exclusive.

## 8. Exclusions

The following sessions are excluded:
- sessions reserved by the replay exclusion (development list; for the reference period, the sealed manifest read by script only, with no dates printed);
- recorded discontinuities;
- sessions with any missing regular-session 1m-derived 15m bar;
- the first 60 sessions of data (warm-up).

## 9. Evaluation plan (to be frozen with the implementation; not run)

**Data.** Development is SPY/QQQ 2016–2021 on the existing local 1m SIP data. No new data. The 2022–2024 reference period is run only after the development verdict, with the selected rules unchanged. TLT/XLE, the sector ETFs 2022–2024, GLD, IWM 2022–2024 and every instrument in 2025–2026 stay untouched.

**Feasibility gate (outcome-blind):**
- at least 150 executable setups;
- at least 60 in each direction is reported, but not required;
- at least 15 per year.

If the gate fails, the strategy is not evaluated.

**Books.**
- The setup book holds every executable setup.
- The portfolio book applies one position per instrument, with SPY and QQQ concurrent, so up to 2R is open at once.
- Bullish and bearish results are reported separately in both books.

**Acceptance criteria** (portfolio book, stressed costs, combined directions):

| Criterion | Requirement |
|---|---|
| Expectancy | ≥ +0.30R |
| Profit factor | ≥ 1.75 |
| Max drawdown | ≤ 15R |
| Win rate | ≥ 50% (65–75% preferred) |
| Consistency | ≥ 5 of 6 years positive, no year < −3R |
| Concentration | positive net without the top 5 trades; month-block bootstrap 90% lower bound > 0 |
| Control | expectancy over the matched random-entry control (same instrument, year, direction, time-of-day bucket and R geometry) ≥ +0.10R |
| Frequency | ≥ 15 trades per year |

**Tiers.** PASS, INCONCLUSIVE, PROMISING, UNSUCCESSFUL, defined as in HTC2.

**Direction rule.** A direction with stressed expectancy ≤ 0 is flagged. It is not removed without an owner decision.

**Hypothesis diagnostics (descriptive, not configurations).**
- The same recognition and management run with the daily-context layer ignored, and separately with the session-momentum layer ignored, show what each hypothesis contributes.
- Also reported:
  - target-hit rate against reachability (§5);
  - the MFE/MAE distribution;
  - the number of stop adjustments;
  - time-exit share;
  - results by trigger hour.

## 10. Manual reproduction checklist (one session, bullish; mirror for bearish)

1. On the daily chart up to yesterday, mark the 2/2 swing points and check D1 and C2. Not bullish means no bullish trades today.
2. At 10:00: is the 30m bar's close above yesterday's close and above the bar's midpoint? If not, no bullish trades today.
3. On 15m bars after 10:00, track the session high IH, the lowest low after it (PB), and the latest 1/1 swing high after IH (K).
4. Trigger: a 15m close above K and below IH, by 14:30, with PB above the opening-range low and IH − PB ≥ 0.20 ATR_d.
5. Entry at the next 1m open + $0.02. Stop = PB − 0.10 ATR15. Check that the risk is within 0.15–0.60 ATR_d.
6. Target = the nearest unreached daily reference above the session high (prior-day high or a daily swing high from the last 60 sessions). Check:
   - room ≥ 1.5R;
   - the day's range at the target ≤ 1 ATR_d;
   - target − fill ≤ 0.60 ATR_d.
7. Manage:
   - raise the stop only to a confirmed 15m higher low after a new closing high, minus 0.10 ATR15;
   - exit at the target, the stop, or 15:55.
8. After any trigger, wait for a new session high before the next bullish opportunity.

## 11. Fixed design constants (stated before any outcome; not tuned)

| Constant | Value |
|---|---|
| Opening range | 30m |
| Trigger window | 10:15–14:30 |
| Minimum pullback | 0.20 ATR_d |
| Stop buffer | 0.10 ATR15 |
| Risk band | 0.15–0.60 ATR_d |
| Minimum room | 1.5R |
| Reachability | day range ≤ 1.0 ATR_d; required move ≤ 0.60 ATR_d |
| Daily reference lookback | 60 sessions |
| Time exit | 15:55 |
| Fractals | daily 2/2, 15m 1/1 |

None of these has been fitted to SPY/QQQ outcomes. Each is a structural choice that can be justified on its own.

## 12. Review notes

- **Reachability against room.** The 1.5R room requirement combined with the 0.60 ATR_d move cap implies risk ≤ 0.40 ATR_d at the fill. That is inside the risk band and consistent with an intraday pullback stop. The combination is deliberate: it keeps only setups whose 1.5R move is achievable within a session.
- **Main risk to the hypothesis.** The 15m recovery trigger is structurally similar to the failed intraday continuation entries (Lab 3 setup C, V1 setup A). Any edge has to come from the daily, session and target layers. The §9 diagnostics will show whether it does.
- **Objective realism.** With targets at 1.5R or more and structural stops, PF ≥ 1.75 needs roughly a 45–50% hit rate on targets net of time exits. The 50% minimum win rate is a binding test. The 65–75% preference is unlikely to be reached with this payoff shape.

## 13. Pre-freeze clarifications (owner approval 2026-12-20; implementation review)

1. **Structural stops are never tightened.**
   - The initial stop is exactly PB − 0.10 × ATR15 at the trigger bar.
   - If the risk band, room or reachability check fails, the setup is not traded. The stop is never moved, re-centred or tightened to make a check pass, and the setup never switches to another level.
   - Verified: a synthetic room-failure test, and 0 stop-identity violations on all 77 real triggers.
2. **Stop adjustment needs confirmed supporting 15m structure.** The stop moves only when both of these hold:
   - a 15m swing low (1/1) forms after entry and is confirmed by the close of the next bar;
   - a later 15m bar closes above the highest high from the entry bar through that low.

   The new stop is that low − 0.10 × ATR15, using the ATR15 of the trigger bar. It never moves down and takes effect from the next minute. A correction that makes a swing low but no new closing high leaves the stop where it is (synthetic test).
3. **Conflicting daily context.**
   - §7 assumed the bullish and bearish daily contexts were mutually exclusive. With HTC's D1/C2 definitions they are not: a contracting structure can satisfy both. This occurs on a handful of sessions.
   - Such sessions are not traded in either direction.
4. **Target gap.** A minute that opens at or beyond T + $0.01 fills the target at T. This applies the same $0.01 trade-through rule as for limits.
5. **Session completeness.** The completeness exclusion is an ex-post data-quality mask. Prefix verification therefore holds the mask fixed.
6. **Implementation.** Bearish setups are computed by the bullish code on the exactly price-mirrored instrument. A synthetic test confirms that the reflection matches.
7. **Disclosure.** Outcome-blind trigger and status counts were seen during verification before the freeze: 77 triggers on SPY+QQQ, 2016–2021. No rule or constant was changed in response.
