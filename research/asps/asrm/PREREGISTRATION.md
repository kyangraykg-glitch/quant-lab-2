# ASPS: Adaptive Structural Rejection Model (ASRM) pre-registration

Registered 2026-12-10, before any ASRM recognition count, feasibility tabulation or outcome. There is exactly one configuration, with no sweeps or variants. `freeze.json` is the binding specification. This document explains it, and the run scripts record its SHA-256.

## Why this pathway

The H2 assessment found that box-first range recognition comes too late. A range is established after about 75% of its observed life, the stops it implies are wide (median ρ 2.46 ATR, mostly from boundary construction), and "transition" is a residual category. ASRM reverses the order:

1. the area is known first;
2. the interaction is the event;
3. the invalidation is the local 15m rejection low of that event.

Context only gates which areas may be faded: trend pullback, defended range boundary, or a stronger area in transition. It does not require a symmetric four-swing box.

## Lifecycle (bullish; the bearish mirror is recognised and logged only)

At completed 15m bars, every input is known at the bar's close.

| Stage | Exact rule |
|---|---|
| Significant area | A zone in the existing inventory at the previous close `Z[k-1]` with strength ≥ 2 and `hi < close[k-1]`. It must contain (inclusive) a support reference alive at `k-1`: a 1H swing low (30 sessions), a 4H swing low (60 sessions), PDL or PWL. Transition context additionally needs strength ≥ 3. |
| Arming (approach from distance) | Some close ≥ area hi + 1.0 ATR within the 26 bars before `k`. The close must come after the end of any earlier interaction with an overlapping area (0.25 ATR tolerance). |
| Interaction | The first bar `k` whose low ≤ area hi. With several candidates, the highest armed area that has a reference wins. The area is frozen at `k`. Id = `instrument\|B\|t[k]`. One active interaction per instrument and side. |
| Interaction end | Close < area lo − 0.25 ATR (area broken, checked first, start bar included); 26 bars without recovery; the session's last bar; or the decision. |
| Local rejection | The interaction's extreme `i` (min low over `k..q`, earliest on ties) must be a confirmed 15m 2-bar fractal low, confirmed at `i + 2 ≤ q`. A lower low replaces it; an unrelated older fractal is never used. |
| Local lower high | The most recent confirmed 15m fractal high `h` with `i − 26 ≤ h ≤ i − 1`: the last pivot high of the decline into the low. |
| Structural recovery | The decision bar `q` is the first bar with a confirmed local low, an available lower high and `close[q] > H[h]`. |
| Context at `q` | See below. |
| Readiness | Eligible non-reserved session, not the session's last bar, 09:45–15:30 ET, and `t + 1 min ≤ flat − 60 min`. |
| Plan | See below. |

### Context (strategy.engine router; exact, causal at the decision bar)

**Exclusions, applied to every context:**
- router trend with a bearish st1h (opposing 1H trend);
- st1h bearish and st4h bearish;
- 4H strongly bearish: st4h bearish and the close below the midpoint of the latest confirmed 4H swing range, or bearish structure alone if that range is unavailable.

**Contexts:**
- **Trend** (router trend, st1h bullish): the protected 1H swing low must exist, and local low ≥ lo1h − 0.25 ATR.
- **Range** (router range): a confirmed 1H swing range lo1h < hi1h; area lo ≤ lo1h + (hi1h − lo1h)/3 and area hi ≥ lo1h − 0.25 ATR.
- **Transition** (router transition): area strength ≥ 3. The recovery close above the lower high is the local bullish evidence. A transition is not read as a reversal: it uses the local target hierarchy only.

### Risk, targets and execution

- **Stop:** local low − 0.05 ATR (the existing buffer). This is the natural stop and is never widened.
- **ρ:** close + 0.02 − stop.
- **Minimum-risk protection:** reject when close − stop < max(0.4 ATR, $0.20). It is measured from the decision close. This is the existing `stop_floor_atr` / `stop_floor_usd` check. The frozen engine's extra 1-ATR minimum (`close − stop ≤ ATR` rejects) is **not** inherited.
- **Maximum risk:** reject when ρ > 2.5 ATR (the existing swing cap).
- **Cost:** reject when 0.04/ρ ≥ 10%.
- **Target hierarchy:** the nearest of:
  1. the lower edge of the nearest significant zone above the close and above the frozen area;
  2. hi1h, hi4h, PDH or PWH above the close;
  3. the 1H range midpoint, in range context only.

  Reject when there is no candidate, the distance is ≤ 0, or the distance is < 0.5ρ. The target is fixed.
