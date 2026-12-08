# Lab 5, Stage 1A report: detectors, lag table and the blank chart packet

Branch `lab5`, 2026-12-08. Outcome-blind: no forward return, MFE, MAE, event outcome, control
comparison or p-value was computed, and no function takes a horizon. Stage 1B was not started. The
work stops at gate G1A, waiting for the owner's marked form.

## 1. Hashes

| File | SHA-256 |
| --- | --- |
| docs/rules_lab5.md | d2646c562cddcaf157e26ed0bfc234b0a1a08da283a4d57efe3e41545c87efc1 |
| config/lab5.yaml | deebd182f2ae51dae13a2078a4ae62158b7172cd4ad3894efeade5059eea558a |
| results/lab5_plan.md | 17ed128d445412d5f5afc9034a754a29c40d72420c4c223cab01d6b85a2c113d (unchanged since approval) |
| results/lab5_chartreview/packet.pdf | 64c2bd2a042dddff5fd8d142c2bf186c2b99c7470f78906127b2807fac39a56b |
| results/lab5_chartreview/form.md | 036489d2172dffbed73616d3aea9474a0ddac251836efa021f083cde30c83e4f |
| answer_key.json (sealed) | d5522911cfbec6dd8645c606d226293948223e52f048c2ac059140d230dcf7ff |
| key_charts.pdf (sealed) | 8d6b5f5e75c6265ec10f54e54c68e66fb0d64ea70bbe2a2d96e7feeda326b458 |
| selection_detail.json (sealed) | 7b6491053bbdc1931dddf3305da37011ece9983b279bdec5927caf351fecb689 |

- **Rules and config changes.** They changed only to add Q50 to Q62 and the `stage1a:` config block. The
  re-hash is recorded in commit da3e386.
- **Run script.** `scripts/lab5_stage1a.py` refuses to run on a hash mismatch. Both runs went
  through with the check in force.
- **Determinism.** The second run reproduced the packet, key and key-chart hashes byte for byte.

**Detector freeze (provisional).** `results/lab5_ledger.json` → `stage1a_detector_hashes`,
status `provisional`:

| File | SHA-256 |
| --- | --- |
| `__init__.py` | 18d41daa44ab3555c44c4681dca0f89928678338695125e6c35559c4a37ab31e |
| `common.py` | e0737b9c62dcb7c43f44ebed95b253ccc39aa22925af3aab64bc8f281caa7b59 |
| `fractal.py` | fd987e4bdcd60bbb3682a0ad0b545a62929b284b3b8c4dd5cac25b818e2c592b |
| `s0.py` | 836d8e5f97ed93df6ec273f0e5dca392cd7b16ab83f8e5f5cce5125608198976 |
| `s1.py` | 81306a3be5e3505e947c4e091af33b5eecd9b35c7834c94e12d80983a2280cc3 |
| `s2.py` | 3ee2d7c272f0c0d9b5e0b3946caff60625c49ef18957bb1b32910d7315fb67f7 |
| `s3.py` | abec2e399d7ac6da623c54a97be2240f96ae3756b35908f364b8f4fcb927e41a |
| `s4.py` | ca05a6e97406fe9b79adf2445275471d308b1cb4499b9d1662ebb166b98f4c58 |
| `s5.py` | 13948c59f9cfa02c46bcea5eb37f9006ccf2d81fa7a489fc4b9dfaad5a0ac24d |
| `s6.py` | 7e9ef7529b1b11be1edc42135ba797a39fd7238644fe21bca930271a0f43cec7 |
| `state.py` | dfd1abd2a34acb838f21e2f6d83da7db60505ad7fe7c5d6af9c3454d838e6fe5 |

## 2. Data coverage

**Source and adjustment.** Alpaca SIP 1-minute bars, adjustment `split` (Q31). Every request went
through `lab5/safety.py`. The cache is at `data/cache/lab5/`, which is gitignored.

The Stage 1A prompt named `data/lab5/`. The rules and config name `data/cache/lab5`, so I followed the
rules.

**Range.** Regular-session minutes run from 2016-01-04 09:30 ET to 2024-12-31 15:59 ET. Nothing is
after the 16:00 ET lock; a test checks this.

