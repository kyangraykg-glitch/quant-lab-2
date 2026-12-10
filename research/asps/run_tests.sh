#!/usr/bin/env bash
# ASPS regression tests with the handoff's PYTHONPATH (REPRODUCE.md). Needs dev/data/cache/lab5/*.csv.gz for offline_tests.
set -euo pipefail
cd "$(dirname "$0")/source"
export PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry:../h1_range_fade:../h2_structure_first:../asrm:../continuation_a:../playbook_review:../mpo
python -m pytest -q ../root_audit/test_audit.py ../execution_foundation/test_execution.py ../adaptive_cycle/test_cycle.py ../capped_entry/test_capped.py ../h1_range_fade/test_h1.py ../h2_structure_first/test_h2.py ../asrm/test_asrm.py ../continuation_a/test_strategy_a.py ../mpo/test_mpo.py "$@"
STRATEGY_DEV_ROOT=../dev python offline_tests.py
