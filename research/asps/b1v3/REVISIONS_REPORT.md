# B1 V3 breakout revisions: evaluation report

**Basis**
- Owner directive: "B1 V3 — Corrective Review Decisions and Evaluation Authorization".
- Rules frozen before outcomes at `560a421` (`REVISIONS_SPEC.md`, `revisions_spec.json`/`.sha256`; the hashes still verify).
- Runner: `rev_run.py` (committed before the run at `84d47ba`).
- One run. Evidence: `evidence/revisions/`.

**Scope**
- SPY/QQQ 2016–2021 development data with reserved-session masks; long breakouts (setup A) only.
- Three-session holding; corrected execution; stressed costs.
- No validation, reference or holdout data was accessed; no sweeps.

**Status:** research only. Nothing is promoted. No continuation development or live trading. Stopping here for independent review.

## 1. Verification (all passed)

| Check | Result |
|---|---|
| `rev.intents(ema_gates=True)` reproduces A0 intents | exact |
| R0 reproduces Phase 2 T (setup) and C\* (portfolio) | exact on instrument, opp, t, e, xi, fill, exit, why, R |
| R1 reproduces Phase 2 MT (setup) | exact |
| R0–R3 use identical entries (setup book) | yes, 153 trades |
| Every structural stop is below the low of the target minute (activates at k+1) | yes |
| Every new stop is strictly tighter than the current stop | yes |
| Protected net R > 0 after TP1; increases after TP2 | yes, all events |
| Portions sum to 1; initial stop and size unchanged | yes |
| Future-data perturbation: bars after t₀ (5m OHLC and 15m closes) replaced with nonsense; selected reference unchanged | 40/40 sampled stop events |
| Reserved sessions, duplicates, latency, fill ≤ limit | pass, all books |
| Unit tests (`test_rev`, `test_phase2`, `test_phase1`, `test_stage1`) | 22/22 |

**Correction made after the run (descriptive only).** The `giveback_tp1_trades_R` field in `results.json` used the inherited `trade_diagnostics` MFE. That MFE is capped at TP1 whenever the first exit is a target, so the field does not measure runner giveback.
- It is superseded by `giveback_uncapped.json` (`rev_post.py`): uncapped high from entry to the last portion's exit.
- No rule, selection or class depends on it.

## 2. Results

All figures are stressed net R on the planned ρ. "Prof %" is the share of trades with net R > 0.

### Management ladder, A0 entries, setup book (153 identical entries)

| Arm | Net R | Exp | PF | Prof % | TP1 | TP2 hit (of trades with TP2) | TP3 hit | Max DD (realized / marked) | Underwater days | + years | Avg win / loss |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (Phase 2 C\*) | +5.86 | +0.038 | 1.07 | 49.7 | 55.6 | 36.0 | – | 20.9 / 22.8 | 1,846 | 4 | 1.15 / −1.06 |
| R1 (no EMA exit) | +8.22 | +0.054 | 1.10 | 48.4 | 56.2 | 37.8 | – | 21.8 / 23.7 | 1,772 | 4 | 1.24 / −1.06 |
| R2 (halves + hierarchy) | +8.71 | +0.057 | 1.11 | 56.2 | 56.2 | 25.2 | – | 22.6 / 24.7 | 1,772 | 4 | 1.03 / −1.19 |
| R3 (thirds, progressive) | +14.65 | +0.096 | 1.19 | 56.9 | 56.2 | 21.6 | 13.3 | 22.4 / 24.5 | 1,709 | 3 | 1.08 / −1.20 |

### Portfolio book (1 per instrument, 2 total)

| Arm | n | Net R | Exp | PF | Prof % | Max DD | + years |
|---|---|---|---|---|---|---|---|
| R0 | 145 | +8.02 | +0.055 | 1.11 | 50.3 | 16.6 | 5 |
| R1 | 145 | +10.38 | +0.072 | 1.13 | 49.0 | 18.0 | 5 |
| R2 | 146 | +10.34 | +0.071 | 1.14 | 56.8 | 18.8 | 4 |
| R3 | 146 | +16.10 | +0.110 | 1.22 | 57.5 | 18.6 | 5 |
| N0 | 295 | −1.65 | −0.006 | 0.99 | 47.5 | 26.3 (not recovered) | 4 |
| N1 | 295 | −2.15 | −0.007 | 0.99 | 45.4 | 35.1 (not recovered) | 4 |

### Frozen comparisons
Class from week-block bootstrap (2,000 resamples, seed 7), plus guards.

