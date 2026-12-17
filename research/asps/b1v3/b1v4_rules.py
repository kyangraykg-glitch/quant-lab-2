"""B1 V4 decision-time rules as pure functions (B1_V4_SPEC.md revision 4). No market data is read here and nothing is
simulated: this module only turns decision-time inputs into a plan, and post-target state into a runner decision.

Prices are per share, long only. `zones` rows are the engine's areas: [low edge, high edge, strength, kinds].
Units of the runner arithmetic follow rev.run_portions exactly: portion weights of the original quantity, R = planned
risk per share, cost_R = stressed round-trip cost per share / planned risk, market exits pay `slip` per share.

Flags: Flags.v4() turns every V4 rule on; Flags.a0() turns every V4 rule off and restores the three A0 rules that V4
removes (natural-risk clause, 1R room rule, terminal-free rearm is handled by the caller). With Flags.a0() `plan`
returns exactly capped.capped_plan + rev.targets_for (tested)."""
from dataclasses import dataclass, fields
import math

import numpy as np

EPS = 1e-9
WEIGHTS = {1: (1.0,), 2: (.5, .5), 3: (1 / 3, 1 / 3, 1 / 3)}           # = rev.WEIGHTS
CAP_R = 0.25                                                         # = capped.CAP_R (frozen)
STOP_BUF_ATR = 0.05                                                  # A0 stop buffer
INVALIDATION_ATR = 0.25                                              # A0 I = edge - 0.25 ATR_k
THESIS_ATR = 0.15                                                    # A0 opportunity invalidation close
MERGE_ATR = 0.25                                                     # engine area merge distance


@dataclass(frozen=True)
class Flags:
    controlling_obstacles: bool      # 1H/4H controlling highs join the obstacle set; obstacles merged
    obstacle_targets: bool           # TP1 = min(A0 TP1 price, first obstacle); TP2/TP3 = next merged obstacles
    entry_inside_supply: bool        # obstacle within the merge distance above the worst admissible fill -> no trade
    position_room: bool              # whole-position theoretical reward >= thesis risk, at the worst admissible fill
    limit_geometry: bool             # cap, TP1-above-limit and room evaluated at the capped limit (worst fill)
    protective_stop: bool            # S = min(S0, max(L_k, Z_base) - buf)
    thesis_exit: bool                # acceptance exit (two closes); used by the exit layer
    runner_sizing: bool              # partial runner retention when R3 would close
    one_decision: bool               # plan rejection terminal at the first triggered bar (A0 rearm otherwise)
    natural_clause: bool             # A0: close - stop > ATR required
    room_rule_1r: bool               # A0: no significant area within 1R of the limit
    consolidation_gate: bool         # A0: 15m EMA-classifier gate (applied upstream; carried for the audit)

    @classmethod
    def v4(cls):
        return cls(**{f.name: f.name not in ("natural_clause", "room_rule_1r", "consolidation_gate") for f in fields(cls)})

    @classmethod
    def a0(cls):
        return cls(**{f.name: f.name in ("natural_clause", "room_rule_1r", "consolidation_gate") for f in fields(cls)})


V4_RULES = ("controlling_obstacles", "obstacle_targets", "entry_inside_supply", "position_room", "limit_geometry",
            "protective_stop", "thesis_exit", "runner_sizing", "one_decision")


# ----------------------------------------------------------------------------------------------- risk
def a0_stop(edge, atr_k, atr_q, I=None):
    """S0: the frozen A0 stop, I - 0.05 ATR_q with I = edge - 0.25 ATR_k (the engine's own I when given)."""
    inv = edge - INVALIDATION_ATR * atr_k if I is None else I
    return inv - STOP_BUF_ATR * atr_q


def protective_stop(edge, atr_k, atr_q, low_k, z_base, flags, I=None):
    """Precedence (spec §4.D): (1) never tighter than S0; (2) at the breakout's origin (breakout-bar low);
    (3) never below the broken area's base, unless (1) requires it. Trendline breaks (z_base None): S0.
    Returns (stop, source)."""
    s0 = a0_stop(edge, atr_k, atr_q, I)
    if not flags.protective_stop or z_base is None:
        return s0, "A0"
    buf = STOP_BUF_ATR * atr_q
    origin = max(low_k, z_base) - buf                  # breakout-bar low, bounded by the area base
    if origin >= s0:
        return s0, "A0 (structure not lower)"
    return origin, "area base" if z_base > low_k else "breakout-bar low"


