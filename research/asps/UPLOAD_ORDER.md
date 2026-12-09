# Upload and extract order

Upload ASPS_06_Integration_Guide.zip first so Claude Code can read the integration and reproduction instructions, followed by ASPS_01_B1_Source.zip, ASPS_02_Execution_Engine.zip, ASPS_03_Benchmark_Ledgers.zip, ASPS_04_Adaptive_Strategy.zip and ASPS_05_Research_Results.zip. Then upload all numbered ASPS_05 supplemental archives in ascending order. Upload one ZIP at a time if there is a per-message attachment limit.

Extract each into the same directory. The parts are ordinary independent ZIPs, and their member paths are disjoint. Do not leave them in separate wrapper directories. FILE_INVENTORY.tsv maps every transferred payload to its archive. Check integrity after extraction:

    sha256sum -c SHA256SUMS
    python3 verify_handoff.py --no-market-data

Attach the existing 2016–2021 bars under dev/data/cache/lab5/ before using the optional historical reproduction commands. The supplied reserved-session CSV and manifest stay under dev/. The full lifecycle ledger already contains all canceled orders. No canceled-trade counterfactual replay was generated here.

Identical historical payload aliases omitted:
- master_work/master_engine.py is identical to source/strategy/master_engine.py. Current reproduction uses the latter; copy it back to the former only when inspecting legacy provenance.
- verification/root_audit/causality.log is identical to verification/causality.log.
- verification/execution_foundation/data_checksums.log is identical to verification/development_data_checks.log.
- An empty chart log was omitted. Empty Python package markers stay at their original import paths.

Chart PDFs and the review PDF are omitted. Source code and CSV chart-selection evidence remain. No prior execution or strategy rules changed.
