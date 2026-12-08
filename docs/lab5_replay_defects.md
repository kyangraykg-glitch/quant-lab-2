# Lab 5 official replay: defect log

Rule: any technical defect found during the official replay is written here first, with what it affects and what was done meanwhile. Only then is a fix made. A fix needs the owner's approval and a rebuild whose new hashes are recorded in the ledger. Logs already recorded are never altered.

| # | Found | Defect | Affects | Status |
|---|---|---|---|---|
| D0 | 2026-12-08, before the replay | The forced end-of-episode export dialog was closed by the decision dialog that ended the episode | Export prompt only; records unaffected | Fixed before the replay (one line, opens on the next tick). Owner approved 2026-12-08. In the published official page |
| D1 | 2026-12-08, before the replay | On reopening an episode, the autosave dialog's **Start fresh** started a new log. Its first action then overwrote that episode's autosave | Could discard unexported progress on that device, and a restart after seeing bars would not be a first viewing | **Fixed before the replay (owner approved 2026-12-08).** For an official episode with saved progress, the dialog offers only Resume and Paste a log. A failed resume keeps the dialog open with a message, and Cancel in Paste returns to it. Practice episodes keep Start fresh. Change in `ui.js` only (`tools/lab5_replay/test/d1_patch.json`). Engine, episodes, order and split unchanged. Tested by `tools/lab5_replay/test/d1.playwright.js`. The receipt check still refuses any later log that drops or changes stored records |
| D2 | 2026-12-08, before the replay | The page carries each episode's future bars in its own data, as an offline single file must; the tool never draws them | Hiding depends on not inspecting the page's source or the episodes file | Inherent to the design. Meanwhile: do not open the page source or the episodes JSON |
| D3 | 2026-12-08, before the replay | Autosave uses the browser's local storage, which the viewer may lack or clear | Resume after closing the page | By design, autosave is a convenience only. The exported log text is the record; Paste resumes from it |

## Template for a new defect

- **#, date, episode id and clock** (for example E07, D2 11:35)
- **What happened**, in words, with a screenshot if possible
- **Expected**
- **Records affected:** none / which. Export the log at once and keep it unchanged
- **Interim handling:** for example, continue, or pause that episode
- **Fix proposed:** not made until approved
