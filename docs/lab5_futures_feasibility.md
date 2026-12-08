# Lab 5, futures data feasibility (A1 prompt Part 6)

Status: desk research from public pages only, 2026-12-08. Nothing was downloaded, bought or signed up for. No account was created. This work runs in parallel and blocks nothing in Lab 5.

**ETF findings are not evidence for futures or options.** Any Lab 5 result on SPY or QQQ says nothing about NQ, ES or GC futures, or about options on them. The instruments differ in several ways:

- trading hours (futures trade nearly 23 hours a day; the ETF sessions here are 09:30 to 16:00 ET);
- roll and expiry, plus the continuous-contract adjustment;
- leverage and margin;
- tick size relative to price;
- costs.

A futures hypothesis would need its own pre-registration, its own data and its own tests.

## 1. Contract specifications (exchange pages)

| Contract | Exchange | Unit | Minimum tick (outright) | Tick value | Listed months | Settlement |
|---|---|---|---|---|---|---|
| NQ, E-mini Nasdaq-100 | CME | $20 × Nasdaq-100 | 0.25 index points | $5.00 | quarterly (Mar, Jun, Sep, Dec) | cash |
| MNQ, Micro E-mini Nasdaq-100 | CME | $2 × Nasdaq-100 | 0.25 index points | $0.50 | quarterly, 5 consecutive quarters | cash; trading ends 09:30 ET on the 3rd Friday |
| ES, E-mini S&P 500 | CME | $50 × S&P 500 | 0.25 index points | $12.50 | quarterly | cash |
| MES, Micro E-mini S&P 500 | CME | $5 × S&P 500 | 0.25 index points | $1.25 | five months in the March quarterly cycle | cash |
| GC, Gold | COMEX | 100 troy oz | $0.10 / oz | $10.00 | per the CME page | physical delivery, minimum 995 fineness |
| MGC, Micro Gold | COMEX | 10 troy oz | $0.10 / oz | $1.00 | Feb, Apr, Jun, Aug, Oct, Dec within the nearest 24 months | deliverable through an ACE (10% of a 100 oz COMEX warrant); trading ends on the 3rd last business day |

Notes:

- The two CME pages found give different hours for Micro Gold. One says Sunday to Friday 6:00 p.m. to 5:00 p.m. ET with a 60-minute break. The other says Sunday to Friday 5:00 p.m. to 4:15 p.m. CT with a 45-minute break. Check the live specification page before using either.
- Calendar-spread ticks are smaller than outright ticks; MNQ's is 0.05 points.
- CME pages are live and can change. Re-check them at the time of any pre-registration.

**Commission: unknown.** It depends on the broker. Exchange and clearing fees, and NFA fees, vary by account type and volume tier. Nothing is assumed here, and config `costs.futures.commission_per_side` stays null (it is in NULLABLE).

## 2. Data sources, in the priority order NQ/MNQ, then ES/MES, then GC/MGC

| Source | Free sample | Coverage | Format and resolution | Licensing | Sign-up |
|---|---|---|---|---|---|
| CME DataMine (the exchange) | Sample reports on each dataset page; CME support says a limited amount of free historical data sits on the CME FTP site; a trial subscription is mentioned | Full CME/COMEX history (time and sales, market depth, end of day) | Exchange formats (MDP 3.0 packet captures, time and sales), delivered by SFTP or API | Exchange licence; pricing varies by data type and range; 50% education discount | Yes, an account is needed for anything beyond the samples |
| Databento | $125 free credit for new accounts (the expiry terms in the 2023 announcement are not confirmed as current); cost shown before each query | CME Globex MDP 3.0 (all CME/COMEX contracts, individual and continuous symbology) | DBN, CSV or Parquet; `ohlcv-1m` schema plus tick-level schemas | Licensed distributor; the redistribution terms were not found in public search, so read the terms before using it | Yes, an account (the free credit needs one) |
| FirstRate Data | Free samples and a free tier are advertised (the details were unclear in search) | About 130 active futures, 1-minute since 2007, individual contracts and continuous series | CSV; 1m, 5m, 30m, 1h bars | Paid bundle (listed by a third party at $299 one-time; unconfirmed); perpetual licence | A purchase needs an account; samples unclear |
| MarketParquet | One-week intraday sample pack (30 symbols, no account) and a daily sample | About 130 active futures including ES, NQ and GC; continuous ratio-adjusted series | Parquet OHLCV | Not checked | The sample needs none (per the vendor) |
| Tick Data, AlgoSeek (through QuantConnect), Massive flat files | Not checked | Full futures coverage | Various | Commercial | Yes |
| Kibot | Not found in search | Not known | Not known | Not known | Not known |

