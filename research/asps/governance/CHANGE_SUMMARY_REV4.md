# Change summary: revision 4 (2026-12-27)

Basis: the owner's final review and conditional approval directive. Compared with commit `11e71b9`. *A record of revision 4 as presented. Its blockers 1 and 4 and the minor point were settled by the owner's final approval the same day; see [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).*

## 1. What changed

| Area | Change |
|---|---|
| **Governing document** | Your decisions entered. Twelve outline gaps filled. Win-rate exception limited to HTC. Confidence bounds no longer a general gate. Framework numbers are guidance |
| **HTC-B comparison** | Protocol approved; recording script and data permission added |
| **30-trade review** | Eight clarifications entered. "Reject" is now "Discontinue". Portfolio book can hold back the recommendation. Benchmark methods written and fixed, not run |
| **HTC materials** | Notice, card and running instructions added as new files |
| **Recording fault** | `fetch_paper.py` no longer saves bars from a session that closed less than 60 minutes ago. New checks refuse and log missing or changed bars |
| **Data registry** | Seven dated rows added; every earlier row kept |
| **Status files** | One dated entry each in `PROJECT_STATUS.md` and `docs/research_ledger.md` |

**Not changed:** frozen HTC rules, code, specifications and checksums; the approved observation protocol, its settings and `paper_observe.py`; the access gate; amendment 2; every classification, ledger and result.

## 2. What was checked

| Check | Result |
|---|---|
| Tests on invented bars: 24 new, 48 existing | All 72 pass |
| Original download script on the same bars | Keeps the unfinished bar permanently, so the fault was real |
| Three invented months, from download to both records | Same entries for A and B; no closed trade changed; no warm-up trade recorded |
| Frozen HTC checksums (7 files) | Match |
| B1 V3, C1, N1 and B1 V4 figures | Re-added from committed ledgers; match their reports |
| Independent review of these changes | **Not done.** You asked for no further audit. The author checked them |

## 3. Remaining operational blockers

| # | Blocker | Needed by |
|---|---|---|
| 1 | **The package is not committed.** The observation should run on a recorded version. Needs your approval to push | 2027-01-04 |
| 2 | **No place is set for the daily run.** It needs your data keys, and storage that keeps the bars and evidence between runs. Nothing is scheduled | 2027-01-04 |
| 3 | **Not proven against the real provider.** The earliest possible run is 2027-01-04 after the close. Whether bars are final by 17:00 is unknown | First run, then the repeat checks |
| 4 | **Two points to confirm:** the meaning of "material" portfolio underperformance, and repeat requests to detect revisions | First closed trade; 2027-01-05 |
| 5 | **Data permission for the review benchmarks.** Without it the best possible outcome is *inconclusive* | The 30-trade review |
| 6 | **Data permission ends 2031-12-31.** Thirty trades by then is likely but not certain (about 78% at the long-run rate, 9% at the recent rate) | Count-only check, 2031-06-30 |

**Minor:** `paper_observe.py` stops with an error, recording nothing, if an instrument has shown no candidate correction at all since July 2026. Unlikely, harmless to the records, and outside what you authorized, so it was not changed.
