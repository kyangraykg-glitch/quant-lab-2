# Lab 5, Stage 0 report: pre-registration

2026-12-08, branch `lab5`. Updated for **Stage 0 revision 2** (same day). The owner approved rules
v1.0, the plan, the chart-review pass thresholds and every Q default except five, which were
revised and are now applied. **Stopped at gate G0: awaiting the go-ahead for Stage 1A** (and
confirmation of the new gaps Q45 to Q49). Stage 1A has not started.

**Stage 0 revision 2 (owner review):**
1. **Q31:** price adjustment `split` only (no dividends): levels use traded prices; outcomes are price
   moves; the split check is kept; Labs 2 to 4 used `all`, so Lab 5 data never mixes with their caches.
2. **Q4, Q36:** a definition's thresholds (S2 k, S3 k, S6 size) are measured in the Wilder ATR(14) of
   the bars the definition runs on (ATR1h, ATR15, ATR5, ATR4h), at the confirming bar's close.
   Everything else stays in ATR15. New gaps Q45 and Q46.
3. **Q27:** chart sample 10 bullish, 10 bearish, 4 no-majority; the 4 are reported separately from
   the 20 clear ones. New gaps Q47 and Q48.
4. **Q5:** e = the minute of the extreme inside the extreme bar (ties to the first minute); lag =
   c - e; the bar-close lag is a secondary column. New gap Q49.
5. **Q26 (and Q24):** cost formulas written with units; new `lab5/costs.py` (pure functions) and a
   hand-example test (ATR15 0.60, F 1: stress 0.0667, base 0.0333 ATR15).
- **Q14** recorded, default unchanged: the H6 control need not follow a break (plan disclosure D6).

**Stage 0 revision 1: S1, S3, S4 and S6 come from proposal Revision 1** (the owner-approved
version), replacing the draft's proposals. S0 is unchanged apart from wording; S2's grid is
k = 1, 2, 3; S5 is plain nested pivots. Three trend readings (default: last two pivots). Stage 1A
compares the seven definitions at their defaults only. Q1 and Q2 resolved. The 84-test list is
unchanged throughout.

## Files written
| File | What it is |
| --- | --- |
| `docs/lab5_proposal_rev2.md` | The approved proposal, moved unchanged from the repository root (the Stage 0 prompt names this path) |
| `docs/rules_lab5.md` | Rules v1.0, approved with five revised Q defaults: conventions, S0 to S6 from proposal Revision 1 with grids and Stage 1A defaults, three trend readings, the six event families, outcome, controls and matching, lag and move before usable, statistics, power gate, stability, chart review, prospective layers, costs with units; Q1 to Q49 |
| `config/lab5.yaml` | Every Lab 5 number; futures commission `null`; YAML trap words quoted |
| `results/lab5_plan.md` | Pre-registered plan v1.0: decisions, disclosures D1 to D6, budget, the 84 tests (one row each), decision rules, label ladder, gates G0 to G5, freeze rule, approval box |
| `results/lab5_ledger.json` | New ledger: 480 prior counted tests by lab, Lab 2's holdout run, earlier-tests policy and the unselected stricter option, budget 84 (running total 564), data layers, lock, `runs: []` |
| `lab5/config.py` | Loader that fails on any missing or empty key (only `costs.futures.commission_per_side` may be null), the 84-test list generator, the rules-hash check |
| `lab5/safety.py` | Lock: refuses requests ending after 2024-12-31 16:00 ET unless the unlock flag, a matching Lab 5 frozen spec (tagged `lab: "lab5"`, naming the current rules hash) and no ledger run for it; also refuses other symbols and starts before 2016-01-04. Reuses `lab2.safety` (imported, not edited) |
| `lab5/costs.py` | Cost formulas with units (round trip, cost in ATR15, delta, economic value and the 2x check); pure functions, no data |
| `scripts/lab5_hash.py` | Checks by default and exits 1 on a mismatch; `--write` records new hashes |
| `results/rules_lab5.sha256` | Hashes below |
| `tests/test_lab5_stage0.py` | 32 tests |

