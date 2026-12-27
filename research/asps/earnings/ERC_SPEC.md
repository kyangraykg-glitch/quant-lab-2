# ERC: earnings reaction continuation. Bounded premise test (frozen before any earnings outcome)

**Date:** 2026-12-24. **Authority:** owner directives of 2026-12-23 (bounded premise test; Alpha Vantage as primary earnings source; SEC deferred).

**Universe:** the 40 stocks of `stocks/universe.json`.

**Data:** cached 30-minute raw bars and daily data from HTCX; Alpha Vantage EARNINGS (amendment 8c).

**Development** runs 2016-2021 only. 2022-2024 stays untouched until a pass.

This is not a PEAD test. Vendor estimates may not be point-in-time, so surprise is descriptive only.

**No entry, stop or target strategy is built before directional advantage is shown.**

## 1. Events

**Event:** an Alpha Vantage quarterly report with `reportedDate` in 2016-01-04..2021-12-30.

**Reaction session S:**

| `reportTime` | S |
|---|---|
| `pre-market` | the report date, if it is a trading session; otherwise the next session |
| `post-market` | the next trading session |
| anything else | **ambiguous**: excluded and counted |

**Data-validity gates**, applied before any outcome:
- **Volume check:** S must have the highest daily volume within [S−1, S+1].
  - Events failing it are excluded and counted.
  - **If fewer than 90% of a stock's events pass, or fewer than 90% overall, stop and report before any outcome.**
- **Exclusions:** S is a lab5 replay-reserved session; S or the holding window contains a recorded discontinuity; S lacks 13 regular-session 30-minute bars; there is no prior session.

## 2. Signal, entry, horizons (causal)

