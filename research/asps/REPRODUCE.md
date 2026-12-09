# Verification and exact reproduction

## Verify the saved evidence without a simulation

From the handoff root:

    sha256sum -c SHA256SUMS
    python3 verify_handoff.py --no-market-data

The standard-library verifier checks source and development-input manifests, counts, exact fill/ledger matches, and the row-preserving rejection extract. It calculates stressed P&L from recorded R, trade risk and contract costs without importing an engine.

## Set up the previously used development environment

The packages exclude historical bars. Place Claude's existing development data at dev/data/cache/lab5/ under the shared extraction root. Use the original gzip CSV filenames and 2016–2021 data values listed by dev/SHA256SUMS. A Git checkout may use a local link to that data directory. Confirm the complete development input after attaching it:

    (cd dev && sha256sum -c SHA256SUMS)
    python3 verify_handoff.py

Use Python 3.12. The preserved source requirements and documented numeric package versions are included. Other packages use the original requirements ranges. The original work did not record a complete dependency lock.

    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r source/requirements.txt -c reproduction-constraints.txt
    cd source
    export PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle

The following commands are reproduction instructions only. They were not executed for this handoff. Create new output directories on subsequent runs.

### Frozen baseline and continuation

    python reconcile.py ../dev ../master_work ../repro_reconciled
    STRATEGY_DEV_ROOT=../dev python offline_tests.py
    python audit_causality.py ../dev
    python continue_strategy.py ../dev ../repro_reconciled ../repro_continuation
    python summarize_continuation.py ../repro_continuation ../repro_reconciled

The continuation runner writes new CSV and Parquet files. The archived evidence uses canonical CSVs. The original reference runner is preserved for source provenance. The row-level reference sample and outputs are outside the package and the completed one-time check is not part of these commands.

### Root-cause audit

    python -m pytest -q ../root_audit/test_audit.py
    python ../root_audit/run_audit.py ../dev ../repro_audit ../continuation
    python ../root_audit/compare.py ../repro_audit ../continuation
    python ../root_audit/extended_hours.py ../dev ../repro_audit

### Corrected execution and adaptive results

    python -m pytest -q ../execution_foundation/test_execution.py ../adaptive_cycle/test_cycle.py
    python ../execution_foundation/check_prefix.py ../dev
    python ../execution_foundation/run.py ../dev ../continuation ../repro_execution
    python ../execution_foundation/make_report.py ../repro_execution/results.json ../repro_execution_report.md
    python ../adaptive_cycle/check_prefix.py ../dev
    python ../adaptive_cycle/cycle.py ../dev ../repro_adaptive ../execution_foundation/release_evidence/corrected_execution_foundation_portfolio_trades.csv.gz
    python ../adaptive_cycle/chart_checks.py ../dev ../repro_adaptive

Original logs are included separately. These commands use only the offline development input and do not activate prospective evaluation or remote data ingestion. The original prototype and master input runners in provenance are archived as received. Use the commands here for the integrated development reproduction.

The data adapter is source/reconcile.py. It reads only the SPY and QQQ development minute files under dev/data/cache/lab5/. The reserved-session CSV and data checksum manifest are in dev/. Reserved bars remain available for continuous context. No new executable decision or entry is allowed during reserved sessions, while existing positions may be managed there.