- **Entry:** cap = close + 0.25ρ. Cancel if the arrival open + 0.02 > cap; otherwise fill at open + 0.02. This is the corrected capped contract; see `../EXECUTION_CONTRACT_NOTE.md`.
- **Engine:** `h1.replay_generic` (the frozen replay logic) with `h1.exit_same_session`. It keeps:
  - the 1-minute latency;
  - the fixed stop and target, with stop-first ordering;
  - conservative target fills and adverse stop gaps;
  - same-session liquidation at the calendar-aware flat bar;
  - planned-R sizing on ρ;
  - portfolio capacity of 1 per ETF and 2 in total.

  It has no EMA exit (frozen), no partials, no breakeven, no trailing and no overnight holds.

### Diagnostics (descriptive only, never filters)

- 15m and 5m EMA5/9/20 order;
- al15 at the start and at the decision, and the number of al15 changes;
- the decision candle (body, close location, range/ATR, adverse wick);
- the local-low bar's rejection wick and close location;
- confirmation delay in bars and minutes, displacement, close beyond the lower high, lower-high height;
- target room, cost/ρ, and stop distance relative to the area.

## Evaluation methodology

1. **Outcome-blind feasibility** on 2016–2021 (`feasibility.py`). It produces:
   - interactions, areas, recovery events and attrition;
   - qualified opportunities by context, ETF and year;
   - delay, displacement, stop, target room and cost;
   - the diagnostics;
   - deterministic causal charts: the first qualified decision per ETF in 2016, 2018 and 2020, with nothing drawn after the decision bar.

   `feasibility.py` also verifies every bullish decision:
   - the area is in `Z[k−1]` with a reference, and the arming close precedes `k`;
   - the low is the interaction extreme and a fractal;
   - the lower high is the latest fractal high in the window;
   - confirmations come at or before the decision;
   - no earlier recovery close was missed;
   - the stop equals local low − buffer.

   `check_prefix_asrm.py` checks prefix invariance on SPY 2016–2017.
2. **Stop rule:** if there are fewer than 100 distinct qualified opportunities, or fewer than 25 per ETF, or causal verification fails, stop without computing profitability.
3. **Profitability, once** (`run_asrm.py`): the setup book, plus the chronological portfolio, which decides promotion. The gates are:
   - ≥ 100 trades and ≥ 25 per ETF;
   - stressed win rate ≥ 65%;
   - stressed expectancy > 0 on SPY, QQQ and pooled;
   - week-block 95% CI lower bound > 0;
   - PF ≥ 1.20;
   - ≥ 4 of 6 positive years;
   - realized DD ≤ 37.82R and marked DD ≤ 39.48R;
   - beats the random benchmark.
4. **Random benchmark** (frozen in `freeze.json`). Random decision bars on the same ETF within ±10 sessions, passing readiness and having the same area-free context label (exclusions applied). Each uses the trade's own ρ and target distance, the 0.25ρ cap and the same engine and costs. Seed 20261211, 2,000 replications. It passes if the ASRM expectancy exceeds the 95th percentile of the random means.
5. **Reference period:** only if every gate passes. The frozen code runs once, unchanged, on 2022–2024, reported as previously examined reference data, not independent out-of-sample evidence.

## Files

- `asrm.py`: recognition, context, plan, intents and replay.
- `test_asrm.py`: synthetic lifecycle, end-condition, arming, prefix, context, mirror, plan and capped-execution tests.
- `feasibility.py`: the outcome-blind audit, verification and charts.
- `check_prefix_asrm.py`: the prefix-invariance check.
- `run_asrm.py`: the conditional profitability run, gates and random benchmark.
- `freeze.json`: the binding specification.
