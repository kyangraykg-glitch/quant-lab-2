# Remaining directions: proposed protocols and critical review (not approved, not run)

**Date:** 2026-12-19.

**Status:** these are proposals only.
- No code has been written for either evaluation.
- No data has been read for them.
- No outcome has been computed.
- Sealed validation data (GLD, TLT, XLE; IWM 2022–2024) and the 2025–2026 holdout are not used.

The owner asked for two remaining directions to be considered before deciding whether to close the project:
- **Protocol R:** a recent-period evaluation of the unchanged B1 V3.
- **Protocol S:** a direction-first assessment of a genuine multi-session swing premise.

---

## 0. Correction: failed implementations versus unproven concepts

`STRATEGIC_REASSESSMENT.md` §4 retired too broadly. What the evidence retires is the **implementations**: intraday, 15m-triggered, with stops of about 1–1.5 ATR15 and same-session to 3-session horizons, on SPY/QQQ (IWM and five single stocks for some). It does not retire the broader concepts at scales that were never tested.

| Concept | What failed | Status of the broader concept |
|---|---|---|
| Trend-continuation pullback | 15m EMA and area pullbacks (V1-A, Family B, Strategy A, B1 Setup B) | **Unproven at swing scale.** Never tested on daily structure. This is Protocol S. |
| Area rejection and fade | Intraday touches and fades (H1, ASRM, MPO, Lab 5 touch tests at 60 minutes and 5 sessions on 1H/4H areas) | Unproven on daily areas. Lab 5 B01 (5-session, 1H/4H swing zones, −0.084R, inconclusive) is the closest evidence and leans negative. |
| Breakout retest | Intraday retest; its edge was overnight carry | Unproven on daily bases |
| Immediate breakout | Intraday B1 line, about +0.03R executable | Unproven on daily ranges. The intraday line is closed. |
| BOS / CHoCH / structural-break systems | Automated 15m and 1H structure breaks (Lab 5 A04, SSS) | Unproven as context on higher timeframes. Failed as standalone intraday triggers. |
| Trend-line bounce | Automated 15m trend lines (Labs 3, 3b, 4) | Unproven for discretionary or daily trend lines |
| Short side on index ETFs | Every intraday implementation | Structurally disadvantaged by positive drift; deprioritised, not disproven |
| Breakeven and trailing stops | Intraday B1 management | Conclusions hold only at the tested scale |
| Rules fitted to the owner's replay decisions | Lab 5 candidate rules | The owner's process was not codified. That says nothing about whether it is profitable. |
| B1 mechanics variants (E5, A1, V4, D5, R0–R3, N, C1, the T subset) | All of them | **Retired as implementations.** These are variations of one opportunity. |
| Parameter tuning | Lab 1 overfit | A methodological rule; stands |

**Corrected statement.** The intraday implementations above should not be re-run or varied. The broader concepts remain unproven at untested scales, and each needs its own premise test before any rules are written.

---

## Protocol R: one-time recent-period evaluation of unchanged B1 V3 (A0 × R3)

### R1. Question
Is B1 V3's performance materially different under recent market conditions (2020–2024) than over its development period?

### R2. Candidate
Exactly the committed A0 × R3. Nothing is modified, added, filtered or re-parameterised.
- `b1v2.intents_a`
- `capped.capped_plan`
- `rev.managed("R3")`
- `b1v2.replay`
- `execution_foundation/contract.json`
- setup and portfolio books, with the portfolio book primary

### R3. Periods and data

| Segment | Status | Source | How it enters the report |
|---|---|---|---|
| 2020–2021 | Development, in-sample: B1 V3 was built on 2016–2021 | Development CSV archive | Re-run once. The re-run must equal the committed `evidence/d5_eval/A0_*_trades.csv.gz` exactly (integrity check). Already known: portfolio 56 trades, +18.33R (2020 +10.53, 2021 +7.80). |
| 2022–2024 | Reference: examined earlier in the project | SPY/QQQ minute bars already cached (gitignored) from the B1 T run; no new download | One run |
| 2025–2026 | Final holdout | — | **Not proposed.** Needs a separate approval. I recommend against spending it on B1 V3 (§3). |

- Indicators use continuous 2016–2024 history.
- The same reserved sessions as B1 T are excluded: the development list, plus 125 of the 753 reference sessions, derived from the sealed manifest by script only.

**Prior exposure, disclosed:**
- The 16 transition-subset trades of 2022–2024 are already known. They are about a quarter of the expected reference trades.
- V3_D, an ancestor of B1 V3 under the older execution model, was evaluated on 2022–2024.

