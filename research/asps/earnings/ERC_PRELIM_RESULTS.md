# ERC preliminary development result: 27 of 40 stocks (2026-12-27)

**PRELIMINARY. Not a verdict.** Pass conditions **not met**. The full 40-stock run under the same frozen rules decides the premise (ERC_SPEC.md A9). 2022–2024 is untouched.

**Bottom line:** following the first half-hour reaction for three days earned about nothing after costs on these 27 stocks (−0.002R a trade). The advantage over matched ordinary days (+0.093R) cannot be told apart from chance.

## Result (k = 3, 547 events, 2016-02 to 2021)

| Measure | Result | Objective |
|---|---|---|
| Net expectancy | **−0.002R** (90% −0.115 to +0.115) | ≥ +0.30R |
| Gross expectancy / cost | +0.085R / 0.087R | |
| Win rate | 50.3% | ≥ 50% (65–75% preferred) |
| Profit factor | 1.00 | ≥ 1.75 |
| Maximum drawdown, all events (positions overlap; not an account figure) | 40.2R | ≤ 15R preferred |
| Matched excess (366 events) | +0.093R (90% −0.087 to +0.275) | gate ≥ +0.05R |

| Gate | Result |
|---|---|
| S0 ≥ 50 matched events | pass (366) |
| S1 excess ≥ +0.05R | pass, but its interval includes zero |
| S2 bullish and bearish same sign | pass (+0.037 / +0.138) |
| S3 ≥ 4 of 6 years positive | pass (4 of 6; 2016 and 2020 negative) |
| **S4 net expectancy > 0** | **fail** (−0.002R: indistinguishable from zero, not a proven loss) |
| **S5 holds with timing conflicts restored** | **fail** (S3 and S4 fail) |

## Why it should not be read as an edge

- **Costs take all of the gross result**, and the gross result itself is not distinguishable from zero (90% −0.035 to +0.201).
- **Much of the "excess" is the controls losing more.** Matched events lose 0.046R net; their controls lose 0.140R.
- **It is concentrated.** Pfizer made +31R in 19 trades; the other 26 stocks together lost 32R. Without Pfizer the excess is −0.001R; without 2018 it is +0.015R. These are descriptions, not selections.
- **Large reactions are barely tested against controls:** 14 of 142 reactions above 4% have a match. Their plain net result is +0.085R, also inconclusive.

**Account overlay** (one position, at most 3 a week): 127 trades, +0.193R, PF 1.34, win 58.3%, drawdown 10.7R, 0.41 trades a week. **Do not rely on it.** Same-time entries are taken alphabetically; with random ordering the same rules average **+0.015R**, and only 0.7% of 3,000 orderings reach +0.193R.

**Other holding periods (secondary; none may be adopted, A4):**

| k | Net R | Matched excess (90%) |
|---|---|---|
| 0 | −0.146 | −0.054 (−0.120 to +0.022) |
| 1 | −0.020 | +0.060 (−0.049 to +0.177) |
| 2 | −0.036 | +0.025 (−0.105 to +0.165) |
| **3** | **−0.002** | **+0.093 (−0.087 to +0.275)** |
| 4 | +0.048 | +0.145 (−0.055 to +0.361) |
| 5 | +0.007 | +0.164 (−0.051 to +0.391) |

Every excess interval includes zero.

**Gaps:** 2.9% of events had an adverse overnight gap above 1R, none above 2R. Gross gains came during sessions (+0.093R), not overnight (−0.008R).

## Independent audit

- **Reproduction:** separate code from raw bars matched 547 of 547 events and every primary headline and gate. Frozen code and data hashes match; one logged run; no price after 2021.
- **Closing-price sensitivity (A8): NOT MATERIAL.** Exit at the official close instead of the last trade:

| | Frozen exit | Official close |
|---|---|---|
| All events: net / PF / win / drawdown | −0.0020 / 0.997 / 50.3% / 40.2R | −0.0020 / 0.997 / 50.6% / 39.8R |
| Overlay: net / PF / win / drawdown | +0.193 / 1.343 / 58.3% / 10.7R | +0.194 / 1.345 / 58.3% / 10.8R |
| Matched excess | +0.0934 | +0.0933 |
| Gates | S4, S5 fail | S4, S5 fail |

  6 of 547 trades (1.1%) change sign, none in the overlay. Ten largest changes in R: PFE 2018-01-30 −0.128; BABA 2020-08-20 +0.096; JNJ 2021-01-26 +0.090; DIS 2018-05-09 +0.076; PCLN 2020-02-27 −0.065; MCD 2018-01-30 −0.064; VZ 2016-07-26 −0.062; JNJ 2020-01-22 −0.058; BABA 2016-11-02 −0.056; PG 2017-04-26 +0.053.
- **Without the two misdated WFC events:** net −0.001R, excess +0.093R, same gates.
- **Reporting error found:** `results.json` computes the bullish and bearish drawdowns in stock order, not date order. Correct values at k = 3 are **40.0R and 31.9R** (not 34.0R and 21.2R); the side drawdowns at other horizons are wrong in the same way. No gate or all-event figure is affected. The frozen code and raw evidence are left unchanged; the full-run report will correct the same fields.
- **Guard to strengthen:** the full run's automatic check compares only `erc.py` and `erc_eval.py`. Before that run, every other code hash in `erc_freeze_prelim.sha256` and every shared data hash must also be compared, and recorded.
- **Audit conduct:** the auditor reported one stray `git fetch --dry-run` against its no-network instruction; nothing changed.
- Audit scripts: `audit_prelim/`.

## Limits

- The most traded 27 stocks; no delisted name (AGN, CELG missing); heavy in financials and technology.
- The full run contains these events, so it is not independent of this result. With S4 this close to zero, 13 more stocks could move it either way. A narrow flip would be weak evidence.
- Even the top of the 95% interval for net expectancy (+0.134R) is well below the +0.30R objective. As a plain three-day hold on these stocks, this premise is unlikely to meet the objectives alone.

## Next

Acquire the remaining 13 stocks, then the full evaluation with identical rules. No rule, horizon or stock choice changes because of this result.
