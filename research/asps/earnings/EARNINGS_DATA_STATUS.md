# Earnings reaction continuation: data status (updated 2026-12-23)

**Status: one source verified on a sample. Full acquisition needs a free Alpha Vantage API key. No hypothesis frozen, no outcome computed, 2022–2024 untouched.**

## Sources evaluated

| Source | Access | Release dates | Release timing | EPS / estimates | Verdict |
|---|---|---|---|---|---|
| Alpaca news (Benzinga) | free, allowed | none before 2026-04-29 | — | — | unusable |
| Alpaca corporate actions | free, cached | no earnings events | — | — | unusable |
| SEC EDGAR (8-K Item 2.02) | host allowed 2026-12-23 | filing date | **filing** acceptance time, not release time | reported only | **deferred**: SEC requires a contact email in each request and none was supplied; none was fabricated, and no request was made |
| Yahoo Finance (query1) | host allowed | quoteSummary 401 and visualization 405 (need a browser session crumb); timeseries 200 but fiscal-period values only, no report dates | — | — | unusable without a session workaround (not attempted) |
| **Alpha Vantage EARNINGS** | host allowed; free key (25 requests/day); public demo key serves IBM only | `reportedDate` | `reportTime`: pre-market / post-market | reported EPS, vendor estimate, surprise | **primary candidate** |

## Alpha Vantage sample check (IBM, demo key)

- 24 quarterly reports in 2016–2021, all labelled post-market, as IBM always reports after the close.
- **Independent cross-check from existing data:** the implied reaction session (the report date if pre-market, the next session if post-market) had the highest volume within ±1 session in **24 of 24** events.
  - This validates date and timing together without using any return.
  - The same check is the frozen cross-validation for every stock (stop if fewer than 90% pass).

## What the data is and is not

- **Release time:** a category (pre-/post-market) attributed to the release, not an exact timestamp. Filing timestamps (SEC) are a different quantity and are not used.
- **Estimates:** a vendor consensus whose point-in-time status is unknown, so they may be revised. **No surprise-based PEAD test is run.** The premise stays price-behavior earnings-reaction continuation; surprise is reported descriptively only.
- **Delisted and renamed stocks:** AGN and CELG coverage is unknown until queried. FB and PCLN will be queried as META and BKNG. Missing names are reported as coverage gaps, not replaced.

## To proceed

- A free Alpha Vantage key (alphavantage.co/support/#api-key), added by the owner as an environment variable `ALPHAVANTAGE_API_KEY` in the environment settings.
  - The key travels as a URL parameter, so the header-injecting credential form cannot be used.
- 41 requests (40 symbols; IBM is already cached) at 25 a day: about 2 days on the free tier.
- Then: volume cross-check, data-status report with frequency by month and quarter (earnings-season concentration), and the frozen hypothesis. No backtest.

## Update 2026-12-24 (keyed acquisition started; supersedes the volume gate above, see ERC_SPEC.md §7)

**Acquisition:** 2 of 40 stocks (AMZN, META). The provider refused the third request of the day, citing its 25-a-day limit, although this project had sent only two. The key or the shared cloud address had other use. Pulls resume after each daily reset; the limit is not worked around.

**Interim quality (2 stocks, volume only, no return):** 48 reports, all post-market; 44 usable. Highest volume on the reaction session in 44 of 46 checkable events. Both misses (AMZN 2017-07-27, 2018-02-01) are `volume_variation`: extended-hours volume before the labelled session was 10–14 times normal and the highest of the three sessions. No timing conflicts.

**Price cache:** lost with the previous container and downloaded again (all 241 half-hour files and 8 others).
- No half-hour file is byte-identical to the HTCX manifest. The cause for files with unchanged row counts is not established; re-encoding one with 6 other library combinations did not reproduce its hash.
- Content check: all **996 of 996** committed HTCX setup fills equal the restored bar open + $0.02 (`evidence/price_verify.json`).
- 25 files for 2021 have 16–26 more rows and 5 for 2019 have one more. Where inspected, the provider had filled regular-session bars that were missing on 2026-12-22. HTCX results are unchanged and were not rerun.
- The freeze will take its own checksum manifest of the data actually used.

**Not done:** S0 counts, freeze and evaluation. All need the 40 stocks.

### Restored prices: provisionally accepted (owner, 2026-12-24)

New checksums: `evidence/price_manifest_restored.sha256` (249 files). Checks: `evidence/price_backfill_check.json`. No post-entry return was computed.

| Check | Result |
|---|---|
| Added regular-session bars | 12 per affected stock in 2021, where compared with the old coverage record (0.37% of that year's bars); 25 stocks |
| Which session(s) were filled | **Not identified**: the old files are gone and row counts fit several dates |
| 2021 closing bars vs separately downloaded daily bars | none differs by more than 0.5% (largest 0.42%) |
| 30-minute range outside the daily range, 59,492 stock-sessions | 92 by more than 0.1%, none by more than 1% (largest 0.61%) |
| Sessions still incomplete | 2016-02-22 (one bar, 13 stocks) and MCD 2017-03-01 (two bars); the frozen 13-bar rule already excludes them as event or control sessions |

**Conclusion: the added bars do not materially compromise the evaluation.** They fill holes and agree with an independent request. Their only effect is that a few sessions once excluded as incomplete can now count.

**Disclosed limitation, unrelated to the added bars:** the exit uses the last trade before 16:00, not the closing auction. The two differ by over 0.5% in 70 stock-sessions, 40 of them in March 2020 (up to 8.3%); the median difference is 0.015%. The definition is unchanged and no filter is added.

**AMZN volume discrepancies (2017-07-27, 2018-02-01):** accepted by the owner as explained diagnostics. Both events are kept.

### Acquisition log, 2026-12-25 to 2026-12-27

| Pull (05:20 UTC) | Requests | New stocks | Total |
|---|---|---|---|
| 2026-12-25 | 2 | 1 | 3 of 40 |
| 2026-12-26 | 25 | 24 (AGN returned empty) | 27 of 40 |
| 2026-12-27 | 1, refused | 0 | 27 of 40 |

**Likely cause of the refusals (inferred, not confirmed by the provider):** the limit counts a rolling 24 hours, so a pull at the same minute as the last one still sees it. The daily run moves to 02:10 US Eastern (07:10 UTC). No 24-hour period will exceed 25 requests.

**Correction, 2026-12-27 07:10 UTC:** the rolling-24-hour explanation above is **refuted**. A single request, sent after every request of the previous pull was over 24 hours old, with only one refused request in between, was also refused. The allowance is being used outside this project's logged requests: by a shared cloud address, or by other use of the key. Which one is not established. No further attempt is made today. The daily run moves to 00:04 US Eastern, close to the presumed reset (reset time also unconfirmed).