### R4. Implementation (after approval only)
- **New file `b1v3/b1r_eval.py`.** It reuses the frozen B1 T reporting functions unchanged: `book_summary`, `drift`, `market_context` and the integrity pattern. It loads the reference period through the frozen `b1t.prepare_period` loader and uses **unfiltered** A0 intents.
- **Its own files:** a contract (`b1r_contract.json`), a checksum, an owner authorisation file and a no-repeat execution record.
- **Before any reference data is read:**
  1. Commit the script and its checksum.
  2. Run the development re-run to confirm the identity check.

### R5. Measurements (both books)
- Trades and trades per year.
- Win rate (Wilson 95% CI).
- Expectancy (bootstrap 95% CI) and profit factor, each at gross, base and stressed costs.
- Max drawdown and longest underwater duration.
- By year (2020, 2021, 2022, 2023, 2024) and by instrument.
- Intraday vs overnight trades; gap R; drift-adjusted net R; net R excluding excess gaps.
- Excess returns against same-minute unconditional entries (+60 minutes, session flat, next open, +3 sessions).
- Net R without the top 1, 3 and 5 trades.
- Context-type breakdown (trend expansion, range expansion, transition), descriptive only.
- Yearly buy-and-hold, overnight and intraday market context.
- **Change against development:** reference expectancy minus development expectancy, with a bootstrap CI.
  - Against all of 2016–2021: portfolio +0.110R per trade, PF 1.22, 146 trades.
  - Against 2019–2021: +26.46R from 79 trades, +0.335R per trade.

### R6. Predetermined criteria (2022–2024 portfolio book, stressed cost)

| Verdict | Condition | Consequence |
|---|---|---|
| **RECENT STRENGTH** | expectancy ≥ +0.20R, PF ≥ 1.30, DD ≤ 15R, net R without the top 5 > 0, at least 2 of 3 years ≥ 0, both instruments ≥ 0, drift-adjusted net R > 0, and net R excluding excess gaps > 0 | The owner *may* consider independent validation (separate approval). The strategy is not modified. |
| **FAILS** | expectancy ≤ 0 or PF ≤ 1.0 | Recent conditions do not rescue B1 V3. The benchmark is retired. |
| **NOT MATERIALLY DIFFERENT** | anything else | The B1 line stays closed |

The owner's objectives (win ≥ 65%, expectancy ≥ +0.30R, PF ≥ 1.75, DD ≤ 15R) are reported alongside but are not part of the verdict.

### R7. Expected sample and power
- About 61 reference trades are expected: 146 ÷ 6 × 3 × (628 ÷ 753).
- With a per-trade standard deviation of 1.28R, the standard error of expectancy is about 0.16R.
- The difference from development has a standard error of about 0.19R. So only a change larger than about ±0.37R would be statistically distinguishable.

---

## Protocol S: direction-first assessment of a swing-scale premise

### S1. The exact directional premise
> **P-S.** In SPY, QQQ and IWM, take an established daily uptrend: bullish daily structure (higher highs and higher lows) with daily EMA9 above EMA20 when the correction begins. A corrective pullback of at least 1.5 daily ATR reaches a significant daily structural area and is rejected: a daily close back above the prior session's high while the area holds. That rejection marks the resumption of the higher-timeframe trend. Returns over the next 10 sessions exceed both (a) passive drift and (b) the average uptrend session.

- Long only.
- One premise, with no alternatives and no variants.

### S2. Why it is not a variation of a failed implementation

| Dimension | Failed implementations | P-S |
|---|---|---|
| Timeframe of recognition | 15m trigger with 1H context | Daily structure, daily area, daily close |
| Holding horizon | Same session to 3 sessions | 5, 10 and 20 sessions (10 primary) |
| Invalidation | 1–1.5 ATR15 | The pullback low: roughly 1–3 daily ATR, about 4–12 ATR15 |
| Costs as a share of risk | 5–10% | About 0.5–1% (0.06 per share against $3–10 of risk) |
| Entry timing exposure | IOC limit fill selection decided outcomes | Next-session open, or the close; fill selection is immaterial |
| Areas | 60% single-price intraday lines | Confirmed daily swing levels |
| What is measured first | Managed trade R | Forward returns against matched controls, with no management |

**Wider stops are not assumed to help.** P-S is measured with no stop at all. The invalidation distance is recorded only to describe the race between hitting the invalidation and reaching the target.

### S3. Context, timeframe and objective recognition
Everything is causal at the daily close of signal session t. Daily bars are built from 1-minute regular-session bars (09:30–16:00).

1. **Daily ATR:** Wilder's ATR over 14 sessions.
2. **Daily swings:** fractals with 2 sessions on each side. A swing is usable only from its confirmation session (two sessions later).
3. **Uptrend context:**
   - the last two confirmed swing highs are ascending, and the last two confirmed swing lows are ascending;
   - daily EMA9 > EMA20 on the session of the 20-session high H;
   - close_t is above the last confirmed swing low.
