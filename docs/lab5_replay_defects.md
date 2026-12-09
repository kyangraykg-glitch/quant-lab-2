# Lab 5 official replay: defect log

Rule: any technical defect found during the official replay is written here first, with what it affects and what was done meanwhile. Only then is a fix made. A fix needs the owner's approval and a rebuild whose new hashes are recorded in the ledger. Logs already recorded are never altered.

| # | Found | Defect | Affects | Status |
|---|---|---|---|---|
| D0 | 2026-12-08, before the replay | The forced end-of-episode export dialog was closed by the decision dialog that ended the episode | Export prompt only; records unaffected | Fixed before the replay (one line, opens on the next tick). Owner approved 2026-12-08. In the published official page |
| D1 | 2026-12-08, before the replay | On reopening an episode, the autosave dialog's **Start fresh** started a new log. Its first action then overwrote that episode's autosave | Could discard unexported progress on that device, and a restart after seeing bars would not be a first viewing | **Fixed before the replay (owner approved 2026-12-08).** For an official episode with saved progress, the dialog offers only Resume and Paste a log. A failed resume keeps the dialog open with a message, and Cancel in Paste returns to it. Practice episodes keep Start fresh. Change in `ui.js` only (`tools/lab5_replay/test/d1_patch.json`). Engine, episodes, order and split unchanged. Tested by `tools/lab5_replay/test/d1.playwright.js`. The receipt check still refuses any later log that drops or changes stored records |
| D2 | 2026-12-08, before the replay | The page carries each episode's future bars in its own data, as an offline single file must; the tool never draws them | Hiding depends on not inspecting the page's source or the episodes file | Inherent to the design. Meanwhile: do not open the page source or the episodes JSON |
| D3 | 2026-12-08, before the replay | Autosave uses the browser's local storage, which the viewer may lack or clear | Resume after closing the page | By design, autosave is a convenience only. The exported log text is the record; Paste resumes from it |
| D4 | 2026-12-09, during the replay (E01, E02, E03 at D1 09:30; also seen in practice P1) | The entry ticket accepts a stop or target on the wrong side of the current price, and it records a "planned entry" price without saying that the order is a market order at the replay clock. In E01 (short) the stop is below the last close; in E02 (long) the target is below it; in E03 (long) the stop is above it. Every episode starts with the last close at 100.00 by construction, and the planned entries (99.30, 92.66) and the markers' times lie in the history | The records hold the owner's intent and the reasons; but on the first advance these orders fill at the next 1-minute open, and a stop or target already crossed then fills at once, which is not what the reasons describe | **Documented, not fixed.** No record is changed. Owner decides how E01, E02 and E03 continue (they have not advanced past D1 09:30). A fix needs approval; proposed: the ticket refuses (or asks to confirm) a stop or target on the wrong side of the last close and shows that entries are market orders at the clock. Analysis will flag such entries |

## Template for a new defect

- **#, date, episode id and clock** (for example E07, D2 11:35)
- **What happened**, in words, with a screenshot if possible
- **Expected**
- **Records affected:** none / which. Export the log at once and keep it unchanged
- **Interim handling:** for example, continue, or pause that episode
- **Fix proposed:** not made until approved
