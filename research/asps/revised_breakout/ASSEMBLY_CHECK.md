# Limited development-data assembly check — exact procedure (PREPARED, NOT EXECUTED)

**Status: not authorized and not executed.** `spec.json` has `assembly_check_authorized: false`. `assembly_check.py`
refuses to run unless that flag is re-frozen to `true` and `--authorized-by` is given. This document is the exact
procedure to follow once the owner authorizes it.

## Purpose and limits

The check confirms that `adapter.build_ctx` assembles valid revised-breakout contexts from the development data. It
produces **no opportunities, decisions, orders, fills, trades or P&L**, and no strategy statistic of any kind. Its
only output is a JSON of booleans and counts.

| Allowed | Not allowed |
|---|---|
| SPY, QQQ, IWM development minute files 2016–2021, already present and checksum-verified (`adaptive_playbook_v1/data_verification/REDOWNLOAD_GZ_SHA256SUMS`) | Any download or paid data request; API credentials |
| Reserved sessions inside 2016–2021 loaded only as masked (`playbook_review.load`, `replay_reserved_sessions_2016_2021.csv`) | Reserved validation instruments, 2022–2024 reference data, 2025–2026 holdout, sealed chart-review files (`results/lab5_chartreview/`) |
| Context assembly and structural assertions | `rb.recognize`, `rb.evaluate`, books, portfolio, `run_rb.py` |

## Steps

1. **Authorization record (owner).** A new commit that sets `"assembly_check_authorized": true` in `spec.json` and
   writes a new checksum record `spec_rev2a.sha256`. Existing records `spec.sha256` and `spec_rev2.sha256` are not
   overwritten. The commit message names the authorizer.
2. **Pre-checks** (from `research/asps/revised_breakout`, with
   `PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1`):
   - `python -m pytest -q tests` must pass;
   - `python3 verify_frozen.py` must PASS;
   - `git status` clean.
3. **Run once:**
   ```
   python assembly_check.py "$DEV_DIR" "$CACHE_DIR" "$OUT_DIR/assembly_check.json" --authorized-by "<owner name>"
   ```
   - `DEV_DIR` is the development directory holding `data/cache/lab5/{SPY,QQQ,IWM}_sip_split_1m_{2016..2021}.csv.gz`
     and `replay_reserved_sessions_2016_2021.csv`.
   - `CACHE_DIR` and `OUT_DIR` are gitignored scratch locations outside the repository.
4. **What the script does, in order:**
   1. `run_apv1.verify_data(DEV_DIR)`: the exact set of development files with matching sha256; it aborts otherwise.
   2. For each symbol: `playbook_review.load` builds the frozen engine context with reserved sessions masked.
   3. For each side: `adapter.build_ctx`, which itself asserts:
      - the 1H structure mirror equals the engine's `st1h`;
      - the engine's `cx["al1h"]` equals the canonical 1H EMA adapter. On a difference it raises and names the first
        differing 15m bar; record and stop, do not proceed;
      - every 15m bar maps to a minute session.
   4. `assembly_check.ctx_checks` on each context:
      - array lengths;
      - strictly increasing bar times;
      - no bar after 2021-12-31;
      - OHLC consistency;
      - ATR availability share;
      - masked share;
      - monotone session index;
      - `sess_ok` = per-session AND of the mask;
      - flat minutes;
      - bar closes within the session;
      - EMA causality (source end ≤ bar end) and availability;
      - crossover event count;
      - 1H candle ordering;
      - protected-level and id consistency;
      - fractal confirmation after the extreme;
      - significant-zone and trendline coverage counts.
   5. It writes `assembly_check.json` and prints `RESULT: PASS|FAIL`; exit status 0 only on PASS.
5. **Record.**
   - Commit `assembly_check.json`: counts and booleans only, no prices.
   - Add a ledger entry.
   - Nothing else is run. A historical evaluation needs its own separate authorization.

## Failure handling

- On a raised assertion or a FAIL flag, stop. Report the failing check with its symbol, side and first index.
- Do not change any rule or parameter to make the check pass. An adapter defect is fixed and re-verified synthetically
  first, and only then re-run under a new authorization.
