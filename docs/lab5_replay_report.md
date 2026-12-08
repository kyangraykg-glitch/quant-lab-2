# Lab 5, A1 + replay work: report at gate G-R1

Date 2026-12-08. Branch `lab5`, mirrored to `claude/new-session-r8ckin`. The official replay has **not** started (ledger `replay.official_replay_started: false`). Work stops here until the owner has tested and approved the practice build.

## 1. Hashes

| Item | SHA-256 |
|---|---|
| docs/rules_lab5.md | 519b3f0c03d2d247ca96fa597eb8c08f7b0750881159e0367ca3a1f0bfc9e340 |
| config/lab5.yaml | ff545dc1ef477592a7382af9a53cd9f0940e27c57f9c0bc2f79efce883be0cc1 |
| results/lab5_plan.md | fbd527fe09884b85dd04c50ac723bdbc575ebbae3d7a740a05b82bfe721b0f03 |
| Replay protocol docs/lab5_replay_protocol.md (frozen before sampling) | 2f81e3322be11e3f77af1c0564ca774052c356fd4c7dd86e5cb0a22521690f78 |
| SEALED results/lab5_replay_manifest.json | 20a9929c19cd99667874402945c04a5af0c9c2667ac7626ffdad9640e0d3fb2a |
| tools/lab5_replay/dist/replay_practice.html (512,132 bytes) | 16d3f6048b94d4323e73694008ba2f1b57463977816222a871f24986004a4ea8 |

Notes on the hashes:

- `python scripts/lab5_hash.py` reports a match.
- Rules and config were re-hashed at each recorded change: Part 1 (21769c58 / 1aabfede), Part 2 (b4bfdc8a / d1b76a49), Part 4 (371dc1d8 / 91d82388), Part 3 (46681204 / 91d82388) and Part 5 (519b3f0c / ff545dc1). Each commit says why.
- The plan has not changed since Part 1.

## 2. Part 1: Amendment A1 (Q63), confirmed

- **Status.**
  - The Stage 1A blind review is recorded as `incomplete_superseded`.
  - The pass thresholds are kept on record but unused.
  - `chart_review.scoring_enabled: false`.
  - The 13 annotated charts are qualitative discovery only.
- **Sealed files.** The three sealed files (answer_key.json, key_charts.pdf, selection_detail.json) were not opened. Their SHA-256s are on record in the ledger, and `git diff` since the Stage 1A report shows no change to them.
- **Scorer.** `scripts/lab5_chartreview_score.py` refuses to run, citing Amendment A1, before it reads any file (tested).
- **Detector freeze.** `stage1a_detector_hashes` is set to `validated: false`. All 11 lab5/structure/ files still match their recorded hashes, and none was edited.
- **Revision 3.** Its decisions are recorded in rules section 11, the plan's change note and the config approval keys. **The Revision 3 text itself is not in the repo**: I recorded it from your prompt and message. Please add the source text if you want it versioned.

## 3. Stage 1B status (Part 2)

Built, and tested on synthetic data only:

- Ledger A (intraday, 4%, Holm split P 2.8% / I 1.2%) and Ledger B (multi-session, 1%), with BY exploratory control at 10%. The allocations are marked **proposed**.
- A power calculator for the 96 / 120 / 144 ceilings (results/lab5_power_ceilings.json). Events needed per test:

  | Ceiling | Ledger A | Ledger B |
  |---|---|---|
  | 96 | 2484 | 2900 |
  | 120 | 2551 | 2966 |
  | 144 | 2606 | 3020 |

- The multi-session first-passage outcome (Q65, Q66). It refuses real data before a frozen spec exists.
- The replay-discovery exclusion (each episode ±5 sessions).

Limitations:

- **Ledger B power.** Ledger B's power numbers use the intraday planning σ/δ, which do not suit multi-session outcomes. No family can be called powered until Stage 2 event counts exist.
- **Detectors not built.** No Stage 1B prompt is in the repo, and this prompt forbids new strategy detectors, so the H1–H8 event detectors were **not** built.
- **No experiments.** No real-outcome experiment was run.

