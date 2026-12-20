# HCR focused diagnostic: directional advantage, levels and target room

**Verdict:** no meaningful directional advantage in either direction, in either period. Under the frozen decision rule, **HCR is closed**.

The HCR configuration, its frozen code and its INFEASIBLE classification are unchanged.

## 1. Provenance and scope

| Item | Record |
|---|---|
| Protocol (measures, controls, decision rules) | `diag_protocol.json`, committed `93deef2` before any price after a decision was read |
| Code and 6 synthetic tests | `diag.py`, `test_diag.py`; checksums `diag_freeze.sha256`, committed `01d967b` before the single run |
| Opportunities | The 557 recognised HCR opportunities (context-aligned triggers, every qualification status). They are reproduced exactly from `evidence/feasibility/triggers_all.csv.gz`. The 2,430 non-aligned triggers come from the same frozen intraday rules and are used only for the daily-context comparison. |
| Controls | 20 matched random decisions per opportunity (59,740 in all; seed 0). Each matches the instrument, year, decision hour, direction and context type, with identical geometry in R. |
| Data | Local SPY/QQQ 1m data, 2016–2024. Reserved sessions excluded. Holdout 2025+ and the sealed sets were not read. |
| Outputs | `results.json`, `opportunities.csv.gz`, `controls.csv.gz` |

**None of these figures are trades or strategy returns.** Rejected opportunities were not treated as executed. First-passage rates and forward moves are path statistics, measured from the executable entry point: the open of the first 1m bar after the trigger close.

Excess means the opportunity's value minus the mean of its matched controls. "q05" is the 5% lower bound of a month-block bootstrap.

## 2. Directional advantage after the signal becomes executable (context-aligned, all statuses)

The direction-adjusted forward move is in ATR_d. "fp1" is the rate at which price reaches +1R before the structural stop (stop counted first on an ambiguous minute).

| Period | Dir | n | fwd +30m excess | fwd +60m excess (q05) | fwd time-exit excess (q05) | fp1: value / control / excess (q05) |
|---|---|---|---|---|---|---|
| 2016–2021 | bull | 238 | +0.002 | −0.011 (−0.034) | +0.003 (−0.040) | 0.172 / 0.138 / +0.035 (−0.003) |
| 2016–2021 | bear | 114 | −0.010 | −0.009 (−0.039) | −0.025 (−0.073) | 0.316 / 0.264 / +0.051 (−0.021) |
| 2022–2024 | bull | 119 | +0.005 | −0.002 (−0.033) | +0.000 (−0.078) | 0.227 / 0.196 / +0.031 (−0.038) |
| 2022–2024 | bear | 86 | +0.004 | +0.016 (−0.047) | −0.007 (−0.083) | 0.302 / 0.252 / +0.050 (−0.060) |
| **2016–2024** | **bull** | 357 | +0.003 | **−0.008** (−0.026) | **+0.002** (−0.037) | 0.190 / 0.157 / **+0.033** (−0.002) |
| **2016–2024** | **bear** | 200 | −0.004 | **+0.002** (−0.030) | **−0.017** (−0.059) | 0.310 / 0.259 / **+0.051** (−0.010) |

- **Frozen rule:** a primary measure must show excess ≥ +0.05 (ATR_d or rate) with q05 > 0 in 2016–2024, and a positive point estimate in both sub-periods.
- **Result:** no measure qualifies in either direction.
- **Forward moves:** the excess is within ±0.02 ATR_d at every horizon, about one hundredth of a daily range. Its sign is inconsistent across periods and directions, so the recovery signal carries no measurable directional information.
- **First passage (fp1):** the small fp1 excess is mostly a volatility effect, not a directional one. Opportunities have larger MFE *and* larger MAE than controls. Among races that resolve before the time exit, target-first shares are:

  | Group | Target first | Control |
  |---|---|---|
  | Aligned bull | 47.2 % | 41.6 % |
  | Aligned bear | 53.9 % | 50.6 % |

  The non-aligned triggers show the same fp excess, together with positive MFE and MAE excess (both q05 > 0).
- **MFE and MAE to the time exit:** both have a median of about 0.19–0.20 ATR_d, for bull and bear alike, against a median structural risk of 0.375 ATR_d. After the signal, price moves about as far against as for, and typically only about half a risk unit either way.
- **By status (2016–2024, descriptive):**

  | Status | n | fwd +60m excess | fwd time-exit excess | fp1 | Control fp1 |
  |---|---|---|---|---|---|
  | Room-failed | 498 | −0.001 | −0.011 | 0.225 | 0.188 |
  | Executable | 46 | −0.020 | +0.047 | 0.348 | 0.264 |

  The executable subset is too small to support any inference and was not used for the decision. The rejected opportunities show no hidden directional advantage.

## 3. Does the daily directional context add advantage?

