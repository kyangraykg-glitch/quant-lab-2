# B1 T: one-time 2022–2024 reference-period confirmation (pre-run specification)

Status: **frozen; not run.** The owner must approve this document before any 2022–2024 data is accessed.
No 2022–2024 market data has been downloaded or read during preparation. The sealed replay manifest was read by script only, for counts. No dates were printed.

**What this run is:** a *reference-period confirmation*. It is not independent validation. 2022–2024 was examined in earlier project cycles (V1–V3 reference runs). The years have never been used to select or tune this candidate, but they are not unseen in the project's history.

---

## 1. The exact frozen candidate

The candidate is B1 V3 (A0 × R3), unchanged, restricted to the transition classification that already exists.

| Element | Frozen source | Change |
|---|---|---|
| Recognition, 15m follow-through trigger, EMA momentum and displacement gates, consolidation gate, 1H-against rejection | `b1v2.intents_a` | none |
| Eligibility | `b1t.is_transition`: at the opportunity's breakout bar k, `st1h[k] == "bearish"` and `al1h[k] != -1` | the only addition |
| Plan (structural stop, natural minimum, cap) | `capped.capped_plan` | none |
| Management | `rev.managed("R3")`: three targets, structural runner stops | none |
| Execution | `b1v2.replay` + `execution_foundation/contract.json` (1-minute latency, 0.02 slippage, 0.01 trade-through, 0.02 base / 0.04 stressed cost per share) | none |
| Portfolio rules | the frozen capacity and duplicate-window rules of `b1v2.replay` | none |

**The classification.** It is the same one as `b1d5.context_type` (unit-tested for all nine state combinations) and as `TRANSITION_ASSESSMENT.md`.

- A0 already rejects bearish structure with `al1h == -1` when it creates an opportunity. For A0 opportunities the filter is therefore equivalent to "1H structure label is bearish at the breakout bar".
- No threshold, indicator, grade or filter was added.
- Nothing was optimised.

**Hypothesis, recorded but not a rule.** These trades capture momentum recovering while the lagging 1H structure label is still bearish. They do not capture a genuine structural reversal. 35 of 42 broken edges lie below the 30-session high (median 9.9 ATR below), and al1h is +1 in 40 of 42. This hypothesis plays no part in eligibility.

**Reproduction on development data.** Running `b1t_eval.py development`, with every check passing:

| Book | Trades | Note |
|---|---|---|
| Setup | 42 | exactly the 42 cohort trades inside A0's committed setup ledger (`dev_cohort_in_A0_is_42`) |
| Portfolio | 39 | 38 inside A0. When standalone, the cohort no longer competes with non-transition A0 trades for capacity. |

## 2. Data governance

- **Instruments:** SPY and QQQ only.
- **Entries:** 2022-01-03 to 2024-12-31 only.
- **Data source:** SIP split-adjusted 1-minute bars, the same feed and adjustment as the development archive.
  - Fetched once per symbol and year (6 requests) through `lab5.data._request`. Its gate `lab5.safety.check_request` refuses anything after 2024-12-31 16:00 ET; I verified that a 2025 request raises `HoldoutLocked`.
  - API keys come from environment variables and are never printed.
  - Bars are stored in `research/asps/dev/data/cache/lab5_ref/`, which is gitignored.
  - These are historical bars older than 15 minutes, as in earlier reference downloads. **The owner should confirm that the account plan incurs no charge.**
- **Indicator history:** continuous 2016–2024 (the development CSV archive followed by the reference bars). Indicators use no data from after an entry; entries are masked to 2022–2024.
- **Reserved sessions:**
  - the development list (260 sessions);
  - plus the 2022–2024 replay-reserved episodes with ±5-session buffers. These are derived by script from the sealed manifest (`lab5.replay_exclusion`): 125 of 753 sessions, counted only.
  - Entries on reserved sessions are refused, and the run asserts this.
- **Not touched:**
  - the validation instruments (GLD, TLT, XLE, and IWM in every period);
  - 2025–2026 holdout data;
  - sealed chart-review materials;
  - the manifest's contents.
- **One attempt.** `b1t_eval.py reference` refuses to run unless all of these hold:
  1. Every file in `b1t_freeze.sha256` matches.
  2. The script matches its committed checksum (`b1t_eval.sha256`) and is unmodified.
  3. `b1t_reference_authorization.json` exists. It is written only after the owner approves, and names the freeze commit, which must be an ancestor of HEAD.
  4. No earlier `execution_record.jsonl` exists.

  The attempt is recorded before any data is loaded. A failed or partial attempt is reported as such and is not retried without the owner's decision.

## 3. Measurements (all reported; both books, primary = portfolio)

