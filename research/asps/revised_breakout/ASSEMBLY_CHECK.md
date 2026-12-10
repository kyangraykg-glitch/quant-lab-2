# Limited development-data assembly check — procedure (revision 3)

**Authorization.** *ASPS — Final Independent Audit Corrections and Assembly Authorization* §15 authorizes the check,
conditionally on all corrections and the synthetic verification passing.

**Scope.**
- SPY, QQQ and IWM development data, 2016–2021, both directions, existing masks.
- The engine and adapter are read-only.

**Output.** Only invariants, counts, availability shares and assertion results. No opportunities, decisions, orders,
fills, trades or profitability.

The revision-2 version of this document is in git history (`1ff017e`).

## Steps

1. **Corrections committed and verified.**
   - The synthetic tests, the regression suite, `verify_frozen` and the synthetic runner all pass (`evidence/rev3/`).
   - The working tree is clean.
2. **Authorization record.** This follows the existing mechanism:
   - a new commit sets `"assembly_check_authorized": true` in `spec.json`;
   - `revision.record` becomes `spec_rev3a.sha256`, and that new checksum record is written;
   - `spec.sha256`, `spec_rev2.sha256` and `spec_rev3.sha256` are not overwritten;
   - the commit message cites audit §15.
3. **Preflight** (`assembly_check.preflight`, run automatically before any market data is opened):
   1. the instrument scope is exactly SPY, QQQ and IWM;
   2. `DEV_DIR/data/cache/lab5` holds exactly the 18 files `{SPY,QQQ,IWM}_sip_split_1m_{2016..2021}.csv.gz`, and nothing
      else;
   3. the cache directory is absent or empty. `playbook_review.load` would otherwise unpickle an unverified cache;
   4. `replay_reserved_sessions_2016_2021.csv` is present. Reserved sessions are masked by
      `playbook_review.load` (`scripts.strategy_v2.allowed_mask`);
   5. the sha256 of every file matches `adaptive_playbook_v1/data_verification/REDOWNLOAD_GZ_SHA256SUMS`.

   The loader reads only those per-instrument files and refuses anything other than 2016–2021
   (`playbook_review/load.py`). No reserved validation instrument, 2022–2024 reference data, 2025–2026 holdout or
   `results/lab5_chartreview/` path is reachable from it.
4. **Run once:**
   ```
   python assembly_check.py ../dev "$FRESH_CACHE" "$OUT/assembly_check.json" --authorized-by "<owner per audit §15>"
   ```
   - For each instrument, it loads the context.
   - For each side, `adapter.build_ctx` checks its own assertions: the 1H structure mirror, al1h against the canonical
     EMA, and session mapping. `assembly_check.ctx_checks` then runs (SPEC.md R3-ASM).
   - It stops at the first failing context.
5. **Record.**
   - `assembly_check.json`, holding counts, shares and booleans only, is copied to `evidence/rev3/assembly/` with its
     console log.
   - The cache (pickles of market-derived data) stays outside the repository and is deleted after the run.
   - A ledger entry is added.

## Failure handling

- On any failed assertion or adapter exception: stop. Report the failing check, the context and the root cause.
- Change no rule or threshold to make it pass. An adapter defect is fixed and re-verified synthetically, and the check
  is re-run only under a new authorization.

## Not authorized

- Historical backtesting, strategy simulations and benchmark replays.
- Parameter sweeps.
- Reserved validation, 2022–2024 reference or holdout access.
- Sealed chart-review access.
- Modification of frozen evidence.