## Hashes (`results/rules_lab5.sha256`)
```
4d1bddee1321c2d3e89a978368bbdbae1b73f2f7872a712b1552b7eb8bce99a6  docs/rules_lab5.md
f568a28264d2169f7fdd905490f740ba683d3bb493dae0a8a8de993ced16245c  config/lab5.yaml
cbe2eaa6376c0a6238c0fbd3197c1dcfe647d525c8cb3c78f0f77970f8a7305e  results/lab5_plan.md
```
Lab 5 hashes the whole config file (Lab 4 hashed one block). Superseded: Stage 0 (rules 9fec5b07..., config 8e0306c6..., plan a05aae24...) and Stage 0 revision 1 (rules 8fa4bace..., config 84aad259..., plan 8a496502...).

## Open questions (full table in rules section 14)
The owner approved every default except the five revised below. The full table (Q1 to Q49) is in
`docs/rules_lab5.md` section 14.

**Revised by owner review (2026-12-08), old and new default:**

| # | Gap | Default |
| --- | --- | --- |
| Q4 | S2 reversal measured on closes or extremes; ATR unit | **Revised by owner review (2026-12-08).** Old default: bar low (high) of the structure timeframe against ATR15 at that bar's close. New default: bar low (high) of the structure timeframe against ATR_tf, the Wilder ATR(14) of the bars the definition runs on (ATR1h for 1h, ATR15 for 15m, ATR5 for 5m), at that bar's close |
| Q5 | Extreme time e and lag units | **Revised by owner review (2026-12-08).** Old default: e = close of the extreme bar; lag in elapsed regular-session minutes. New default: e = the timestamp of the 1-minute bar that contains the swing's extreme price, inside the extreme bar, ties to the first minute; lag = c minus e in elapsed regular-session minutes; the bar-close-based lag is a secondary column |
| Q26 | Economic value cost per event | **Revised by owner review (2026-12-08): units stated explicitly.** Old default: 2c / (F x ATR15(t)) per event; gate at the stress cost. New default: cost per side 1 cent (base) or 2 cents (stress) per real share; round trip 2 x 1 = 2 cents (base) and 2 x 2 = 4 cents (stress) per real share; one event's cost in ATR15 = round-trip cents / (F x ATR15(t) in cents), F the split factor at the trade time; V subtracts the round-trip cost once, and the 2x check subtracts twice the base round trip (= the stress round trip), which must stay positive; delta (Q24) = 2 x the mean stress round-trip cost in ATR15. Example: ATR15 = 0.60, F = 1: stress 0.0667, base 0.0333 ATR15 |
| Q27 | Trend state for drawing chart times | **Revised by owner review (2026-12-08).** Old default: 12 bullish and 12 bearish by the majority (4 of 7) of the default definitions; no majority, redraw. New default: 10 bullish, 10 bearish (4 of 7 majority) and 4 with no majority (neither side reaches 4 of 7); fixed seed, at least 2 per year where possible, 10:30 to 14:30 ET, alternating SPY and QQQ, date hidden, truncated at t, as before |
| Q31 | Price adjustment | **Revised by owner review (2026-12-08).** Old default: `all` (splits and dividends), as Labs 2 to 4. New default: `split` only (levels at traded prices; outcomes are price moves; split check kept; never mixed with Labs 2 to 4 caches) |
| Q36 | S3: how prominence is measured causally; ATR unit | **Revised by owner review (2026-12-08).** Old default: pivot price minus the extreme opposite point (lowest low for a high) among the W bars before the pivot and the bars from the pivot up to its confirmation, in ATR15 at c; base pivots N = 3 fractals. New default: the same measure in ATR_tf at c, the ATR(14) of the bars the definition runs on (ATR1h for major swings on 1h bars, ATR15 for internal swings on 15m bars) |

**Wording aligned or recorded (no change in value):**

