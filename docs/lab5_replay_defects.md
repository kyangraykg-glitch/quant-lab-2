# Lab 5 official replay: defect log

Rule: any technical defect found during the official replay is written here first, with what it affects and what was done meanwhile. Only then is a fix made. A fix needs the owner's approval and a rebuild whose new hashes are recorded in the ledger. Logs already recorded are never altered.

| # | Found | Defect | Affects | Status |
|---|---|---|---|---|
| D0 | 2026-12-08, before the replay | The forced end-of-episode export dialog was closed by the decision dialog that ended the episode | Export prompt only; records unaffected | Fixed before the replay (one line, opens on the next tick). Owner approved 2026-12-08. In the published official page |
| D1 | 2026-12-08, before the replay | On reopening an episode, the autosave dialog's **Start fresh** starts a new log. Its first action then overwrites that episode's autosave | Could discard unexported progress on that device, and a restart after seeing bars would not be a first viewing | **Not fixed (needs approval).** Meanwhile: never tap Start fresh on an official episode; export after each session. The receipt check refuses any later log that does not contain the stored records unchanged, so a restart cannot replace a submitted log |
| D2 | 2026-12-08, before the replay | The page carries each episode's future bars in its own data, as an offline single file must; the tool never draws them | Hiding depends on not inspecting the page's source or the episodes file | Inherent to the design. Meanwhile: do not open the page source or the episodes JSON |
| D3 | 2026-12-08, before the replay | Autosave uses the browser's local storage, which the viewer may lack or clear | Resume after closing the page | By design, autosave is a convenience only. The exported log text is the record; Paste resumes from it |

## Template for a new defect

- **#, date, episode id and clock** (for example E07, D2 11:35)
- **What happened**, in words, with a screenshot if possible
- **Expected**
- **Records affected:** none / which. Export the log at once and keep it unchanged
- **Interim handling:** for example, continue, or pause that episode
- **Fix proposed:** not made until approved
