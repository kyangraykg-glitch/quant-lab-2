# B1 V3 Configuration N: frozen rules, acceptance criteria, result tiers and diagnostics (before outcomes)

**Basis**
- Owner directive "B1 V3 — Profit Concentration and Natural-Risk Evaluation Amendment", §1 and §4.
- Proposal: `EA_AUDIT_REPORT.md` §8 (`03490c6`).
- This file, `n_spec.json`, `natrisk.py` and `test_natrisk.py` are committed and pushed **before** the run. The hashes are in `n_spec.sha256`.

**Scope (unchanged)**
- SPY/QQQ 2016–2021 development data, reserved-session masks for entries.
- Long breakouts, setup A immediate rows only; continuation suspended.
- Corrected execution, three-session hold, base ($0.02) and stressed ($0.04) round-trip costs per share.
- Portfolio: 1 position per instrument, 2 in total.
- **One run. No sweeps.** No other configuration.

## 1. Configuration

| Arm | Entries | Plan | Management |
|---|---|---|---|
| **BASE** (A0 × R3) | `b1v2.intents_a` | `b1v2.plan_for` (`capped.capped_plan` over `model.price_plan`) | `rev.managed("R3")` |
| **N** (A0 × R3, N plan) | identical | `natrisk.configuration_n()`: for setup A immediate rows, `model.price_plan` with **only** the `close − stop ≤ ATR15` clause removed | identical |

**The change, exactly**
- Before: reject if `close − stop ≤ ATR_q` **or** `close − stop < max(0.4·ATR_q, $0.20)`.
- After: reject if `close − stop < max(0.4·ATR_q, $0.20)`.
- Here `stop = I − 0.05·ATR_q` and `close` is the decision (trigger) close.

**Unchanged:** A0 recognition, every EMA gate, extension ≤ 0.5 ATR, candle acceptance, the stop, the stop floor, the 2.5 ATR swing cap, the room rule, the limit, the 0.25R cap, TP1 = 1R, R3 targets and stops, rearm, duplicates, decision window, costs, sessions and portfolio limits.

**Not added:** no replacement risk threshold, no cost filter, no structural or overnight rule, no EMA change, no lower-timeframe entry rule. `model.price_plan`, `capped.py`, `b1v2.py` and `rev.py` are not modified.

**Outcome-blind expectation** (from `evidence/ea_audit/geometry_rows.csv.gz`): 54 A0 decision rows failed only the natural minimum; 14 of those still fail the floor. So up to **40** first-bar rows newly qualify, before duplicate, capacity and arrival effects.

## 2. Verification (before any comparison is used)
- `test_natrisk.py`: with the clause kept, the wrapper reproduces `model.price_plan` and `capped_plan` exactly (synthetic grid and every A0 decision row).
- BASE reproduces the committed `evidence/c1/BASE_{setup,portfolio}_trades.csv.gz` on `phase1.COLS`. **If not, the run stops.**
- Every N plan that differs from BASE is a row BASE rejected with the natural-minimum reason.
- Stop-event audits (N setup book):
  - stop below the event-minute low;
  - stop strictly tighter;
  - protected net R > 0 after TP1 and increasing after TP2;
  - portions sum to 1.
- Perturbation with regeneration of the 15m fractals and 5m swings: 40 sampled stop events, references unchanged.
- No entry on a reserved session; no duplicate (instrument, opp); latency 1 minute; fill ≤ limit.

## 3. Attribution (N vs BASE, each book)
| Class | Definition |
|---|---|
| unchanged | same (instrument, opp, entry minute) |
| moved | same opportunity, different entry minute |
| new | opportunity absent from BASE |
| lost | BASE trade absent from N (e.g. duplicate window, capacity) |

**N-only trades** = new + moved, setup book.

## 4. Frozen acceptance criteria (benchmark promotion)
N **qualifies for promotion to the development benchmark** only if **all ten** hold.

**Setup book, N vs BASE**
1. `phase1.weekly_diff` class is "supported" or "directionally supported" (week-block bootstrap, 2,000 resamples, seed 7).
2. Realized maximum drawdown not deeper.
3. Number of positive years not fewer.
4. Profitable-trade percentage not lower.
5. Net expectancy per trade (stressed) not lower.
6. N-only trades: aggregate net R > 0 after stressed costs.

