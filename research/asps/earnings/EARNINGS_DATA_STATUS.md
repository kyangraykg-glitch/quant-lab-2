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
