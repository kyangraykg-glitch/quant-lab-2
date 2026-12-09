# 0.25R capped entry and outcome-blind qualification audit

Pre-registration: `PREREGISTRATION.md` and `freeze.json` (committed before any run).

    cd ../source
    export PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry
    python -m pytest -q ../capped_entry/test_capped.py
    python ../capped_entry/check_prefix_capped.py ../dev
    python ../capped_entry/run_capped.py ../dev ../capped_entry/evidence/run
    python ../capped_entry/audit.py ../dev ../capped_entry/evidence/audit

Python 3.12/3.13 with pandas 2.2.3 and numpy 2.3.5 (reproduction-constraints.txt).
