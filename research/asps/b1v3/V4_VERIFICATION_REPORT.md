# B1 V4: implementation verification and freeze

**Status**
- Revision 4 is integrated, verified and **frozen**. Every integrity check passed.
- No V4 historical evaluation has been run, and none is authorized. No V4 performance statistic was computed or reported. Continuation remains suspended.
- Development data (SPY/QQQ 2016–2021) was used only for:
  - reproducing the A0 × R3 baseline;
  - integrity testing.
- No restricted data was opened:
  - no reserved validation instruments;
  - no 2022–2024 reference data;
  - no 2025–2026 holdout;
  - no sealed chart-review materials;
  - no IWM files.
- No paid data. Market data stays gitignored.

**Next milestone:** authorization of the single comprehensive V4 historical evaluation defined in `b1v4_contract.json`.

---

## 1. What was implemented

| File | Role |
|---|---|
| `b1v4_rules.py` | Decision-time rules: protective stop, obstacles, targets, geometry, room, runner sizing, integer shares. Pure functions, unchanged in behavior from revision 4 |
| `b1v4.py` | Integration over the frozen engine: `b1v2.replay` and its order lifecycle, capped entry, and the `rev` R3 exit loop |
| `test_b1v4_rules.py` | 20 synthetic rule tests |
| `test_b1v4.py` | Synthetic exit-engine tests: 17 tests, one of them run over 200 random paths, for 217 test cases |
| `b1v4_verify.py` | Data-level integrity verifier. Output: `evidence/v4_verify/checks.json` |
| `b1v4_contract.json` | The frozen evaluation contract |

**What `b1v4.py` adds over the frozen engine**
- Controlling 1H/4H highs and lows from the frozen `lab5.events.structure_pass`.
  - The pass is asserted to reproduce the engine's own `cx.st1h` / `cx.st4h` states exactly.
- Decision inputs: the broken edge, ATR at k, breakout-bar low, the broken area's base, and controlling highs at the decision bar.
- The V4 plan, called through the engine's existing plan hook. The engine's own invalidation I is passed through, so A0 is reproduced bit for bit.
- `run_portions_v4`, a line-for-line copy of `rev.run_portions` plus:
  1. the thesis exit before any target fills;
  2. runner sizing when R3 would close the runner;
  3. pending partial closures at the next minute open.

**Flags:** `Flags.v4()` switches all nine V4 rules on. `Flags.a0()` switches them all off and restores A0's natural clause, 1R room rule and consolidation gate.

## 2. Test results

| Suite | Result |
|---|---|
| `test_b1v4_rules.py` (rule module) | **20 passed** |
| `test_b1v4.py` (exit engine) | **217 passed** |
| `b1v4_verify.py` (data-level) | **75 of 75 checks pass** (`all_pass: true`) |
| `run_tests.sh` (execution foundation, capped entry and earlier lab suites) | **56 passed; offline 26 passed** |
| b1v2 + b1v3 + sss_v1 suites, with data tests | **301 passed**; the 2 opt-in data tests (`NATRISK_DATA=1`, `REV2_DATA=1`) were then run explicitly: **5 passed** |

This suite collected `test_b1v4.py` before its random-path equivalence test was widened from 40 to 200 paths with nearer targets. The final file passes on its own (217 passed).

**Command:** run from `research/asps/source` with
`PYTHONHASHSEED=0 PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1`.

## 3. A0 × R3 reproduction with all V4 changes disabled

| Check | Setup | Portfolio |
|---|---|---|
| A0 intents equal `b1v2.intents_a` | ✓ | ✓ |
| Trade ledger equals the committed `evidence/c1/BASE_*_trades.csv.gz` exactly | ✓ (74 columns, 0 mismatches) | ✓ (74 columns, 0 mismatches) |
| Order ledger equals the committed `BASE_*_orders.csv.gz` exactly | ✓ (38 columns, 0 mismatches) | ✓ (38 columns, 0 mismatches) |
| Per-portion exits equal the frozen `rev.managed("R3")` path | ✓ | ✓ |

The ledgers are compared column by column, with NaN treated as equal, after the same CSV round trip and diagnostics as the committed files.

## 4. V4 mechanics audits

The V4 books were replayed in memory and audited. No outcome was computed. Every check below passes in **both** books.