The incremental effect is the aligned excess minus the non-aligned excess, 2016–2024, bootstrap (q05, q95):

| Dir | fwd +60m | fwd time-exit | fp1 | Verdict |
|---|---|---|---|---|
| bull | −0.001 (−0.020, +0.020) | +0.007 (−0.039, +0.051) | +0.023 (−0.020, +0.068) | not meaningful |
| bear | −0.003 (−0.037, +0.031) | −0.019 (−0.061, +0.021) | +0.017 (−0.050, +0.081) | not meaningful |

Two findings follow:
- The intraday recovery signal alone (non-aligned triggers against their own controls) shows no directional advantage either. Its forward-move excess is within ±0.01 ATR_d in both directions.
- HTC-A's daily context adds nothing to this intraday entry.

HTC-A's own daily-timeframe result is unaffected. This diagnostic only shows that the context does not carry over to the HCR intraday recovery signal.

## 4. Do the nearby significant levels terminate movement?

All figures are context-aligned, 2016–2024. "Crossed" means price traded ≥ 0.10 ATR_d beyond the level before the stop or time exit. The placebo is a level at the same R distance above each control's entry reference.

| Level | Reached | Placebo reached | Crossed given reached | Placebo crossed | Difference (q05) |
|---|---|---|---|---|---|
| T1, nearest level (mostly ORH/ORL) | 56.9 % | 54.4 % | **71.0 %** | 65.5 % | +5.5 pp (+1.3 pp) |
| P, session high | 34.6 % | 32.3 % | 69.4 % | 64.7 % | +4.7 pp (−1.5 pp) |

The "significant" levels do not stop price. Once reached, they are crossed at least as often as arbitrary prices at the same distance. After touching T1, only 13 % of paths go on to hit the stop. The levels are therefore not real barriers. However, the movement that crosses them is also small: median extension beyond the level is 0.18 ATR_d.

## 5. Why target room was insufficient

Room failures, 2016–2024, n = 498. The classes follow the frozen decomposition, which uses no outcomes.

| Class | Definition | Count | fp1 | Control fp1 |
|---|---|---|---|---|
| LATE_CONFIRMATION | Recovery consumed at the decision ≥ half the correction | **302 (61 %)** | 0.189 | 0.149 |
| TARGET_INTERPRETATION | ≥ 1R to the session high, but an intermediate level < 1R | 156 (31 %) | 0.282 | 0.246 |
| RISK_GEOMETRY | Fails only because of the 0.05 ATR_d stop buffer | 40 (8 %) | 0.275 | 0.261 |

Supporting figures (medians):
- At the decision, 55 % of the correction is already retraced.
- The confirming lower high K sits at 49 % of the correction depth.
- The trigger comes 70 minutes after the correction low.
- The stop buffer is 13 % of the risk.
- Room to the session high is 0.72R; room to the blocking level is 0.33R.

How each candidate explanation fares:
- **Late confirmation** is the dominant *geometric* cause. Waiting for a close above the lower high puts the entry near the middle of the correction, so the stop below the low is about as far away as the prior high.
- **Target interpretation** is real but secondary. The blocking levels do not terminate movement (§4). Yet removing them would not help: from these entries only 23 % of paths reach +1R before the stop at all (control 19 %). Even in the TARGET_INTERPRETATION class, only 28 % reach 1R before the stop (control 25 %).
- **Risk geometry** (the stop buffer) is minor.
- **Insufficient subsequent movement** is the underlying cause. After the signal, the typical favourable excursion before the stop is 0.44R (median MFE-before-stop). It is indistinguishable from matched random entries, and adverse excursion is of the same size.

The room requirement did not filter out good opportunities. It exposed the absence of a directional follow-through that any target placement would need.

## 6. Conclusion

| Question | Answer |
|---|---|
| Directional advantage after the recovery signal is executable, including rejected opportunities | **Absent** in bull and in bear, 2016–2021, 2022–2024 and combined. No primary measure meets the frozen rule. |
| Movement, MFE and MAE at practical horizons | Forward excess within ±0.02 ATR_d. Favourable and adverse excursions are symmetric (about 0.2 ATR_d) and match controls. |
| Matched controls | Not exceeded on direction. The small first-passage excess reflects higher volatility at trigger times and appears equally without daily context. |
| Incremental value of the daily context | Not meaningful in either direction. |
| Levels | Crossed about 70 % of the time once reached, as often as placebo levels, so they are not terminal barriers. |
| Cause of insufficient room | Late confirmation geometrically (61 %); fundamentally, insufficient directional follow-through relative to the natural structural stop. |

Under the frozen decision rule, **HCR is closed**. No variant is proposed: an earlier entry, different targets or another stop would not create the directional advantage that is absent after the signal.

HTC-A is unchanged and stays in prospective observation. The independent validation restrictions and the 2025+ holdout are unchanged and were not accessed.
