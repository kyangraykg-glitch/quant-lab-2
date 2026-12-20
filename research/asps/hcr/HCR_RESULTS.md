# HCR — feasibility outcome and critical review

Status: **CLOSED** — INFEASIBLE in both periods (evaluation not authorised) and no directional advantage in the focused diagnostic (`diagnostic/HCR_DIAGNOSTIC.md`); closed under the owner directive of 2026-12-20. Original classification below unchanged.

## 1. Provenance

| Item | Record |
|---|---|
| Criteria freeze (spec §1–13.6, `hcr_contract.json`) | `83cd822`, before any real-data count |
| Code freeze (`hcr_freeze.sha256`; tests 17/17; context oracle 5,964 sessions / 0 mismatches; prefix invariance 557/557; 0 stop, single-use or causality violations) | `0624b9d` |
| Feasibility run | `hcr_eval.py feasibility` once, from the frozen code. It is outcome-blind: it reads no price after a trigger's decision bar. |
| Data | Local lab5 1m SIP, SPY/QQQ. 2016–2021 from CSV; 2022–2024 from lab5_ref parquet. 125 reserved 2022–2024 sessions excluded (count only). Nothing downloaded; holdout 2025+ not touched. |
| Evidence | `evidence/feasibility/feasibility.json`, `evidence/feasibility/triggers_all.csv.gz` (no outcome columns) |

No rule, threshold or criterion was changed after the counts were seen.

## 2. Frozen feasibility protocol and result

| Period | Requirement (frozen) | Executable | Per year | Classification |
|---|---|---|---|---|
| 2016–2021 | ≥ 150 and ≥ 15 every year | **26** | 4 / 4 / 3 / 4 / 3 / 8 | **INFEASIBLE**: a historical frequency limitation |
| 2022–2024 | ≥ 75 and ≥ 15 every year | **20** | 8 / 7 / 5 | **INFEASIBLE**: no contemporary practical viability |
| 2016–2024 | ≥ 225 (descriptive) | 46 | — | INFEASIBLE |

- **By direction:** bull 16, bear 30.
- **By instrument:** QQQ 27, SPY 19.
- **Conclusion:** both periods fail by a factor of about 6 to 7 in total and in every single year. The shortfall is therefore not a historical artefact. The rules produce about 5–8 setups a year in today's market as well, so historical frequency and contemporary viability give the same answer.
- **Consequences:** the evaluation, matched random controls, no-context comparison, directional test and bull/bear assessments were not run (`evaluation_authorised = false`). No win rate, expectancy, PF or drawdown exists for HCR. The performance objectives (win 65–75 %, conditional ≥ 50 %; ≥ +0.30R stressed; PF ≥ 1.75; DD ≤ 15R; consistency; frequency) were neither met nor missed. They are untested.

## 3. Funnel (2016–2024, outcome-blind)

| Stage | Bull | Bear |
|---|---|---|
| Eligible sessions | 3,648 | 3,648 |
| Daily trend D1 | 2,000 | 997 |
| HTC-A daily context (correction within the trend) | 817 | 470 |
| Session correction ≥ 0.40 ATR_d, all sessions | 2,504 | 2,885 |
| Session correction in context sessions | 593 | 385 |

There were 557 triggers in context sessions. Their qualification results:

| Status | Count |
|---|---|
| room_fail (T1 room < 1.0R) | **498 (89 %)** |
| reach_fail | 13 |
| risk_floor_fail | 0 |
| executable | 46 |

The no-context scan qualified only 230 of 2,987 triggers (7.7 %). Room is again the main reason: room_fail 2,137.

## 4. Owner clarifications, as answered by the feasibility evidence

1. **Distinct structural events, combined effect.** The two conditions are not redundant.
   - The daily context selects 22 % (bull) and 13 % (bear) of sessions.
   - The session correction occurs in 69 % / 79 % (bull / bear) of all sessions and 73 % / 82 % of context sessions. It is neither implied by the daily context nor materially more likely within it.
   - Together they leave 593 + 385 sessions, about 109 a year across both instruments.
   - Neither layer is the binding restriction. Target room is.
2. **Target selection and reachability.** T1 was the nearest causally known level above the planned entry and at or below the session high. T2 was used only when within the time-scaled reach (runner share 59 %). Reach was rarely binding (13 failures).
   - The binding conflict is between the structural stop and the destinations. See §5.
3. **Causal execution.** All checks ran at the trigger close against ref = close + $0.02. No order is cancelled after its fill, and size is fixed from the planned risk. This was verified by the tests and real-data checks; no executed setup is filtered on its fill.
4. **Objectives.** Retained unchanged. Untested (§2).
5. **HTC-A as supporting evidence only; bull and bear independently.** No HCR outcome exists. The bull and bear counts (16 / 30 over nine years) would each have been below the frozen 30-trade minimum for a direction assessment even if the evaluation had been authorised.

## 5. Independent critical review

**Verdict: the design fails on geometry before any question of directional edge can be asked.** The failure is not one of implementation, execution or management.

- **Design (cause).** The entry confirms recovery by a 5m close above the correction's latest 15m lower high K. It places invalidation below the correction low Lc.
  - The confirmation itself uses up much of the correction's depth. At the trigger, the distance from the entry back to Lc (risk, median 0.375 ATR_d) is about as large as what remains up to the session high.
  - For bullish context triggers, the distance from the entry to the session high P is a median of only **0.70R**. Only about 20 % of context triggers have ≥ 1R to P, even before nearer levels (ORH/ORL, PDH/PDL) intervene.
  - Among room failures the nearest level lies a median 0.33R away. That level is usually the opening-range high or low (351 of 498).
  - The correction depth is modest (median 0.61 ATR_d). A recovery inside the same session therefore offers little more than one risk unit before the prior high.
  - This is the same conflicting risk/target geometry that DSC showed, reached by a different route. Clarification 2 asked for it to be avoided, and it could not be avoided within this structure.
- **Implementation (not the cause).** The real-data checks show the daily context matches HTC-A exactly (0 mismatches over 5,964 session checks). Triggers are prefix-invariant (557/557), with 0 stop, single-use or causality violations. Every status in the funnel is explained by the frozen rules.
- **Execution (not the cause).** There is no dollar cost floor in HCR (risk_floor_fail = 0). This contrasts with FBR, where the cost floor drove infeasibility. Fill slippage plays no part in qualification.
- **Management (untested).** No trades were simulated.
- **Directional advantage, and the incremental value of daily context (untested).** Without outcomes, nothing can be concluded about whether HTC-A's daily context improves the intraday recovery. HTC-A's own positive intraday evidence stays what it was: support for the hypothesis, not validation of this entry method.

The underlying hypothesis has not been tested. It is that a session counter-move against the daily correction context resolves in the daily direction. This review deliberately proposes no adjustment. Lowering the room requirement, moving T1 beyond the session high or changing the trigger would each be a new design and a new optimisation cycle, which the owner has excluded. Under the frozen protocol HCR, as specified, is **not a viable strategy**: it is infeasible both historically and contemporarily.

## 6. Unchanged

- HTC-A, frozen and in prospective observation.
- All checksum records. All earlier research.
- The sealed validation sets and the holdout 2025+ (not accessed).
- No live trading. No pull request.
