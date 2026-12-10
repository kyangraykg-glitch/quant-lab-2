# H1: bullish structural range fade

Pre-registration: `PREREGISTRATION.md` and `freeze.json`, committed before any run.

    cd ../source
    export PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry:../h1_range_fade
    python -m pytest -q ../h1_range_fade/test_h1.py
    python ../h1_range_fade/verify_h1.py ../dev
    python ../h1_range_fade/feasibility.py ../dev ../h1_range_fade/evidence/feasibility
    python ../h1_range_fade/check_prefix_h1.py ../dev
    python ../h1_range_fade/run_h1.py ../dev ../h1_range_fade/evidence/run
