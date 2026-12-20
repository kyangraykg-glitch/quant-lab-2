# HTC2: focused continuation cycle (SPY, QQQ)

Approved by the owner on 2026-12-20. The frozen terms are in `htc2_contract.json`, which takes precedence over this summary.
The freeze is `htc2_freeze.sha256`. It is a new file; `htc_freeze.sha256` is unchanged.

## What is compared

Recognition, entry, cancellations, the R1/R2 recheck at the fill and the initial structural stop are HTC v1 V30. They are unchanged from `1c88fd5`.
Only position management differs between the two candidates.

| | A: existing V30 | B: full-position continuation |
|---|---|---|
| Partial exit | 50% limit at H | none |
| Stop before H is traded | structural (L − 0.10 ATR) | structural, raised only to a confirmed 4h higher low (formed after entry) − 0.10 ATR |
| Stop after H is traded | runner: confirmed 4h higher lows only | same rule as before H |
| Target | runner at T2 = H + (H − L) | whole position at T2 |
| Time exits | e+15 without T1; runner e+30 | e+15 if H not traded through; e+30 maximum |

Code: `htc.simulate` (A, unchanged) and `htc.simulate_full` (B, appended).
`open_risk_at` dispatches B trades to `open_risk_full`, which gives the full position times the distance to the current stop.

Five synthetic tests cover B (`test_htc.py`):
- entry identical to A;
- no partial exit, holds through H to T2;
- the stop moves only on a confirmed higher low formed after entry;
- time exits;
- ambiguous bars resolve stop-first, plus gap handling.

## Protocol

1. **Development, 2016–2021.** Evaluate both A and B on every executable SPY/QQQ V30 setup. Report the setup book, the SPY+QQQ portfolio book, a matched control per management, criteria C1–C8 and the tier.
2. **Selection.** Apply the frozen rule in the contract: eligibility needs win ≥ 50% and DD ≤ 15R; among eligible managements, the higher stressed portfolio expectancy wins.
3. **Reference, 2022–2024.** Run the selected management once, unmodified. Classify the result as CONFIRMS, SUPPORTS WEAKLY, CONTRADICTS or INSUFFICIENT.

All three steps run in one execution of `htc2_eval.py`. The script refuses a second run.

## Disclosure and limits

- **A was already seen.** Management A's SPY+QQQ development results appear in `HTC_RESULTS.md`; B has not been run on real data.
- **Development has few trades.** The development portfolio has about 40 trades in six years, so every criterion is measured on a small sample.
- **The reference period is not independent.** 2022–2024 SPY/QQQ were examined in earlier cycles (B1 T), so a reference result is a confirmation on seen years, not independent validation.
- **No sealed data is used.** Sealed and holdout data (TLT, XLE, sector ETFs 2022–2024, GLD, IWM 2022–2024, 2025–2026) are not read.
