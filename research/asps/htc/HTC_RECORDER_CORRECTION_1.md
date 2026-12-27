# HTC recorder correction 1

**2026-12-27. Authorized by the owner: narrow investigation and correction of `paper_observe.py`.**

**Defect (confirmed).** `htc.scan` returns a table with no columns when an instrument has had no candidate correction at all since the first bar (2026-07-01). The recorder then read the column `status` and stopped with `KeyError`. Nothing false could be recorded, but nothing would be recorded for the *other* instrument either.

**Correction.** Two additions to `paper_observe.py`:
1. If the scan is empty, go on to the next instrument.
2. Each line of `run_log.jsonl` lists the instruments with no recorded setup so far, as `no_opportunity`.

The frozen `htc.py` is unchanged. So are the entry, exit, stop, target, management, cost and window rules, and every ledger field.

**Tests (invented bars only), `test_paper_observe_empty.py`:**

| Test | Result |
|---|---|
| The original script fails on bars with no candidate | Confirmed |
| Both instruments empty: a valid empty record, and HTC-B records zero pairs | Pass |
| One instrument empty: the other is still recorded | Pass |
| Trades recorded after an empty start | Pass |
| **Original and corrected scripts on 12 random synthetic markets (8 to 11 trades each)** | **Ledgers identical, byte for byte** |

The original version stays in the repository's history at commit `11e71b9`.