| | SPY | QQQ |
| --- | --- | --- |
| Sessions expected / present | 2264 / 2264 | 2264 / 2264 |
| Missing sessions | none | none |
| Early-close sessions | 18 | 18 |
| 1m rows (regular session) | 879,646 | 879,605 |
| 5m bars | 175,935 | 175,927 |
| 15m bars | 58,648 | 58,646 |
| 1h bars | 15,794 | 15,794 |
| 4h bars | 4,510 | 4,510 |
| Low-coverage bars (5m / 15m / 1h / 4h) | 7 / 5 / 0 / 0 | 7 / 6 / 1 / 0 |
| Split check: raw vs split daily closes | 2264 sessions, no split | 2264 sessions, no split |

## 3. Swing counts (raw / alternated, Stage 1A defaults)

| Def | SPY major | SPY internal | SPY context | QQQ major | QQQ internal | QQQ context |
| --- | --- | --- | --- | --- | --- | --- |
| S0 | 3007 / 2394 | 10929 / 9046 | 861 / 706 | 3036 / 2360 | 10951 / 9032 | 859 / 715 |
| S1 | 1935 / 1569 | 7046 / 5748 | 515 / 415 | 1965 / 1589 | 6920 / 5648 | 523 / 441 |
| S2 | 1807 / 1807 | 6066 / 6066 | 549 / 549 | 1809 / 1809 | 6135 / 6135 | 537 / 537 |
| S3 | 3006 / 2393 | 10925 / 9041 | 859 / 705 | 3034 / 2357 | 10945 / 9023 | 857 / 714 |
| S4 | 835 / 195 | 2790 / 815 | 259 / 52 | 837 / 205 | 2780 / 779 | 254 / 54 |
| S5 | 3007 / 2394 | 10929 / 9046 | 861 / 706 | 3036 / 2360 | 10951 / 9032 | 859 / 715 |
| S6 (15m) | 2546 / 1277 | 8383 / 5914 | none | 2538 / 1249 | 8413 / 5910 | none |

**Breaks and trend share from the 15m timeline (default reading).**

| Def | SPY BOS up / down | SPY CHoCH down / up | SPY share bullish / bearish | QQQ BOS up / down | QQQ CHoCH down / up |
| --- | --- | --- | --- | --- | --- |
| S0 | 258 / 162 | 46 / 42 | 0.37 / 0.27 | 301 / 171 | 55 / 40 |
| S1 | 196 / 97 | 33 / 23 | 0.40 / 0.24 | 212 / 103 | 42 / 21 |
| S2 | 174 / 134 | 40 / 39 | 0.36 / 0.28 | 191 / 131 | 45 / 38 |
| S3 | 258 / 162 | 46 / 42 | 0.37 / 0.27 | 301 / 170 | 55 / 40 |
| S4 | 237 / 30 | 13 / 4 | 0.54 / 0.18 | 233 / 35 | 9 / 3 |
| S5 | 258 / 162 | 46 / 42 | 0.37 / 0.27 | 301 / 171 | 55 / 40 |
| S6 | 402 / 180 | 38 / 23 | 0.41 / 0.26 | 439 / 184 | 33 / 21 |

The "share" columns give the share of 15m closes that are bullish or bearish.

**Findings, reported without judgement on merit:**

- **S5 = S0 at its default.** The pair 1h/15m with N = 3 is the same computation (Q54).
- **S3 ≈ S0.** S3 at k = 1 and W = 20 drops only a few pivots per symbol. So three of the seven
  chart-selection votes nearly always agree.
- **S4 collapses under alternation.** S4 alternates from 835 raw majors to about 200. In a trend,
  each new 50-bar extreme replaces the last one of the same type. Its state is bullish on about half
  of all 15m closes, and it has few CHoCHs.
- **S2 needs no alternation.** Its zigzag already alternates, so raw and alternated counts are equal.

## 4. Lag and move before usable (results/lab5_structure_lag.csv; SPY + QQQ pooled)

**Definitions.**

- **Lag.** Regular-session minutes from the extreme minute e to the confirmation c.
- **Bar-close lag.** Measured from the close of the extreme's bar.
- **Move before usable.** The distance from the swing price to the close at c. It is given in ATR15
  at c and in the definition's own-timeframe ATR. It uses prices up to c only.

