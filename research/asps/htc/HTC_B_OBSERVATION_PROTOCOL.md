# HTC-B comparison record: observation protocol

> **Approved by the owner 2026-12-27 (decision A-11).** Comparison record only. HTC-A's approved protocol is unchanged and takes priority in any conflict.

## 1. Purpose
HTC-A and HTC-B take the **same entries** and manage them differently. This record answers one question: *on new trades, what does holding the whole position gain and cost, compared with taking half at the prior high?*

It does not test a second strategy. HTC-B is a **comparison record, not a candidate**: its frozen selection rule ruled it out on win rate (46.3% against a 50% floor), and its class stays REMAIN_CLOSED.

## 2. What is recorded

| Item | Rule |
|---|---|
| Rules | HTC-B exactly as frozen at `aad73ba` (`htc.simulate_full`). No change |
| Trades | Every trade recorded for HTC-A, and no others. Same instrument, entry time, fill, starting stop, prior high and target |
| Start | The same first session as HTC-A (on or after 2027-01-04), if approved before then |
| Costs | As HTC-A: $0.04 a share round trip and $0.02 slippage, stressed. Base cost also shown. No dividend credit |
| Data | The bars already fetched for HTC-A. **No extra request, instrument or cost** |
| Storage | A separate file (`evidence/paper_b/`). HTC-A's ledger, script and log are never written to |
| Orders | None. Paper only |

**If approval comes later than the start,** pairs that triggered before approval are marked *reconstructed* and shown separately from pairs recorded as they happened.

## 3. How the two rules differ

| | HTC-A | HTC-B |
|---|---|---|
| At the prior high | Sell half | Hold everything |
| Raising the stop | Only once half is sold | From entry |
| How the stop is raised | To 0.10 daily ATR below a confirmed 4-hour higher low. Never lowered | Same |
| Final target | Measured move, for the remaining half | Measured move, for the whole position |
| Time limit | 15 sessions if the prior high is not reached; 30 in total | Same |

## 4. What is measured
A pair counts when **both** trades have closed. Report the number of pairs every time, with a warning below 100.

1. **Average difference (B minus A)** in R, with its 90% range (section 9). This is the main figure.
2. Pairs where B did better, worse or the same.
3. Win rate, average win, average loss and worst loss for each.
4. Drawdown and time to recover for each.
5. **Round trips:** trades that reached the prior high, where A banked half and B then gave the gain back.
6. How much of the total difference comes from the best three pairs.
7. Each rule's holding time and overnight share.

A one-position-per-instrument account book is shown separately, because B can hold longer and so block a later trade.

## 5. What to expect

| History (75 paired setups, 2016 to 2026-12-18; under 100) | |
|---|---|
| Average difference, B minus A | +0.25R a trade |
| B better / worse / same | 26 / 14 / 35 |
| Correlation of the two results | 0.96 |
| Uncertainty of a 30-pair average | about ±0.25R (90% range) |

- Thirty pairs can show whether B's advantage continues or disappears. They cannot measure it precisely.
- In 2025–26 (9 trades) B did *worse* than A: −0.163R against −0.061R.
- These figures are history the project has already seen, not new evidence.

## 6. What the result can and cannot do
**Can:** inform how payoffs and management are thought about (methodology §12).

**Cannot:**
- count as a second confirmation of HTC. The entries are the same, so **30 pairs are 30 observations, not 60**;
- add to, delay, shorten or change HTC-A's 30-trade review;
- promote HTC-B, change its class, or switch HTC-A to B's management;
- be used to design a blend of A and B;
- become a universal management rule;
- authorize live trading or any new test.

There is no pass or fail. The result is reported beside HTC-A's review and the owner decides what, if anything, follows.

## 7. Integrity
- The frozen code checksums are checked on every run. If they differ, nothing is recorded.
- Entry details must match HTC-A's exactly. Any mismatch stops the recording and is reported.
- Closed results never change. Open trades may update.
- Interim reports show counts and closed results only. No rule changes and no stopping early for performance.
- New pairs stop when HTC-A's observation ends. A trade still open under either rule is followed to its exit if the data permission allows. Otherwise it is reported as *unpaired* and left out of the averages.

## 8. What the owner authorized
1. The recording script `paper_observe_b.py`, with tests on invented data. It reads HTC-A's bars and ledger and changes neither.
2. The data permission `data_expansion/allocation_amendment_9.json`: *"Bars fetched under amendment 2 may also be read, without any further request, to record HTC-B management on HTC-A's observed trades, as a comparison only."*

No extra data request, optimization or live execution.

## 9. Uncertainty
- **Paired:** the figure is the difference within each trade, never two separate averages.
- **Clustered:** entries on either instrument within seven days of a cluster's first entry form one cluster. The 90% range resamples whole clusters (5,000 draws, seed 0), because nearby trades share the same market move.
- With fewer than 10 clusters no range is given. The report says so and shows the pairs only.
- Settings are in `paper_observation_b.json`.
