# Verification Results

## Revision 2 (independent review corrections) — logs in `evidence/rev2/`

All verification is synthetic or static. **No market data was opened.** No historical backtest, replay, simulation,
sweep or assembly check was made. The revision-1 logs in `evidence/` are kept unchanged.

| Check | Command | Result |
|---|---|---|
| Synthetic tests | `python -m pytest -v tests` | **100 passed, 0 failed** (90 test functions) — `evidence/rev2/test_results.log` |
| Causality subset | `pytest -k "CAUSAL or DETERMINISM"` | **12 passed** — `evidence/rev2/causality.log` |
| Regression (10 pre-existing synthetic suites) | see `README.md` | **64 passed, 0 failed** — `evidence/rev2/regression_results.log` (`offline_tests.py` not run: it reads market data) |
| Frozen files | `python3 verify_frozen.py` | **PASS** — `evidence/rev2/verify_frozen.log` |
| Synthetic runner | `python run_rb.py --synthetic evidence/rev2/synthetic_run` | **exit status 0** — `evidence/rev2/synthetic_run/`, `evidence/rev2/synthetic_run_exit_status.txt` |

**Frozen-file detail.**
- 12 manifests: 321 entries ok, 0 mismatches.
- 1 pre-existing entry: the living `PROJECT_STATUS.md`, identical to baseline.
- 158 market-data entries and 3 market-data manifests skipped and not opened.
- `git diff` vs `6a69f0b` **and** vs `aa47ea8` outside `research/asps/revised_breakout`: none, apart from the
  append-only research ledger, whose content at both commits is verified as an exact prefix. APv1 code, evidence and
  every other frozen file are therefore unchanged.
- Spec records:
  - `spec.sha256` (revision 1) is unchanged since `aa47ea8` and equals the revision-1 `spec.json` committed there
    (`0755e983…a625`);
  - `spec_rev2.sha256` equals the current `spec.json` (`0b45427e…dd71`).

**Causality.**
- `test_R_CAUSAL_truncated_equals_extended`, 6 seeded worlds, each with a reserved session and an early close.
  Contexts are truncated at every session boundary; every array, minute, 1H candle, fractal and management bar is cut
  at the truncation, so nothing beyond it is visible.
- Recognition: same lineages, same status, duplicate_of, predecessor and predecessor_end, and the same lifecycle end
  wherever that end lies inside the truncation.
- Decisions: identical evaluation records. The exception is a plan whose horizon lies beyond the truncated data, which
  is gated `beyond_data_end` there, as R2-HZN-AV requires.
- Submissions: identical attempt numbers and arrival opens. Management: identical fill, exit, cause, excursions and
  deterioration events. `test_R_CAUSAL_coverage_across_seeds` asserts that all four categories were exercised.
- `test_R_CAUSAL_exit_uses_no_minute_after_the_exit`: perturbing every minute after an exit changes none of the
  exit, its cause or the excursion bounds.

**Synthetic runner evidence** (`evidence/rev2/synthetic_run/`).
- Inputs: 6 seeded random worlds (3 pseudo-instruments × 2 sides, a reserved session and an early close each) plus
  one scripted world whose first arrival opens above the cap.
- Output: every ledger, `summary.json` and `REPORT.md`.
- It exercised:
  - opportunities: active, vetoed, duplicate and re-breaks;
  - C retest observations;
  - decision categories: gate, temporary rejection, cancellation, capacity block, lineage closed, lifecycle ends;
  - exit causes: stop, stop gap, target, deadline;
  - a repeated submission after a cancellation;
  - identical-fill comparisons;
  - the benchmark-inclusion path.
- It uses a fixture `results.json`, never the frozen capped results. **These numbers are synthetic and carry no
  information about the strategy.**

---

## Revision 1

All verification is synthetic or static. **No market data was opened, and no historical run, replay or sweep was
made.**