**Portfolio book, no material deterioration**
7. Δ net R ≥ 0.
8. Realized maximum drawdown no more than 1.0R deeper.
9. Number of positive years not fewer.
10. Profitable-trade percentage no more than 1.0 percentage point lower.

**No guard is relaxed retrospectively.** Promotion here means "replaces A0 × R3 as the development benchmark". It is not validation, and it is not authorization for anything else.

## 5. Frozen result tiers (reported separately; a promotion failure does not by itself reject the hypothesis)
| Tier | Rule |
|---|---|
| **A. Qualifies for benchmark promotion** | All ten criteria in §4 hold |
| **B. Statistically supported improvement** | Setup-book `weekly_diff` class = "supported": Δ > 0, expectancy not lower, and the 95% CI lower bound > 0. Reported as a flag, independent of tier A |
| **C. Hypothesis status** (exactly one) | **Directionally useful research finding:** setup class "supported" or "directionally supported" **and** N-only net R > 0 (stressed). **Rejected:** setup Δ net R ≤ 0 **and** N-only net R ≤ 0 (stressed). **Inconclusive:** anything else |
| **D. Quality of the added exposure** (exactly one, N-only setup trades vs all BASE setup trades, stressed expectancy) | **Comparable or better quality:** N-only expectancy ≥ BASE expectancy. **Positive but lower quality:** 0 < N-only expectancy < BASE expectancy. **Low-quality exposure:** N-only expectancy ≤ 0. Within low quality it is labelled **cost-dominated** if N-only gross expectancy > 0 |

Tier D answers the directive's question: does removing the restriction improve directional performance, or merely add exposure to low-quality trades?

## 6. Pre-registered diagnostics (descriptive only; no threshold or filter is derived from them)

**Populations**
- **(a) Newly admitted decision rows:** outcome-blind N decision rows that produced a plan where BASE gave the natural-minimum rejection. Counts, states (filled, canceled, duplicate, capacity) and the distributions below that do not need outcomes.
- **(b) Executable fills:** N-only trades (new + moved), compared with the BASE trades, setup book and portfolio book.

**Measures**
- Gross R, base-cost net R (`base_R`), stressed net R (`net_R`): sum, expectancy, profitable %, PF.
- **Friction bands** by stressed round-trip cost / planned risk (`0.04 / risk`):
  - **< 5%**
  - **5% to < 10%**
  - **≥ 10%**

  In each band: n, gross, base and stressed sums and expectancy. The same bands are also reported for the BASE trades.
- Share of trades never reaching **+0.25R** and **+0.5R** (MFE < 0.25R, MFE < 0.5R).
- **Initial stop-out frequency:** trades with no TP1 whose exit is `stop` or `stop_gap` on every portion.
- **Ordinary correction vs structural failure**, among initial stop-outs:
  - *structural failure:* a completed 15m close below the broken edge between the fill and the stop;
  - *ordinary correction:* no such close.
  - Reported with whether the TP1 price traded later in the three-session window (same definitions as `ea_audit.py`).
- **Entry distance above the broken boundary** (ATR15 at decision): breakout close, trigger close, fill.
- **Actual vs planned risk:** (fill − stop) / planned risk, and net R on actual fill-to-stop risk.
- MFE / MAE medians; average win and loss; holding minutes; overnight before TP1.
- **By instrument and by year.**

**Also reported (no criterion attached)**
- Benchmarks A0 × R1 and A0 × R0, as committed.
- Exits on reserved sessions, listed separately for BASE and N (current contract: entries only are masked).
- Portfolio capacity exclusions.
- Lost trades and their R.

## 7. Governance
- One run. If the run stops on a verification failure, the cause is reported and the configuration is not changed.
- C1's frozen rejection stands. R3 is unchanged. Continuation stays suspended.
- Results are in-sample development evidence. **54 of the newly admitted rows were seen, outcome-blind, in the audit, and A0 outcomes were seen in earlier cycles.**
- No further configuration follows without owner authorization.
