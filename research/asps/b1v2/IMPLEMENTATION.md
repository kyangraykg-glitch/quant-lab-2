# Revised B1 V2: implementation record (before any historical outcome)

The frozen specification is `spec.json` and `FROZEN_SPEC.md`; their hashes are in `spec.sha256`, committed in `9acc6f8`. The pre-run review is `REVIEW.md`. This file records:
- how the implementation maps to the specification;
- one reading that the specification leaves implicit;
- the verification done before the historical run.

No Setup B outcome, Setup C outcome or new performance number had been computed when this file was written.

## Files

| File | Role |
|---|---|
| `b1v2.py` | Engine. It contains:<ul><li>`prepare`: `reconcile.prepare`, also keeping the 5m bars</li><li>Setup A intents: frozen `model.confirmed`, immediate breakouts only</li><li>Setup B: `recognize_b` (15m) and `decide_b` (5m), pure array functions</li><li>`plan_for`: `capped_plan`, plus the previous-impulse-high room test for B</li><li>`replay`: a copy of frozen `model.replay` that takes external intents</li><li>`frozen_replay_with`: the frozen engine with fixed intents, used for identity checks</li><li>`counterfactual`: diagnostic only</li></ul> |
| `test_b1v2.py` | 41 synthetic tests, listed below |
| `check_setup_a.py` | Setup A reproduction on development data. It reports identity only. |
| `run_b1v2.py` | Historical runner. It contains:<ul><li>preflight guards</li><li>six isolated jobs</li><li>atomic persistence, seals and the hash-chained `ATTEMPTS.jsonl`</li><li>the determinism re-run</li><li>per-trade diagnostics</li></ul> |
| `report_b1v2.py` | Aggregation (`summary.json`) and chart evidence over the sealed job outputs. Written before outcomes. |
| `evidence/setup_a_reproduction.json` | Output of `check_setup_a.py` |
| `IMPLEMENTATION.sha256` | Hashes of the implementation files at this commit |

## Mapping to the specification

- **Setup A.** The frozen `model.confirmed()` rows with `fam == "A"` and `setup_note == "immediate"`, unchanged. All thresholds therefore come from the frozen source (`REVIEW.md` §1). The pre-replay `terminal_signal_block` events for Family A are kept, so the order ledger matches the frozen format.
- **Setup B identification** (`recognize_b`). Implements `spec.json` `setup_B.identification` and `.lifecycle`, clause by clause:
  - the leg extreme comes from `X["frac"][1]`;
  - lookback 26 and window 30;
  - origin is the first argmin;
  - structural advancement uses the latest 15m fractal high confirmed at or before the origin;
  - context is checked at `c0`;
  - completion, 1H invalidation and supersession are applied as specified.
- **Setup B decisions** (`decide_b`). Implements:
  - the P0 5m bar;
  - the running correction extreme;
  - the meaningful-reference selection: latest 5m fractal high, confirmed, inside the correction, below P0, and at least 0.5·ATR15 above the extreme;
  - fresh-crossing triggers;
  - the 0.5·ATR15 extension block;
  - the decision-time HTF context (1H trend, 4H not bearish);
  - the reserved-session and period mask on the 15m bar containing the decision;
  - price invalidation at 5m granularity.

  Blocked crossings are kept in a crossing ledger with their reason.
- **Qualification.** `plan_for` calls `capped.capped_plan` unchanged for both pathways. For Setup B only, it then rejects the decision if the previous impulse high is above the close and less than ρ above the anchor (`"previous impulse high inside planned 1R"`). The frozen rejection reasons take precedence. A B rejection consumes its (T, I) exactly like any frozen qualification rejection.
- **Replay and arbitration.** The frozen `model.replay` code, which `replay_capped` runs with `capped_plan` as its plan, with two changes:
  - intents come from outside and are sorted by the frozen key (time, family priority B > A > C > D, instrument, opportunity);
  - the plan is dispatched per pathway.

  Everything else is frozen code: decision window, last-bar rule, rearm, duplicate window, capacity, arrival, exit.

## Reading made explicit (literal, not a change)

**Masked legs do not supersede.** `spec.json` lists the period clause ("allowed mask true at c0 … skipped, as model.confirmed") under `identification`. A leg whose confirmation bar is reserved or out of period is therefore not an identified opportunity, so it neither trades nor supersedes an earlier leg. This mirrors `model.confirmed`, which skips masked opportunities entirely. The other reading would let a leg confirmed in a reserved session end a live, eligible earlier opportunity. That is not material in practice: the window is 30 bars, about 1.15 sessions, and a reserved session spans 26 bars, so an earlier opportunity rarely survives into one.

## Diagnostic definitions (fixed here, before outcomes; none affects any decision)

**Per-trade fields**
- `gross_R`, `base_R`, `net_R`: R before costs, after 0.02 per share, and after 0.04 per share, per planned ρ.
- `mfe_R` / `mae_R`: the best and worst minute high and low from the entry minute through the exit minute, relative to the fill, in planned R. MFE is capped at the target for target exits.
- `overnight`: the exit is in a later session than the entry. `gap_R`: the overnight gap moves inside the holding (`run_capped.gaps`).
- Entry sacrifice: `sacrifice_usd` = fill − decision close; `sacrifice_vs_anchor_R` = (fill − anchor) / ρ.
- `realized_rr` = (target − fill) / (fill − stop).