| Def | Role | TF | Swings | Lag median (min) | Lag p25 to p75 | Bar-close lag median | Move, median ATR15 | Move, median own ATR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S0 | major | 1h | 6043 | 202 | 185 to 224 | 180 | 2.87 | 1.39 |
| S0 | internal | 15m | 21880 | 54 | 50 to 58 | 45 | 1.31 | 1.31 |
| S0 | context | 4h | 1720 | 714 | 646 to 761 | 540 | 6.30 | 1.52 |
| S1 | major | 1h | 3900 | 315 | 301 to 335 | 300 | 3.77 | 1.78 |
| S1 | internal | 15m | 13966 | 84 | 80 to 88 | 75 | 1.73 | 1.73 |
| S1 | context | 4h | 1038 | 1104 | 1035 to 1153 | 930 | 8.34 | 2.00 |
| S2 | major | 1h | 3616 | 168 | 110 to 275 | 120 | 3.90 | 2.01 |
| S2 | internal | 15m | 12201 | 47 | 30 to 76 | 45 | 2.02 | 2.02 |
| S2 | context | 4h | 1086 | 606 | 390 to 777 | 390 | 7.93 | 2.06 |
| S3 | major | 1h | 6040 | 202 | 185 to 224 | 180 | 2.87 | 1.39 |
| S3 | internal | 15m | 21870 | 54 | 50 to 58 | 45 | 1.31 | 1.31 |
| S3 | context | 4h | 1716 | 714 | 646 to 761 | 540 | 6.31 | 1.52 |
| S4 | major | 1h | 1672 | 205 | 186 to 227 | 180 | 2.64 | 1.30 |
| S4 | internal | 15m | 5570 | 54 | 50 to 58 | 45 | 1.35 | 1.35 |
| S4 | context | 4h | 513 | 719 | 650 to 767 | 540 | 5.26 | 1.28 |
| S5 | major | 1h | 6043 | 202 | 185 to 224 | 180 | 2.87 | 1.39 |
| S5 | internal | 15m | 21880 | 54 | 50 to 58 | 45 | 1.31 | 1.31 |
| S5 | context | 4h | 1720 | 714 | 646 to 761 | 540 | 6.30 | 1.52 |
| S6 | major | 15m | 5084 | 54 | 50 to 58 | 45 | 1.26 | 1.26 |
| S6 | internal | 15m | 16796 | 54 | 50 to 58 | 45 | 1.33 | 1.33 |

The CSV also has each symbol separately, plus the mean of each measure.

**Reading the table.**

- **Fractal majors (S0, S3, S4, S5)** become usable about 3.4 regular-session hours after their
  extreme. By then price has already moved about 2.9 ATR15 away.
- **S1 majors** take about 5.3 hours and about 3.8 ATR15.
- **S2** has the widest spread of lag, because its confirmation waits for a 2 ATR reversal. It also
  has the largest move before usable on the 15m panel: about 2 ATR15.

## 5. The chart packet (results/lab5_chartreview/)

**Packet.** `packet.pdf` has 24 pages, C01 to C24, each with four panels:

- 4h: 30 bars;
- 1h: 60 bars;
- 15m: the session of t and the two before it;
- 5m: the session of t.

Only completed bars are drawn. Prices are as traded. Symbol and dates are not shown. PDH and PDL are
on every panel, and bar numbers run 0, -5, -10, and so on (Q58). No detector output is drawn. I
checked page C01 by eye and found no symbol, date or mark.

**Selection.** Q59, seed 20261210:

- Candidates (15m closes from 10:30 to 14:30 ET):
  - SPY: 14,035 bullish, 8,717 bearish, 15,373 no-majority.
  - QQQ: 15,133 bullish, 9,309 bearish, 13,681 no-majority.
- Strata: 10 / 10 / 4. No slot needed the fallback.

**Files.**

| File | Status | Contents |
| --- | --- | --- |
| `form.md` | Open | One line per chart, the field list and an example (C00) |
| `selection_log.json` | Open | The seed, the procedure, candidate totals and the SHA-256 of every file |
| `answer_key.json` | Sealed | Detector output per chart |
| `key_charts.pdf` | Sealed | One page per chart × definition |
| `selection_detail.json` | Sealed | Each chart's symbol, time and stratum |

The sealed files are committed so their hashes are fixed. Please do not open them before the form is
returned.

**A fix made during the build.** The first run's selection log listed each chart's symbol, time and
stratum. That would have given away the trend vote and the date. Those fields now sit in the sealed
`selection_detail.json`. The packet, key and key-chart hashes did not change.

## 6. Scoring (not run on the real key)

`scripts/lab5_chartreview_score.py --form <completed form>`, with the logic in `lab5/scoring.py`.

**Refusals.** It refuses to run in three cases:

- a rules-hash mismatch;
- an answer key whose SHA-256 differs from the one in the selection log;
- a form with no answers.

