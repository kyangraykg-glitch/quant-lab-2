# ASPS playbook visual review (no strategy, no backtest)

This review shows, side by side, how price behaves at significant areas (strength ≥ 2) and which features and trigger points line up with that behaviour. It uses SPY, QQQ and IWM 2016–2021 development data. The data allocation in `DATA_ALLOCATION.md` was committed before IWM was downloaded; its checksums are in `IWM_SHA256SUMS`.

## Deliverables

All in `output/`:

| File | Contents |
|---|---|
| `review.pdf` | Summary, summary tables, candidate rules, and 40 numbered charts (Panel A decision view, Panel B what followed) |
| `interactions.csv` | One row per interaction (14,635), every field; `chart_no` links rows to charts |
| `data_dictionary.md` | Column definitions |
| `summary.md` | Concise findings, limitations, candidate (unvalidated) rules |
| `summary_tables.md`, `tables.json` | All tables |
| `charts/` | The 40 chart PNGs |

## Code

- `load.py`: data and context loading, using the existing engine context with reserved sessions masked.
- `detect.py`: causal interaction detection, labels, trigger and excursion measurements.
- `review.py`: tables, the stratified sample (seed 20261210), charts and the PDF.

## Reproduce

Run from `research/asps/source`:

```
PYTHONPATH=.:..:../playbook_review python ../playbook_review/review.py analyse ../dev ../playbook_review/output
PYTHONPATH=.:..:../playbook_review python ../playbook_review/review.py pdf ../playbook_review/output
```

## Scope

There are no entries, stops, targets, R, P&L, threshold optimization or strategy code.
