# ASPS import: verification and reconciliation (2026-12-09)

**Inputs.** The nine handoff ZIPs (ASPS_01 to ASPS_06, plus ASPS_05 and its parts 02, 03 and 04) were extracted into this subtree with their internal layout preserved.
- `SHA256SUMS` covers 426 of 426 payloads, all OK. Re-checked after import.
- The development minute data is the existing 2016–2021 CSV export. Its manifest is identical to `dev/SHA256SUMS`, all 12 files are OK, and the files are not committed (`.gitignore`).
- Logs are in `verification/integration_2026-12-09/`.

**Implementation inspected.**
- `source/` is a quant-lab-2 snapshot (frozen commit 1f5dbee) holding the unchanged V2/V3/V4 engines plus `strategy/master_engine.py` (A1, A2, B1, B2) and `strategy/continuation_*`.
- `execution_foundation/model.py` and `run.py` hold the corrected execution contract (`contract.json`).
- `adaptive_cycle/cycle.py` holds the latest adaptive pathway and partial-profit overlays.
- No network calls, no sealed or holdout files, no credentials.

| Check (all re-executed from source on the development data) | Result |
|---|---|
| `verify_handoff.py` (saved evidence, then with market data) | 3,607 lifecycle rows; 405 submitted, 201 filled, 204 cancelled; 201 trades at −21.286623343577R stressed; 820 rejections (359 / 303 / 158), row-exact extract |
| `reconcile.py`: V3_D, A1, A2, B1, B2 | All metric deltas are 0. V3_D is 564 trades at +0.153294R. B1 is 411 setup trades, reconciled row by row against `master_work` |
| `offline_tests.py` / `audit_causality.py` | 26 passed / prefix decisions and 12,261 feature bars agree |
| `continue_strategy.py` (C1–G1) | 60 of 60 continuation files identical to the archive |
| `root_audit` tests, `run_audit`, `compare`, `extended_hours` | 7 passed; 28 of 28 files identical with the pinned packages (see note) |
| `execution_foundation` tests, prefix check, `run.py` | 16 passed (together with the adaptive tests); prefix check reconciles 526 order-state rows; B1 reconciled at 411; 28 of 28 release-evidence files identical. The 3,607 regenerated orders give the same 405/201/204, and their 820 rejection rows equal the extract exactly |
| `adaptive_cycle` prefix check, `cycle.py` | Control matches 201 trades; 13 of 13 evidence files identical (immediate −2.84R / 17, retest +4.98R / 73, continuation −7.48R / 23, no promotion) |

**Environment note.**
- With pandas 3.0.5 (this container's default), `extended_hours.py` parses CSV timestamps at microsecond resolution and finds no overnight prints. `results.json` also writes one boolean as text.
- With the handoff's pinned versions (Python venv, pandas 2.2.3, numpy 2.3.5, `reproduction-constraints.txt`), all root-audit files are identical.
- Every other stage was identical under both environments. New ASPS work uses the pinned environment.
