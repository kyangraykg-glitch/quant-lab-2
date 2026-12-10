# Adaptive Playbook V1: development data re-download and integrity verification (2026-12-10)

Owner approval: re-download only the existing development data, SPY/QQQ/IWM 2016–2021, from Alpaca. No other data was requested or opened. That excludes sealed validation instruments, 2022–2024 reference data, the 2025–2026 holdout and sealed chart-review material.

## Download
- `data_verification/fetch.py` mirrors `lab5.data._request` / `load_minutes`: SIP feed, split adjustment, 1-minute bars, all hours. Each year is requested over `[max(2016-01-04 00:00 ET, Jan 1 ET), Jan 1 next year ET)`. A hard guard refuses any other symbol or year and any bar on or after 2022-01-01 ET.
- Keys come from the environment and are never printed or logged. The SIP history requested is older than 15 minutes, so the request is within the free tier.
- Files are written by `data_verification/write.py` to `research/asps/dev/data/cache/lab5/` (gitignored by `research/asps/.gitignore`). The layout is `start,open,high,low,close,volume`, with the timestamp written `%Y-%m-%d %H:%M:%S.%f%z` and floats written at full round-trip precision. Each file is read back and checked equal to the downloaded frame.
- Row counts and first/last minutes: `data_verification/row_counts.txt`.

## Checksums
- **Recorded checksums (`dev/SHA256SUMS` for SPY/QQQ, `playbook_review/IWM_SHA256SUMS` for IWM): 0 of 18 match.** The records are unchanged and were not overwritten.
- Investigation (`data_verification/ser2.py`): 108 serializations were tried per file, on SPY 2016/2017/2021, QQQ 2017/2021 and IWM 2017/2021. They cover three timestamp formats, zlib levels 1–9, header file-name variants with mtime 0, and GNU `gzip -n` levels 1–9. None reproduces the recorded gzip bytes.
- A gzip member stores a modification time and an optional file name in its header. The compressed stream also depends on the compressor implementation and level. The original gzip parameters were not recorded, so byte identity cannot be reconstructed. The original files are not in this workspace, so a decompressed-content comparison is not possible either.
- New checksums are recorded separately and do not replace the originals: `REDOWNLOAD_GZ_SHA256SUMS` (gzip bytes) and `REDOWNLOAD_CONTENT_SHA256SUMS` (decompressed CSV).

## Content verification against recorded evidence (outcome-independent; no backtest run)
Recorded prices were looked up in the re-downloaded bars (`check.py` → `price_check.log`):

| Evidence | Field | Instruments | Exact matches |
|---|---|---|---|
| Corrected execution foundation orders | arrival_open at arrival_ns | SPY, QQQ | 405/405 |
| Corrected execution foundation orders | trigger_close = close of minute before t | SPY, QQQ | 2,510/2,510 |
| Strategy A setup + portfolio orders | arrival open at t+1m | SPY, QQQ, IWM | 688/688 |
| Strategy A setup trades | trigger close at t−1m | SPY, QQQ, IWM | 303/303 |
| MPO A/B/C setup orders | arrival open at t+1m | SPY, QQQ, IWM | 3,390/3,390 |

The order samples cover all 18 symbol-years.

Whole-history check (`atrcheck.py` → `atr_check.log`): the existing `lab5.data.build_bars` was run with the documented package versions (scratch venv, Python 3.12, `reproduction-constraints.txt`). It rebuilt the 15m ATR(14, Wilder), which runs continuously across all six years. This was compared with the recorded `atr` of all 14,635 playbook-review interactions: SPY 4,729/4,729, QQQ 4,581/4,581, IWM 5,325/5,325 match. The maximum absolute difference is 8.9e−16, which is floating-point rounding.

**Conclusion:** the checksum differences come from compression and serialization metadata. No market data difference was found. Limitation: pre-market and after-hours minutes are not covered by these evidence checks, because the recorded evidence uses regular-session bars.

## Notes for existing tools (not modified)
- With raw data attached, `verify_handoff.py` will report the 12 SPY/QQQ files as checksum mismatches for the reason above. Its expected-file assertion also lists SPY/QQQ only, so the IWM files in the same directory would fail that assertion. Use `--no-market-data` plus this record.
- `PROJECT_STATUS.md` fails its line in the handoff `SHA256SUMS`. This is an expected historical status update: entries were added after the import manifest. The manifest is unchanged.