## 4. Replay tool R1 (Part 3)

**Technical choice: a custom canvas renderer in pure JavaScript, one self-contained HTML file with no network.** I chose it over lightweight-charts 5.3.0 (Apache-2.0) for three reasons:

- lightweight-charts has no built-in drawing tools, and its plugins need hand-written hit-testing for every shape;
- its touch scrolling conflicts with touch drawing;
- a custom renderer gives one shared drawing model across the four synced panels (5m, 15m, 1h, 4h).

The engine:

- Fills are simulated on 1-minute bars: market orders fill at the next 1-minute open; gaps fill at the open; a bar that touches both stop and target counts as a stop.
- Advancing halts at the requested step, a checkpoint (first bar, 10:00, 14:00, last bar), the session close, or a fill.
- The log is append-only and hash-chained. Importing a log replays it to the exact same state.

**Tests: all passed.**

- 19 Node engine tests cover:
  - no look-ahead on any panel;
  - checkpoints that cannot be skipped;
  - reasons required for every decision;
  - session-close halts;
  - fill, gap and ambiguous-bar rules;
  - undo and redo;
  - tamper detection;
  - exact replay from a log.
- 8 pytest tests cover:
  - a cross-language hash chain (JavaScript writes, Python verifies);
  - tamper detection;
  - CSV export;
  - a build that refuses official episodes and network URLs;
  - disjoint practice and official sessions;
  - the iPad-viewport smoke test.
- The smoke test passed: import reproduced an identical state, with no console errors and no network requests. **It ran in Chromium at 1180×820 with touch emulation, not in real iPad Safari**, so the owner's test on the iPad is the real check.

Screens are in docs/lab5_replay_screens/.

**Practice build:** `tools/lab5_replay/dist/replay_practice.html`. It holds practice episodes P1 and P2 only. How to open it on the iPad is in docs/lab5_replay_howto.md. The iPad Files app can preview the file but may not run its scripts. The reliable way is `python3 -m http.server 8000` in that folder on the Mac, then open `http://<mac-ip>:8000/replay_practice.html` in iPad Safari.

## 5. Replay sampling (Part 4)

The protocol was frozen and hashed before any sampling. The sampler ran once.

| Stratum | Candidates (pooled) | SPY | QQQ | Official | 
|---|---|---|---|---|
| high_volatility | 922 | 433 | 489 | 5 |
| trending | 824 | 394 | 430 | 5 |
| ranging | 1395 | 706 | 689 | 5 |
| ambiguous | 1317 | 696 | 621 | 5 |

- Episodes: 20 official, 8 reserve and 2 practice. No stratum needed a fallback.
- The held-out split (10 fitting / 10 held out) is recorded by id in the ledger, before any rule was fitted.
- **Excluded fraction: 17.0%** of candidate sessions are reserved by episodes ±5 sessions.
- If the 31 history sessions shown before each episode were reserved too, it would be **57.6%**. Q69's default is not to reserve them, because the history is seen only as completed context. Please confirm.
- No dates are printed anywhere. The official and reserve episode files sit in gitignored data/replay/ and are never in the tool.

## 6. Part 5: rule-elicitation evaluation (built, not run)

`scripts/lab5_replay_agreement.py` with `lab5/replay_agreement.py`:

- **Fitting and scoring.** A rule is fitted on the fitting half only and scored on the held-out half only.
- **Decision agreement.** Reported beside four baselines: majority class from the fitting half, always wait, always skip, and the 1h-trend direction (Q74).
- **Per-class metrics.** Enter, wait and skip one-vs-rest precision, recall and balanced accuracy, plus long and short accuracy.
- **Drawing and price agreement.** Agreement on levels, trendline anchors, entries, stops and targets, at the tolerances fixed in config `replay.agreement`.
- **Safeguards.**
  - It refuses to run until the ledger has `replay.official_replay_completed: true`.
  - It refuses broken or foreign logs.
  - It computes no profit or loss.
  - No single number in it is a stopping criterion.
