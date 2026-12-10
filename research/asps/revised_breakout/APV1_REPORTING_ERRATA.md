# APv1 Reporting Errata (authorization §4)

**Applies to:** `research/asps/adaptive_playbook_v1/REPORT.md` and the run ledgers at commit `6e8712a`.

The original report and ledgers are **preserved unchanged**. `verify_frozen.py` confirms that every frozen APv1 file
matches its recorded sha256.

**Sources:**
- the pre-implementation contract audit, `research/asps/pre_implementation_contract_audit/AUDIT.md` (§1.1, 1.2, 1.9,
  1.10 and 1.11);
- its ledger quantification, `ledger_checks.log`, recomputed from the committed ledgers.

No figure here comes from a new run.

## 1. Corrections to reported figures (portfolio book, 431 trades)

| Item | As reported / labelled | Corrected | Class |
|---|---|---|---|
| Exits labelled "deterioration: failed expansion" | 288 | **191** genuine failed-expansion exits. **97** were deadline exits mislabelled because no signal preceded the horizon end: 95 had no deterioration signal at all, and 2 had a signal at or after the end | Reporting only |
| Deterioration exits (failed expansion + protected break) | 342 (288 + 54) | **245** (191 + 54) | Reporting only |
| Deterioration-exit rate | "79%" (342/431, REPORT.md §4) | **56.8%** (245/431) | Reporting only |
| Deadline exits ("liquidation" / "horizon") | 0 in the ledger | **97**: 95 intraday liquidation at a mean of +0.168R; 2 swing horizon at +0.418R | Reporting only |
| Deterioration exits with MFE ≥ 0.5R | "142 of the 342" (REPORT.md §4) | **99** of 245. This is subject to the excursion defect below, which overstates MFE | Reporting only (and an upper bound) |
| Trades whose MFE/MAE include movement after the exit | — | **345** of 431 exits occurred at a minute open, and that whole minute's range was counted. The 65 intrabar stop exits also counted the exit minute's high | Reporting only |
| Planned versus actual risk | R = (exit − fill)/ρ, presented as "R" | **42.7%** of fills carried actual risk above ρ (max **1.233ρ**). The minimum stop-exit result was **−1.525R** in planned units. Fill-based RR: min 1.000, median 1.619; planned median 1.562 | Measurement and disclosure (P&L in dollars unaffected; R units understate per-trade risk) |
| Breakout decision timeframe | all 253 B fills labelled `5m`, and counted in the "5m trigger" column of the REPORT.md §4 trigger-timeframe table | **92** of 253 were decided at a 15m close. The B entry-strength score observation read the 5m bar instead of the completed 15m bar | Reporting **and decision** (through the score) |

**Corrected exit table, portfolio** (from `ledger_checks.log`):

| Corrected exit | n | Mean net R |
|---|---|---|
| Failed expansion | 191 | −0.025 |
| Protected break | 54 | −0.315 |
| Liquidation (intraday deadline) | 95 | +0.168 |
| Horizon (swing deadline) | 2 | +0.418 |
| Stop | 65 | −1.016 |
| Stop gap | 3 | −1.337 |
| Target | 21 | +1.545 |

**Setup book (550 trades)**, for completeness:
- 380 labelled failed expansion, of which 126 were deadline exits;
- 315 genuine deterioration exits (57.3%), 131 of them with MFE ≥ 0.5R;
- 444 exits at an open;
- 44.7% of fills carried risk above ρ.

## 2. Which statements in REPORT.md are affected

- **The exit-reason table and the §4 management bullets.** They overstate deterioration exits by 97, and they omit
  deadline exits entirely.
- **§5 Q11, the "deterioration exits cut winners" reading.** It relied on the mislabelled count and on MFE that included
  post-exit movement. The direction of the conclusion is unverified once both defects are removed.
- **Any MFE/MAE statistic.** All are overstated by an unquantified amount; quantifying it would need minute data, and
  no run is authorized.
- **Any "R" statistic.** These are in planned-risk units. Per-position actual risk was larger for 42.7% of fills.
- **The §4 trigger-timeframe table and the §5 reading of it ("5m trigger … performed worse … more false signals
  from earlier triggering").** Its "5m" column contains the 92 B fills that were decided at a 15m close.

**Unaffected:**
- fill and exit prices and times;
- dollar P&L;
- the headline net expectancy of −0.099R stressed, in planned units, and the fail verdict against the frozen criteria.
  The labels and excursions do not change fills or exits. The only decision-affecting item (the B score bar) does not
  change any recorded fill after the fact.

## 3. Reporting-only versus decision/P&L defects

| Defect | Reporting only | Decision / P&L |
|---|---|---|
| Deadline exits labelled as deterioration (audit 1.1) | ✔ | — |
| MFE/MAE include post-exit movement (1.10) | ✔ | — |
| Planned-R units without actual-risk disclosure (1.9) | ✔ (units and disclosure) | — |
| B 15m decisions labelled 5m (1.2) | ✔ | ✔ through the diagnostic score, which was a qualification threshold in APv1 |
| Failed-expansion warning never resets (1.3) | — | ✔ exits |
| Ordinary swings in place of the protected level (1.4) | — | ✔ exits and swing eligibility |
| Breakout-candle stop fallback (1.5) | — | ✔ stops |
| Score thresholds block qualification (1.7) | — | ✔ entries |

## 4. Fixes in the revised implementation (`rb.py`)

| Defect | Fix | Test |
|---|---|---|
| Exit misclassification | Exits are labelled by what executed. The deadline is always `deadline`; a scheduled exit at or after the deadline is labelled `deadline`; deterioration cannot exit, so it is never an exit label (R-LBL) | `test_R_EXIT_deadline_label_intraday`, `test_R_EXIT_deterioration_is_diagnostic_only` |
| Excursions | Minutes from the fill to the exit only, with the stop/target-only exit minute (R-EXC) | `test_R_EXIT_no_post_exit_excursion`, `test_R_EXIT_intrabar_target_excludes_unordered_low` |
| Planned vs actual risk | Planned risk, max permissible entry risk, actual risk, planned and actual RR, net planned-R, net actual-risk R and net exposure R are all recorded (§9) | `test_R_ACC_*` |
| Decision timeframe | B decisions exist only at completed 15m closes with a strict close beyond H[k]. There is no 5m entry authority, and the decision bar is recorded (`q`, `t`) | `test_R_CONF_*` |
