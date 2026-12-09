# Pre-registration: 0.25R capped marketable entry and qualification-rejection audit

Registered on 2026-12-09, after the import reconciliation (commit b23ceca) and before any run of this
configuration or any tabulation of the rejection audit. The machine-readable copy is `freeze.json`; `run_capped.py` and `audit.py` record its SHA-256.

Scope: 2016–2021 development data only, with the reserved-session convention unchanged. There is a budget of one new executable
configuration, with no sweeps. Section-6 exclusions apply (zone-as-TP1, overextension or delayed-entry alternatives,
min-risk changes, restored B1 core, multi-candle retest changes, EMA qualification changes, continuation
reconstruction, bearish, reversal or countertrend execution, partial profits, stop advancement, and adaptive overnight changes).

## 1. Control
The control is `corrected_execution_foundation`, the frozen `execution_foundation/model.py` run with `replay(..., corrected=True)`.
Each run first reproduces the following and asserts it:
- 201 portfolio trades;
- −21.286623 R stressed;
- 405 submitted orders, 201 filled and 204 canceled;
- 820 qualification rejections;
- a row-exact match to the release evidence.

## 2. The one configuration: `capped_entry_025R`
Decision time, unchanged from the corrected contract:
- `stop = I − 0.05·ATR`;
- `ρ = (close + 0.02) − stop`;
- `target = (close + 0.02) + ρ`.

Qualification (natural minimum, swing cap, significant opposing area inside 1R) is decided by the frozen
`price_plan` at `close + 0.02`. It does not change.

Only the cancel threshold changes:
- `cap = close + 0.25·ρ` is frozen with the plan, before the arrival minute exists.
- At the 1-minute arrival open: **cancel if `open + 0.02 > cap`** (tolerance 1e-10). Otherwise fill at `open + 0.02`.
- R is always `(exit − fill)/ρ`. Sizing is planned-risk based. The stop, target and ρ are never recomputed, and there is no requalification at the fill.

Implementation: `capped.py` runs the frozen `model.replay` bytecode with only its `price_plan` global replaced by
a wrapper that calls the frozen `price_plan` and then sets `limit = cap`. Everything else is the frozen code:
- arrival and fill;
- exits (EMA, 3-session horizon, stop-first, gap and conservative target fills);
- costs;
- the rearm rule;
- opportunity identity;
- arbitration, the duplicate window and capacity (1 per ETF, 2 in total).

Diagnostics only:
- entry deterioration `(fill − (close+0.02))/ρ`;
- fill risk `(fill − stop)/ρ`;
- target room `(target − fill)/ρ`;
- realized reward/risk `(target − fill)/(fill − stop)`.

## 3. Primary metric and gates (portfolio, stressed 0.04 $/sh round trip)
The primary metric is stressed net expectancy per trade in planned R. Win rate is secondary.

The promotion gates are the prior final bar, frozen here:
- ≥100 trades and ≥25 per ETF;
- positive stressed expectancy on SPY, QQQ and pooled;
- PF ≥ 1.20;
- ≥4 of 6 positive years;
- a lower 95% week-block bootstrap expectancy bound > 0;
- realized DD ≤ 37.82 R;
- marked (RTH close) DD ≤ 39.48 R.

Labels:
- **credible edge**: all gates pass.
- **research-foundation improvement**: a gate fails, but stressed expectancy per trade > control (−0.105903 R) *and* stressed net R > control (−21.2866 R).
- **no improvement**: otherwise.

The result is never called an edge without all gates passing.

Reported for the setup book and the portfolio separately:
- submitted, filled and canceled orders;
- expectancy, net R, PF, average win/loss and win rate;
- realized and marked drawdown and recovery;
- slices by year, instrument and setup;
- raw overnight gap contribution (open − prior close inside each holding, in ρ);
- diagnostics.

Attribution versus control, keyed by instrument|opportunity, as an exact decomposition of Δ stressed net R:
- (a) common trades on the same signal, split into entry price `(fill_ctrl − fill_cap)/ρ` and exit/remainder;
- (b) common opportunities filled on a different signal;
- (c) new fills whose identical control order was canceled ("admitted by the cap");
- (d) other new fills, through path dependence;
- (e) displaced control trades.

## 4. Verification
- Benchmark reproduction.
- Unit tests (`test_capped.py`):
  - the anchors and the qualification are identical to the frozen plan;
  - the cancel threshold includes the $0.02 debit;
  - the frozen module is not mutated.
- Run-time assertions on every trade:
  - no reserved sessions;
  - unique opportunities;
  - exactly 1 minute of latency;
  - fill ≤ cap;
  - stop, ρ and target recomputed from decision inputs;
  - R = (exit − fill)/ρ;
  - target exits at the target;
  - no portfolio overlap per ETF and ≤2 concurrent positions.
- Prefix invariance (`check_prefix_capped.py`, the same truncation as the frozen check).
- The existing regression suites.

## 5. Outcome-blind rejection audit (definitions frozen before tabulation)
Input: the control order ledger, reading only decision columns (instrument, opp, t, state, family, setup note,
jd, T, I, session, trigger close, ATR, reason). R, fills, exits and arrival prices of any row are not read.

Features at the decision bar `jd`:
- `s = I − 0.05A`, `L = C + 0.02`, `ρ = L − s`;
- `nat = (C − s)/A`, `ext = (C − T)/A`;
- `trigger_risk = (T + 0.02 − s)/A`;
- `room = (Z − L)/ρ`, where Z is the lowest significant (strength ≥ 2) zone edge above C (+∞ if there is none);
- `cost = 0.04/ρ`;
- the independently recomputed failures `fail_min`, `fail_cap` and `fail_zone`, which must reproduce the engine reason.

Thresholds are taken from the rule set's own constants (1 ATR natural minimum, 2.5 ATR cap, 1R room, 0.5 ATR
maximum trigger extension) or are round values fixed here, before looking at any feature distribution. The flags are non-exclusive:

| Flag | Definition |
|---|---|
| Poor | `I ≥ T`, or `nat < 0.5`, or `cost ≥ 0.10R`, or (`fail_cap` and `trigger_risk > 2.5`, meaning the structure is too wide even at the trigger level), or ≥2 failed checks |
| Overextended | `fail_cap` and `trigger_risk ≤ 2.5` (the excess risk comes from price extension beyond T) |
| Premature | `ext < 0.10` (the close is barely through the trigger level) |
| Close target | `fail_zone` (a significant opposing zone inside planned 1R) |
| Tight-but-valid stop | `fail_min` and `I < T` and `nat ≥ 0.5` and `C − s ≥ max(0.4A, $0.20)` |

- Primary category: the first true flag in the order Poor > Overextended > Premature > Close target > Tight-but-valid > Unclassified.
- At the opportunity level, the primary category is that of the first rejection row. Opportunities whose rows differ are counted as *mixed*.
- Report:
  - distributions by reason, by flag and by flag combination;
  - setup family and note, instrument, year and time of day;
  - 1H/4H structure and alignment;
  - invalidation depth;
  - cost relative to ρ;
  - overlapping failures;
  - lifecycle (later filled or canceled on another attempt, using states only).
- Qualification rules are not modified and rejected opportunities are not simulated.
