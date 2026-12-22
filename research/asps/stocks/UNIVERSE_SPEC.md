# Stock universe for the HTC-A expansion: construction and data-integrity requirements

**Date:** 2026-12-22. **Authority:** owner directive of 2026-12-22 (Option 1). **Data:** allocation amendment 7.

This document is frozen before any request. The evaluation protocol (`HTCX_SPEC.md`) is frozen separately, before any 30-minute bar is downloaded.

## 1. Why the original large-cap rule is not used

`allocation.json` defined a conditional large-cap set: the largest stock per GICS sector on 2015-12-31. Its 2015 market capitalisations could never be verified, because no point-in-time source is reachable (SEC and index-provider sites are not allowed). A list built from recalled rankings would be hindsight-prone, so the rule stays on record but unused.

## 2. Selection rule (point-in-time, survivorship-free)

**Selection date:** data dated 2016-01-04..2016-01-29 only, which is before every evaluated decision (evaluation starts 2016-02-01).

**Pool:** every symbol that could have traded in January 2016, drawn from all three of:
- Alpaca US-equity assets with status active;
- Alpaca US-equity assets with status inactive (delisted or renamed);
- every old or acquiree symbol in Alpaca corporate actions dated 2016-02-01..2026-12-18 (mergers, worthless removals, name changes).

**Survivorship probe (step U0):** 12 known non-survivors are checked. At least 11 must be reachable, or the cycle stops with a limitation report (amendment 7).

**Eligibility, from January 2016 daily raw bars:**
1. Bars on at least 15 of the 19 sessions.
2. Median daily close ≥ $10.
3. A US common stock or ADR:
   - Excluded by asset name (case-insensitive) if it contains any of: ETF, ETN, FUND, TRUST, ISHARES, SPDR, PROSHARES, DIREXION, VANGUARD, INVESCO, POWERSHARES, WISDOMTREE, VELOCITYSHARES, IPATH, "SELECT SECTOR", INDEX, ULTRA, "2X", "3X", NOTES, PREFERRED, DEPOSITARY SHARES REPRESENTING, WARRANT, UNIT, RIGHT.
   - Excluded if the symbol contains ".", "/", "-" or a space.
   - An asset with no name is kept only if its symbol has 1–4 letters.
4. Not previously examined in this project: AAPL, NVDA, TSLA and PLTR are excluded. Bias note: they are among the most liquid names, and removing them trades a little representativeness for independence from earlier work.
5. One share class per issuer. When two eligible symbols share the first two words of their asset name, the one with the lower dollar volume is dropped (e.g. GOOG/GOOGL).

**Ranking:** median daily dollar volume (volume × VWAP) over the 19 sessions.

**Universe:** the top **40**.
- Why 40: HTC-A produced about 3 executable setups per instrument-year on SPY/QQQ. Reaching about 2 a week needs roughly 35–40 instruments at a similar rate. The number was fixed before any stock data.
- Options: every name selected this way is a large, liquid US stock with listed options. Historical option liquidity before 2024 cannot be checked on this plan, which is recorded as a limitation.

**Membership is fixed.** No addition or removal after selection.
- A stock acquired or delisted later is evaluated up to its last bar.
- A position open at delisting exits at the last available bar, per the frozen data-end rule.
- This is what keeps the test free of survivorship bias.

## 3. Data-integrity requirements

| Requirement | Rule |
|---|---|
| Prices | 30-minute SIP **raw** bars: the executable representation, as in the frozen contract. Regular session only (XNYS calendar, early closes). |
| Splits | From corporate actions, cross-checked against the daily raw/split-adjusted ratio. Each split session is a recorded discontinuity: under frozen HTC rules, setups spanning it are cancelled and open trades exit before it. A ratio jump with no matching corporate action is reported; the instrument-year is flagged, not silently fixed. |
| Dividends | Cash dividends from corporate actions, credited to longs held over the ex-date (frozen HTC rule). Special dividends above 5% of price are treated as discontinuities. |
| Spin-offs and mergers | Spin-off sessions are discontinuities. A merger or delisting ends the instrument at its last bar. |
| Coverage | Per instrument-year: share of expected 30-minute slots present, missing-session count, zero-volume bars. An instrument-year with < 95% of slots is reported. Missing bars are never filled. |
| Sanity | high ≥ max(open, close), low ≤ min(open, close), positive prices and volume. Rows failing this are reported and dropped (the count is logged). |
| Reserved sessions | The lab5 replay-reserved dates are excluded as decision sessions for every instrument (as for the sector ETFs). |
| Earnings | No point-in-time earnings calendar is reachable for free. The frozen gap-through fill rule prices earnings gaps realistically. Gap exposure is reported (§HTCX_SPEC 6), and earnings dates themselves are not identified (limitation). |
| Storage | `research/asps/dev/data/cache/stocks/` (gitignored). Checksums are recorded in a new manifest; no existing record is changed. |
| Printing | Counts and aggregates only. No bars, prices or credentials. |
