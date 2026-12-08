# Lab 5 sequential replay protocol (v1.0, 2026-12-08)

Frozen before the sampler runs. Its SHA-256 is in `results/lab5_replay_protocol.sha256`, and the
sampler refuses to run if the file changes. Every number named here is in `config/lab5.yaml`
under `replay:` and is covered by the rules hash. Authority: the owner's Revision 3 decisions and
Amendment A1 (rules section 11; Q63 to Q70).

## 1. Purpose and status of the data

The replay is a discovery exercise. The owner trades three-session episodes bar by bar, and their
decisions are later turned into candidate rules (section 8).

- **What the replay is not.** It is not evidence of profitability, and no result is reported as
  performance.
- **Excluded sessions.** Every drawn episode (official, practice, reserve) and the 5 sessions on
  either side of it are excluded from all confirmatory research (section 5).

## 2. Pool and episodes

- **Pool.** SPY and QQQ regular sessions, 2016-02-01 to 2024-12-31, from the Lab 5 cache
  (adjustment `split`). Nothing after 2024-12-31 16:00 ET is read, and no legacy holdout data is
  used.
- **Episode.** One symbol and three consecutive sessions.
- **History.** The tool shows the 31 sessions before the episode as history, at least 60 4h, 150
  1h, 300 15m and 400 5m bars.
- **Earliest start.** A candidate start needs 31 earlier sessions in the cache (Q67).

## 3. Strata (from information known at the episode start only)

Daily bars are built from the regular-session minutes. Daily ATR is Wilder ATR(14). Everything is
measured at the close of the session before the start, over the 20 daily changes ending there
(21 closes, Q68). The strata are assigned in this order of priority:

1. **High-volatility.** ATR / close is at or above the 75th percentile of its trailing 250 values.
   Where fewer than 250 exist, use what exists, with at least 20 (Q67).
2. **Trending.** The efficiency ratio (|net change| / sum of |daily changes|) is at least 0.4, and
   the absolute 20-session change is at least 2 daily ATR.
3. **Ranging.** The efficiency ratio is at most 0.2.
4. **Ambiguous.** Everything else.

If any stratum has fewer than 40 candidate starts (pooled over both symbols), the sampler stops
and reports. Selection never uses anything after the episode start.

## 4. Draws

All draws come from one seed (`replay.seed`) split into independent streams by
`numpy.random.SeedSequence(seed).spawn`. The streams are used in this order:

1. **Official.** 5 per stratum, 20 in all, drawn stratum by stratum in the order above.
2. **Reserve.** 8, at most 2 per stratum. These are for the up to 8 extra episodes the stopping
   criteria allow.
3. **Practice.** 2, from any stratum.

Rules for every draw:

- **One draw per slot.** Each slot is a uniform draw from the remaining eligible starts.
- **Spacing.** At least 30 sessions lie between any two drawn episodes, whatever their symbol, so no
  two episodes share or neighbour a session.
- **Symbols.** Slots alternate SPY and QQQ where possible. If the preferred symbol has no eligible
  start, the other symbol is used, and this is logged.
- **Practice is separate.** Practice episodes are drawn last and are disjoint from the official
  and reserve episodes. They are excluded from the official sample and from all confirmatory
  research.
- **Held-out split.** The fourth stream splits the 20 official episodes into a fitting half and a
  held-out half, stratified (within each stratum, 3 and 2 alternately). The split is written to the
  sealed manifest and to the ledger by episode id before any rule is fitted.

The manifest (`results/lab5_replay_manifest.json`) is **SEALED**. It holds episode ids, symbols,
session ranges, strata and data-file hashes, and the owner does not open it. Reports print only
counts per stratum and the excluded fraction, never dates.

## 5. Discovery reservation

- **Reserved sessions.** All drawn episodes, plus 5 sessions before and after each (Q65 window and
  lookback buffer, `replay_exclusion.buffer_sessions`). Confirmatory event generators drop every
  event whose decision session is reserved (`lab5/replay_exclusion.py`).
- **Limit.** The exact fraction of 2016 to 2024 sessions excluded is reported. Above 20%, the sampler
  stops and asks.
- **The history panels (Q69).** The 31 history sessions shown before each episode are not
  reserved under this rule. The owner sees them only as completed history, never bar by bar. The
  fraction excluded if they were reserved too is also reported, for the owner's decision.