# ----------------------------------------------------------------------------------------------- obstacles
def obstacle_set(zones, anchor, controlling_highs, significant, atr, flags):
    """Merged [lo, hi] obstacles above the anchor, ascending. Significant areas whose high edge is above the anchor,
    plus controlling 1H/4H highs (point obstacles) when enabled. Merge when the gap is < 0.25 ATR."""
    obs = [(float(lo), float(hi)) for lo, hi, st, *_ in np.asarray(zones, float).reshape(-1, 4)
           if st >= significant and hi > anchor]
    if flags.controlling_obstacles:
        obs += [(float(h), float(h)) for h in controlling_highs if h is not None and np.isfinite(h) and h > anchor]
    obs.sort()
    merged = []
    for lo, hi in obs:
        if merged and lo - merged[-1][1] < MERGE_ATR * atr:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


# ----------------------------------------------------------------------------------------------- geometry
def geometry(entry, tps, edge, atr_k, stop, contract):
    """Per share at entry price `entry` (spec §3.4, correction 4). Planned quantities, gross and stressed-net:
    W_theoretical: whole-position reward if every target fills (an upper bound, never an expectation);
    thesis_risk: loss if the thesis exit executes at its trigger level (not a bound: the next open or a gap can be worse);
    max_protective_risk: loss if the protective stop executes at its price (not a bound through gaps).
    Expected reward is not a decision-time quantity: it is only measured, from realized trades, in the evaluation."""
    cs, slip = contract.stress_round_trip_per_share, contract.market_exit_slippage_per_share
    w = WEIGHTS[len(tps)]
    Wg = sum(wi * (tp - entry) for wi, tp in zip(w, tps))
    x_th = edge - THESIS_ATR * atr_k
    return {"W_theoretical_gross": Wg, "W_theoretical_net": Wg - cs,
            "thesis_risk_gross": entry - x_th, "thesis_risk_net": entry - x_th + slip + cs,
            "max_protective_risk_gross": entry - stop, "max_protective_risk_net": entry - stop + slip + cs}


def plan(R, zones, close, atr_q, edge, atr_k, low_k, z_base, controlling_highs, contract, flags, I=None):
    """Decision-bar plan. Returns (plan, None) or (None, reason). With Flags.a0() identical to
    capped.capped_plan(R, zones, close, atr_q, I, contract) plus rev.targets_for(..., 3), I = edge - 0.25 ATR_k
    (pass the engine's I to keep the floating-point value identical)."""
    sig = R["areas"]["significant_strength"]
    anchor = close + contract.entry_limit_tolerance_per_share
    s0 = a0_stop(edge, atr_k, atr_q, I)
    stop, src = protective_stop(edge, atr_k, atr_q, low_k, z_base, flags, I)
    floor = max(R["risk"]["stop_floor_atr"] * atr_q, R["risk"]["stop_floor_usd"])
    cap_atr = R["risk"]["stop_cap_atr"]["swing"] * atr_q
    if flags.natural_clause and (close - stop <= atr_q or close - stop < floor):
        return None, "decision risk at or under natural minimum"
    if not flags.natural_clause and close - stop < floor:
        return None, "decision risk under stop floor"
    risk = anchor - stop
    if risk > cap_atr:
        return None, "limit risk exceeds swing cap"
    zs = np.asarray(zones, float).reshape(-1, 4)
    if flags.room_rule_1r:
        s = zs[(zs[:, 0] > close) & (zs[:, 2] >= sig)]
        if len(s) and ((s[:, 0] - anchor) < risk).any():
            return None, "significant opposing area inside planned 1R"
    u = anchor - s0                                     # A0's planned risk = A0 reward unit
    limit = close + CAP_R * u                           # frozen cap, never looser in price than A0's (= A0 when S = S0)
    p = {"anchor": close, "anchor_limit": anchor, "stop": stop, "stop_source": src, "s0": s0, "risk": risk,
         "limit": limit, "cap": limit, "target": anchor + u}
    if not flags.obstacle_targets:
        import rev                                      # frozen R3 target construction
        p["tps"] = rev.targets_for(zs, p["target"], sig, 3)
    else:
        obs = obstacle_set(zs, anchor, controlling_highs, sig, atr_q, flags)
        if flags.entry_inside_supply and obs and obs[0][0] < limit + MERGE_ATR * atr_q:
            return None, "entry inside supply"
        first = next((i for i, (lo, _) in enumerate(obs) if lo - 0.01 < anchor + u), None)
        if first is not None:
            tps, nxt = [obs[first][0] - 0.01], first + 1
        else:
            tps, nxt = [anchor + u], next((i for i, (lo, _) in enumerate(obs) if lo > anchor + u), len(obs))
        tps += [obs[i][0] for i in range(nxt, min(nxt + 2, len(obs)))]
        p["tps"] = tps
    p["target"] = p["tps"][0]
    if flags.limit_geometry:
        if p["tps"][0] <= limit + contract.target_trade_through_per_share + EPS:
            return None, "TP1 not above the capped limit"
        if limit - stop > cap_atr:
            return None, "risk at the capped limit exceeds swing cap"
    ga = geometry(anchor, p["tps"], edge, atr_k, stop, contract)
    p.update({f"{k}_at_anchor": v for k, v in ga.items()})
    p.update({f"{k}_at_limit": v for k, v in geometry(limit, p["tps"], edge, atr_k, stop, contract).items()})
    p["u"] = u
    if flags.position_room and ga["W_theoretical_gross"] < u - 1e-9:
        return None, "whole-position structural reward below the A0 reward unit"
    if not any(flags.__getattribute__(f) for f in V4_RULES):   # exact A0 dict shape
        return {k: p[k] for k in ("limit", "stop", "risk", "target", "anchor", "anchor_limit", "cap", "tps")}, None
    return p, None


