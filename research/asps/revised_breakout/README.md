# ASPS Revised Immediate Breakout (B) — implementation package

This package implements OD-1 … OD-14 (revision 1, `aa47ea8`) and the *Independent Review Corrections* (revision 2,
this commit). It covers implementation and synthetic verification only. **No historical testing; the assembly check
is prepared but not executed.**

| # | Deliverable (revision 2) | File |
|---|---|---|
| 1 | Amended specification and checksum | `SPEC.md` (Revision 2 section), `spec.json`, `spec_rev2.sha256` (revision 1 `spec.sha256` kept) |
| 2 | Source | `rb.py`, `adapter.py`, `run_rb.py`, `synthetic.py`, `assembly_check.py` (guarded), `verify_frozen.py` |
| 3 | Diff vs `aa47ea8` | `IMPLEMENTATION_DIFF_REV2.patch` (the revision-1 `IMPLEMENTATION_DIFF.patch` vs `6a69f0b` is kept) |
| 4 | Traceability | `TRACEABILITY.md` (Revision 2 table) |
| 5 | Synthetic tests | `tests/test_rb.py`; `evidence/rev2/test_results.log` |
| 6 | Regression | `evidence/rev2/regression_results.log` |
| 7 | Causality | `evidence/rev2/causality.log`; `VERIFICATION.md` |
| 8 | Frozen benchmark/file verification | `evidence/rev2/verify_frozen.log` |
| 9 | Defect summary | `DEFECTS.md` |
| 10 | Recurring-problem review | `REVIEW.md` (Revision 2) |
| 11 | Synthetic runner output | `evidence/rev2/synthetic_run/`, `evidence/rev2/synthetic_run_exit_status.txt` |
| 12 | Assembly-check procedure (not executed) | `ASSEMBLY_CHECK.md`, `assembly_check.py` |
| 13 | Readiness verdict | `READINESS.md` |
| 14 | Commit and paths | this file; commit message |

The revision-1 evidence (`evidence/*.log`) and `APV1_REPORTING_ERRATA.md` are unchanged.

**Reproduce** (from this directory):
```
export PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1
python -m pytest -v tests
python3 verify_frozen.py
python run_rb.py --synthetic /tmp/rb_synthetic      # exit status 0
```
Regression, from `../source`:
```
PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry:../h1_range_fade:../h2_structure_first:../asrm:../continuation_a:../playbook_review:../mpo:../adaptive_playbook_v1 \
  python -m pytest ../root_audit/test_audit.py ../execution_foundation/test_execution.py ../adaptive_cycle/test_cycle.py \
  ../capped_entry/test_capped.py ../h1_range_fade/test_h1.py ../h2_structure_first/test_h2.py ../asrm/test_asrm.py \
  ../continuation_a/test_strategy_a.py ../mpo/test_mpo.py ../adaptive_playbook_v1/test_apv1.py
```

**Suggested reading order for a reviewer:**
1. `SPEC.md`, Revision 2;
2. `rb.py`;
3. `TRACEABILITY.md`;
4. `tests/test_rb.py`;
5. `REVIEW.md`;
6. `DEFECTS.md`;
7. `READINESS.md`;
8. `ASSEMBLY_CHECK.md`.
