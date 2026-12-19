# Proposed expansion of the development data scope

**Date:** 2026-12-19.

**Status:** proposal only.
- Nothing has been downloaded.
- No data-access restriction has been changed.
- No cost has been incurred.
- No strategy, research lab or evaluation has been started.

**Owner decisions recorded:**
- Protocol R (NOT MATERIALLY DIFFERENT) and Protocol S (INFEASIBLE as defined) are accepted.
- B1 V3 stays a historical benchmark: not optimised, no holdout access.
- P-S produced no evidence about profitability. It is not reopened or loosened.

**Purpose:** the development foundation is too narrow. Six years of three highly correlated index ETFs cannot test slower-scale ideas: P-S had 31 events, and only 81 deep corrections occurred in total. The aim is to widen the foundation in the smallest way that materially improves the ability to develop *and later validate* strategies, while SPY and QQQ remain the intended trading instruments.

**Verification limits of this proposal.**
- Alpaca's documentation hosts (`docs.alpaca.markets`, `alpaca.markets`) are not on this session's network allowlist, so the provider's current terms could not be read.
- I did not probe the API. That would be a download, and the data gate refuses requests before 2016.
- Statements below about Alpaca coverage come from the installed `alpaca-py` client, the project's own records, and labelled assumptions.
- §9 lists zero-cost checks to make after approval, before any bulk download.

---

## 1. Historical availability through the existing provider (Alpaca)

| Item | Finding | Basis |
|---|---|---|
| Timeframes | Minute, Hour, Day, Week and Month bars; multi-minute bars such as 30Min | `alpaca-py` `TimeFrameUnit` |
| Feeds | SIP, IEX, delayed SIP | `alpaca-py` `DataFeed` |
| Adjustments | raw, split, dividend, all | `alpaca-py` `Adjustment` |
| Corporate actions | A separate corporate-actions endpoint exists (dividends, splits, mergers, spin-offs) | `alpaca-py` `CorporateActionsClient` |
| **Coverage before 2016** | **Probably not available.** Every Alpaca dataset in the project, including Lab 1 in an earlier repository before the 2016 data gate existed, starts 2016-01-04. Alpaca's stock history is generally described as starting in 2016. | Project records; **assumption to verify** (§9) |
| Instruments | Current US-listed ETFs and stocks | Delisted coverage unknown; see §4 |

**Consequence:** extending development to about 2010 is **probably not achievable with the existing provider.** It would need either:
- another provider: a new network allowlist entry, possibly a cost, and a new quality and adjustment audit; or
- confirmation that Alpaca does serve earlier data.

I do **not** recommend the history extension as part of the smallest expansion (§8). The cross-sectional expansion does not depend on it.

## 2. Costs
- The project has always used SIP historical bars older than 15 minutes, within the free plan (`adaptive_playbook_v1/DATA_VERIFICATION.md`, and the B1 T authorisation record).
- Alpaca bills data as a plan subscription, not per request (assumption carried from earlier records).
- **Expected additional cost: none.**
- **Before any download, the owner confirms the account plan is unchanged** (§9).
- Request volume is small: about 30–250 paged requests (§6).