| Item | Definition |
|---|---|
| Prior close | C₋₁ = last regular-session close before S |
| Initial reaction r₀ | (close of S's first 30-minute bar, 09:30–10:00, + dividend with ex-date S − C₋₁) / C₋₁. Known at 10:00. |
| Direction | d = sign(r₀); bullish if d > 0, bearish if d < 0; no event if r₀ = 0 |
| Entry | open of S's second 30-minute bar (10:00) + $0.02 in the direction d |
| Exit, horizon k | close of session S+k − $0.02 in the direction d, for k = 0 (intraday-flat, same-day close) and k = 1..5 |
| **Primary horizon** | **k = 3** (prespecified; the others are reported, not selectable) |
| Unit | 1R = daily ATR(14, Wilder, raw prices) at S−1. Directional net R = d × (exit − entry) / ATR, after the $0.04 stressed round trip. Dividends with ex-date in (S, S+k] are credited to longs and debited to shorts. |

## 3. Matched controls

For each event, every session c of the same stock in 2016-2021 that:
- is not within ±5 sessions of any event;
- is not reserved and not a discontinuity, and has 13 bars;
- has |r₀(c) − r₀(event)| ≤ 0.5 percentage points;
- has a prior 20-session realized volatility (daily log returns) within ±20% of the event's.

Each control uses the identical signal, entry, exit, horizon and unit.

**Event excess** = event net R − mean net R of its controls. Events with no control are reported and excluded from excess.

## 4. Frozen stopping rules (primary horizon, net)

| # | Rule | Timing |
|---|---|---|
| S0 | Feasibility: < 50 events with ≥ 1 control over 2016-2021 → stop | before outcomes (counts only) |
| S1 | Mean matched-control excess < +0.05R → stop | |
| S2 | Bullish and bearish mean excess of opposite signs → stop | |
| S3 | Mean excess positive in < 4 of 6 years → stop | |

**PASS** (all of S1–S3 hold) leads to a single confirmation on 2022-2024 with no modification, data acquired then.

**Otherwise:** the earnings direction closes, and cross-sectional relative strength is recommended (not started).

## 5. Reported (descriptive, frozen definitions)

**Per horizon k = 0..5:**
- gross and net directional R;
- share with net > 0;
- matched excess, with its month-block bootstrap 90% interval (5,000 reps, seed 0);
- bullish and bearish separately;
- per year and per stock.

**Frequency:**
- events per year, **by calendar month and quarter**;
- earnings-season concentration: share of events in the busiest 4 weeks of each quarter, and weeks with zero events;
- executable frequency under the one-position overlay (one position at a time, at most 3 a week, holding to k = 3).

**Overnight dependence:** for k ≥ 1, the share of net R from overnight gaps versus intraday moves after entry.

**Gap risk:**
- share of events whose largest adverse overnight gap during the hold exceeds 1R, 2R or 3R;
- the distribution of that gap in R.

This measures the R distortion a stop would suffer.

**Surprise (descriptive only):** excess by sign of the vendor surprise.

## 6. Procedure

1. Earnings acquisition, then validity gates and a data-status report (coverage, ambiguous count, volume check, month/quarter frequency).
2. S0 counts.
3. Freeze code (sha256), commit and push.
4. Single run.
5. Independent audit.
6. Report and ledger entry.

## 7. Amendment 1 (2026-12-24, owner directive; committed before any earnings outcome)

At this commit, earnings metadata existed for 2 of 40 stocks and no ERC return had been computed. Where this section differs from §§1–6, **this section governs**. The primary horizon (k = 3), the development window, S0–S3 and the untouched 2022–2024 period are unchanged.

### A1. Surrounding-session volume is a diagnostic (replaces the volume gate in §1)

The 90% stop rule is **withdrawn**: for each stock and overall. The share of events with the highest daily volume on S within [S−1, S+1] is still reported. An event failing it is investigated, using volume only (no price is read):

- **Extended-hours volume** X(s) = volume from 16:30 to 20:00 on session s−1, plus 04:00 to 09:30 on session s. The 16:00 bar is left out because it carries closing-auction prints. X̃(s) = X(s) / median of X over the 20 sessions ending at S−2.
- The session a release moved is the one *preceded* by unusual extended-hours volume, whichever side of midnight the release fell on.

| Class | Condition | Treatment |
|---|---|---|
| `consistent` | S has the highest daily volume | kept |
| `volume_variation` | not consistent; X̃(S) is the highest of the three and ≥ 2 | kept: timing supported, volume simply peaked on another day |
| `timing_conflict` | not consistent; the neighbour with the highest daily volume also has the highest X̃, X̃ ≥ 2 there, and ≥ 1.5 × X̃(S) | **excluded** as a probable date or timing error; never relabelled, since no second source exists |
| `unresolved` | anything else | kept and flagged |

- **Unreliable stock:** ≥ 3 conflicts **and** > 10% of its events → the stock is excluded.
- **Unreliable dataset:** conflicts > 10% of all events → stop and report before outcomes.
- **Sensitivity (reported, not selectable):** the primary result with `timing_conflict` events restored, and with `unresolved` events removed.

### A2. Execution (replaces the cost terms in §2)

- **Entry only after the observation is complete:** the first bar (09:30–10:00) must have ended at or before the entry bar starts; the entry bar must be the 10:00 bar. The code asserts this on every event and control.
- **Every adjustment is adverse to the trader.** With d = +1 (bullish) or −1 (bearish), and cost per side a(p) = $0.02 + 0.05% × p:

| | Bullish (buy, then sell) | Bearish (sell short, then buy back) |
|---|---|---|
| Entry fill = open + d·a(open) | open **+** a | open **−** a |
| Exit fill = close − d·a(close) | close **−** a | close **+** a |

- **Why 0.05% per side is added:** $0.02 is under 0.01% of price for the high-priced stocks, and spreads are wide at 10:00 after a report. It equals the 10 bp round-trip sensitivity already used in HTCX (§9, R12). Results at $0.02 per side only are reported as a diagnostic.
- **Not modelled:** short-borrow fees (small for these large caps over three days) and the delay between the 10:00 close of the observation and the fill.

### A3. Costs must be able to change the verdict (adds one gate)

Controls pay the same costs, so costs largely cancel in the matched excess and S1–S3 cannot detect an edge that costs consume.

| # | Rule |
|---|---|
| S4 | Mean net directional R of **all** eligible events at k = 3, after A2 costs, ≤ 0 → stop |

PASS now needs S1–S4. This only makes passing harder.

### A4. Holding period

k = 3 is the only horizon with a verdict. k = 0, 1, 2, 4, 5 are secondary diagnostics. **None may be adopted, or described as validated, because of these results**, whatever they show.

### A5. Clarifications (outcome-blind)

- **Control direction:** a control must have the same sign of r₀ as its event, besides |Δr₀| ≤ 0.5 pp.
- **Control distance:** ±5 sessions from every vendor report date and reaction session, including ambiguous and excluded ones.
- **Warm-up:** events and controls need 20 prior daily returns and ATR(14) at S−1, so reports from January 2016 are dropped and counted.
- **Discontinuities:** S is excluded if one falls in the 20 sessions up to and including S (ATR and volatility would be distorted), or in (S, S+k] for horizon k.
- **Holding window:** every session to S+k needs its opening and closing bars. Windows never extend past 2021-12-31.
- **Matching limit:** large reactions seldom have a same-size non-event match. The matched share by |r₀| size is reported with the S0 counts, and the excess speaks only for matched events.
- **Coverage:** S0 and the evaluation run only when all 40 stocks have been queried. No partial-universe outcome is computed.
- **Overlay order:** same-time entries are taken alphabetically by symbol.
- **Objectives:** expectancy, profit factor, win rate and drawdown of the events and the overlay are reported against `GOVERNING_OBJECTIVES.md`. A pass here is a premise result, not a finished strategy.

### A6. Data preservation

The repository is public, so raw vendor files are not committed. They stay in the git-ignored cache, with checksums and the request log in `evidence/`.

### A7. Independent pre-run audit (2026-12-24; no outcome computed)

The auditor's separate implementation matched returns in 9,066 of 9,066 synthetic session-horizon cells, and found no look-ahead or sign error. Every finding is settled here, before the freeze, and each choice is the stricter one.

| # | Finding | Resolution |
|---|---|---|
| D1 | A missing price file would pass unnoticed | Freeze and run require every file; bars are compared with the HTCX manifest |
| D2 | Two vendor rows could make one trade count twice | One event per stock and reaction session; same date with different release times = ambiguous |
| D3 | A failed git command read as "committed" | It now stops the run |
| D4 | One failed vendor reply became a permanent coverage gap | A gap needs empty replies on two different UTC days; an API-key error stops the pull |
| R1 | ATR stays inflated long after a split | Discontinuity exclusion before S is **60** sessions (replaces 20 in A5) |
| R2 | Timing classes use volume from S and S+1, known only after entry | Disclosed. New gate **S5**: S1–S4 must also hold with `timing_conflict` events (and unreliable stocks) restored |
| R3 | A report the vendor lacks would leave an earnings day among the controls | No controls from a gap of more than 120 days between reports; gaps are listed |
| R4 | S1–S4 can pass by luck (about 4–8% in the auditor's no-edge simulation) | A PASS whose 90% interval for excess includes zero is reported as **WEAK** |
| R5 | S1–S3 cover matched events only, S4 all events | Net R is reported for matched and unmatched events separately |
| R6 | Controls are reused and can be later in time; the interval ignores reuse | Disclosed: the interval is probably too narrow |
| R7 | Holding windows may cross replay-reserved sessions | Intended; only S is checked |
| R8 | No rule for a crashed run | A crash is logged. A rerun is allowed only if no output was written or seen, after a re-freeze |
| R9 | Smaller gaps | Events with too little volume history are `not_checkable` and kept; extended-hours volume starts 30 minutes after the actual close, so early-close days are covered |

### A8. Closing-price sensitivity (owner, 2026-12-24; defined before any outcome, done within the post-run audit)

The frozen exit stays the last regular-session trade, and **the verdict comes from it alone**. The auditor recomputes the primary horizon (k = 3) with one change: the exit price is the official daily close (raw daily bars) of session S+3. Signal, entry, costs, events and controls stay the same.

**Reported, frozen exit against official close:**
- net expectancy, profit factor, win rate and maximum drawdown, for all events and for the one-position overlay;
- matched excess and gates S1–S5;
- the number of trades whose result changes sign, the distribution of the change in R, and the ten largest changes, listed individually.

**Material** if any gate changes, net expectancy or excess moves by more than 0.02R, maximum drawdown moves by more than 1R, or more than 2% of trades change sign. A material difference is stated beside the verdict. It neither changes the verdict nor selects an exit rule.

### A9. Preliminary evaluation on 27 stocks (owner, 2026-12-27; committed before any outcome)

The owner lifted the "no partial-universe outcome" rule (A5, Coverage) for **one** preliminary development run. The provider's daily allowance is erratic, and 13 stocks are still missing.

**Universe:** `prelim_universe.json`, frozen here: the 27 stocks acquired by 2026-12-26. The 40-stock universe stays the intended full evaluation. Hypothesis, signal, entry, exit, costs, controls, quality rules, S0 and gates are identical; both stages run the same code, and the full run is refused if that code has changed.

**Does acquisition order bias the sample?** Requests followed the January-2016 dollar-volume ranking, fixed before any result, so selection cannot depend on earnings reactions. The sample still differs from the 40 (`evidence/prelim_universe_characteristics.csv`):

| Difference | 27 acquired | 13 missing | Likely effect |
|---|---|---|---|
| Liquidity rank | 1–26 and 28 | 27, 29–40 | The most traded stocks: tighter spreads, probably faster price discovery. Median daily dollar volume $1,087m vs $641m |
| Volatility (median, annualised) | 28.7% | 26.3% | No clear difference (permutation p = 0.60) |
| Delisted during the period | **0** | **2** (AGN 2020, CELG 2019) | **Survivorship:** the preliminary sample holds no delisted stock; both were taken over |
| Sector | all 6 financials, both telecoms, 6 of 8 technology | 4 of 7 health care, 2 of 3 staples | Heavier in financials and technology |

**Assessment:** no outcome-based selection, but material differences in liquidity, survivorship and sector mix. The preliminary result speaks for these 27 stocks and is not assumed to hold for the 40.

**What the preliminary result can and cannot do**
- It is always labelled preliminary. It is not a PASS or NOT SUPPORTED verdict, whichever gates are met.
- It cannot open the 2022–2024 confirmation, close the earnings direction, or change any rule, horizon or stock list.
- The full run follows once the remaining 13 are queried. It contains these 27 stocks, so it is **not independent** of this result. The 13 added stocks are therefore also reported separately, as a description only.

**Quality and feasibility of the 27 (volume and counts only, before any outcome)**
- 648 reports (24 per stock), none ambiguous. Highest volume on the reaction session: 89.6% (diagnostic only). Probable timing errors: 7 of 625 checkable events (1.1%; limit 10%), excluded. No unreliable stock. Usable: **547**.
- **S0 passes:** 366 events have at least one control (at least 46 in every year; 162 bullish, 204 bearish; median 17 controls).
- **Matching limit:** controls exist for 98% of reactions under 1%, 97% of 1–2%, 73% of 2–4%, but only **10% above 4%**. The matched excess (S1–S3) therefore says little about large reactions; S4 covers all events.
- **Wrong vendor dates the volume rule does not catch:** WFC 2017-03-01 and 2018-03-01 (and JPM 2019-02-26, already out as a reserved session) are annual-filing dates. The volume pattern puts the releases on 2017-01-13, 2018-01-12 and 2019-01-15. The frozen rules keep the two WFC events (2 of 547); the 120-day rule already keeps the true dates out of the controls. The audit reports the primary result without them, as a sensitivity only.