| Comparison | Δ net R | 95% CI | Class | DD not deeper | + years not fewer | Prof % not lower |
|---|---|---|---|---|---|---|
| R1 vs R0, setup (owner decision; reproduction) | +2.36 | [−2.84, +7.85] | directionally | ✗ | ✓ | ✗ |
| **R2 vs R1, setup** | +0.48 | [−8.43, +11.24] | directionally | **✗** (22.58 vs 21.84) | ✓ | ✓ |
| R3 vs R2, setup | +5.94 | [−1.54, +14.43] | directionally | ✓ | **✗** (3 vs 4) | ✓ |
| R3 vs R1, setup (descriptive) | +6.43 | [−4.96, +18.29] | directionally | ✗ | ✗ | ✓ |
| **N1 vs R1, setup** | −16.02 | [−48.34, +16.69] | not supported | ✗ | ✓ | ✗ |
| N1 vs R1, portfolio | −12.53 | [−44.01, +19.34] | not supported | ✗ | ✗ | ✗ |
| N0 vs R0, setup / portfolio | −12.80 / −9.67 | | not supported | ✗ | ✗ | ✗ |
| COMBO (= R1) vs R0, portfolio | +2.36 | [−2.84, +7.85] | directionally | ✗ (18.03 vs 16.60) | ✓ | ✗ |

**Frozen selection outcome**
- **M\* = R1.** R2 failed the drawdown guard by 0.73R, so R3 was not reached in the sequence.
- **E\* = A0.**
- **COMBO = A0 × R1**, the Phase 2 MT path.

No arm meets the governance targets (65–75% win rate, +0.30R expectancy, PF 1.75–2.0, DD ≤ 15R). The closest is R3 portfolio: 57.5% / +0.110 / 1.22 / 18.6R.

### Stop hierarchy on real runs (setup book)

| | R2 after TP1 | R3 after TP1 | R3 after TP2 |
|---|---|---|---|
| Kept on 15m reference | 27 | 23 | 5 |
| Kept on 5m expansion reference | 16 | 12 | 5 |
| Closed (no valid stop) | 14 | 24 | 3 |
| Protected net R, median (sum) | +0.32 (+13.2) | +0.28 (+9.4) | +1.06 |
| Remaining risk, median | 0.20R | 0.23R | |

- The pre-freeze feasibility counts were R2 30/18/16 and R3 22/14/28.
- The real-run counts are lower mainly because of the 7 trades where TP1 and TP2 filled in the same minute, leaving no runner to protect.

### Profit protection and missed winners (setup book)

| | R1 | R2 | R3 |
|---|---|---|---|
| Trades reaching TP1 then ending at a net loss | 13 (−4.40R) | 1 (−0.49R) | 0 |
| Runner portions stopped, then target reached later in the window (premature) | 21 | 25 | 35 |
| Runner portions closed for no valid stop, then target reached later (missed) | – | 10 | 29 |
| Giveback, TP1 trades, uncapped MFE − realized: median (sum) | 0.58 (81.0) | 0.50 (66.4) | 0.41 (65.1) |

### EMA-free entries
Matched by opportunity in the setup book.

**Matched trades**
- All 153 A0 trades are retained.
- 151 are identical. In 2, the EMA-free path fills on an earlier row of the same opportunity, Δ +0.84R.
- No A0 winner is lost.

**Added trades**
- 155 trades: 64 winners, −16.85R (R1 management).
- By instrument, N1 against R1: QQQ −26.47R vs +1.65R; SPY +18.67R vs +6.57R.

**Newly admitted trades, by the gate they would have failed** (groups overlap; each of the 155 fails at least one)

| Removed gate | n | Net R | Prof % | TP1 % |
|---|---|---|---|---|
| 1H "structure AND EMA against" rejection (Q1) | 63 | −12.17 | 39.7 | 47.6 |
| 15m EMA momentum / warm-up | 98 | −16.81 | 37.8 | 43.9 |
| Displacement (close − EMA20 ≥ 0.5 ATR) | 111 | −14.12 | 39.6 | 45.9 |
| **EMA-classifier consolidation state (Q2)** | **21** | **+7.01** | **61.9** | **61.9** |

## 3. Critical audit, after the run
1. **The R2 rejection is narrow.**
   - The DD guard failed by 0.73R on a 22R drawdown, and the Δ of +0.48R is noise (CI ±10R).
   - The frozen rule is applied as written. The outcome itself is effectively neutral, not negative.
