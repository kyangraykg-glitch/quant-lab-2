# SSS v1.1: isolated implementation and synthetic verification

This package implements the *SSS Consolidated Technical Specification v1.1*:
- pinned source 377cbd3;
- branch `claude/sss-v1-implementation`;
- no historical evaluation: `config/sss_v1.json` sets `historical_evaluation_authorized: false`, and `sss/run.py` refuses anything but synthetic runs and has no market-data input.

Earlier strategies, results, benchmarks and execution contracts are untouched. Inherited code is imported read-only through `sss/inherited.py`, never copied or edited.

**Read first:** `SPEC_AUDIT.md` (critical audit), then `UNRESOLVED.md` (decisions required), then `TRACEABILITY.md` (clause → code → test).

## Layout
| Path | Content |
|---|---|
| `config/sss_v1.json` | Frozen configuration. Inherited values are checked against the pinned YAML by `inherited.check()`. |
| `sss/inherited.py` | Resolves inherited values from `lab2.yaml`, `lab5.yaml` and `rules_v2.yaml`, records sha256 of every reused file, lists the deliberate changes. |
| `sss/types.py` | Tick-exact predicates and the typed objects. |
| `sss/perception.py` | RTH bars, ATR, S2 and fractal swings, EMA knownness, PD/PW levels, `gap_before`. |
| `sss/structure.py` | Directional protected structure per timeframe (invalidation → break → replacement). |
| `sss/references.py` | Versioned zones, trendlines, 15m structure, rejection-then-advance evidence. |
| `sss/plan.py` | Stops, destinations (primary / intermediate / projection), Emax economics. |
| `sss/engine.py` | Recognition, lineage, contextual branches 1–5, structural baseline. |
| `sss/execution.py` | Arrival (inherited `model.arrival`), exits, M0/M1/M2, dual R accounting. |
| `sss/book.py` | Chronological setup book and capacity-aware portfolio book. |
| `sss/synthetic.py`, `sss/scenarios.py` | Synthetic calendar worlds and the named spec-7.1 scenarios. |
| `sss/run.py`, `sss/charts.py` | Synthetic runner (ledgers, comparison, manifest, checksums) and annotated charts. |
| `tests/` | 84 tests: units, reproduction, causality and symmetry, execution, scenarios, predicates, book, runner. |
| `output/` | Generated synthetic evidence, with its own `output/SHA256SUMS`. |
| `verification/` | Test logs, regression logs, frozen-file verification log, environment. |
| `SHA256SUMS` | Config, source, tests and documents. |

## Output contents
| File | Content |
|---|---|
| `output/inherited_manifest.json` | Resolved inherited configuration, deliberate changes, source hashes. |
| `output/comparison.json` | Per scenario (long and mirrored) and per random world: decision-action differences contextual vs baseline, distinct lineages per branch, fills, fill differences, branch reach. |
| `output/action_differences.csv.gz` | Every paired decision whose action differs. |
| `output/scenarios/<name>/<long\|short_mirror>/` | Per variant: `decisions`, `events`, `lineages`, `orders` and `trades` ledgers, plus `reach.json`. Per world: `protection_{15m,1h,4h}` transitions and `zone_lineage`. |
| `output/random/seed_N/` | The same ledgers for five random synthetic worlds. |
| `output/charts/*.png` | Annotated charts: candles, zones, events, contextual decisions with the baseline action where it differs, fills, stops, targets and exits. |

## Reproduction
Requirements: Python 3.12, numpy, pandas, PyYAML, numba, exchange_calendars, matplotlib and pytest (versions in `verification/environment.txt`).

```bash
cd research/asps/sss_v1
python -m pytest -p no:cacheprovider -v tests/                 # 84 passed
python -m sss.run --out output                                 # synthetic ledgers, comparison, charts, SHA256SUMS
sha256sum -c SHA256SUMS                                        # config/source/tests/docs
(cd output && sha256sum -c SHA256SUMS)                         # generated evidence (ledgers are byte-deterministic)

# existing non-historical regression (unchanged packages)
cd ../source
PYTHONPATH=.:..:../execution_foundation:../adaptive_cycle:../capped_entry:../h1_range_fade:../h2_structure_first:../asrm:../continuation_a:../playbook_review:../mpo:../adaptive_playbook_v1 \
  python -m pytest -p no:cacheprovider -q ../root_audit/test_audit.py ../execution_foundation/test_execution.py \
  ../adaptive_cycle/test_cycle.py ../capped_entry/test_capped.py ../h1_range_fade/test_h1.py ../h2_structure_first/test_h2.py \
  ../asrm/test_asrm.py ../continuation_a/test_strategy_a.py ../mpo/test_mpo.py ../adaptive_playbook_v1/test_apv1.py   # 64 passed
cd ../revised_breakout
PYTHONPATH=.:tests:../source:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1 \
  python -m pytest -p no:cacheprovider -q tests                # 133 passed
python verify_frozen.py    # all checksum manifests mismatch=0 (see the note below)
```

`verify_frozen.py` belongs to the revised-breakout package. It also asserts that nothing outside `revised_breakout/` differs from its baselines, so the new `sss_v1/` directory makes that one isolation check report FAIL by design. Every frozen checksum manifest and benchmark check passes (`verification/verify_frozen_pre_commit.log`).

## Results (synthetic only)
- **SSS tests:** 84 passed. **Regression:** 64 passed. **Revised-breakout tests:** 133 passed.
- **Prefix causality and long/short mirror symmetry:** pass for both interpretations.
- **Contextual vs structural baseline (five random worlds):** 83 vs 100 fills; 21 fills only in the contextual book and 38 only in the baseline. Distinct lineages with an action difference: branch 2: 43; branch 4: 71 (opposing EMA) plus 25 (EMA unknown); branch 3: no entry difference. These are decision differences only. No profitability is claimed or computed.

Stop here: independent review of the code and charts comes before any historical authorization.

## Correction pass C1

`CORRECTIONS.md` covers the specification changes, attribution, focused review, open choices, historical-problem classification and critical audit.

- **Configuration:** the flags are in `config/sss_v1.json → corrections`; all false reproduces 99bbdc3.
- **Evidence:** `output_c1/`. The packet is in `output_c1/packet/`.
- **Checksums:** `SHA256SUMS_C1` covers the package after the pass. `SHA256SUMS` and `output/SHA256SUMS` are the untouched 99bbdc3 records.
- **Historical evaluation:** remains unauthorized.

## Final pass C2

See `CORRECTIONS.md` §9. The flags are `window_readiness` and `retest_stop_zone_edge`; both false reproduces C1.

- **Evidence:** `output_c2/`. Regenerate with `python -m sss.run --out output_c2`, `python -m sss.attribution --stage c2 --out output_c2`, `python -m sss.review_metrics --out output_c2` and `python -m sss.packet --stage c2 --out output_c2/packet`.
- **Checksums:** `SHA256SUMS_C2`.

## Historical evaluation preparation (H0)
`hist/PROTOCOL.md` (frozen protocol), `hist/protocol.json`, `hist/SCHEMAS.json` and `hist/FROZEN_H0_SHA256SUMS`, plus the runner `sss/hist_eval.py`, safeguards `sss/hist_data.py` and tests `tests/test_hist.py`. Historical runs are refused while `historical_evaluation_authorized` is false. Synthetic runner evidence is in `output_h0_synthetic/`. The engine changes since C2 (3a21ff9) are performance-only and verified result-identical.
