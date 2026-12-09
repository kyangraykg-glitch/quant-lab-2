# Lab 5 official replay: instructions

Approved 2026-12-08 (gate G-R2).

- **Page:** "Lab 5 replay (official)", SHA-256 1719a22b… (with the D1 fix and Q82, play to end)
- **Fallback:** the split build `tools/lab5_replay/dist_split/replay.html` with `episodes_official.json`.

## Before you start

- Warm up on **Practice P1 / P2** if you like. Practice logs are never part of the official analysis.
- Official episodes are **E01 to E20**. Their order and the fitting/held-out split are frozen and sealed. You are not told which episodes are held out, and nothing you do can change that.
- **Do not open the page source or the episodes file** (D2).

## During an episode

- Work as you normally would. Every drawing, edit, delete, undo, entry, add, exit, stop/target change, wait, skip and hold is a record in the hash-chained log **at the moment you make it**, before any further candles appear.
- Each checkpoint (first bar, 10:00, 14:00, last bar of each session) must be answered before the clock can move, unless you use Play to end.
- **Orders (Q82, 2026-12-09):**
  - **Long / Short** opens the ticket. *At entry price* (the default): set the entry price, stop and target (type them or tap the chart). The ticket says whether that is a buy/sell **limit** or **stop**; it waits until the price trades there. *Market (now)* fills at the next 1-minute open.
  - The stop and target must sit on their own side of the entry price (or of the current price for a market order); the ticket refuses otherwise.
  - **Place & play to end** places the order and runs the episode to its end: the stop and target manage the trade, and the checkpoints are passed for you (recorded as passed by Play to end, not as your decisions). **Place order** places it and leaves the clock to you.
  - **Play to end** (bottom bar) does the same at any time, with a one-line reason. **Cancel order** removes an unfilled entry order, with a reason.
  - E01, E02 and E03 each hold an unfilled market order from before this change (nothing has been revealed): tap **Cancel order**, then place your order again.
  - Play to end means the analysis has no checkpoint-by-checkpoint holding or management decisions for that episode; use the manual clock where you would manage the trade yourself.
- Reasons:
  - Use the tags and one line of text.
  - Name the things you actually used, where they apply: the level or zone, the trendline and its anchors, internal or external structure, momentum, why this entry bar, why that stop and target, and why you waited or skipped.
  - Short is fine. Do not tidy reasons after the fact; there is no way to edit a record.
- The tool shows execution events only. **I will give no feedback on results, no totals and no suggestions until all 20 episodes are complete.**

## Saving and resuming

1. At the end of each session (and whenever you stop), tap **Export → Copy log**. Paste the text into a note or a text file named after the episode, for example `E07.json`.
2. To resume, open the page, pick the episode and tap **Resume** in the dialog. If there is no autosave, tap **Paste** and paste the last copied log. The log is replayed and checked before you continue.
3. Official episodes with saved progress can only be resumed (D1 fix): the dialog offers Resume or Paste a log, never Start fresh. If Resume fails, paste your last exported log. On another device, or after the browser storage is cleared, use Paste before doing anything else in that episode.
4. When an episode ends, the export dialog opens by itself and stays until you tap Close. Copy the log before closing it.
5. One log per episode. A resumed log only adds records to the earlier one.

## Submitting logs

- Send each **finished** episode's log as a file attachment, or paste it into the chat. You can send several at once, or all at the end; unfinished ones can be sent as checkpoints.
- I run `scripts/lab5_replay_check_logs.py --accept` on each log. It reports only:
  - **integrity:** the hash chain verifies, and the approved engine re-runs every record to the same head hash;
  - **completeness:** the episode ended, and every checkpoint was answered or passed by Play to end;
  - **progress:** episodes complete, in progress and not started.
- Accepted logs are stored in `data/replay/logs/` and committed to the private repository (owner approved 2026-12-09); their SHA-256 goes into the ledger. Keep your own exported copies as well.
- A later log for the same episode must contain every stored record unchanged, or it is refused.
- When all 20 are complete, the ledger's `official_replay_completed` is set. Only then does analysis begin.

## If something goes wrong

- **Export the log immediately** and keep it unchanged.
- Describe the problem with the episode id and clock (template in `docs/lab5_replay_defects.md`). It is logged before any fix.
- You may continue other episodes meanwhile.

## After the replay (Q79, Q81)

1. **Behavioural analysis on the 10 fitting episodes:**
   - levels and zones, trendline anchors, internal and external structure, momentum;
   - entry timing, structural stops, targets, holding periods;
   - skipped and waited setups;
   - the reasons you gave.
2. Candidate rules are written from it and frozen with a hash.
3. Only then are the 10 held-out logs read, once, for the pre-registered agreement evaluation.
4. A descriptive summary of all 20 can follow. It cannot change the frozen rules.
5. If agreement is insufficient, the reasons are documented and the rules are not retuned on the held-out episodes. If the fitting episodes don't represent your style well enough, new independent discovery episodes are proposed instead.
6. Agreement measures how well the rules reproduce your decisions, not profitability. Both trade and no-trade decisions are evaluated, and every figure comes with its uncertainty: 10 episodes per half is a small sample.
7. None of this starts until all 20 episodes are complete and you give separate approval. No detectors, outcome experiments or optimization without it.