**Per definition.** It reports:

- major and internal recall and precision (Q61 matching: one-to-one, closest first, within 2 bars
  and 0.25 ATR15);
- trend agreement, on the default reading and the other two;
- protected-level and break agreement;
- the median algorithm lag and the owner's lag, with the late flag.

**Thresholds.** These are applied to the 20 clear charts only. The 4 no-majority charts are reported
separately (Q47).

**Testing.** The scorer was tested only on synthetic forms and a synthetic key.

## 7. New Q rows (Q50 to Q62, defaults; no earlier rule changed)

| Q | Gap | Default |
| --- | --- | --- |
| Q50 | Split check tolerance | Raw / split daily close ratio more than 0.001 away from 1 = split; none found |
| Q51 | Swings confirmed at the same close | Earlier extreme first; the high before the low |
| Q52 | S2 zigzag mechanics | Starts at the first bar with ATR; the bar that sets an extreme cannot confirm it; both extremes tracked before the first swing; ties keep the first bar |
| Q53 | S3 and S4 windows | Full window needed; S4 strictly above (below) the L - 1 bars before |
| Q54 | S5 at default | Same computation as S0; both kept as votes; S3 nearly the same too |
| Q55 | S6 legs and window | Legs from the alternated base list known at c; 60-session window; linear percentile; at least 20 legs |
| Q56 | Instant of e | The extreme minute's start time |
| Q57 | Protected levels and breaks | Walked over 15m closes with majors known at each close; a level breaks once; BOS only in the matching state; protected = last opposite major before the BOS bar; cleared on CHoCH or state change |
| Q58 | Chart content | As in section 5 |
| Q59 | Chart selection | As in section 5 |
| Q60 | Extra form fields | Optional recognition bar (`H-12@-9`) and latest break (`BOS up 15m-3`) |
| Q61 | Scoring details | As in section 6 |
| Q62 | Causality test | Cut the minutes at t, rebuild bars and ATR, rerun; must equal the full run known at t; 200 t per symbol |

## 8. Tests

**Full suite.** `python -m pytest tests/`: **105 passed**. That is 32 Stage 0 tests, 23 Stage 1A
tests and the rest from the earlier labs, which were run but not edited.

**Stage 1A tests cover:**

- **Detectors:**
  - fractal pivots against a brute-force reference (N = 3 and 5);
  - S0 on a hand-built series;
  - S2 on a hand-built series, plus properties: it alternates, never confirms on its own bar, and
    every reversal is at least k ATR;
  - S3 and S4 against brute-force references;
  - S5 equals S0;
  - S6's major and internal lists split the base list, with no major before 20 legs.
- **Rules:**
  - the ATR warm-up rule;
  - alternation (replace and drop);
  - the three trend readings;
  - BOS, the protected low and CHoCH on a hand-built timeline;
  - a timeline cut at t equals the full timeline up to t.
- **Safety and code:**
  - the safety gate refuses requests after the 16:00 ET lock, other symbols and an early start;
  - an AST scan finds no horizon or forward argument, no MFE/MAE/forward-return/p-value names and no
    `scipy.stats`;
  - the ledger detector hashes match the files.
- **Scorer:** synthetic perfect, wrong and near forms; one-to-one matching; a blank form.
- **Data-backed** (needs the cache):
  - data within the lock;
  - e ≤ c and no swing known before c;
  - panels hold no bar after t;
  - a 6-point causality sample.

**Q62 causality check.** `scripts/lab5_causality_check.py` produces
`results/lab5_causality_check.json`. At each of 200 random 15m closes per symbol, it cuts the
minutes, rebuilds every bar and ATR, and reruns all seven detectors and the state walk:

- **SPY:** 200 checked, 0 failed.
- **QQQ:** 200 checked, 0 failed.

## 9. Earlier labs untouched

`git diff --name-only lab4 HEAD` lists no file outside the Lab 5 paths. There are no edits to
`lab2/`, `lab3/`, `lab3b/`, `lab4/`, their configs, rules, plans or results, or to
`results/test_ledger.json`. Lab 2's calendar, bar aggregator and ATR are imported read-only.

## 10. Gate G1A: next step for the owner

1. Open `results/lab5_chartreview/packet.pdf` only. Do not open the sealed files.
2. Fill in one line per chart in a copy of `form.md`, then return it.
3. I then run the scorer once on it (gate G1). The detector hashes stay provisional until then.

Stage 1B has not been started.
