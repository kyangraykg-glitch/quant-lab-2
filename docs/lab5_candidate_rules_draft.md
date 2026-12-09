# Lab 5 candidate rules: DRAFT for owner review (Q81 step 2)

> **Redacted 2026-12-09 (protocol deviation PD1).** An earlier version of this file named the episodes in this half. They are removed here; the earlier version remains in the Git history and is not rewritten. Redaction does not restore the owner's blinding (see docs/lab5_replay_defects.md, PD1).

These rules were written from the 10 fitting episodes only. Nothing here is frozen yet. No held-out log has been opened by any analysis.

The rules are frozen with a hash once you approve them. After that they are evaluated once on the 10 held-out episodes and are not changed again (Q81, items 2 to 4).

Files:
- **Spec:** `config/lab5_candidate_rules.yaml`
- **Code:** `lab5/replay_rules.py`
- **Tests:** `tests/test_lab5_replay_rules.py`. They show that a rule reads neither future bars nor your own label, stop, target or entry.
- **In-sample description:** `scripts/lab5_candidate_rules_insample.py`, with results in `results/lab5_candidate_rules_insample.json`.

## The two candidates

Both candidates share these parts:
- **Structure.** Levels are 4h swing highs and lows: a bar beats the 2 bars on each side, within the last 20 completed 4h bars. Pivots within 0.25 ATR15 of each other count as one level.
- **Direction.** The sign of the 4h close change over the last 6 completed 4h bars. With no change, the rule waits.
- **When you are not flat.** In a position, or with an order pending, the rule answers "wait". In a position, you answered "wait" twice and "hold" once.
- **Plan:**
  - entry at the last 5m close;
  - stop 0.25 ATR15 beyond the nearest 4h pivot on the adverse side, or 6 ATR15 if there is none;
  - target at the next 4h pivot in the trade direction, or 1.8R if there is none.
- **Trendlines.** None are drawn by the rule: you drew 4 in 10 episodes, too few to define one.

The two candidates differ only in timing:
- **C1: enter at once.** When flat, it enters in the 4h trend direction at the first decision.
- **C2: wait out the open.** When flat, it waits until 10:00 and then does the same as C1. This mirrors your waits in 4 episodes.

## In-sample description (fitting half, 23 decisions)

These numbers are optimistic by construction: the rules were written from these same episodes. They are shown for your review only and are not evidence for either rule.

| | C1 | C2 | Baselines |
|---|---|---|---|
| Decision agreement (enter / wait / hold / exit) | 0.61 | 0.52 | majority class (enter) 0.52; always wait 0.39; 1h trend 0.52 |
| Long decisions matched | 6 of 8 | 5 of 8 | |
| Short decisions matched | 1 of 4 | 0 of 4 | |
| 4h levels: yours matched by the rule | 9 of 32 (precision 0.18) | same | |
| Entries within 0.25 ATR15 | 1 of 7 | 0 of 5 | |
| Stops within 0.5 ATR15 | 0 of 7 | 0 of 5 | |
| Targets within 0.5 ATR15 | 1 of 7 | 1 of 5 | |

## What the fitting half does not support

- **Shorts.** You shorted at the open against an up 4h trend in 3 episodes ("break of trendline", "sweep", "gap fill"). You also went long against a down trend in 1 episode. No simple rule on these 10 episodes separates those fades from your trend trades, so both candidates follow the trend and miss them.
- **Prices.** Your stops sat a median 6.0 ATR15 away and were not tied to the nearest 4h pivot. Your entries were often limit or stop orders set away from the last close. Neither candidate reproduces your entry, stop or target prices.
- **Waiting.** C2 waits only by clock time. Your stated reason, "waiting to hit key area", needs a level-proximity rule, and 14 checkpoint answers are too few to set one.

Under Q81, a rule must not be changed after the held-out evaluation. If these drafts don't describe your style well enough, the two options are:
- write a better rule from the fitting half now, before the freeze; or
- propose new independent discovery episodes (item 5).

## What the freeze will hash

The freeze will record the SHA-256 of each file below in `results/lab5_candidate_rules.sha256` and in the ledger:
- `config/lab5_candidate_rules.yaml`
- `lab5/replay_rules.py`
- `lab5/replay_agreement.py`
- `scripts/lab5_replay_agreement.py`

The agreement tolerances in `config/lab5.yaml` are already under the Lab 5 rules hash. Both C1 and C2 will be reported on the held-out half, and neither is picked using the held-out results.
