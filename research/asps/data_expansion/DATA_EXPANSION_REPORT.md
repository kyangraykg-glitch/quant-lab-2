# Data expansion: execution and verification report

**Date:** 2026-12-19. **Authority:** owner approval in principle, with requirements, 2026-12-19.

**Allocation record:** `allocation.json` (sha256 `25b38be6…`), committed in `994f893` **before** any download.

**Scope of this work:**
- Data only.
- No setup, strategy outcome, forward return or profitability was computed on any data.
- B1 not reopened. Protocol S not rerun or loosened. Nothing optimised.

## 1. What was done
| Step | Result |
|---|---|
| Exposure audit (`EXPOSURE_AUDIT.md`) | **GLD 2016–2024** confirmed examined in Lab 4 (primary line, and the source of its lead): reclassified as previously examined. **IWM 2022–2024** also found exposed (Lab 4 secondary line; Lab 2's single test run): reclassified. **TLT and XLE** have no exposure and stay sealed. All stay access-restricted. |
| Consolidated registry (`registry.csv`) | Every instrument × period with its status, exposure and access. Includes the reserved sessions, the untouched 2022–2024 reserve for new instruments, and the 2025–2026 holdout. |
| Gate (`gate.py`, 18 tests) | Allows only the 10 enabled symbols, 2016-01-04 00:00 to 2021-12-31 23:59:59 ET, SIP feed, 30Min bars, raw/split adjustment. Refuses sealed and previously examined symbols, unverified large caps, 2022+, and any change to the allocation file (checksum). The lab5 gate is unchanged. |
| Download (`fetch.py`, `evidence/fetch_log.jsonl`) | **121 requests:** 120 bar requests (10 symbols × 2 adjustments × 6 years) and 1 corporate-action request. **0 errors**, no plan or permission refusals, self-limited to 100 requests per minute. |
| Bar construction (`bars.py`, 6 tests) | 30m regular-hours bars, then 1h, 4h and daily bars anchored at the open from the XNYS calendar. Early closes handled. Completeness flag on each bar; each bar is usable only at its `end`. |
| Verification (`verify.py`, `evidence/verification.json`) | §3 |
| Diversity (`diversity.py`, `evidence/diversity.json`, `evidence/correlation_matrix.csv`) | §4 |

The existing minute datasets (`cache/lab5`, `cache/lab5_ref`) and every existing checksum record are untouched. `manifest.sha256` is a new file covering the 121 downloaded files.

## 2. Inventory, storage and cost

| Item | Value |
|---|---|
| Instruments | SPY, QQQ, IWM, XLF, XLV, XLI, XLY, XLP, XLU, XLB |
| Period | 2016-01-04 to 2021-12-31: 1,511 sessions, 21 early closes. 260 reserved sessions flagged on every instrument. |
| Files | 120 bar files (30m raw and split, all hours) and 1 corporate-action file |
| Storage | **28 MB**, gitignored under `research/asps/dev/data/cache/dx/` |
| Regular-hours bars per instrument | 19,571 (30m), 10,541 (1h), 3,010 (4h), 1,511 daily |
| Corporate-action records | 237 cash dividends; no splits, spin-offs, mergers or name changes recorded |
| Cost | **Zero additional.** Alpaca Basic plan; no upgrade; no paid feed. |
| Compute | Download about 9 minutes. Full verification 27 s. Diversity a few seconds. |

Per-symbol details are in `evidence/inventory.csv`.

## 3. Data-quality verification

| Check | Result |
|---|---|
| Coverage | 1,511 of 1,511 sessions on all 10 instruments. **1 missing 30m slot in 196,000 expected** (QQQ 2016-02-22; the 1h bar containing it is flagged incomplete). |
| Duplicates | 0 bar duplicates |
| Window | 0 bars outside 2016-01-04 to 2021-12-31 |
| Session boundaries | 0 misaligned regular-hours bars (all on the 09:30 grid). Early-close sessions end at 13:00, with no regular-hours bar after the close. |
| OHLC validity | 0 invalid bars (low ≤ open/close ≤ high, prices > 0, volume ≥ 0) |
| Split consistency | Raw/split ratio = 1.000 on every session for all 10 instruments. Matches the corporate-action record (no splits). |
| **Price consistency against the minute data** (SPY, QQQ, IWM) | 30m bars agree with the existing 1-minute cache **exactly**: 100% identical OHLC, median volume ratio 1.000, no unmatched bars. Daily high, low and close are 100% identical. |
| Causal aggregation | 120 random cut times (SPY, XLF, XLU) × 3 timeframes: bars built from truncated data equal the completed full-data bars, **0 mismatches**. Synthetic tests: early close, anchoring, missing-bar flag, prefix invariance, future perturbation. |
| Symbol changes | None recorded or observed for the 10 instruments in 2016–2021 |
| **Discontinuity found** | **XLF 2016-09-19: raw overnight gap −18.2%.** This is the distribution of XLRE shares when real estate left the financials sector. **It is not in the split adjustment or in the corporate-action record.** Recorded in `discontinuities.json`. The XLF analytical return for that day is excluded. Any level or structure spanning the break must use a verified factor or restart after it. |
| **Dividend record gaps** | Missing quarters: SPY 2016Q1, 2018Q2 and 2021Q4; XLV, XLI, XLY, XLP, XLU and XLB 2016Q1. Exact duplicate records removed: 4 (XLF). Two records unverified (XLF 2016-09-19 $0.139; XLV 2019-12-30 $0.666). Missing dividends are **not imputed**. Analytical total returns understate those ex-dates by about 0.3–0.6%. |
| Composition change (limitation) | XLY lost several media and internet constituents to the new XLC in Sept 2018. XLY's character changes, with no price break. |

**Representations:**
- **Executable:** raw SIP prices (what traded).
- **Analytical:** split-adjusted prices, plus deduplicated cash dividends and recorded discontinuities, giving total-return daily series.

For these ETFs, split-adjusted and raw prices are identical in 2016–2021. They differ only through dividends and the XLF break.

**On 30m sufficiency (as the owner required):**
- 30m bars support daily, 4h and 1h recognition and swing-level orders: next open, market-on-close, stop or target hits, with a conservative stop-first rule when both fall in one bar.
- They are **not** sufficient for precise intraday execution: limit-fill realism, a first-minute entry, or 1–5 minute triggers. Those need minute data, which exists only for SPY, QQQ and IWM.

## 4. Correlation, market diversity and effective sample size
**Data:** daily total returns, 1,229 sessions (reserved sessions and the session after each excluded).

| Group | n | Mean ρ | N_eff (mean ρ) | N_eff (eigenvalue participation) | First PC share |
|---|---|---|---|---|---|
| Current (SPY, QQQ, IWM) | 3 | 0.85 | 1.11 | 1.22 | 90% |
| Sector ETFs only | 7 | 0.71 | 1.33 | 1.70 | 76% |
| Expanded (10) | 10 | 0.75 | 1.30 | 1.63 | 78% |

**Correlation varies by year** (expanded group):

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Mean ρ | 0.63 | 0.46 | 0.66 | 0.64 | 0.85 | 0.51 |

- The 2020 crash dominates the full-sample figure.
- On SPY-down-1% days (114 days), mean ρ rises to 0.80. Diversification is weakest exactly when pullbacks happen.
- Least correlated with SPY: XLU (ρ 0.63), XLP (0.80). Most redundant: XLY (0.92 with SPY, 0.89 with QQQ) and XLI (0.90).

**Event-level independence.** Outcome-free market-state description: close ≥ 1.5 ATR below the 20-session high; no context, no trigger, no forward returns.

| | Current 3 | Expanded 10 | Gain |
|---|---|---|---|
| Episode starts (2016–2021, reserved excluded) | 235 | 829 | 3.5× |
| Distinct 5-session blocks containing a start (of 302) | 128 | 214 | **1.7×** |
| Share of other instruments starting within ±5 sessions | 69% | 64% | — |

**Conclusion:**
- The ETF expansion gives **about 1.5–1.7× the effective information**, not the 3.3× its instrument-year count suggests. The proposal's assumed correlations (0.6–0.9) were somewhat optimistic for sector ETFs, especially in stress.
- This is a real gain, mostly from XLU, XLP, XLV and XLF. But most sector-ETF pullbacks are the same market event seen several times.
- Single large caps would add more independence, but they are not enabled (§5).

**Opportunity frequency (descriptive):** broad pullback states occur about 14 times per instrument-year (about 12 per year in SPY). Any qualifying strategy will select a fraction of these.

## 5. Large caps: conditional, not downloaded
The allocation rule (largest company per GICS sector on 2015-12-31; exclusions recorded) needs **verifiable 2015-12-31 market capitalisations**. No point-in-time source is reachable from this session: SEC EDGAR and index-provider sites are not on the network allowlist. So **nothing was downloaded**.

Rule applied to widely published year-end 2015 rankings (**recalled, unverified**: for the owner to confirm, not yet usable):

| Sector (2015 GICS) | Largest | Applied result | Exclusions and bias note |
|---|---|---|---|
| Information Technology | Apple | **Alphabet (GOOGL)** | AAPL already examined. Alphabet is tech; the owner may drop this seat because QQQ covers it. |
| Financials (real estate included in 2015) | Berkshire Hathaway | **BRK.B** | Alpaca symbol format to confirm |
| Energy | Exxon Mobil | **XOM** | — |
| Health Care | Johnson & Johnson | **JNJ** | — |
| Industrials | General Electric | **GE** | 2021 1:8 reverse split (a split, handled); 2019 Wabtec-related distribution to be checked against the 5% rule |
| Consumer Discretionary | Amazon | **AMZN** | — |
| Consumer Staples | Procter & Gamble | **PG** | — |
| Telecommunication Services | AT&T | **T** | — |
| Utilities | Duke Energy vs NextEra (**too close to call from memory**) | DUK or NEE | Verification decisive |
| Materials | DuPont, then Dow, then Monsanto | **LyondellBasell (LYB)** (to verify) | DuPont and Dow (2017 merger) and Monsanto (2018 acquisition) excluded for continuity breaks. **Bias:** the rule drops takeover targets, so the materials seat is a non-acquired survivor. |

**Verification options (owner's choice):**
- (a) Allow `data.sec.gov` / `www.sec.gov` temporarily. Shares outstanding from the FY2015 10-K XBRL, times the 2016-01-04 opening price (enabling these symbols in the gate for that day only).
- (b) The owner supplies a point-in-time source, e.g. sector-fund holdings as of 2015-12-31.

Either way, the list is frozen and committed before any large-cap price is downloaded.

## 6. Limitations
1. **No history before 2016** on the Basic plan. The data includes one bear phase (2020) and one correction regime (2018).
2. ETF diversity is modest (§4). Stress correlation is high.
3. **Dividend record** has gaps and two unverified entries. **The XLF 2016-09 break has no verified factor.** A zero-cost fix is possible: Alpaca daily bars with `dividend` adjustment for the same 10 symbols and period (10 requests) would give exact dividend factors as a cross-check. **This needs an allocation amendment, so it was not done.**
4. 30m bars are not enough for intraday execution on the new instruments.
5. XLY's composition change in 2018.
6. Clean validation capacity is now TLT and XLE (2016–2024; different asset classes) and the untouched 2022–2024 of the 7 sector ETFs. GLD and IWM 2022–2024 no longer count.

## 7. Recommendation: using the expanded foundation to construct a practical strategy
The expansion is a better **measuring instrument**, not a source of edge. My recommendation is to move from premise studies to **one complete, pre-registered strategy-construction cycle**, organised as follows.

1. **Start from a complete trading plan, not a premise.**
   - Define entry, invalidation, target, management, sizing and a frequency estimate together.
   - The objectives (win 65–75%, stressed +0.30R, PF ≥ 1.75) imply wins at least about 0.6–0.95 of the loss size: targets near the entry, invalidation wide relative to typical noise.
   - That geometry fits **pullback continuation in an established daily uptrend**, entered on a 30m/1h confirmation, with a partial or full exit at the prior swing high and a time stop. It does not fit breakouts.
   - This is a design family for the owner to choose, not a claim of edge.
2. **Use the sector ETFs as both context and evidence.**
   - **Context:** breadth across 10 instruments, e.g. how many are in an uptrend or pullback state on a given day. It is computable causally from the new data and is a market-regime input for SPY/QQQ decisions.
   - **Evidence:** the same rules applied to all 10 instruments in development. Report the setup and portfolio books separately, with **same-date signals clustered into one market event**, so the effective sample (about 1.7×) is not inflated.
3. **Owner decision on tradable instruments.**
   - If only SPY and QQQ are traded, a selective swing strategy will produce only about 5–15 trades a year.
   - Allowing liquid sector ETFs as **secondary tradable instruments** raises nominal frequency about 3.5×, but only about 1.7× in independent events.
   - Otherwise, practical frequency must come from combining a swing component with an intraday component on SPY/QQQ, which have minute data.
4. **Fix acceptance criteria and the confirmation sequence before any outcome.**
   - **Development:** 10 ETFs, 2016–2021, at most 2 pre-registered variants, no sweeps.
   - **Confirmation (only if development passes):**
     - (i) untouched sector ETFs 2022–2024 (clean);
     - (ii) SPY/QQQ 2022–2024 (reference only);
     - (iii) XLE and TLT (sealed; generality);
     - (iv) the 2025–2026 holdout, last, once.
5. **Execution.**
   - Swing orders are modelled on 30m bars with the stop-first ambiguity rule.
   - Any intraday-precise rule is restricted to SPY/QQQ/IWM minute data.
   - The frozen execution contract's costs apply, scaled per share for each instrument's price.
6. **Before that cycle (data housekeeping, each needs approval):**
   - the dividend cross-check (limitation 3);
   - the XLF factor;
   - optionally, the large-cap verification (§5).

None of these steps begins without the owner's approval.

## Independent critical review
- **Verified strongly:** coverage, alignment, causality, and agreement with the existing minute data (exact). The data foundation is sound for daily, 4h, 1h and 30m work.
- **Weaker than proposed:** independence. The proposal implied about 2× N_eff from ETFs; the measurement gives about 1.3–1.7×, and less in stress. The proposal's opportunity estimate (about 200 P-S-like events, 100–150 effective) should be scaled down by roughly a third for an ETF-only universe.
- **Single source of truth:** Alpaca alone, no second vendor. The exact minute/30m agreement is an internal consistency check, not an independent one.
- **Corporate actions are Alpaca's weak spot:** a missed −18% distribution and missing dividends. Any multi-session study must apply `discontinuities.json`, and should complete the dividend cross-check first.
- **The episode statistic** uses P-S's depth threshold for comparability. It is a market description; it must not be read as an opportunity count for any strategy.
- **Governance held:**
  - allocation committed before download;
  - no sealed, reclassified, 2022+ or holdout data requested;
  - no credentials printed;
  - no evaluation performed.
- **Risk ahead:** with more instruments available, the next cycle must keep to one or two pre-registered complete strategies. The larger universe makes subset-mining easier, not harder.

---

## Addendum: dividend cross-check (allocation amendment 1, `b92deeb`)
**Download:** 10 zero-cost requests for dividend-adjusted SIP daily bars (same 10 instruments, 2016–2021). The amendment was committed before the requests; the original allocation is unchanged.

**Method (`crosscheck.py`):**
- Factor f = dividend-adjusted daily close / raw regular-session close.
- A 9-session centred median removes one-day close mismatches.
- Persistent steps are matched to records within ±5 sessions.

**Both sources are Alpaca's,** so agreement is consistency, not independent verification. The adjusted prices are used **only** to check the record. Executable prices stay raw.

| Outcome | Count |
|---|---|
| Consistent | 220 |
| Duplicates confirmed (Alpaca's own adjustment double- or triple-counts XLF 2016-03 and 2016-06) | 2 (deduplicated) |
| Implied size 20–40% off (small dividends; noise-limited) | 8 (record kept) |
| Record with no adjustment step (XLF 2016-09-19 $0.139; XLV 2019-12-30 $0.666; QQQ 2020-09-21) | 3 (unverified) |
| Recovered from the adjustment (SPY 2021-12-17, $1.58) | 1 (unverified) |
| Small steps rejected as noise | 3 |
| Missing in both sources: SPY 2016 and 2018; XLV, XLI, XLY, XLP, XLU and XLB 2016 (one each) | 8 |

**Corrections to the main report:**
- IWM pays in July, so its "missing quarters" were a counting artefact. IWM is complete.
- SPY 2021Q4 is recovered.

**Usage rule** (reconciled record in the gitignored cache; checksum in `manifest_dividends.sha256`):
- Verified-consistent dividends apply to both directions.
- Unverified dividends are charged to shorts and **not credited** to longs.
- Missing dividends are not imputed for longs (conservative). For shorts, the instrument's median quarterly rate is charged on the third Friday of the quarter's last month.

**XLF/XLRE:** the dividend-adjusted series has **no** adjustment for the distribution. Its only step near 2016-09-16/19 is about 1.6%, made up of the duplicate and unverified records, against an 18.2% raw gap. No reliable factor is available, so **the documented exclusion is preserved**.

**Large caps:** deferred until the 2015 selection rule can be independently verified.
