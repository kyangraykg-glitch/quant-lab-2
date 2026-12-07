# Lab 4 rules: Setups B and C, frozen, on new instruments

Status: **v1.0, approved by the owner** (2026-12-07), Q1 to Q6 as proposed. Nothing has been run for Lab 4: no new data downloaded, no
code written, no detector run on the new symbols. Items marked **[Q#]** are gaps in the owner's
description. Each has a proposed default, chosen before any Lab 4 data was seen. The owner
confirms or changes them before approval; they never change after results. Every Lab 4 number
goes into `config/lab4.yaml` (block `lab4`, hashed with this file in `results/rules_lab4.sha256`);
the code holds no magic numbers.

Source: the owner's LAB4_PROMPT. Labs 2, 3 and 3b found no detectable edge on SPY, QQQ, IWM and
DIA, with samples that could only detect large effects. Lab 4 changes **no rule**. It runs the
same rules on instruments from the owner's watchlist that the rules were never examined on.

---

## 1. What stays frozen (checked by code)
- **Setups B and C, rules v1.2**: `docs/rules_lab3.md` and `config/lab3.yaml` block `setups`,
  hashes in `results/rules_lab3.sha256` (15m trigger, Lab 3).
- **The Lab 3b 5m trigger, rules v1.1**: `docs/rules_lab3b.md` and `config/lab3b.yaml` block
  `trigger5m`, hashes in `results/rules_lab3b.sha256` (5m trigger and 5m entry).
- **Lab 4 rules** (this file) and `config/lab4.yaml` block `lab4`, hashes in
  `results/rules_lab4.sha256`.
- Every Lab 4 script checks all three hash files before it loads any bar and **refuses to run on
  any mismatch**.

Unchanged, in short: regular-session 1-minute bars; 5m, 15m, 1h and 4h bars anchored at 09:30;
ATR(14, Wilder); confirmed pivots, N = 3; long setups need the 1h uptrend (the 4h trend is a
tag); 1h HL cancel on a 15m close; expiry 52 15m bars; B's trend line, touch, resistance R and
touch replacement; C's lower high L, confirmed pullback low and re-entry rule; stop 0.25 x atr15
beyond the touch low (B) or pullback low (C); target T = the most recent confirmed 1h swing high
above the signal close; minimum 1.0R to T; skip rules at entry; one open trade per symbol,
direction and setup; 2-trading-day time stop; fills on 1-minute bars, gap through the stop fills
at the open, stop before target in the same minute; pooled B+C counts a shared entry bar once,
as B. Shorts are the mirror and are descriptive only.

## 2. What Lab 4 uses
- **Two triggers, run separately**: the 15m trigger of rules v1.2 (Lab 3 code, `lab3/`) and
  the 5m trigger of Lab 3b v1.1 (Lab 3b code, `lab3b/`). Neither is edited.
- **Exit A (fixed target) only**: exit at T, the stop or the time stop. Exit B and B5 are not
  run.
- **Benchmark, bootstrap and labels**: Lab 3b's (matched random entries on the trigger's own bar
  size, week-block bootstrap, labels, cost-fragile flag), with Lab 4's seeds.
- **TEST lock and ledger**: `lab2/safety.py`, `results/test_ledger.json`, unchanged.

## 3. Instruments and data
| Group | Symbols | Status |
| --- | --- | --- |
| New (primary) | TSLA, GLD, PLTR, AAPL, NVDA | never examined by any lab |
| Old (secondary) | SPY, QQQ, IWM, DIA | analyzed in Labs 2, 3 and 3b |

- SPX is skipped: index data is not on the free Alpaca feed, and SPY already tracks it.
- Alpaca SIP 1-minute bars, adjustment `all` (splits and dividends), regular session only, TRAIN
  2016-01-04 to 2020-12-04, as Lab 2. No new data source, no sign-up.
- **PLTR** listed on 2020-09-30, so TRAIN holds about 47 of its sessions, part of them used up by
  the warm-up of ATR, pivots and the 1h trend. It will contribute almost no TRAIN trades. It stays
  in the primary line regardless of its count (no symbol is added or dropped after any result).
- **Coverage per session** is reported for every symbol: sessions present, minutes present
  against the calendar's expected minutes, sessions below the Lab 2 coverage flag (half the
  expected minutes), and the first and last session. Single stocks can halt; halted minutes
  simply have no bar, as in Labs 2 to 3b.
- **Old four**: the cache is not in the repository, so their TRAIN minutes are downloaded again
  with the same request, for the secondary lines and for a regression check (section 6).

## 4. Cost per real share **[Q1]**
Split-adjusted prices are far below the prices actually traded before a split. Under
adjustment `all`, one 2016 NVDA share of the time is about 40 adjusted shares (4:1 in 2021,
10:1 in 2024), TSLA about 15 (5:1 in 2020, 3:1 in 2022), AAPL 4 (4:1 in 2020). A cost of 1 cent
per **adjusted** share would charge 2016 NVDA trades 40 cents per real share, which would kill
every NVDA trade on cost alone and is not what the owner pays.