2. **R3's improvement is not robust.**
   - The setup gain over R2 sits in 2019 (+3.1) and 2020 (+2.7); 2018 is worse (−1.6), turning the 2018 setup year negative (−0.1).
   - The bootstrap CI includes zero.
   - It closes 24 of 59 runner sets at TP1 (41%). It records 29 missed targets after closure and 35 premature runner stops.
   - Its higher total comes from portions banked at TP1/TP2 and from fewer TP1-then-loss trades, not from reaching TP3 (13%).
3. **The hierarchy protects profit but costs runners.**
   - TP2 attainment drops from 37.8% (R1) to 25.2% (R2): many runners are now stopped at a structural swing that price later reclaims.
   - Average loss deepens (−1.06 → −1.19) because the small TP1-then-loss trades become wins. The losers that remain are mostly full-stop losses.
4. **EMA-free entries add losers, not opportunity.**
   - Admitted trades, in aggregate: 41% profitable, −16.9R.
   - QQQ concentrates the damage. SPY benefits, which is contradictory evidence worth review, not adoption.
   - The consolidation-state gate (Q2) is the exception: 21 trades, +7.0R, 62% profitable, 2018–2021 only because the classifier was unavailable in 2016.
   - This was not a frozen arm, so it is not adoptable from this run.
5. **Recurring problems shared by every arm**
   - 2016: −12 to −16R in all A0 arms.
   - The 2016 → 2019 drawdown, about 1,700–1,850 underwater days.
   - Drawdown is 16.6–22.6R, above the 15R target.
   - None of the revisions addresses the 2016 regime.
6. **Integrity notes**
   - Stop selection uses only bars closed at or before t₀ (perturbation 40/40).
   - Same-minute TP1/TP2 is handled sequentially and conservatively.
   - Portfolio trade counts differ by 1 for R2/R3 because capacity frees earlier when runners close sooner.
   - 15m fractal confirmation uses the precomputed `frac` arrays: the perturbation does not regenerate them, but they are confirmed by `lc` close time ≤ t₀.

## 4. Retain / change / reject

| Revision | Decision | Evidence |
|---|---|---|
| Remove the 15m EMA exit (R1) | **Retain** (owner decision) | +2.36R, directionally supported. Regressions flagged: DD +0.9R (setup) / +1.4R (portfolio); profitable % −1.3 pts; 13 TP1-then-loss trades |
| Structural runner-stop hierarchy after TP1 (R2) | **Change: review** (rejected by frozen guard) | Prof % 48.4 → 56.2; TP1-then-loss 13 → 1; median protected +0.32R. But TP2 attainment −12.6 pts, DD +0.73R, Δ ≈ 0 |
| Thirds with progressive stops (R3) | **Not eligible** (sequence); descriptively the strongest | +14.65 / +16.10R, 57% profitable, 0 TP1-then-loss. Fewer positive setup years, 41% runner closure at TP1, gain concentrated in 2019–2020 |
| Remove the 1H structure-and-EMA rejection (Q1) | **Reject** | 63 added trades, −12.2R |
| Remove 15m EMA momentum / warm-up gate | **Reject** | 98, −16.8R |
| Remove displacement gate | **Reject** | 111, −14.1R |
| Remove EMA-classifier consolidation gate (Q2) | **Change: candidate for a separately frozen test** | 21, +7.0R, 62% profitable; small n, no 2016 data |
| EMA-free entries as a whole (N1) | **Reject** | −16.0R vs A0, DD 42.4 vs 21.8R (setup), not recovered |

## 5. Questions for independent review
1. **R2 vs the guard.** Should the frozen guard rejection of R2 stand, given that it failed by 0.73R with Δ ≈ 0, or should the profit-protection evidence matter more than the drawdown tie?
2. **The R3 path.** R3 was not reached because R2 failed. Should a future cycle test R3 directly against R1 under a new frozen rule? Descriptively that comparison fails two guards.
3. **The Q2 consolidation gate.** Should its removal alone be frozen and tested as a single entry change (A0 minus the consolidation gate)?
4. **The SPY/QQQ divergence** under EMA-free entries.
5. **The 2016 regime**, which dominates the drawdown in every arm.

## Files
- **Code:** `rev.py`, `rev_run.py`, `rev_post.py`, `test_rev.py`.
- **Spec:** `REVISIONS_SPEC.md`, `revisions_spec.json`/`.sha256`.
- **Evidence:** `evidence/revisions/`, containing:
  - trade and order ledgers per arm and book;
  - opportunity matches;
  - `results.json`, `giveback_uncapped.json`;
  - `charts/equity_setup.png`, `charts/equity_portfolio.png`;
  - `SHA256SUMS`.
