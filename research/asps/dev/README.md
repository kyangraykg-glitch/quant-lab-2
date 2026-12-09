# quant-lab-2 cached market data: 2016-2021 (development)

These are the existing cached files, unchanged, copied from `data/cache/lab5/` of repository commit 0ad1ee8. They are the data behind the V3_D and V4 runs.

## Format

- **Bars:** `data/cache/lab5/{SPY,QQQ}_sip_split_1m_{year}.csv.gz`, 1-minute OHLCV from Alpaca with the SIP feed. These are gzip-compressed CSV files converted one-to-one from the cached Parquet files; reading them back reproduces the Parquet values exactly.
- **CSV layout:** column `start` holds an ISO-8601 UTC timestamp with microseconds and a +0000 offset (bar start), followed by open, high, low, close and volume as float64 written at full round-trip precision. Rows are in chronological order.
- **Engine input:** the engine reads Parquet files. To run it offline, convert each file back with `pd.read_csv(f, index_col='start')`, parse the index with `pd.to_datetime(..., utc=True)` and save it as `.parquet` under the same name.
- **Adjustment:** split-adjusted only, with no dividend adjustment (config `data.adjustment: split`, decision Q31).
- **Hours:** every hour is included (pre-market and after-hours too).
- **Timestamps:** the index is the bar start, as UTC nanoseconds.
- **Columns:** open, high, low, close, volume.

## Sessions and warm-up

- **Calendar and session hours:** the XNYS calendar in America/New_York time (`config/lab2.yaml` session block).
- **Short and low-coverage bars:** flagged by `lab5/data.build_bars`.
- **Warm-up:** the first development session is 2016-01-04, and no earlier data exists or is used. The engine warms up its indicators inside 2016 (for example, the Lab 5 EMA classifier needs 250 sessions), as it did in the original runs.

## Replay-reserved sessions (owner decision, 2026-12-09)

- **Kept:** the reserved sessions remain in the minute files, so indicators run with full history.
- **Listed:** `replay_reserved_sessions_2016_2021.csv` gives their dates, including the 5-session buffers.
- **Seal ended:** these dates and their prices are now visible, so the manual replay sample is no longer unseen.
- **Engine behaviour:** the engine only skips these sessions when deciding entries. Offline, read this list in place of the sealed manifest; the reserved set is the list in this archive plus the list in the other archive.

## Running offline

1. Copy `data/` and `config/` into a checkout of the repository.
2. Install `requirements.txt`.
3. Make two offline changes, which are not committed:
   - The engine loads every year up to `periods.dev_end` in `config/lab5.yaml` (2024-12-31) and tries to download any missing year. With only this archive installed, set `dev_end` to the last session it contains, or install both archives.
   - The engine finds reserved sessions by reading the sealed manifest at `results/lab5_replay_manifest.json`, which is not included. Offline, replace `reserved` in `scripts/strategy_v2.prepare` with the dates in the list.

**Reproduction:** the reported numbers come from runs with both archives installed. With this archive alone, trades in the last three sessions of 2021 can differ.

## Excluded

- Legacy-holdout data (2025 onward), which is not cached at all.
- The sealed replay manifest and the replay episode files.
- Lab 5 A2 event caches.
- Credentials (the API keys exist only as environment variables).