| Area | Measure |
|---|---|
| Profitability | win rate (Wilson 95% CI), expectancy (bootstrap 95% CI), PF, at gross, base and stressed cost |
| Risk | max drawdown (R), longest underwater duration (days) |
| Consistency | by year, by instrument, trades per year |
| Directional follow-through | validity (follow-through vs structural failure), MFE/MAE, forward returns at +60 min and at session flat |
| Overnight | intraday vs overnight trades; portion-weighted overnight gap R actually held (`gap_R_w`) |
| Gap dependence | net R excluding all gaps (`net_R_ex_gaps`); net R with every held gap replaced by the instrument-year mean gap (`net_R_ex_excess_gap`) |
| Market drift benchmarks | drift-adjusted net R (net R minus what the same holdings would earn at the mean overnight drift, `gap_R_drift`); excess returns vs unconditional entries at the same minute of day in the same instrument-year, in ATR, at +60 min, session flat, next open and +3 sessions; yearly buy-and-hold, summed overnight and summed intraday returns |
| Concentration | without the top 1, 3 and 5 winners; top-3 share; without the top 15 |
| Costs | cost R, cost bands |
| Execution | manual reproducibility: 1-minute bars, a limit fill one minute after the 15m decision, fixed stop and target prices from the plan. Order ledgers are written for both books. |

**Separating genuine direction from overnight exposure:**

- **S6** (intraday excess return, with no overnight component) tests directional advantage.
- **S5** tests profit beyond passive long-overnight drift.
- **`net_R_ex_excess_gap`** shows whether the result depends on above-average gaps. The verdict labels that dependence explicitly (§4).

## 4. Pre-determined criteria (frozen in `b1t_contract.json`)

All figures are for the portfolio book at stressed cost.

| Test | Requirement |
|---|---|
| S1 | expectancy ≥ +0.20R (about half the development estimate, as an allowance for selection shrinkage) |
| S2 | PF ≥ 1.30 |
| S3 | max drawdown ≤ 15R |
| S4 | net R excluding the 3 largest winners > 0 |
| S5 | drift-adjusted net R > 0 |
| S6 | mean excess entry→session-flat return > 0 ATR |
| S7 | net R ≥ 0 in at least 2 of 3 years |
| S8 | net R ≥ 0 in both SPY and QQQ |

**Verdicts:**

| Verdict | Condition | Consequence |
|---|---|---|
| CONTRADICTS | n ≥ 15 and (expectancy ≤ 0 or PF ≤ 1.0) | Close the transition opportunity; no optimisation. |
| SUPPORTS | n ≥ 15, S1–S8 all pass, and `net_R_ex_excess_gap` > 0 | Consider promotion to independent validation (a separate owner approval). |
| SUPPORTS (overnight-continuation dependent) | S1–S8 all pass but `net_R_ex_excess_gap` ≤ 0 | No automatic promotion. The owner decides whether an overnight-continuation effect is worth independent validation. |
| INCONCLUSIVE | anything else, including n < 15 | Not established; close without an optimisation cycle. |

Low frequency alone does not reject the candidate. The development objectives (win ≥ 0.65, expectancy ≥ 0.30, PF ≥ 1.75, DD ≤ 15) are reported but not gated.

**Disclosed criteria change, made before any reference access.** My first draft of S5 subtracted the *excess* gap (actual minus mean-drift gap). That measures dependence on above-average gaps, not market drift, and the development cohort fails it (−4.07R). The draft was corrected after the development baseline had been computed:

- S5 now subtracts the drift itself.
- The excess-gap measure is kept as the label that separates SUPPORTS from SUPPORTS (overnight-continuation dependent).

The change makes the verdict labelling *stricter*, not weaker: a pass that relies on excess gaps can no longer be read as a clean SUPPORTS. It was decided with development data only.

## 5. Development baseline under these criteria (cohort selected on this data)

Portfolio book, 2016–2021, stressed cost:

| Measure | Value |
|---|---|
| Trades | 39 (6.5 per year) |
| Win rate | 69.2% [53.6, 81.4] |
| Expectancy | +0.455R [+0.07, +0.85] |
| PF | 2.29 |
| Max DD / longest underwater | 3.6R / 643 days |
| Years ≥ 0 | 6 of 6 |
| By instrument | SPY +8.1R; QQQ +9.6R |
| Net R | +17.75R |
| Without top 3 / top 5 / top 15 | +9.40 / +5.06 / −6.16R |
| Overnight gap R held | +25.59R, of which mean drift +3.77R |
| Drift-adjusted net R (S5) | **+13.99R** |
| Net R excluding excess gaps | **−4.07R** |
| Net R excluding all gaps | −7.84R |
| Intraday trades (20) / overnight trades (19) | −1.20R / +18.95R |
| Mean excess return to session flat (S6) | +0.53 ATR [+0.10, +0.98] |
| Mean excess return at +60 min / next open / +3 sessions | +0.29 / +1.48 / +2.23 ATR |
| Validity | follow-through 31 trades, +26.8R; structural failure 8 trades, −9.0R |

