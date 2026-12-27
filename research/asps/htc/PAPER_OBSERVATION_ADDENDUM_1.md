# HTC paper observation: addendum 1

> **Approved by the owner 2026-12-27 (decision A-13).** It says how to run the approved protocol safely. It changes no strategy rule and does not edit `PAPER_OBSERVATION_PROTOCOL.md`. For the commands, use this file instead of that protocol's "Operation" section.

## 1. How to run it
From 2027-01-04, after each session: **after 17:00 New York time, or 14:00 on early-close days.**

```
cd research/asps/data_expansion && python fetch_paper.py        # keys from the environment, never printed
cd ../htc && python paper_run.py YYYY-MM-DD                     # the session just completed
```

`paper_run.py` checks first, then records HTC-A, then the HTC-B comparison. **If a check fails, neither is recorded.** Do not run `paper_observe.py` alone: it skips the checks.

Once the first sessions exist, also run `python fetch_paper.py --recheck` the next day, for at least the first 10 sessions and then about monthly.

## 2. The fault that was corrected
The download could save the 15:30 bar before it had finished, and saved bars are never downloaded again. On invented bars, the original script did exactly that: run at 16:05 and again at 17:00, it kept the unfinished bar.

## 3. How problems are now handled

| Problem | What happens |
|---|---|
| **Unfinished bar** | Never saved. Only sessions that closed at least 60 minutes ago are kept. The rest is requested again next time |
| **Bar published late, at the end of the saved data** | Recording is refused that day. The next fetch picks it up |
| **Missing bar inside a session** | Recording refused and logged, until the owner enters a dated decision |
| **A saved bar changes, or bars are downloaded again and differ** | Each complete session has a stored fingerprint (no prices). If it no longer matches, recording is refused and logged. The fingerprint is never replaced |
| **The provider later revises a bar** | `--recheck` finds it. **The bars first saved stay in use.** The difference is logged and every run shows a warning until the owner decides |
| **Code, settings or permission files change** | Recording refused. `htc2_freeze.sha256` and `paper_tools.sha256` are both checked |
| **A closed trade would change** | Recording stops (already in the approved script) |

**Records:** `evidence/paper/integrity_log.jsonl` (append-only), `bar_digests.csv` (fingerprints) and `integrity_resolutions.json` (owner decisions: `id`, `decision`, `date`). A decision clears a warning. It never edits a bar or a recorded trade.

## 4. What is verified and what is not

| Statement | Status |
|---|---|
| The corrected script does not save an unfinished bar from an unsettled session | **Verified on invented bars** |
| Missing, changed and revised bars are detected, logged and handled as above | **Verified on invented bars** |
| The first saved bars are not overwritten | **Verified on invented bars** |
| The provider returns unfinished bars if asked too early | **Unknown.** Assumed possible |
| The final bar is complete and final 60 minutes after the close | **Unknown.** 17:00 is a precaution, not a guarantee |
| The provider never revises a bar later | **Unknown.** `--recheck` exists to find out |
| The corrected script works against the real service | **Not verified.** It can first be run on 2027-01-04, after the close |

An unfinished bar that arrives after the 60-minute wait looks like any other bar. Only `--recheck` could reveal it, by finding a different value later.

`--recheck` repeats requests for observation sessions only (never the warm-up), inside the instruments, dates and zero cost of amendment 2. That amendment does not mention repeat requests, so the owner approved them separately on 2026-12-27, for integrity checks only (`allocation_amendment_10.json`).

## 5. Other points
1. The 30 closed trades are recorded setups. The portfolio book is reported beside them at the review.
2. Reports state that no dividends are credited and cancelled signals are not recorded.
3. The protocol's description of the 2025–2026 data was correct on 2026-12-20. Later approved work used SPY and QQQ data to 2026-12-18.
4. This observation tests the frozen rules, not manual execution.
5. **Corrected 2026-12-27:** an instrument with no candidate correction no longer stops the run. The log lists it under `no_opportunity` ([details](HTC_RECORDER_CORRECTION_1.md)).
6. **The bars must be kept.** They are not stored in the repository. If they are lost, downloading them again is safe: the fingerprints show any difference. The evidence folders must also be kept, or the fingerprints and ledger are lost.

**Checksum of `paper_tools.sha256` at approval:** `79af014ca5f3e647beb316214d7cb30994965bbd63f2537be2bc6448ff300e1d`