Environment: Python 3 with numpy/pandas/pytest. Run from `research/asps/revised_breakout` with
`PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1`.

## 1. Synthetic acceptance tests — `evidence/test_results.log`

**79 passed, 0 failed** (`python -m pytest -v tests`).

Coverage by area (R-ids in `TRACEABILITY.md`):

| Area | Coverage |
|---|---|
| Recognition | levels, buffered crossing equality, zones known before the break, significance, prior-bar trendline (rule and adapter), duplicates, re-break after invalidation, full cross on re-break, no re-break after a filled predecessor, combined veto |
| Confirmation | strict close, 16-bar window, developing state, invalidation, retest transition and observation, B1 safeguards including zero range, clock, reserved-session mask |
| Grades | qualification identical under changed diagnostics |
| Stop | latest intact, wick vs close-through, buffered pre-entry breach, older leg origin chosen / not chosen, no candle fallback, 26-bar window, confirmation by k, deterministic order |
| Plan | 1R target, cap = anchor (C1), RR ≥ 1 for any fill ≤ cap (1,000 random plans), obstacle `<` T and equality, ordinary fractals and weak zones do not block, open space, destination ≠ target, horizon sources, economics boundary at ρ = $0.80 |
| Books / portfolio | missing protected structure → intraday only, swing thesis, independent books with a shared plan, final-2h priority, capacity 1/2, one fill per lineage, 15-minute submission duplicate, cancel above the cap and rearm, `no_horizon` |
| Exits | deadline label, completed-1H protected invalidation, persistence after a 15m CHoCH, strict equality, intraday application, stop-first, target / stop gaps, entry-minute stop, trade-through, 3-session swing with an early close, deterioration diagnostic only, warning reset, no post-exit excursion, intrabar target excursion |
| Accounting | fill-based risk and RR, costs charged once (stress and base), exposure R, max permissible entry risk |
| Comparisons | identical fill under benchmark vs structural management |
| Adapter | genuine protected level, internal swing not substituted, CHoCH clearing vs persistence; EMA crosses, warm-up, restart, broad alignment and transitions, loose alignment = lab5 classifier |
| Integrity | short-side mirror; determinism; runner refuses without authorization; spec hash |

## 2. Causality — `evidence/causality.log`

- `test_R_CAUSAL_truncated_equals_extended`, 6 random worlds. For every lineage and decision bar, the decision
  computed on a context truncated at each of several cut points equals the decision computed on the full context. No
  decision exists only in the truncated run.
- `test_R_CAUSAL_exit_uses_no_minute_after_the_exit`, 4 random worlds. Perturbing every minute after a trade's exit
  leaves its exit minute, price, MFE and MAE unchanged.
- Related tests: `test_R_TL_*` (trendline known at k−1), `test_R_REC3_*` (zones from Z[k−1]),
  `test_R_EXIT_reference_persists_after_15m_choch` (reference read before the candle).

## 3. Regression — `evidence/regression_results.log`

The ten pre-existing synthetic suites (root audit, execution foundation, adaptive cycle, capped entry, H1, H2, ASRM,
Strategy A, MPO, APv1): **64 passed, 0 failed**.

`offline_tests.py` was **not** run, because it reads development market data.

## 4. Frozen-file checksums — `evidence/verify_frozen.log` (`python3 verify_frozen.py`)

**Result: PASS.**
- 12 committed manifests were re-verified: 321 entries ok and 0 mismatches.
- One root-manifest entry is pre-existing: `PROJECT_STATUS.md`. It is a living document, updated since the import
  manifest `b23ceca`, and identical to the baseline.
- 158 market-data entries and 3 market-data manifests were skipped and **not opened**.
- `git diff 6a69f0b` outside `research/asps/revised_breakout` is empty, apart from the append-only research ledger,
  whose baseline content is verified to be an exact prefix.
- `spec.json` sha256 `0755e983…a625` matches `spec.sha256`.