**Setup B features** (`b_features`), measured at the decision:
- impulse size in ATR and its 15m bars;
- correction depth in ATR, its retracement fraction, and its 5m and 15m bars;
- healthy vs weakening correction (see below);
- 15m classifier state;
- reference height in ATR, its age in 5m bars, and the candidate count;
- 5m bars from the correction extreme to the trigger;
- entry distance from the extreme, and the entry's position within the extreme-to-P0 range;
- room to P0 in R, and ρ in ATR;
- support at the extreme (four separate fields; see below);
- distance to the 1H swing low;
- 5m EMA stack and close above the 5m EMA20;
- 15m alignment and close above the 15m EMA20;
- trigger candle body, close location and direction.

**Healthy vs weakening correction.** Uses B1's own Family B "weak" predicate (`engine_v2.fam_b`): `al15 != 1` or (`st15 == "weakening"` and `dir15 == 1`). A correction is weakening if any completed 15m bar from i0 + 1 through the decision bar is weak; otherwise it is healthy.

**Support at the extreme.** Four fields:
- Area: B1's Family B area touch, with `area_touch_atr` and the zone at least 0.5·ATR below P0.
- 15m EMA20 within 0.25·ATR.
- Rising 1H trendline within 0.25·ATR.
- Distance to the 1H swing low.

**Never moved:** MFE < 0.25R.

**Minor 5m noise suppressed** (`minor_breaks`): fresh crossings of the latest candidate pivot of any size at a time when no meaningful reference existed. These are the decisions the 0.5·ATR rule removed, counted per opportunity within its lifecycle.

**Counterfactual**, for opportunities that never filled. Applies to their first rejected, cancelled or blocked decision:
- frozen plan arithmetic (stop, ρ, target) with no qualification;
- fill at the arrival open + 0.02 regardless of the cap;
- frozen exit.

It is reported only as "missed winners / rejected opportunities". It is a hypothetical with no execution claim.

## Verification before the historical run

| Check | Result |
|---|---|
| `test_b1v2.py` (41 tests) | All pass. Coverage:<ul><li>an independent brute-force oracle reproduces every Setup B crossing (opportunity, time, T, I, block reason) in 12 random worlds;</li><li>prefix invariance (causality): for 6 random worlds × about 30 cutoffs, decisions up to each cutoff are identical when later data are removed;</li><li>hand-built lifecycle scenarios: reference and trigger, meaningful threshold, fresh crossing, extension, 1H invalidation timing, 1H-swing and origin price invalidation, HTF context, reserved sessions, expiry, structural advancement;</li><li>the B plan room rule and its reason precedence;</li><li>replay identity against the frozen capped engine on synthetic mixed A/B intents in both books (8 cases);</li><li>arbitration: B first at equal times, shared duplicate window, B rejection consumes the arm;</li><li>attempts chain and seal tamper detection;</li><li>counterfactual arithmetic.</li></ul> |
| `check_setup_a.py` (development data, identity only) | Pass on all four points:<ul><li>`prepare` is identical to `reconcile.prepare` for SPY and QQQ: context, zones, fractals, trendlines, 5m EMAs, minutes, opportunities, mask and reserved list.</li><li>Frozen `replay_capped` reproduces the saved capped evidence byte for byte (setup 387 and portfolio 338 trades; trades and orders ledgers).</li><li>Setup A through `b1v2.replay` is byte-identical to the frozen engine in both books.</li><li>Against the saved capped book's immediate rows: all 146 / 136 matched rows are identical, and the 10 differences per book are all cross-family interactions in the saved run. The breakdown follows this table.</li></ul> |
| Real-data decision smoke check (no replay, no outcomes) | All structural invariants hold:<ul><li>the P0 5m bar is exact for every opportunity;</li><li>I < T < P0;</li><li>features are finite;</li><li>no decision falls in a reserved session.</li></ul> |
| Regression | `execution_foundation` 11 passed; `capped_entry` 3 passed; the cross-package set 64 passed; SSS suite 159 passed; `revised_breakout` 133 passed. `verify_frozen.py`: every manifest mismatch=0. Its isolation line reports the new directories by design (`sss_v1/README.md`). `git diff 9acc6f8^` outside `b1v2/` is empty. |

The 10 differences per book in the Setup A reproduction break down as follows:

| Book | Difference | Cause in the saved run |
|---|---|---|
| Setup | 7 A-only extra fills | A Family B submission in the same 15-minute window |
| Setup | 3 saved-only fills | Later decisions of those same opportunities, made after the earlier one was blocked |
| Portfolio | 6 A-only extra fills | A Family B submission in the same 15-minute window |
| Portfolio | 4 A-only extra fills | A Family B position held the capacity |

**Unattributed differences: 0.**