**Plans** (236 setup plans, 241 portfolio plans)
- Stop never tighter than A0 (S ≤ S0).
- Stop never below the broken area's base, unless S0 requires it.
- Cap never looser than A0's: cap = close + 0.25·u.
- TP1 above the cap plus the trade-through.
- Swing cap holds at the cap.
- Whole-position structural reward W ≥ u.
- No obstacle inside supply (re-derived independently from the plan's zones and controlling highs).
- Targets ascending.

**Execution timing and entry caps**
- Every fill is exactly one minute after the decision.
- Fill = min(cap, open + 0.02) and never above the cap.
- Cancels only when open + 0.02 > cap.
- No trade in a reserved session.
- One fill per opportunity.
- Portfolio capacity (max_total, one position per instrument) holds at every submission.
  - The capacity checker itself first accepts the committed A0 portfolio.

**Exits**
- Portions sum to 1, and each trade's exit is the weighted portion exit. R = (exit − fill)/risk.
- Stop exits are at stop − slip on a low touch; stop gaps at open − slip when the open ≤ stop.
- Targets fill at the target price with the 0.01 trade-through. Targets fill in order.
- **Same-minute target/stop conflicts resolve as the stop.**
- The exit equals a brute-force first-touch scan of every portion, including the thesis signal.
- Thesis exit:
  - at the first accepted signal;
  - never after any target.

**Runner sizing** (sized events in both books)
- Kept weight ≤ remaining weight; never more exposure.
- New stop strictly tighter than the old one and strictly below the target-minute low.
- Planned protection ≥ need.
- Allocation across TP2/TP3 proportional to the original weights.
- **Pending partial closures fill at the next minute open − slip.**
- Stops never loosened.

**Exit paths exercised on data:**

| Path | Exercised |
|---|---|
| Stop | yes |
| Stop gap (overnight gaps included) | yes |
| Target | yes |
| Target gap | yes |
| No valid stop: runner closed | yes |
| Sized close | yes |
| Scheduled flat | yes |
| Thesis exit | **no** (see §6.4) |
| Fill beyond stop | **no** (covered synthetically) |

Per-path counts were reduced to these coverage flags in the record, because they are outcome-adjacent.

**Integer quantities**
- The 1R dollar budget at which each kept runner portion is at least one share has a median of about **$2.6**; the maximum is $6.4.
- Integer runner quantities are therefore practical at any realistic risk budget.
- The backtest itself remains fractional; integer accounting is a pre-registered report (contract, distinction 6).

## 5. Causality and perturbation

| Test | Result |
|---|---|
| **Decision causality with structure regenerated.** For 12 sampled decisions (filled, canceled and rejected, both instruments), minutes were truncated at the decision time, then rebuilt: bars, context, swings, zones, the 1H/4H structure pass and controlling levels, opportunities and intents. Decision inputs, zones and the plan were compared | **12 of 12 identical**, including rejection reasons |
| **Runner references.** For 31 sampled sized-runner events, every 15m and 5m bar after the event was perturbed, and the 15m fractals and the 5m tracker were regenerated | **31 of 31 unchanged** |
| **Thesis signal.** For 119 acceptance signals over the swing horizon, every 15m close after the signal bar was perturbed | **119 of 119 unchanged** |
| **One decision per opportunity.** T and I are constant for every V4 opportunity, so the frozen stale-rearm rule makes a rejection terminal | ✓ |

## 6. Defects found and fixed (no change to intended behavior)

1. **The rule module recomputed I.**
   - `b1v4_rules` recomputed I = edge − 0.25·ATR_k instead of using the engine's own value, a floating-point difference.
   - Fix: the engine's I is passed through. This was required for the exact A0 reproduction.
2. **Verifier defects in the audits themselves, not in the strategy:**
   - The portfolio-capacity audit was evaluated at the fill minute. The frozen engine checks at the submission minute. Corrected, and validated on the committed A0 portfolio.
   - The thesis perturbation mixed the setup trades with the portfolio book's legs. Corrected.
   - NumPy-boolean audit results were dropped from the official checks list. Corrected: 75 checks, previously 41 recorded.
   - Plan audits were missing ATR_q and the plan's zones. Both are now stored in the decision record.

No strategy rule, threshold or configuration was changed.

## 7. Disclosures

These are gap resolutions and observations. None changes a rule, and none requires a design decision before the evaluation. The owner may overrule any of them before authorizing the run, which would mean a new freeze.

1. **Bearish state with no protected high.**
   - Before the first bearish BOS there is no protected high. The controlling high is then the last swing high: the engine's nearest structural break level, and the level the spec already uses in bullish states.
   - Active at 191 of 513 V4 decisions.
   - Removing it changes the **targets of 5 plans and no accept/reject decision** (plan-level comparison, no outcomes).
2. **Bullish state with no protected low.** The controlling low is the last swing low. Lows are reported only.
3. **Thesis exit timing.** The open of the minute at t15[j] + 1 min, the frozen 1-minute latency convention.
4. **The thesis exit is almost unreachable under the specified levels.**
   - The test level (edge − 0.15·ATR_k) lies only about 0.15 ATR above the A0 stop.
   - In the in-memory replay, all 119 acceptance signals over the swing horizon came **after** the trade had already exited (stop, target or flat).
   - A direct scan found only 3 V4 setup trades with any test close before their exit. In each, the stop was hit 0–2 minutes later, before the confirming close.
   - The rule is implemented, synthetically tested and perturbation-tested. It is left unchanged, since changing it would be a new rule.
   - Expect "thesis exits" in the evaluation to be near zero. Its losses are taken by the protective stop.
5. **Fractional portions in the backtest.** The integer audit and the pre-registered integer accounting are described above.
6. **The evaluation reporting script is not yet written.**
   - It must be committed, with its SHA-256, before the authorized run.
   - It may compute only the contract's quantities and contains no strategy logic.

## 8. Frozen evaluation contract (summary of `b1v4_contract.json`)

**The run:** one run, `Flags.v4()`, on SPY/QQQ 2016–2021, setup and portfolio books, at base, stressed and 1.5× stressed costs, under the unchanged execution contract.

**Development criteria** (all must hold in both books):

| # | Criterion | Setup | Portfolio |
|---|---|---|---|
| 1 | Stressed expectancy | ≥ 0.1458R | ≥ 0.1603R |
| 2 | Stressed PF | ≥ 1.35 | ≥ 1.35 |
| 3 | Maximum drawdown | ≤ 22.45R | ≤ 18.64R |
| 4 | Positive years | ≥ 3 | ≥ 5 |
| 4 | Both instruments net-positive | yes | yes |
| 5 | Stressed net R without the top 15 winners | ≥ −21.01R | ≥ −19.45R |
| 6 | Net R at 1.5× stressed costs | > 0 | > 0 |
| 7 | Setup trades | ≥ 110 | |
| 8 | All integrity checks | pass | pass |

**Objectives** are reported against, unchanged: win rate 65–75%, stressed expectancy ≥ +0.30R, PF 1.75–2.0, drawdown ≤ 15R.

Passing the criteria permits only a request for separately authorized validation. It does not establish the objectives and is not promotion or a live-trading decision.

**Required distinctions** in the report (definitions in the contract):
1. **Entry quality vs nearer-target TP1 rates.** MFE/MAE and +1u before −1u in fixed A0 units; capped vs uncapped TP1; matched TP1 at A0's vs V4's price.
2. **Avoided unnecessary stop-outs vs extra losses on genuine structural failures.** Matched opportunities; failure defined as a 15m close below the area base.
3. **Runner retention vs overnight exposure.**
4. **Profitability vs sizing and R denominator.** R, u and constant-dollar units; price vs denominator decomposition.
5. **Whole-position profitability vs target-hit rates.**
6. **Practical integer runner quantities vs fractional positions.** $100 and $1,000 per 1R, rounded down.

The setup and portfolio books are reported separately, each with MFE and MAE.

## 9. Checksums and freeze

**Implementation checksums:** `b1v4_freeze.sha256`, which covers the spec, rules, integration, tests, verifier, contract and `checks.json`, plus the frozen engine dependencies.

**Frozen commit:** `d6c78ef12c1204dfebe0fd0ed39ab002f86454b6`. Every checksum in `b1v4_freeze.sha256` was verified against that tree with `sha256sum -c`.
