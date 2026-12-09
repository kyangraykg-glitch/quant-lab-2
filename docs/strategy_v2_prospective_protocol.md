# Strategy V2_6 prospective validation protocol (frozen 2026-12-09, before any new outcome is observed)

**What is evaluated:** the frozen V2_6 (`results/strategy_v2_rules.sha256`), long cells A (breakout) and B (continuation), both grades, SPY and QQQ. It is evaluated with no rule change. The logger is `scripts/strategy_v2_prospective.py`. It calls the frozen `strategy/engine_v2.py` (same `context`, `opportunities`, `run`) and contains no trading logic of its own.

## Data

- Source: Alpaca SIP 1-minute bars with the owner's existing free keys (env `ALPACA_API_KEY` and `ALPACA_API_SECRET`), adjustment `split`.
- Fetched only from **2026-12-07** onward, the first session after the locked legacy window ends on 2026-12-04. The logger refuses any earlier start, so no 2025–2026 holdout data is read.
- Only completed sessions are used, fetched after the close.

## Warm-up and start-up state (a declared deviation from the historical runs)

- The series starts fresh on 2026-12-07, as the historical series did on 2016-01-04.
- The first **20 sessions are warm-up**. Their signals are logged but marked `warmup` and are not evaluated. In this period the EMAs, the 1h EMA alignment, swings and areas build up.
- **The Lab 5 EMA classifier stays "unavailable" for its first 250 sessions**, as it did through 2016. During that time:
  - B's alternative momentum-loss condition ("weakening") cannot fire, so only the loss of alignment can;
  - B grade A cannot occur.
  The raw 5/9/20 alignment rules are unaffected. This is the same code path the historical runs used in 2016.

## Records (append-only)

- `results/prospective/v2_events.jsonl`: one line per event.
  - `signal_open`: an entry was decided and its holding period is not yet complete.
  - `signal_closed`: the final outcome.
  - `signal_changed`: a recomputation disagreed with an earlier record. This is an operational failure; it is kept, not overwritten.
  - Each line carries `recorded_utc` and `record_delay_hours` (from the decision time). Signals first recorded more than 24 hours after their decision are flagged `late_record`. They stay in the sample, because decisions are deterministic from completed bars, but they are reported separately.
- `results/prospective/v2_runs.jsonl`: every run, with the last session covered, missing sessions, low-coverage bars and errors.
- `results/prospective/v2_summary.json`: rebuilt from the event log on every run. It holds the setup level and the portfolio level (1 position per instrument, 2 in total) separately.

## Evaluation

- **Sample:** distinct (non-duplicate) closed trades decided on or after the 21st session.
- **Operational checkpoints at 25 and 50 trades:** check data integrity, missing runs, `signal_changed` events and the manual-versus-engine comparison only. No rule changes.
- **Formal review at 200 trades,** or on 2028-12-31 if that comes first. At about 10 trades a month this is roughly 20 months.
- **Statistics:**
  - net R at 2× cost (2¢ per share per side);
  - week-block studentized bootstrap 95% interval;
  - effective sample size from week clusters (`scripts/strategy_v2.py` metrics).

**Acceptance (all required at the formal review):**
1. 2× net expectancy > 0, with the bootstrap 95% lower bound > 0.
2. Base-cost profit factor ≥ 1.2.
3. 2× net > 0 on both SPY and QQQ.
4. Portfolio-level 2× net > 0.

**Reported, not gating:**
- win rate against the 65–75% goal;
- breakout vs continuation;
- grade A vs acceptable;
- trend vs transition vs range;
- SPY vs QQQ;
- late records.

No group is promoted or dropped on prospective results before the formal review.

## Not covered

- The +1R exit is not the owner's 30% options rule. Options and futures validation are separate, later tasks.
- No orders, paper or live. No brokerage integration.
