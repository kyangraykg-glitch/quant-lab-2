# ASPS Revised Immediate Breakout (B) — implementation package

**Revision 4 (final approval):** A-R3-1 closed; historical runner safeguards; drawdown labels; one frozen
development evaluation authorized. Spec `spec_rev4.sha256`. Pre-run verification is in `evidence/rev4/pre_run/`,
and the evaluation is in `evidence/hist_rev4/` (see `HISTORICAL_EVALUATION.md`).

Historical evaluation (exactly as run; clean tree; new output directory; fresh cache, deleted afterwards):
```
export PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1
python run_rb.py --historical evidence/hist_rev4 --dev ../dev --cache "$FRESH_CACHE" --authorized-by "<owner>"
python analyze_hist.py evidence/hist_rev4
```

This package implements OD-1 … OD-14 (revision 1, `aa47ea8`), the *Independent Review Corrections* (revision 2,
`1ff017e`) and the *Final Independent Audit Corrections* (revision 3, this cycle).

- It covers implementation, synthetic verification and the limited development-data assembly check, which was
  authorized under audit §15.
- **One frozen development evaluation was run (revision 4)** — results in `HISTORICAL_EVALUATION.md`; verdict: not credible. No rerun is authorized.

| # | Deliverable (revision 3) | File |
|---|---|---|
| 1 | Amended specification and checksum | `SPEC.md` (Revision 3 section), `spec.json`, `spec_rev3.sha256` (earlier records `spec.sha256` and `spec_rev2.sha256` kept), then `spec_rev3a.sha256` (assembly authorization) |
| 2 | Source and diff | `rb.py`, `adapter.py`, `run_rb.py`, `synthetic.py`, `assembly_check.py`, `verify_frozen.py`; `IMPLEMENTATION_DIFF_REV3.patch` (vs `1ff017e`) |
| 3 | Traceability | `TRACEABILITY.md` (Revision 3 table) |
| 4 | Defects | `DEFECTS.md` (Revision 3) |
| 5 | Synthetic results | `tests/test_rb.py`; `evidence/rev3/test_results.log` |
| 6 | Regression | `evidence/rev3/regression_results.log` |
| 7 | Causality | `evidence/rev3/causality.log`; `VERIFICATION.md` |
| 8 | Benchmark preservation | `evidence/rev3/verify_frozen.log`; `VERIFICATION.md` |
| 9 | Synthetic runner verification | `evidence/rev3/synthetic_run/`, `evidence/rev3/synthetic_run_exit_status.txt` |
| 10 | Recurring-problem review | `REVIEW.md` (Revision 3) |
| 11 | Reproducible commands and environment | this file; `VERIFICATION.md` (environment) |
| 12 | Assembly results (6 contexts) | `evidence/rev3/assembly/assembly_check.json`, `ASSEMBLY_CHECK.md` |
| 13 | Limitations and readiness | `READINESS.md` |
| 14 | Commits and paths | `READINESS.md`; ledger `docs/research_ledger.md` |

Earlier evidence (`evidence/*.log`, `evidence/rev2/`) and `APV1_REPORTING_ERRATA.md` are unchanged.

**Reproduce** (from this directory, in a full repository checkout; the inherited modules are imported read-only from
sibling directories, and `apv1` comes from `../adaptive_playbook_v1`):
```
export PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1
python -m pytest -v -p no:cacheprovider tests                    # 126 passed
python -m pytest -v -p no:cacheprovider tests -k "CAUSAL or DETERMINISM or rebreak_while or chained"
python3 verify_frozen.py                                          # RESULT: PASS
python run_rb.py --synthetic /tmp/rb_synthetic                    # exit status 0
```
Regression, from `../source`:
```
PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry:../h1_range_fade:../h2_structure_first:../asrm:../continuation_a:../playbook_review:../mpo:../adaptive_playbook_v1 \
  python -m pytest -p no:cacheprovider ../root_audit/test_audit.py ../execution_foundation/test_execution.py \
  ../adaptive_cycle/test_cycle.py ../capped_entry/test_capped.py ../h1_range_fade/test_h1.py \
  ../h2_structure_first/test_h2.py ../asrm/test_asrm.py ../continuation_a/test_strategy_a.py ../mpo/test_mpo.py \
  ../adaptive_playbook_v1/test_apv1.py                            # 64 passed
```
Assembly check (authorized once; see `ASSEMBLY_CHECK.md`). `DEV_DIR` is the gitignored `research/asps/dev`; the
cache must be a new empty directory:
```
python assembly_check.py ../dev "$FRESH_CACHE" "$OUT/assembly_check.json" --authorized-by "<owner>"
```