# ----------------------------------------------------------------------------------------------- thesis exit
def thesis_exit_due(closes, edge, atr_k, i):
    """Acceptance back inside: close[i-1] <= edge - 0.15 ATR_k (a test) and close[i] <= edge (not reclaimed).
    The exit executes at the next minute open after bar i completes."""
    return i >= 1 and closes[i - 1] <= edge - THESIS_ATR * atr_k + EPS and closes[i] <= edge + EPS


# ----------------------------------------------------------------------------------------------- runner
def protected_value(realized, keep_w, close_w, s, minute_low, fill, risk, slip, cost_R):
    """Planned net R of the whole trade if the kept weight exits at stop s and the closed weight exits at the
    TP-minute low (conservative valuation of an exit at the next open). Both exits pay market slippage."""
    return realized + keep_w * (s - slip - fill) / risk + close_w * (minute_low - slip - fill) / risk - cost_R


def runner_keep(realized, rest_w, s, minute_low, fill, risk, slip, cost_R, need):
    """Largest kept weight k in [0, rest_w] with protected_value >= need + EPS (closed weight = rest_w - k).
    Linear in k; never above rest_w (no added exposure)."""
    base = protected_value(realized, 0.0, rest_w, s, minute_low, fill, risk, slip, cost_R)   # close everything
    per_w = (s - minute_low) / risk                                   # < 0: s is below the minute low
    if base < need + EPS:
        return 0.0
    if per_w >= 0:
        return rest_w
    return max(0.0, min(rest_w, (base - need - EPS) / -per_w))


def runner_decision(refs, cur_stop, minute_low, buf, realized, rest_w, fill, risk, slip, cost_R, need, flags):
    """After a target fill. refs = [(tier, price or None)] in hierarchy order (15m, 5m).
    1) R3 unchanged: first reference strictly tighter than the current stop and strictly below the minute low whose
       full-runner protection exceeds `need` -> keep the whole runner at it.
    2) V4 (runner_sizing): otherwise the first reference that is tighter and below price is kept with the largest
       weight whose planned protection exceeds `need`; the rest closes at the next open.
    3) Else close the runner at the next open (R3).
    Returns dict(stop, keep_w, close_w, source). keep_w <= rest_w; stop never below cur_stop."""
    valid = []
    for tier, px in refs:
        if px is None:
            continue
        s = px - buf
        if s > cur_stop + EPS and s < minute_low - EPS:
            valid.append((tier, s))
            if realized + rest_w * (s - slip - fill) / risk - cost_R > need + EPS:          # rev.select_stop test
                return {"stop": s, "keep_w": rest_w, "close_w": 0.0, "source": tier}
    if flags.runner_sizing and valid:
        tier, s = valid[0]
        k = runner_keep(realized, rest_w, s, minute_low, fill, risk, slip, cost_R, need)
        if k > EPS:
            return {"stop": s, "keep_w": k, "close_w": rest_w - k, "source": f"{tier} sized"}
    return {"stop": None, "keep_w": 0.0, "close_w": rest_w, "source": "closed"}


def scale_portions(weights, keep_w):
    """Kept weight spread over the remaining targets in their original proportions (allocation preserved)."""
    tot = sum(weights)
    return [w * keep_w / tot for w in weights] if tot > 0 else list(weights)


def shares(weight, q0):
    """Integer shares for a kept weight: rounded down (never more exposure than planned)."""
    return int(math.floor(weight * q0 + EPS))