4. **Pullback:**
   - H was set at least 3 sessions before t;
   - L, the lowest low since H, satisfies H − L ≥ 1.5 ATR;
   - L ≥ the last confirmed swing low − 0.25 ATR (a sweep is allowed; a structure break is not).
5. **Significant area:** L lies within 0.5 ATR of either:
   - a confirmed daily swing high from the prior 120 sessions that lies below H (former resistance), or
   - the last confirmed swing low (the higher low).
6. **Trigger:** close_t > high_{t−1}, within 3 sessions after the session that set L.
7. **One event per pullback:** only the first trigger counts. A new event needs a new 20-session high.

Fixed descriptive levels:
- natural invalidation = L − 0.1 ATR;
- risk R = entry − invalidation.

**Reserved sessions:** no event is recognised on a reserved session. Forward windows may cross reserved sessions, as in the earlier engines.

### S4. Data
- **Development only:** SPY, QQQ and IWM, 2016–2021. This is the existing gitignored 1-minute cache. IWM 2016–2021 is development data under the committed playbook allocation.
- **Nothing downloaded.** No use of 2022–2024 (reference), sealed validation data or the holdout.
- Events start once warm-up is complete (about April 2016).

### S5. Forward returns, controls, costs, drift and overnight exposure

**Entry and horizons:**
- Entry at the open of session t+1. The return from close_t is recorded as a sensitivity, as if the trade were executed at the close.
- Horizons: the close of sessions t+5, t+10 (primary) and t+20.
- Returns are recorded both in percent and in daily ATR at the decision.

**Matched controls.** Same instrument and calendar year, same entry convention, same horizons.
- **C0, drift:** every eligible session.
- **C1, trend-matched (primary):** every session where the uptrend context (S3 step 3) holds. This isolates what the pullback, the area and the rejection add beyond simply being long in an uptrend.
- **C2, attribution:** uptrend sessions that meet the pullback rule (step 4) but have no area or trigger. This asks whether the area and the rejection add anything beyond buying any pullback.

**Path measures** use minute bars and handle gaps:
- the probability of reaching +1R before −1R, and +2R before −1R, within 20 sessions, for events and for C1;
- each control gets an invalidation at the event median's risk in ATR.

**Costs:** stressed costs are deducted (0.04 per share round trip plus 0.02 entry slippage). That is about 0.01 daily ATR, which is immaterial at this scale. The hurdle is therefore set on economic size, not on cost.

**Drift and overnight exposure:**
- Every comparison is made against C0 and C1, which carry the same overnight exposure.
- Event and control returns are each split into overnight and intraday components.
- Excess returns are reported per component.

**Risk premium check (reported):** the excess over C1 is also reported within terciles of realised volatility. Pullbacks coincide with volatility spikes, so higher subsequent returns could be a volatility premium rather than directional skill.

**Exposure and risk-adjusted view (reported, not gated):** a non-overlapping hypothetical book, holding 10 sessions per event with one position per instrument, against buy-and-hold. It reports:
- time in market;
- return per exposure-day;
- Sharpe ratio of daily P&L;
- max drawdown;
- win rate.

Capturing less absolute return than buy-and-hold is not a failure by itself. The gate is incremental directional advantage.

### S6. Statistics
- Confidence intervals come from a block bootstrap on calendar months, pooling instruments. SPY, QQQ and IWM pullbacks share dates, and 10-session windows overlap.
- One primary test; everything else is descriptive or a consistency condition.

### S7. Predetermined criteria (development 2016–2021)

**Step 1: feasibility.** This is outcome-blind and computed before any return.
- Required: at least 90 events in total, at least 25 per instrument, and events in at least 5 of the 6 years.
- If this fails, **STOP**. Nothing is loosened.

**Step 2: verdict.**

| Verdict | Condition | Consequence |
|---|---|---|
| **SUPPORTED** | excess₁₀ vs C1 ≥ +0.30 daily ATR with 95% CI lower bound > 0; excess₁₀ vs C2 > 0; excess₅ vs C1 > 0; excess₁₀ vs C1 > 0 in at least 4 of 6 years and in all 3 instruments; excess still > 0 without the top 5% of events | Only then: the simplest rule set (one setup, invalidation at L, one target, next-open entry), evaluated once on development data and then on SPY/QQQ 2022–2024. Each step needs separate approval. |
| **CONTRADICTED** | excess₁₀ vs C1 ≤ 0 | The swing-pullback concept is closed at this definition |
| **NOT ESTABLISHED** | anything else | Closed. No redefinition, no second premise from these results. |

