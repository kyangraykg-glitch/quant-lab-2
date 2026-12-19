# Research-exposure audit of the sealed instruments

**Date:** 2026-12-19.

**Method:**
- Searched the whole repository (code, configs, results, ledgers and reports) for each instrument, excluding the sealed `results/lab5_chartreview/`.
- Read the Lab 2 and Lab 4 configurations, `results/test_ledger.json`, `results/lab5_ledger.json`, `results/lab4_coverage.csv` and `docs/lab4_findings.md`.
- Checked every preregistration that names the sealed instruments.

| Instrument and period | Finding | Evidence | Classification |
|---|---|---|---|
| **GLD 2016–2024** | **Exposed.** Downloaded and evaluated as a primary Lab 4 symbol. Most of Lab 4's C-long excess came from GLD: without it, −0.06R (15m) and +0.01R (5m). | `config/lab4.yaml` (`symbols_new`), `results/lab4_coverage.csv` (2,264 sessions), `results/lab5_ledger.json` (lab4 symbols), `docs/RESEARCH_FINDINGS_AUDIT.md` | **Reclassified: previously examined.** Not independent validation. Access stays restricted. |
| **IWM 2022–2024** | **Exposed.** Lab 4's TRAIN period 2016–2024 included the "old four" as descriptive secondary lines. Lab 2's single test run (Setup A, 2020-12-05 to 2026-12-04) included IWM. | `config/lab4.yaml` (`symbols_old`), `docs/lab4_findings.md` (secondary lines), `results/test_ledger.json` | **Reclassified: previously examined.** Exposure was descriptive or single-setup, but it is still exposure. Access stays restricted. |
| **TLT 2016–2024** | No exposure found. Named only in preregistrations (H1 confirmation, which never ran: "no confirmation data was downloaded") and in exclusion lists. | `h1_range_fade/REPORT.md` | **Sealed validation, clean.** |
| **XLE 2016–2024** | Same as TLT. | same | **Sealed validation, clean.** |

**Limits of the audit:**
- Covers this repository only. The earlier repository's Lab 1 used SPY/QQQ only, as recorded in the ledger.
- Absence from the record is not proof of absence. The owner's own discretionary chart viewing, for example, is not recorded.

**Effect:** the clean independent validation set is now **TLT and XLE 2016–2024**, plus the **untouched 2022–2024 of the seven new sector ETFs** (and of the large caps, if approved). The 2025–2026 holdout stays locked.
