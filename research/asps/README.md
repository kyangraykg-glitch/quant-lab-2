# ASPS complete repository handoff

Start with PROJECT_STATUS.md, INTEGRATION.md and REPRODUCE.md. FILE_INVENTORY.tsv lists every member, including the inventory and detached checksum index. SHA256SUMS covers every payload, including the inventory, apart from itself.

| Record | Canonical location | Verified contents |
|---|---|---|
| Trades | execution_foundation/release_evidence/corrected_execution_foundation_portfolio_trades.csv.gz | 201 trades, −21.286623343577R stressed |
| Orders | execution_foundation/release_evidence/corrected_execution_foundation_portfolio_orders.csv.gz | 3,607 lifecycle rows including 405 submissions, 201 fills and 204 cancellations |
| Rejections | execution_foundation/release_evidence/corrected_execution_foundation_portfolio_qualification_rejections.csv.gz | 820 original pre-submission rejection rows, with opportunity IDs, reasons and timestamps |
| Benchmark metrics | execution_foundation/release_evidence/results.json | Full precision metrics, setup and portfolio results |
| Latest development | adaptive_cycle/evidence/results.json | All six completed configurations, gate decisions and observations |
| Governing architecture | reports/adaptive_strategy_implementation_spec.md | Current specification |

The rejection extract preserves all original columns and row order. Trade and order rows match on instrument, opportunity and decision timestamp, with exact execution timestamps, fill, limit, stop, target and planned risk.

The workspace contains the original cancellation records and documented development diagnostics. A separate canceled-trade replay could not be identified here. Any replay reported from Claude Code or another environment is external and unverified in this handoff. No replay source, counterfactual fills or results were inferred.

Included are original source, prior candidate inputs, test logs, canonical evidence and the development input manifest. The recipient supplies the 12 existing development minute files. The split archives omit raw historical bars, PDF reports and charts, duplicate payloads, environments, caches and Git history. The ZIP contains no restricted holdout, sealed keys, credentials, raw reference data or reference trade exports. Original reports retain previously documented aggregate findings. No new trading simulations or strategy changes were performed.
