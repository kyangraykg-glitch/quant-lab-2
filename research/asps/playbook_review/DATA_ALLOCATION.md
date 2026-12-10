# ASPS playbook visual review: data allocation

Committed 2026-12-10, before any new data was downloaded or accessed. This is owner directive "ASPS — Playbook visual review".

| Role | Symbols and period | Status |
|---|---|---|
| Development | SPY, QQQ 2016-01-04 … 2021-12-31 (existing cache) and IWM 2016–2021 (downloaded now: Alpaca SIP, 1-minute, split-adjusted, the same format as the existing cache) | Used in this review |
| Validation, sealed | GLD, TLT, XLE 2016–2024; IWM 2022–2024 | Not downloaded, opened or inspected |
| Final holdout | All symbols 2025–2026 | Untouched |

The SPY/QQQ 2022–2024 reference data (previously examined) is also not used here.

Other rules for this review:
- **Credentials:** the Alpaca key is read from `ALPACA_API_KEY` / `ALPACA_API_SECRET` in the environment. It is never printed, logged or committed.
- **Storage:** downloaded minute files live in the gitignored data cache and are not committed.
- **Replay-reserved sessions:** these are excluded from interaction detection on every symbol, using the existing list and mask. This is the same convention as the engines.
- **No trading logic:** there are no entries, stops, targets, R, P&L, strategy implementation, threshold optimization or backtest. "After" fields are excursions for analysis only.
