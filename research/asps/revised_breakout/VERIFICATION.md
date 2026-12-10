# Verification Results (authorization §9 items 5–8)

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