## 3. Data quality, corporate actions and coverage
- **Split adjustment** (the project's convention) keeps traded price levels, which suits areas and structure. Over multi-session horizons, though, **dividends create false price drops on ex-dates.** For utilities, staples and telecom stocks these are about 0.5–1.5% per quarter. That can manufacture "pullbacks" and bias forward returns downward.
  - **Proposal:** download split-adjusted bars **and** the dividend record from the corporate-actions endpoint.
  - Structure and areas use split-adjusted prices. Returns are measured on a total-return basis (dividends added back).
- **Mergers and spin-offs** break price continuity, for example DowDuPont (2017–2019) and GE's later spin-offs. The selection rule (§4) excludes instruments with a continuity-breaking corporate action in 2016–2021, and the exclusion is recorded.
- **Session alignment:** Alpaca 1Hour bars are aligned to the clock hour. The 09:00–10:00 bar would mix pre-market (09:00–09:30) with the first half-hour of regular trading.
  - **30-minute bars align with the 09:30 open and the 16:00 close.** They give exact regular-hours daily OHLC, an intraday ordering of highs and lows, and first-half-hour behaviour.
  - That is about 13 regular-hours bars per session against 390 one-minute bars.
- **Quality checks for every new file,** as for the existing cache:
  - session completeness against the XNYS calendar, early closes included;
  - OHLC validity;
  - split continuity, comparing raw and split daily closes on split dates;
  - outlier prints;
  - recorded checksums.
- **Single stocks have earnings gaps.** Alpaca's corporate actions do not include earnings dates, so swing results on stocks may be dominated by earnings moves. This limitation has no clean fix within the provider. It is one reason ETFs carry the primary weight (§8).

## 4. Survivorship and selection bias
- **Survivorship:** choosing today's large caps would build in hindsight. It is how NVDA and TSLA entered Lab 4.
  - **Rule:** the **largest constituent of each GICS sector at 2015-12-31** (point-in-time, before the development period).
  - Excluded: names already examined (AAPL, NVDA, TSLA, PLTR) and names with continuity-breaking corporate actions in 2016–2021.
  - The membership and market-cap source must be point-in-time. **I cannot verify it offline,** so the list in §8 is tentative and must be confirmed against a recorded source before freezing.
- **Delisted names:** large caps chosen this way all survived 2016–2021. The bias that remains is mild; it would matter more for small caps, which are not proposed.
- **ETF selection:**
  - The SPDR sector ETFs all existed before 2016, apart from XLRE (Oct 2015, short history) and XLC (2018), which are excluded.
  - XLE is sealed.
  - XLK is excluded as highly redundant with QQQ.
  - The choice is by rule, not by performance.
- **No instrument is chosen by looking at its returns.**

## 5. Correlation and effective sample size
Daily-return correlations, typical approximate values for 2016–2021 (assumptions):
- SPY–QQQ about 0.9;
- SPY–sector SPDRs about 0.6–0.9;
- SPY–single large caps about 0.4–0.7;
- stock–stock across sectors about 0.3–0.5.

**Effective number of independent instruments** on a given date, using N_eff ≈ N / (1 + (N − 1)ρ̄):

| Universe | N | ρ̄ | N_eff per date |
|---|---|---|---|
| Current (SPY, QQQ, IWM) | 3 | ≈ 0.85 | ≈ 1.1 |
| + 7 sector ETFs | 10 | ≈ 0.7 | ≈ 1.4 |
| + 10 large caps (proposed total) | 20 | ≈ 0.45 | ≈ 2.1 |

- Most of the *independence* comes from single stocks and defensive sectors (utilities, staples, health care), not from more equity-index ETFs.
- Swing events are less synchronised than daily returns, because a stock-specific pullback happens on its own dates. So the event-level gain is larger than N_eff per date suggests.
- Statistics must still cluster by date: the block bootstrap already in `ps.block_ci`.

## 6. Compute and storage
| Option | Size (compressed) | Requests (10,000 bars per page) | Compute |
|---|---|---|---|
| 30-minute bars, 17 new instruments × 6 years | ≈ 20–30 MB (about 16 bars per session including extended hours, about 4,000 per instrument-year) | ≈ 100 | seconds to minutes |
| Daily bars only | < 2 MB | ≈ 17 | negligible |
| 1-minute bars, 17 × 6 years (for comparison) | ≈ 200 MB (existing cache is about 2 MB per instrument-year) | ≈ 2,500+ | the current engine is designed for this |

Everything fits easily in the container. All data stays gitignored, with checksums committed.

## 7. Can daily and 30-minute data support swing-scale development?
**Yes, for recognition and for realistic swing execution, without minute data.**
- **Recognition:** daily structure and areas, the daily close, and the 30-minute first-hour context.
- **Execution modelling** at swing scale:
  - next-open or market-on-close entries;
  - gaps through invalidation fill at the open;
  - stop and target ordering resolved within 30-minute bars, with the conservative rule (stop first) when both fall in one bar.

  With risks of 1–3 daily ATR, the share of ambiguous same-bar cases is small and measurable.
- **Where minute data is still needed:**
  - intraday strategies with 15m triggers;
  - limit-fill realism, the IOC and capping problem of the B1 line;
  - a precise first-minute entry.

  None of these is the target of the expansion. The existing SPY/QQQ/IWM minute cache stays available.

## 8. Opportunity frequency: the smallest practical expansion
**Measured base rate:**
- P-S found about 4.5 deep, structure-intact corrections per index-ETF instrument-year (81 across 18 instrument-years).
- About 1.7 of those qualified fully as P-S events per instrument-year.
- Stocks and sectors normalise by their own ATR, so similar or somewhat higher rates are expected, especially for single stocks. This is an assumption.

**Proposed expansion (development years 2016–2021 only):**

| Group | Instruments | Rationale |
|---|---|---|
| Primary (unchanged) | SPY, QQQ | Intended trading instruments |
| Existing development | IWM 2016–2021 | Already cached |
| Sector SPDRs (7) | XLF, XLV, XLI, XLY, XLP, XLU, XLB | Liquid; low cost; defensive sectors add diversity. XLE sealed; XLK redundant with QQQ |
| Large caps (≈ 10), point-in-time rule (§4) | Tentative, to be confirmed: MSFT (IT, AAPL excluded), BRK.B, JPM or WFC (financials), XOM, JNJ, GE, PG, AMZN, T or VZ, NEE or DUK, plus the materials leader if it has no continuity break | Independence; tests whether premises are general rather than index-specific |

**Expected scale:**

| Measure | Current | Proposed |
|---|---|---|
| Instrument-years | 18 | 120 |
| Deep corrections (P-S-type base rate) | 81 | ≈ 500 |
| A premise as selective as P-S | 31 events | ≈ 200 events, perhaps 100–150 effective after date clustering |

**What that buys:**
- **Feasible and moderately powered** tests of swing premises. The detectable excess improves from about 0.6 to about 0.3–0.4 daily ATR at 10 sessions.
- Small effects (≈ 0.2 daily ATR) would still be hard to confirm.

**Not proposed now:**
- the 2010–2015 extension (§1);
- additional technology names;
- futures and options.

**A major side benefit: a clean reference set.**
- Download **only 2016–2021** for the new instruments.
- Their **2022–2024 stays untouched**, which creates a genuinely unseen cross-sectional confirmation set.
- That set is better than the twice-examined SPY/QQQ 2022–2024, and it would be sealed by the same governance.

## 9. What has already been examined (not independent validation)

| Instrument | Years examined | Where |
|---|---|---|
| SPY, QQQ | 2016–2024 | Labs 1–6, V1–V4, ASPS, B1, T, R |
| IWM | 2016–2021 | Labs 2–3b, playbook review, Strategy A, MPO, APv1, S feasibility (2022–2024 sealed) |
| DIA | 2016–2020 | Labs 2–3b |
| TSLA, PLTR, AAPL, NVDA | 2016–2024 | Lab 4 |
| **GLD** | **2016–2024** | **Lab 4.** GLD is listed as a sealed validation instrument, but Lab 4 examined it, and its C-long excess drove that lab's lead. **GLD is not clean independent validation.** Disclosed for the owner's decision. |
| TLT, XLE | not examined | Remain sealed and clean |
| All instruments 2025–2026 | Final holdout | Untouched. Lab 2 loaded data in that window, and the owner's 2026 trades inspired Lab 3, so it is "locked, not untouched", as already recorded. |

**Pre-download checks after approval (zero cost):**
1. The owner confirms the Alpaca plan is unchanged.
2. Any probe of pre-2016 availability needs a temporary, recorded exception to the data gate. **Not proposed unless the owner wants the history extension.**
3. Confirm the point-in-time sector-leader list against a recorded source.
4. Extend the data gate's `allowed_symbols` to the approved list only. Commit a data-allocation record before downloading, with GLD, TLT, XLE and all 2022–2026 data excluded from the download scope.

---

## Independent critical review

1. **More data does not create an edge.** It improves the ability to *measure* one.
   - Lab 4 already widened the universe (TSLA, GLD, PLTR, AAPL, NVDA). The best lead was +0.02–0.05R of excess, mostly GLD and drift.
   - That is direct contradictory evidence against expecting new edges just from breadth.
2. **Transfer to SPY/QQQ is uncertain.** A premise that works on single stocks (idiosyncratic trends, earnings drift) may not carry over to index ETFs, which are dominated by market drift and macro gaps. Any premise established on the wider universe must be confirmed on SPY/QQQ before it can count toward the trading objective.
3. **More instruments mean more multiple-testing risk.** The wider universe must be used to test pre-registered premises, not to search for subsets that work. One premise, one primary test, as in Protocol S.
4. **Selection bias remains possible** in the large-cap list. The point-in-time rule reduces it, but the source of market capitalisation is not yet verified.
5. **Earnings gaps** in single stocks cannot be identified with the current provider. They may dominate swing results on stocks. ETFs and an explicit gap decomposition must carry the primary weight.
6. **Dividend adjustment** must be handled, or swing measurements on defensive sectors will be biased.
7. **History extension:** the owner's 2010–2021 request probably cannot be met through Alpaca. Meeting it would mean a new provider, a new trust and quality audit, and possibly cost. It would add useful regime diversity (2011, 2015–16), but it is not essential to the immediate sample problem.
8. **Opportunity frequency and the objective.** Even with a larger universe, swing setups of P-S selectivity occur about 1–2 times per instrument-year. For SPY and QQQ alone, that is still only about 3–4 trades a year. The expansion improves *evidence*. It does not by itself make a rare setup frequent enough to be a primary strategy, and it would not justify re-running P-S without a separate decision.
9. **Proportionality.** Small cost (about 20–30 MB, about 100 requests, no fees expected) and a large improvement in power and validation capacity, *if* the governance in §9 is kept.

## Recommendation
**The smallest practical expansion:**
- **What:** 7 SPDR sector ETFs and about 10 point-in-time sector-leading large caps.
- **Period:** 2016–2021 only.
- **Data:**
  - 30-minute SIP bars, regular-hours aligned, split-adjusted;
  - dividend and split records from the corporate-actions endpoint;
  - no minute data, and no 2022–2026 data for the new instruments.
- **What stays the same:**
  - SPY and QQQ remain the primary trading instruments;
  - the existing minute cache;
  - sealed GLD, TLT and XLE, IWM 2022–2024, and the 2025–2026 holdout.
- **Not now:** the 2010–2015 history extension, unless the owner approves a provider check.

**Approval needed:**
1. the instrument list (after the point-in-time confirmation);
2. the 30-minute and corporate-actions data plan;
3. a change to the data gate's symbol list, plus an allocation record committed before download;
4. confirmation that the Alpaca plan is unchanged;
5. the owner's decision on GLD's validation status.

Nothing will be downloaded until then. No evaluation will follow automatically.
