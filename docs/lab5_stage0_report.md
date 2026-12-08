# Lab 5, Stage 0 report: pre-registration

2026-12-08, branch `lab5`. **Stopped at gate G0: awaiting the owner's approval of the plan and the
Q1 to Q35 defaults.** Stage 1A has not started.

## Files written
| File | What it is |
| --- | --- |
| `docs/lab5_proposal_rev2.md` | The approved proposal, moved unchanged from the repository root (the Stage 0 prompt names this path) |
| `docs/rules_lab5.md` | Rules v1.0 draft: conventions, S0 to S6 with grids, the six event families, outcome, controls and matching, lag and move before usable, statistics, power gate, stability, chart review, prospective layers, costs; Q1 to Q35 |
| `config/lab5.yaml` | Every Lab 5 number; futures commission `null`; YAML trap words quoted |
| `results/lab5_plan.md` | Pre-registered plan v1.0: decisions, disclosures D1 to D5, budget, the 84 tests (one row each), decision rules, label ladder, gates G0 to G5, freeze rule, approval box |
| `results/lab5_ledger.json` | New ledger: 480 prior counted tests by lab, Lab 2's holdout run, earlier-tests policy and the unselected stricter option, budget 84 (running total 564), data layers, lock, `runs: []` |
| `lab5/config.py` | Loader that fails on any missing or empty key (only `costs.futures.commission_per_side` may be null), the 84-test list generator, the rules-hash check |
| `lab5/safety.py` | Lock: refuses requests ending after 2024-12-31 16:00 ET unless the unlock flag, a matching Lab 5 frozen spec (tagged `lab: "lab5"`, naming the current rules hash) and no ledger run for it; also refuses other symbols and starts before 2016-01-04. Reuses `lab2.safety` (imported, not edited) |
| `scripts/lab5_hash.py` | Checks by default and exits 1 on a mismatch; `--write` records new hashes |
| `results/rules_lab5.sha256` | Hashes below |
| `tests/test_lab5_stage0.py` | 23 tests |

## Hashes (`results/rules_lab5.sha256`)
```
9fec5b072dd1f4b34ddd1de2714581fb3fcc515d69bc44dc06b651473eb44522  docs/rules_lab5.md
8e0306c69d7fbd458242e805fe8f9f75b1e882f95dedc4dd5b9e876601e95a42  config/lab5.yaml
a05aae2426cb9923eb17156287d1a63a6fc98bf586c5331ed66ef0849d4f3d72  results/lab5_plan.md
```
Lab 5 hashes the whole config file (Lab 4 hashed one block).

## Open questions (defaults apply unless changed; full text in rules section 14)
**The one that matters most is Q1.** Revision 2 names seven structure definitions but describes only
S0 (3-bar fractal), S2 (ATR zigzag, k = 2) and S5 (nested 1h / 15m). Revision 1 is not in the
repository. S1, S3, S4 and S6 are therefore my proposals. If Revision 1 defines them differently,
please send its text before approval.