Default: costs are charged **per real share at the time of the trade**:
- Split factor F(d) for each session d = raw close / split-adjusted close, from Alpaca **daily**
  bars downloaded twice for TRAIN, adjustment `raw` and adjustment `split` (rounded to the
  nearest ratio of the splits found; the splits found are listed in the stage 2 report).
- Cost per adjusted share per side = c / F(d of the fill), where c is 1 cent (base case) or 2
  cents (sensitivity). Net R = (exit - entry - entry cost - exit cost) / 1R, all in adjusted
  prices.
- For SPY, QQQ, IWM, DIA, GLD and PLTR, F = 1 throughout TRAIN (no splits), so their costs are
  exactly Labs 3 and 3b's. The old four reproduce Lab 3 and Lab 3b trade by trade (section 6).
- F enters **only the cost**. The detectors, skip rules (raw next open before costs), stops,
  targets and exits never use it. Dividends are left in the adjustment as before (a small scale
  change, no effect on R before costs).
- The random benchmark entries pay the same cost per real share as their own fill dates.
- Break-even cost per side is reported in cents per real share.

## 5. Tags (descriptive only, never filters)
All Lab 3 and Lab 3b tags as before (setup, symbol, direction, year, weekday, 4h alignment, gap
flag, entry position, time of day, consolidation, trend-line touches for B, entry timing against
the 15m trigger for 5m trades, R in dollars and cents, cost share of 1R, MFE, MAE, giveback, hold
time, exit reason), plus:

- **Symbol group**: new or old; and **instrument type**: ETF (GLD, SPY, QQQ, IWM, DIA) or single
  stock (TSLA, PLTR, AAPL, NVDA).
- **Split factor** F at the entry session (section 4).
- **Earnings-gap proxy [Q2]**. No earnings calendar is used.
  - Daily bars are built from the regular-session minutes (open of the first minute, close of
    the last, high and low of the session). ATRd = ATR(14, Wilder) on these daily bars.
  - The overnight gap of session d = |open(d) - close(d-1)|, compared with **ATRd known at the
    close of session d-1** (never a later value).
  - A trade is flagged if any session d from its **entry session** through its **exit session**
    has a gap larger than 3 x ATRd. Two parts are recorded separately: **gap at entry** (the
    entry session's own opening gap, which also covers an entry at the 09:30 open right after the
    gap) and **gap in hold** (a later session's opening gap while the trade is open).
  - The gap size in ATRd units is recorded. Sessions without 14 earlier daily bars (the start of
    TRAIN, PLTR's first weeks) have no ATRd: the tag is `n/a`.
  - News and events stay information only.

## 6. Regression check (before any new result counts)
On SPY, QQQ, IWM and DIA, the Lab 4 pipeline at 1 cent, exit A, must reproduce Lab 3's 15m trade
list and Lab 3b's 5m trade list exactly (same signals, entries, stops, targets, exits and net R;
`results/lab3_trades_train.csv`, `results/lab3b_trades_train.csv`). A mismatch stops the lab
before any new-symbol performance number.

## 7. Single values (no grids)
| Name | Value |
| --- | --- |
| Primary symbols | TSLA, GLD, PLTR, AAPL, NVDA |
| Secondary symbols | SPY, QQQ, IWM, DIA |
| Triggers | 15m (rules v1.2), 5m (Lab 3b v1.1) |
| Exit | A only |
| Cost, base case | 1 cent per real share per side |
| Cost, sensitivity | 2 cents per real share per side |
| Earnings-gap proxy | overnight gap > 3 x ATR(14, daily), ATRd at the previous close |
| Everything else | rules v1.2 and Lab 3b v1.1, unchanged |

## 8. Open questions for the owner (defaults apply unless changed)
| # | Question | Proposed default |
| --- | --- | --- |
| Q1 | Cost on split-adjusted prices | 1 (or 2) cents per **real share at the time**, via the split factor from raw and split-adjusted daily bars (section 4). Alternative: 1 cent per adjusted share, which overstates NVDA's 2016 cost about 40 times (not proposed) |
| Q2 | Earnings-gap proxy details | Absolute regular-session gap, ATRd from regular-session daily bars known at the previous close, entry session through exit session, parts "at entry" and "in hold" kept separate |
| Q3 | Charts per setup | 12 per setup on the new symbols, 6 drawn from the 15m-trigger trades and 6 from the 5m-trigger trades (seed in config). Alternative: 12 per setup per trigger (48 charts) |
| Q4 | Week blocks in the bootstrap | Whole calendar weeks of the signal, all symbols of the line together (the five new symbols for the primary line) |
| Q5 | Old four data | Download again (same free Alpaca request) for the secondary lines and the regression check of section 6 |
| Q6 | Daily bars for ATRd | Built from the regular-session minutes, not Alpaca's daily bars (which may include extended hours) |

## 9. Revision history
| Version | Date | Change | Performance numbers seen? |
| --- | --- | --- | --- |
| v1.0 | 2026-12-07 | First draft with Q1 to Q6; approved by the owner with all defaults | No. No Lab 4 data downloaded, no code run. Lab 3 and 3b TRAIN results on the old four had been seen |
