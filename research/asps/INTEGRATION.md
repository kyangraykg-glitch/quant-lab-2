# Import into quant-lab-2

Use a dedicated branch and a self-contained subtree at research/asps/. Preserve the archive's internal layout. No GitHub push or source modification was made during handoff.

| Handoff directory | Place in quant-lab-2 | Purpose |
|---|---|---|
| source/ | research/asps/source/ | Frozen engine modules, configurations, tests, selection rules, hashes and reproduction runners. |
| master_work/, reconciled/, continuation/ | Same siblings under research/asps/ | Original benchmark inputs, reproduced development records and frozen candidate evidence. |
| root_audit/ | research/asps/root_audit/ | Audit source, tests and case-level evidence. |
| execution_foundation/ | research/asps/execution_foundation/ | Isolated corrected engine, contract and canonical portfolios and ledgers. |
| adaptive_cycle/ | research/asps/adaptive_cycle/ | Latest adaptive implementation, partial-profit and close overlays, gates, test code and rejected-candidate evidence. |
| dev/ | research/asps/dev/ for offline runs | The one authorized development input copy. Use your existing data workflow if appropriate. Verify that you can redistribute the supplied bars before pushing market data to a remote. |
| reports/, verification/, provenance/ | Same siblings under research/asps/ | Governing design, existing reports, test logs and archived prototype. |

1. Create a branch from the existing quant-lab-2 checkout. Extract into a fresh research/asps/ directory. If it already exists, extract to a sibling staging directory and compare the trees before integrating.
2. Run the verification-only commands in REPRODUCE.md. Compare identical-path upstream files by hash before attempting any flatter integration. Preserve frozen rule, source and result bytes and the original prospective protocol.
3. Review and commit the intended files explicitly. Keep local environments, new outputs, credentials and unrelated data outside the Git index. For later path migration, validate the manifests and imports on a separate branch. The modules named model and run are resolved through the PYTHONPATH in REPRODUCE.md.
4. The historical source snapshot omits unrelated replay-practice assets and caches. Tests documented in this package concern ASPS. Unrelated upstream test suites may need their original fixtures.

The quant-lab-2 checkout and remote were outside this packaging operation. The ZIP provides the material for a maintainer to import.