## 3. Feasibility assessment

- **A free futures sample cannot answer any Lab 5 question.**
  - One week of 1-minute bars, or a sample report, is enough to check formats, session handling and continuous-contract rolls, and to build a loader.
  - It is not enough for a research sample.
  - Even this check is optional. It would only run if the owner approves fetching a sample that needs no account.
- **A research-grade dataset needs an account or a purchase.** Every source with years of 1-minute NQ, ES or GC needs one. For this project the closest fit is Databento's free credit with `ohlcv-1m` on GLBX.MDP3. That needs a sign-up, which the hard rules forbid without owner approval, so it is listed as an option only.
- **Data issues to decide before any futures pre-registration (new Q#s at that time):**
  - roll rule (calendar or volume) and back-adjustment (ratio or difference);
  - session definition (RTH only or the full Globex session);
  - the overnight gap;
  - the daily maintenance break;
  - holiday sessions;
  - limit-up/limit-down periods;
  - micro contracts' thin early history: MNQ and MES launched in May 2019 and Micro Gold in 2010, so a longer history has to use NQ, ES or GC prices.
- **The legacy holdout stays locked.** No futures data dated after 2024-12-31 16:00 ET would be loaded under the current rules. A futures sample would also have its own holdout, set at pre-registration.

## Sources

- [CME, Micro E-mini Nasdaq-100 contract specs](https://www.cmegroup.com/markets/equities/nasdaq/micro-e-mini-nasdaq-100.contractSpecs.html)
- [CME, E-mini Nasdaq-100 contract specs](https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100.contractSpecs.html)
- [CME, E-mini S&P 500 contract specs](https://www.cmegroup.com/markets/equities/sp/e-mini-sandp500.contractSpecs.html)
- [CME, Micro E-mini S&P 500 contract specs](https://www.cmegroup.com/markets/equities/sp/micro-e-mini-sandp-500.contractSpecs.html)
- [CME, Micro E-mini futures fact card](https://www.cmegroup.com/trading/equity-index/files/cme-micro-e-mini-futures-fact-card.pdf)
- [CME, Micro Gold contract specs](https://www.cmegroup.com/markets/metals/precious/e-micro-gold.contractSpecs.html)
- [CME, Micro Metals](https://www.cmegroup.com/markets/microsuite/metals.html)
- [CME, Gold futures and options fact card](https://www.cmegroup.com/trading/metals/files/fact-card-gold-futures-options.pdf)
- [COMEX rulebook, chapter 120 (Micro Gold)](https://www.cmegroup.com/rulebook/COMEX/1a/120.pdf)
- [CME DataMine historical data](https://www.cmegroup.com/market-data/datamine-historical-data.html)
- [CME DataMine FAQ](https://cmegroup.com/market-data/datamine-faq.html)
- [CME DataMine for education](https://cmegroup.com/market-data/cme-datamine-for-education.html)
- [CME DataMine support](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457319709/CME+DataMine+Support)
- [Databento, futures](https://databento.com/futures)
- [Databento, set up](https://databento.com/docs/quickstart/set-up)
- [Databento, custom OHLCV](https://databento.com/docs/examples/basics-historical/custom-ohlcv)
- [FirstRate Data, futures](https://firstratedata.com/it/futures)
- [NexusFi, FirstRate Data listing](https://nexusfi.com/d/data-providers/firstrate-data/)
- [MarketParquet, futures](https://marketparquet.com/data/futures)
- [Tick Data, futures](https://www.tickdata.com/available-futures-data/)
- [QuantConnect, AlgoSeek US futures](https://quantconnect.com/data/algoseek-us-futures)

All facts above are as stated on those pages on 2026-12-08. Where a third-party page and an exchange page differ, the exchange page is used.
