# Earnings reaction continuation: data status (2026-12-23)

**Status: BLOCKED BY DATA before any hypothesis freeze or outcome.** Nothing was tested and no price data was used.

## What was tried (amendments 8 and 8a, about 21 free requests, all HTTP 200, no charges)

| Probe | Result |
|---|---|
| Alpaca news feed (Benzinga), FB 2016-01, ORCL 2016-03, WMT 2016-02 | 0 items |
| WMT and MSFT, first half of February each year 2016–2021, plus META 2021-02 | 0 items |
| MSFT latest headlines, no date filter | 5 items, December 2026: the API and credentials work |
| MSFT earliest available item (ascending sort, with and without a 2015 start) | **2026-04-29** |

**Conclusion:** on this account the free feed's history begins 2026-04-29. It cannot supply 2016–2021 earnings dates or release times.

## Other sources

| Source | Status |
|---|---|
| Alpaca corporate actions | No earnings events |
| SEC EDGAR (8-K Item 2.02 filings carry exact acceptance timestamps, which would give date and before/after-market timing) | Host not on the network allowlist |
| Nasdaq, exchange and vendor calendars | Not reachable |

## Not done, and why

- **Inferring "earnings days" from volume spikes or gaps would select events by the size of the price reaction.** That would test large-gap continuation, not earnings reaction continuation, and it biases the reaction sample. The directive forbids substitution, and the frozen 8a rule says to report the block instead.
- **Recall-based date lists** are not point-in-time records.

## Ways to unblock (owner's choice)

1. **Allow `data.sec.gov` and `www.sec.gov`** in the environment's network settings.
   - EDGAR's free submissions API lists every 8-K with its Item 2.02 flag and acceptance time.
   - It is point-in-time and authoritative, and gives release timing.
   - SEC requires a User-Agent with a contact name and email, which the owner must supply or approve.
2. **Owner-supplied earnings-date file** (date and before-open/after-close flag) for the 40 stocks, 2016–2021, from any source the owner can export. Volume-spike and spacing checks would then validate it, objectively.
3. **Close the earnings direction** and move to cross-sectional relative strength. That needs no event dates.
