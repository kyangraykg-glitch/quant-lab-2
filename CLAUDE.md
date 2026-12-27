# CLAUDE.md

## External data access: check before running anything
Opening or downloading market data needs the owner's approval for that specific request. Some older scripts **and tests** download data without warning when their cache is missing (for example `tests/test_strategy_v2.py`, through `lab5/data.load_minutes`).

Before running any script or test:
1. **Read it and what it imports, including test fixtures,** for data loaders, API clients, URLs and key use. Good search terms: `load_minutes`, `StockHistoricalDataClient`, `requests`, `fetch`, `ALPACA_`.
2. **If it can reach a data provider, do not run it** without the owner's approval for that data.
3. **Run everything else without the keys:** `env -u ALPACA_API_KEY -u ALPACA_API_SECRET <command>`. Check that no `.env` file supplies them.
4. **Run `git status` afterward.** If data appears, stop, tell the owner and record it in `docs/research_ledger.md`.

Reason: the incident of 2026-12-27 in `docs/research_ledger.md`.

## Standing
Project status and restrictions: `research/asps/PROJECT_STATUS.md`. Paper trading only. Never commit keys or raw market data.