| # | Gap | Default |
| --- | --- | --- |
| Q14 | H6 level-free pullback construction | Section 7 table: within 24 bars of a new 24-bar extreme, depth within 0.25 ATR15, low more than 0.5 ATR15 from any known level. **Recorded by owner review (2026-12-08), default unchanged:** the control is not required to follow a break; it answers whether touching the broken level matters compared with an ordinary pullback of the same depth (plan disclosure D6) |
| Q24 | How delta is measured | 2 x the mean stress round-trip cost in ATR15 units, 4 cents / (F x ATR15(t) in cents), over Stage 2 SPY and QQQ events (primary definitions). Units written out with the revised Q26; value unchanged |
| Q40 | S6 details: units, window, quartile | Size = leg price range in ATR_tf at c of the base bars (ATR15 for the 15m base; wording aligned with the revised Q4 and Q36, value unchanged); duration = elapsed trading minutes from extreme to extreme; window = base legs whose c falls in the previous 60 sessions; "top quartile" = at or above the 75th percentile (quartile 4), quartile 3 = at or above the 50th; major legs need at least 20 legs in the window, otherwise no major swing is formed (warm-up) |

**New gaps opened by the revisions (proposed defaults, for confirmation):**

| # | Gap | Default |
| --- | --- | --- |
| Q45 | ATR on 1h, 4h and 5m bars (new with the revised Q4 and Q36) | Wilder ATR(14) on the session-anchored bars of that timeframe, continuous across sessions (true range uses the previous bar's close across the overnight gap, as ATR15); the shorter last 4h bar and early-close bars enter as they are; no swing on a timeframe before its ATR has 14 bars |
| Q46 | Units of move before usable, the dominant-leg trend reading and chart-review matching (new with the revised Q4 and Q36) | Stay in ATR15 (they are measurements, not definition thresholds); move before usable also gets an ATR_tf column |
| Q47 | Which charts the pass thresholds use, once a no-majority stratum exists (new with the revised Q27) | The 20 clear charts; the 4 no-majority charts are reported separately with the same metrics, descriptively |
| Q48 | Strata of a v2 revision set of 12 charts (new with the revised Q27) | 5 bullish, 5 bearish, 2 no-majority, same drawing rule |
| Q49 | Which time the chart-review matching and price rules use once e is a minute (new with the revised Q5) | The extreme bar (bar-level ties to the first bar); the minute is used only to time the extreme for the lag |

## Test results
- `tests/test_lab5_stage0.py`: **32 passed** (23 from Stage 0; 3 from revision 1 for Revision 1's grids, defaults and trend readings; 6 from revision 2: adjustment is `split` and the cache is separate from Labs 2 to 4, definition thresholds in their own timeframe's ATR, chart strata 10 / 10 / 4 and v2 strata 5 / 5 / 2, extreme time at the minute, the cost formulas on the hand example, and the revised Q rows showing old and new defaults). The lock refuses 2025 to 2027 ends with and without
  the flag, refuses 2024-12-31 16:01 ET and accepts 16:00 ET; Lab 2's and Lab 4's frozen specs at
  their own paths, a Lab 4 spec copied to Lab 5's path, and a spec claiming Lab 5 with the wrong rules
  hash all fail to unlock; a proper Lab 5 spec unlocks once and then fails if either ledger records
  it (positive control, in a temporary folder). The hash check fails on one changed byte in each of
  the three files and on a missing hash file. The config holds exactly the required keys, fails on
  each one removed and has no YAML-trap booleans. The test list has 84 unique IDs (Tier 1: 14 P and
  28 I; Tier 2: 28 robustness and 14 regime), matching the plan table row by row.
- **Whole suite: 82 passed** (50 earlier-lab tests plus 32 Lab 5), 1 existing warning.
  `scripts/lab5_hash.py` reports a match.

## Confirmation
- **No data was downloaded or loaded.** No `data/` folder exists; no Lab 5 code calls a loader; no
  detector, event, chart, backtest or statistic was built or run.
- **No earlier file changed.** `git diff --stat lab4 -- lab2 lab3 lab3b lab4 config/lab2.yaml
  config/lab3.yaml config/lab3b.yaml config/lab4.yaml docs/rules.md docs/rules_lab3.md
  docs/rules_lab3b.md docs/rules_lab4.md results/test_ledger.json` prints nothing (empty). The full
  diff against `lab4` adds only the 13 Lab 5 files listed above (including the moved proposal and this report).
  The Lab 3, 3b and 4 hash checks still pass.
- No frozen spec, no scheduled task, no purchase, account or sign-up.