| # | Default |
| --- | --- |
| Q1 | S1 fractal with ATR amplitude filter (m 1.0, 1.5); S3 close-through confirmation (b 0, 0.15 ATR); S4 swing chart ignoring inside bars (2 or 3 bars); S6 retracement swing (r 0.382, 0.5; leg at least 1 ATR). S0 N = 3; S2 k 1.5, 2, 3; S5 1h fractal (N 2, 3) confirmed by a 15m break of the last internal low |
| Q2 | Every grid point (14 in all) is scored at Stage 1; overlays show one default point; "definition" means definition plus grid point |
| Q3 | Primary and two robustness definitions chosen per hypothesis at G1 |
| Q4 | S2 reversal on bar lows and highs, ATR15 at that bar's close |
| Q5 | e = close of the extreme bar; lag in elapsed regular-session minutes |
| Q6 | Internal swing in the leg: after the leg start and strictly between the last major low and high; 4h is chart context only |
| Q7 | Equal highs or lows, or too few swings: neutral |
| Q8 | Protected low = last known major low before the BOS bar; kept until the next BOS or a CHoCH |
| Q9 | Touch needs the previous close on the acting side; a breaking bar is a break, not a touch |
| Q10 | First touch per level only; a level lives until broken |
| Q11 | "Significant swing level" = major (1h) swing |
| Q12 | H1-UP and H4-BOSU share events: allowed and disclosed |
| Q13 | H4 near-miss: same level kind and state, unbroken; closes in [L, L + 0.15 ATR) excluded |
| Q14 | H6 control: within 24 bars of a new 24-bar extreme, depth within 0.25 ATR, low more than 0.5 ATR from any known level |
| Q15 | H8 leg from the protected (or last major) low; one event per leg extreme |
| Q16 | Outcome window must end by the session close (early closes too); each horizon its own window |
| Q17 | One event in flight per test key, instrument and definition; controls not thinned |
| Q18 | ATR percentile over the last 20 sessions' 15m values; gap state at 0.5 x daily ATR(14) known at the previous close |
| Q19 | Events with no control in their cell dropped and counted |
| Q20 | SMD per level of each categorical covariate |
| Q21 | Week-block studentized bootstrap, both instruments together, controls attached |
| Q22 | 200-day trend: previous close above its 200-session average; events before the 201st session excluded from regime tests (Alpaca starts 2016-01-04) |
| Q23 | Power-gate sigma = control-pool SD x sqrt(1 + 1/20); per-test level from the Stage 0 family sizes |
| Q24 | delta = 2 x mean stress round-trip cost in ATR over Stage 2 SPY and QQQ events |
| Q25 | Stability years 2018 to 2024, at least 30 events per year, ceil(2/3) rule |
| Q26 | Economic value cost per event 2c / (F x ATR15); gate at 2 cents |
| Q27 | Chart-time trend state: majority (4 of 7) of default points |
| Q28 | Repeats: H4 (as proposed) and also H6 (Lab 1 breakout-retest and retests) |
| Q29 | Warm-up rules; a missing exact covariate drops the event, counted |
| Q30 | Max-T: 10,000 date shuffles |
| Q31 | Adjustment `all`, as Labs 2 to 4 |
| Q32 | Continuous Wilder ATR across sessions |
| Q33 | Delay curve uses ATR15(t) and the same horizon; shifted window inside the session |
| Q34 | Pooled clusters: SPY and QQQ on one date are one cluster |
| Q35 | Permutation null: shuffle dates within year x weekday, keep time, redraw controls; 1,000 shuffles |

Also awaiting approval: the chart-review pass thresholds (70% recall and precision, 75% trend state,
60% protected level, late flag at 2x).

## Test results
- `tests/test_lab5_stage0.py`: **23 passed**. The lock refuses 2025 to 2027 ends with and without
  the flag, refuses 2024-12-31 16:01 ET and accepts 16:00 ET; Lab 2's and Lab 4's frozen specs at
  their own paths, a Lab 4 spec copied to Lab 5's path, and a spec claiming Lab 5 with the wrong rules
  hash all fail to unlock; a proper Lab 5 spec unlocks once and then fails if either ledger records
  it (positive control, in a temporary folder). The hash check fails on one changed byte in each of
  the three files and on a missing hash file. The config holds exactly the required keys, fails on
  each one removed and has no YAML-trap booleans. The test list has 84 unique IDs (Tier 1: 14 P and
  28 I; Tier 2: 28 robustness and 14 regime), matching the plan table row by row.
- **Whole suite: 73 passed** (50 earlier-lab tests plus 23 new), 1 existing warning.
  `scripts/lab5_hash.py` reports a match.

## Confirmation
- **No data was downloaded or loaded.** No `data/` folder exists; no Lab 5 code calls a loader; no
  detector, event, chart, backtest or statistic was built or run.
- **No earlier file changed.** `git diff --stat lab4 -- lab2 lab3 lab3b lab4 config/lab2.yaml
  config/lab3.yaml config/lab3b.yaml config/lab4.yaml docs/rules.md docs/rules_lab3.md
  docs/rules_lab3b.md docs/rules_lab4.md results/test_ledger.json` prints nothing (empty). The full
  diff against `lab4` adds only the 11 Lab 5 files listed above (including the moved proposal).
  The Lab 3, 3b and 4 hash checks still pass.
- No frozen spec, no scheduled task, no purchase, account or sign-up.