---

## 3. Independent critical review

### Protocol R
1. **The prior is low.**
   - The development expectancy was +0.11R, with a CI that includes zero.
   - 2016 lost 12.2R, while 2019–2021 earned all of the profit.
   - The question "is recent performance different?" is genuine, because B1 V3's results look regime-dependent.
2. **A RECENT STRENGTH verdict would not make the strategy tradable.** Strong 2022–2024 results alongside weak 2016–2018 results would show regime dependence. A trader cannot use that without a regime rule fixed in advance, and adding one is a new configuration.
3. **Power.** With about 61 trades, only a change of roughly ±0.37R or more against development is distinguishable. The verdict thresholds are point-estimate gates, and a CI spanning zero is likely.
4. **Prior exposure** (§R3) weakens any pass, and the 2020–2021 segment is in-sample.
5. **Risk of motivated reopening.** The owner has closed the B1 line. Unless the owner accepts in advance that only RECENT STRENGTH reopens anything, this run cannot change the decision.
6. **Holdout.** Spending the 2025–2026 holdout on a candidate with weak development evidence would leave nothing clean for a stronger candidate. I recommend against it.
7. **Value.** The run is cheap (data cached, code reused) and it closes the question definitively. Its information value is modest.

### Protocol S
1. **Novelty is genuine.** P-S changes the recognition timeframe, horizon, invalidation scale and cost share at the same time. It matches the scale of the owner's own replay trades (stops about 6 ATR15, targets about 9.7 ATR15). No completed test measured it.
2. **Power is the main weakness.**
   - The standard deviation of a 10-session return is roughly 2.6 daily ATR.
   - Expected events: about 100–200. Shared dates cut the effective sample to perhaps 60–100.
   - So the standard error is about 0.26–0.34 daily ATR, and **SUPPORTED effectively needs an excess of about 0.6 daily ATR or more** (roughly 0.7% per 10 sessions).
   - An effect that is realistic but economically useful (0.2–0.3 daily ATR) would most likely come out **NOT ESTABLISHED**.
   - Six years of three correlated index ETFs cannot confirm a modest swing edge. Adding power would need more history (refused by the 2016 data gate) or more instruments (validation instruments are sealed). I see no legitimate way to resolve this within the current governance.
3. **The adjacent evidence leans against P-S.**
   - Lab 5 B01 (1H/4H swing-zone touches, 5 sessions): −0.084R.
   - Lab 5 B05 (with-trend events, 5 sessions): +0.158R, inconclusive.
   - Lab 6 correction depth and duration features: no gain at 5 sessions (ΔIC +0.003).
   - Every intraday pullback-continuation implementation was negative.

   None of these measured daily structure, but none supports it either.
4. **Researcher degrees of freedom.** Every threshold (1.5 ATR pullback, 0.5 ATR area tolerance, 3-session trigger window, fractals with 2 sessions each side, 120-session lookback) is my own a-priori choice. None was tuned. They must be frozen before any computation, with no variants afterwards. A different reasonable definition could give a different answer, and that ambiguity stays.
5. **Risk premium versus skill.** Buying pullbacks in uptrends can earn a volatility premium. C1 and the volatility terciles address this only partly.
6. **Popularity.** "Buy the dip in an uptrend" is widely known. Persistence is not guaranteed, and 2016–2021 was dip-friendly. C1 controls for being in an uptrend, but not for 2016–2021 being an unusually rewarding period for dips.
7. **High-win-rate goal.** A positive premise could support a high-win-rate payoff (target closer than invalidation). But the race probabilities measured intraday were about 0.5, and nothing guarantees better at daily scale.
8. **Value.** This is the only remaining direction that tests something new about the trading concept. It is bounded to one premise, one primary test and no rules. Its most likely outcome is NOT ESTABLISHED for power reasons, and the owner should decide in advance whether that ends the project.

---

## 4. Recommendation and approval needed

- **Protocol S** is the more informative of the two, because it tests an unproven concept at the owner's own scale. Its limitation is statistical power, not design. **Approve it only if** the owner accepts in advance that NOT ESTABLISHED or CONTRADICTED closes the swing direction, and with it the project's price-action line.
- **Protocol R** adds little decision value. It cannot reopen the closed B1 line unless RECENT STRENGTH is reached, and even then regime dependence would remain. **Approve it only if** the owner wants the B1 V3 record completed.
- If both are approved, run S's outcome-blind feasibility step first. R is independent of S.
- I recommend leaving the 2025–2026 holdout untouched for both.

The owner decides on each protocol: approve S (and its frozen definitions), approve R, or approve neither. Nothing will be implemented or run until then.