- **Tests.** 12 tests, all on synthetic episodes and logs.
- **Reproducibility limitation.** Agreement measures how well a written rule reproduces the owner's choices on 10 held-out episodes. That is a small sample from one person. A high or low score does not stop the other components, which proceed through their own pre-registered gates.

## 7. Part 6: futures feasibility

docs/lab5_futures_feasibility.md:

- **Contract specs.** Cited from CME/COMEX pages for NQ/MNQ, ES/MES and GC/MGC.
- **Data sources.** CME DataMine, Databento, FirstRate, MarketParquet and others, with each one's samples, coverage, format, licence and sign-up needs.
- **Commission.** Left **unknown**, and config `costs.futures.commission_per_side` stays null.
- **Status.** Nothing was downloaded, bought or signed up for. It states that ETF findings are not evidence for futures or options.
- **Conclusion.** Free samples are enough to check formats only. Research-grade history needs an account, which needs your approval.

## 8. Your points

- **Four replay-derived hypotheses vs a budget that reserves one (Q64).** Each replay-derived hypothesis is an ordinary inferential test inside the 144 ceiling and inside its ledger's Holm family. Up to four may be listed before the Stage 2 freeze, and each displaces one slot, so the ceiling is never exceeded. A fifth needs a new plan. The reserved slot is the minimum, not the maximum.
- **Live evaluation vs forward confirmation.**
  - Forward confirmation comes first: data collected after the freeze, and the 2025–2026 legacy holdout (kept locked). As you asked, the legacy holdout is not described as completely untouched.
  - Live evaluation, if any, comes only after forward confirmation passes. As recorded, that is not before early 2028.
  - Nothing in this work trades live.
- **Discretionary practice vs paper trading.**
  - The replay is **historical discretionary practice**: anonymized past bars, revealed step by step, with simulated fills and no costs. It elicits rules and measures agreement.
  - **Paper trading** is forward, in real time, on a broker's simulator. It is not part of this stage, and replay results are not paper-trading results.

## 9. New questions with defaults

| Q# | Topic | Default |
|---|---|---|
| Q63 | Amendment A1 | Stage 1A review superseded; thresholds unused; sealed files stay closed |
| Q64 | Replay hypotheses and the budget | Up to 4, inside the 144 ceiling and the Holm families |
| Q65 | Multi-session window | Up to 5 sessions |
| Q66 | Gaps and the entry bar | Gap fills at the open; the entry bar counts; ambiguous bar is stop-first |
| Q67 | Replay history | 31 history sessions |
| Q68 | Strata window | 20 daily changes; Wilder ATR14 vol percentile |
| Q69 | History sessions in the exclusion | Not reserved (17.0%, vs 57.6% if reserved) |
| Q70 | Practice episodes and the split | Practice from their own seed stream; split by a fourth stream |
| Q71 | Clock on a fill | Halts at the close of the 5m bar holding the fill |
| Q72 | Exit at the last checkpoint | Recorded `unresolved`, `exit_order_unfilled` |
| Q73 | Volume and scale | Volume not shown; scale stored but never displayed |
| Q74 | Part 5 baselines and run gate | As in section 6 |

## 10. Diff check against `lab4`

`git diff --name-only lab4 HEAD`, with every path containing `lab5` removed, leaves only `.gitignore`. Two lines were added to it: `data/replay/` and `node_modules/`. No earlier-lab path changed: lab2/, lab3/, lab3b/, lab4/, their configs, rules, plans and results, and results/test_ledger.json are all unchanged. tools/lab5_replay/ is new.

## 11. Next, after your approval

1. You test `replay_practice.html` on the iPad with P1 and P2, and send back any interface changes.
2. Once you approve the interface, the official replay starts: 20 episodes, logs exported from the tool.
3. When all 20 logs are in, `official_replay_completed` is set and Part 5 runs on the held-out half.