The setup book is close to this: 42 trades, +16.24R, PF 2.00, DD 6.0R, 4 of 6 years.

**The development cohort passes S1–S8, but its verdict would be SUPPORTS (overnight-continuation dependent).**

The direction itself appears favourable: the excess return to session flat is positive with a CI above zero, and the excess return at next open is +1.5 ATR. However, the R3 management converts the intraday part into nothing (intraday trades −1.2R). The entire profit comes from runners held overnight that collected above-average gaps.

The development data therefore already shows what the reference run must decide. Is the overnight continuation after these breakouts a repeatable directional effect, or a feature of the 2016–2021 bull market?

## 6. Independent critical review

1. **Power is low.** About 20 reference trades are expected, at 6.5 per year after the 125 reserved sessions. With the development per-trade SD of 1.26R, the standard error of expectancy at n = 20 is about 0.28R.
   - If the true expectancy is zero, the chance of S1 passing by luck is about 24%. The other gates lower the chance of a false SUPPORTS, but not to a negligible level.
   - If the true expectancy is +0.20R, S1 passes only about half the time. Resampling the development trades, S1 and S2 together pass about 82% of the time.
   - Consequence: a SUPPORTS verdict justifies only independent validation, never deployment. An INCONCLUSIVE verdict is a likely and legitimate outcome, and must be accepted as closing the line.
2. **Selection bias.** The cohort was found by scanning context types after the fact, across several arms (A0, N, V4, D5) and several context labels. It is one subset of a strategy that failed in aggregate (D5) or was marginal (V4). The development CI lower bound (+0.07R) is near zero before any allowance for multiple comparisons. Shrinkage toward zero is expected, which is why S1 sits at half the development estimate.
3. **Overnight confound.** This is the central risk. Over 2016–2021 the summed overnight returns of SPY and QQQ were large (for example, SPY 2018 was +10.3% overnight against −17.2% intraday). In 8 of the 12 development instrument-years the summed overnight return exceeded the summed intraday return, and in 2 more it was within about 2 percentage points.
   - 2022 (a bear market) is an informative test.
   - S5 removes passive drift. The excess-gap label exposes reliance on above-average gaps.
4. **Concentration.** Without the top 15 winners the development result is −6.2R, and the top 3 contribute 47%. S4 tests the top-3 dependence. With about 20 trades, a single gap can decide the outcome; this is reported, not hidden.
5. **The period is not unseen.** Earlier cycles ran other B1 configurations on 2022–2024. This candidate's classification and rules were set on 2016–2021 only, and no rule was chosen with reference to 2022–2024 results. Even so, the project's prior exposure to these years means a pass is weaker evidence than a pass on truly unseen data.
6. **Regime.** 2022 was a bear market with high volatility, and 2023–2024 were strong trending markets. A transition label ("bearish 1H structure") may occur more often in 2022. Frequency per year is reported.
7. **Execution realism.** Limit fills one minute after the decision, slippage and stressed costs are those of the frozen contract. Overnight gaps through a stop fill at the open (frozen behaviour). The 1-minute bar data cannot resolve the order of events inside a bar beyond the contract's conservative rules.
8. **Standalone vs inside A0.** The standalone portfolio has 39 trades against 38 inside A0, because capacity is freed. This is a known, disclosed difference. The setup book is identical to the cohort.
9. **No second look.** If the verdict is INCONCLUSIVE or CONTRADICTS, no variant (another management, another context label, another period split) will be proposed. The objective is a decision, not a success.

## 7. Execution plan (only after the owner's approval)

1. The owner approves this specification. Then I write `b1t_reference_authorization.json` with `freeze_commit`, commit it and push.
2. From `research/asps/source`, run `b1t_eval.py reference ../b1v3/evidence/t_ref` once. The Alpaca keys are passed through `env -i` and are not printed.
3. Commit the results, ledgers and execution record. Write the report against §4, then the ledger row. Stop for the owner's decision.

## 8. Frozen files

- `b1t_freeze.sha256` lists:
  - `b1t.py`, `test_b1t.py` (9 tests pass) and `b1t_contract.json`;
  - the frozen dependencies (`b1v2.py`, `capped.py`, `rev.py`, `phase1.py`, `rev_run.py`, `tradefeat.py`, `b1d5.py`, `b1d5_eval.py`, `model.py`, `contract.json`, `engine_v2.py`, `replay_exclusion.py`, `lab5/data.py`, `lab5/safety.py`).
- `b1t_eval.sha256` records the evaluation script and is committed separately, after the freeze commit.
- Development baseline evidence is in `evidence/t_dev/`.
