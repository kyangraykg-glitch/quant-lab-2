# V4 evidence export: data dictionary and reconciliation

These records come from `scripts/strategy_v4.py --run` (ledger `results/strategy_v4_ledger.json`).

- **Scope:** 2016–2021 development period only, SPY and QQQ, long breakouts (A) and long continuations (B).
- **Excluded:** replay-reserved sessions. No holdout, sealed files or 2022+ data appear in any record.
- **Configurations:** `V2_6`, `V3_D`, `V3_E`, `V4_A`, `V4_B` (V4_C was not run).
- **Formats:** each table is a `.parquet` file with an identical `.csv.gz` copy.

**Time and index conventions:**
- Timestamps `t`, `*_t` and `exit_t` are UTC nanoseconds.
- `t` is the decision bar's close; the fill is the next 1-minute open.
- `j`, `jd`, `q`, `row_j`, `id_j` and `end_j` index the 15m bar array of the instrument. `e` and `xi` index its 1-minute array.
- `d` = +1 (long).

**Feature conventions:**
- Every `*_atr` value is in ATR15.
- Candle measures follow the trade direction: `body` is (C−O)/range; `close_loc` is 1 when the bar closes at its favourable extreme; `adverse_wick` is the wick against the trade divided by the range.

**Keeping pre-entry and outcome information apart:**
- `id_*`, `dec_*`, `ok_*`, setup features, `fill`, `stop`, `risk` and `target` are known at the decision time.
- Everything else is retrospective: `R`, `net_*`, `mfe_R`, `mae_R`, `p*_`, `path_*`, `why`, `exit*`, `hyp_*` and `cf_*`.

## Tables

| File | One row per | Key columns |
|---|---|---|
| `opportunities` | identified A or B long opportunity in the period (configuration-independent) | `instrument`+`opp` (stable id); see below |
| `attempts` | entry attempt per configuration: a 15m close beyond the active trigger, or the early-break bar | see below |
| `trades` | executed trade per configuration (distinct, cells A_long/B_long; `outcome_type`=actual) | V2 engine fields; see below |
| `opportunity_states` | opportunity × configuration | see below |
| `matched_outcomes` | opportunity × configuration pair, matched by `instrument|opp` | see below |

**`opportunities` columns:**
- **Lifecycle:** `id_j`/`id_t` (identification), `end`/`end_j`/`t_end` (invalidation, expiry, completion, duplicate, or rejection at identification), `n_rows` (bars armed with a trigger), and `first_row_*`.
- **Area:** `area`, `area_strength`, `area_kinds`, `level` (the broken edge), and for B `leg_px`/`leg_i`.
- **Grade and context:** `grade_existing_at_id` (the existing A/acceptable grade), and context and candle values at identification (`id_*`).
- **Break and retest measures (A):** break size, break-bar candle, acceptance, retest depth and recovery, extension from the area.
- **Correction measures (B):** `first_row_corr_*` (impulse, depth, retrace, bars, recovery).
- **Observational only:** `obs_strong_break` (break bar with body ≥ 0.6, favourable close, momentum and extension within the limit) and `obs_strong_break_fails_displacement`.

**`attempts` columns:**
- **Path and result:** `path` (original/early), `result` (executed, incomplete, overextended, blocked, rejected) and the first failing `reason` under that configuration.
- **Independent checks:** `ok_*` are all checks evaluated separately, so overlapping failures are visible. They are `beyond_trigger`, `momentum`, `extension`, `e20_displacement`, `not_consolidation`, `trigger_close_half` (V3_E), `break_bar_accepted` (V3_E, A only), `context_1h` (V4_B) and `early_candle` (V4_A).
- **Decision-time features:** context and candle values at the decision bar (`dec_*`), extension from the trigger and from the area, retest and correction measures, and the computed entry, stop, risk and target where qualification reached them.
- **Hypothetical outcome:** `hyp_*` is the outcome of a non-executed attempt under the configuration's own qualification and management (`hyp_status`=hypothetical). Where no entry could be computed, `hyp_status` is unavailable and `hyp_reason` says why.
- **Duplicates:** executed attempts include 15-minute duplicates that `trades` drops (`duplicate`).

**`trades` columns:**
- `setup_note` is immediate, retest, area…, or `early_break` (V4_A).
- `gradeA` is the existing grade.
- `net_base` and `net_2x` are net of costs.
- MFE, MAE and path diagnostics come from the V2 engine.

**`opportunity_states` columns:** `final_state` (executed, invalidated, expired, completed, duplicate, rejected at identification), the set of attempt results, and `never_attempted`.

**`matched_outcomes` columns:** `category` is one of excluded_winner, excluded_non_winner, new_winner, new_non_winner, delayed_entry, earlier_entry, or same_entry_improved / deteriorated / unchanged.

## Reconciliation

The instrumented engine was checked against the stored frozen results:

| Check | Result |
|---|---|
| V2_6, V3_D and V3_E design keys (n, win, expectancy, total, PF, DD) | identical to `results/strategy_v3_design.json` |
| Trade frames and opportunity logs vs `engine_v2.run` | identical (`tests/test_strategy_v4.py`) |
| V2_6→V3_D matched outcomes | excluded_non_winner **102**, excluded_winner **54**, delayed_entry **27** (as reported earlier) |

The individual records for these groups are in `matched_outcomes` (pair `V2_6->V3_D`), with full detail in `trades` and `attempts`. Excluded historical winners are not assumed to stay winners under other execution.

The top overlaps of failure reasons for V3_D non-executed attempts are in `results/strategy_v4.json`, under `export`.