## 6. Episode files

Each file holds:

- an anonymized episode id;
- the 1-minute bars of the three episode sessions;
- the 5m, 15m, 1h and 4h bars of the history and episode sessions, each with its completion time;
- the scale factor.

Prices are rescaled so that the last regular-session close before the episode is 100. Times are
relative: a session number (history negative, episode 1 to 3) and the minute of the day in ET.
Symbol, dates, weekdays, real prices and volume are not stored.

Bars are built by Lab 2's session-anchored aggregator through `lab5.data.build_bars` (the Stage 1A
bar rules). The browser never computes a bar boundary. Official episode files are generated but kept
out of the tool until the owner approves the interface.

## 7. Replay rules (tool R1)

**Panels and clock.** There are four synchronized panels (4h, 1h, 15m, 5m) on one replay clock.
Only bars completed at the clock are drawn. The clock moves on completed bars: one 5m, 15m or 1h
step at a time.

**Checkpoints.** The required checkpoints in each session are:

- after the first 5m bar;
- at 10:00 ET and 14:00 ET;
- at the last 5m bar. If a position is open here, the owner must decide to hold or exit.

At each checkpoint the owner records wait, skip or an action, with a reason. The tool will not
advance until they do. A 15m or 1h step runs the 1-minute simulation and halts at the earliest of:

- the requested step;
- the next checkpoint;
- a stop or target fill;
- a session boundary.

**Entries.** Each entry records:

- direction, and intent (intraday or swing);
- entry type (close beyond structure, break and retest, other);
- context (continuation, potential reversal, countertrend correction, range breakout, other);
- reasons (trendline break, range break, level reclaim, internal change of character, momentum,
  sweep, target room, other);
- confidence 1 to 5, and one line of reasoning.

A stop is expected. "No stop" is allowed but flagged. Changing a stop or target needs a reason tag
and one line of text.

**Execution** (1-minute bars):

- A market order decided at a bar close fills at the next 1-minute open.
- Stops are stop-market orders and targets are limit orders.
- A bar that opens beyond a level fills at that open (a gap).
- If both stop and target are touched in one bar, the stop fills first, flagged
  `ambiguous_bar=true`.
- The entry bar counts.
- A modification takes effect from the next 1-minute bar.
- No costs are applied in the tool.

**Episode end.** An open position is not closed. It is recorded as `unresolved`, never as a win or
a loss.

**No feedback.** No profit and loss, R-multiple, running total or aggregate performance is shown,
in practice or official episodes. Only execution events are shown, for example "buy filled at
101.23" or "gap through stop: filled at the open 99.80".

**Records.** The log is append-only and hash-chained: SHA-256 of the previous record plus this
record's content. A record is written before any later bar is revealed, and nothing can be edited
or deleted. Drawings (horizontal line, zone, trendline) are stored in time and price; creating,
editing, deleting, undoing and redoing each adds a record. The log can be exported at any time,
and an export is forced at the end of each episode. Importing an export resumes the exact state.
`scripts/lab5_replay_verify.py` checks the chain and the schema.

## 8. Rule-elicitation evaluation (Part 5; run only after the official replay)

`scripts/lab5_replay_agreement.py` fits candidate rules on the fitting half of the episodes only.
It evaluates them on the held-out half only:

- **Decision agreement.** Measured against the majority-class baseline and simple baselines
  (always wait, always skip, direction from the 1h trend).
- **Direction.** Long and short decision accuracy.
- **Decision types.** Enter, wait and skip separately, each with precision, recall and balanced
  accuracy.
- **Matching tolerances,** fixed now (`replay.agreement`):

  | Item | Price tolerance | Other tolerance |
  | --- | --- | --- |
  | Levels | 0.25 ATR15 | none |
  | Trendline anchors | 0.25 ATR15 | 2 bars of their timeframe |
  | Entries | 0.25 ATR15 | none |
  | Stops and targets | 0.5 ATR15 | none |
  | Decision timing | none | 3 bars of 5m |

No single raw agreement number is a stopping criterion. If the whole discretionary process cannot
be reproduced, that is reported, and a component that is independently supported goes on through
its own pre-registered gate.
