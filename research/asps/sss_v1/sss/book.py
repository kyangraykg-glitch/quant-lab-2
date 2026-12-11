"""Chronological books (spec 4, 5.3, 7). At each completed 15m close: settle active obligations (positions
whose exit is at or before t free capacity), run every instrument's two direction engines (atomic snapshot),
rank actionable plans (earliest time, then higher worst-fill net reward/risk, then stable id), apply lineage
and exposure rules, submit one-minute IOC orders and resolve fills and exits.

book='setup': every actionable plan is submitted (no capacity), so fills are identical across M0/M1/M2.
book='portfolio': one position or pending reservation per instrument, two in total, risk reserved at
submission; run separately per management because capacity frees at different times."""
from __future__ import annotations

import numpy as np

from . import execution as X
from .engine import Engine
from .references import Inventory, Structure15
from .structure import track

MANAGEMENTS = ("M0", "M1", "M2")


def shared_for(M, cfg):
    return {"T1h": track(M.tf["1h"], M.swings["1h"]), "T4h": track(M.tf["4h"], M.swings["4h"]),
            "T15m": track(M.tf["15m"], M.swings["15m"]), "T5m": track(M.tf["5m"], M.swings["5m"]),
            "inv": Inventory(M, cfg), "S15": Structure15(M)}


def _plan_dict(p, log):
    return {"lineage": p.lineage, "pathway": p.pathway, "horizon": p.horizon, "anchor": p.anchor, "stop": p.stop,
            "stop_ref": p.stop_ref, "target": p.target, "target_ref": p.target_ref, "target_kind": p.target_kind,
            "cap": p.cap, "cap_policy": p.cap_policy, "emax": p.emax, "worst_risk_D": p.worst_risk_D,
            "worst_net_rr": p.worst_net_rr, "thesis_invalidation": p.thesis_invalidation,
            "target_area": (log or {}).get("target_area")}


def _refs_ahead(E, j, anchor):
    out = []
    for b in E.dest.barriers(j, "intraday"):
        if gt_(b["lo"], anchor):
            out.append((b["id"], b["lo"]))
    return sorted(out, key=lambda x: (x[1], x[0]))


def gt_(a, b):
    from .types import gt
    return gt(a, b)


def run(markets: dict, cfg: dict, variant: dict, book: str = "portfolio", management: str | None = None,
        shared: dict | None = None, allowed: dict | None = None):
    """allowed (historical evaluation only; None = every session, the unchanged behaviour): instrument ->
    boolean array over session ordinals. An entry decision in a session that is not allowed (reserved
    session, or outside the evaluation period) is not submitted: it is recorded as order state
    `masked_reserved_session` and the engine receives the existing `cancelled` notification (no new rule)."""
    shared = shared or {k: shared_for(M, cfg) for k, M in markets.items()}
    engines = {(k, d): Engine(M, cfg, d, variant, shared[k]) for k, M in markets.items() for d in (1, -1)}
    views = {(k, d): X.minute_view(M, d) for k, M in markets.items() for d in (1, -1)}
    times = sorted({(int(t), k) for k, M in markets.items() for t in M.tf["15m"].end})
    jidx = {k: {int(t): j for j, t in enumerate(M.tf["15m"].end)} for k, M in markets.items()}
    if book == "portfolio" and management is None:
        management = (cfg.get("primary_variant") or {}).get("management") or "M0"
    mgmts = MANAGEMENTS if book == "setup" else (management,)
    active = {}                       # instrument -> exit ns (portfolio)
    open_setup = {}                   # (instrument, d) -> [(exit ns, (horizon, S, T))] (setup book)
    decisions, orders, trades = [], [], []
    seq = 0
    for t, k in times:
        j = jidx[k][t]
        cands = []
        for d in (1, -1):
            E = engines[(k, d)]
            for dec, extra in E.step(j):
                row = {"instrument": k, "d": d, "j": j, "t": t, "lineage": dec.lineage, "pathway": dec.pathway,
                       "action": dec.action, "branch": dec.branch, "reason": dec.reason, **{
                           kk: (str(v) if kk in ("plan_log", "alternatives", "warning", "warning_history") else v)
                           for kk, v in extra.items()}}
                if dec.plan is not None:
                    row.update({f"plan_{kk}": v for kk, v in _plan_dict(dec.plan, extra.get("plan_log")).items()
                                if kk != "target_area"})
                decisions.append(row)
                if dec.action == "enter":
                    cands.append((dec, extra, E, row))
        if not cands:
            continue
        cands.sort(key=lambda c: (-c[0].plan.worst_net_rr, c[0].lineage))
        taken_inst = set()
        if book == "portfolio":
            active = {s: x for s, x in active.items() if x is None or x > t}
        for dec, extra, E, row in cands:
            p = dec.plan
            seq += 1
            o = {"order": seq, "instrument": k, "d": dec.d, "t": t, "j": j, "lineage": dec.lineage,
                 "pathway": p.pathway, "horizon": p.horizon, "cap": p.cap, "stop": p.stop, "target": p.target,
                 "fingerprint": str(p.fingerprint), "alternatives_same_bar": len(cands) - 1}
            if allowed is not None and not bool(allowed[k][int(E.b15.session[j])]):
                o["state"] = "masked_reserved_session"
                E.notify(dec.lineage, "cancelled", p)
                row["outcome"] = o["state"]
                orders.append(o)
                continue
            if k in taken_inst:
                o["state"] = "not_selected_one_order_per_instrument"
                E.notify(dec.lineage, "not_selected", p)
                row["outcome"] = o["state"]
                orders.append(o)
                continue
            if book == "portfolio" and (k in active or len(active) >= cfg["portfolio"]["total"]):
                o["state"] = "capacity_blocked"
                E.notify(dec.lineage, "capacity_blocked", p)
                row["outcome"] = o["state"]
                orders.append(o)
                continue
            if book == "setup":
                eq = [x for x in open_setup.get((k, dec.d), []) if x[0] > t and x[1] == p.fingerprint[1:4]]
                if eq:
                    o["state"] = "equivalent_open_position"
                    E.notify(dec.lineage, "duplicate_blocked", p)
                    row["outcome"] = o["state"]
                    orders.append(o)
                    continue
            taken_inst.add(k)
            mv = views[(k, dec.d)]
            due = t + cfg["execution"]["entry_latency_minutes"] * X.MIN
            e, raw, why = X.F.arrival(mv, due, int(E.b15.session[j]), p.cap, cfg["execution"]["entry_slippage"])
            o.update(due_ns=due, arrival_open_norm=raw)
            if e is None:
                o["state"] = f"cancelled_{why}"
                E.notify(dec.lineage, "cancelled", p)
                row["outcome"] = o["state"]
                orders.append(o)
                continue
            fill = raw + cfg["execution"]["entry_slippage"]
            o.update(state="filled", fill_ns=int(mv["t"][e]), fill_norm=fill)
            E.notify(dec.lineage, "filled", p, j)
            row["outcome"] = "filled"
            orders.append(o)
            pd_ = _plan_dict(p, extra.get("plan_log"))
            refs = _refs_ahead(E, j, p.anchor)
            base = {"instrument": k, "d": dec.d, "lineage": dec.lineage, "pathway": p.pathway, "horizon": p.horizon,
                    "event": extra.get("event"), "decision_t": t, "decision_j": j, "fill_ns": int(mv["t"][e]),
                    "fill_norm": fill, "fill_raw": dec.d * fill, **{f"plan_{kk}": v for kk, v in pd_.items()}}
            exit_t_for_capacity = None
            for mg in mgmts:
                end, why_end = X.deadline_index(markets[k], mv, e, p.horizon, cfg)
                end_t = int(mv["t"][end]) if end is not None else int(mv["t"][-1])
                trig = None
                cand_t = []
                uses_m1 = p.horizon == "swing" or p.pathway == "continuation"
                if mg in ("M1", "M2") and uses_m1:
                    emg = None
                    if p.horizon == "swing" and str(p.stop_ref).endswith("emerging_unassigned"):
                        emg = (p.stop_ref.split("|1h_")[0], next(sw.price for sw in markets[k].swings["1h"]
                                                                if sw.id == p.stop_ref.split("|1h_")[0]))
                    m1 = X.m1_trigger(markets[k], E.T1, dec.d, int(mv["t"][e]), end_t, emg)
                    if m1:
                        cand_t.append((m1[0], m1[1], None))
                if mg == "M2":
                    m2 = X.m2_trigger(E, pd_, refs, int(mv["t"][e]), end_t, fill, cfg)
                    if m2:
                        cand_t.append(m2)
                if cand_t:
                    trig = min(cand_t, key=lambda x: x[0])
                xi, px, reason, det = X.simulate_exit(markets[k], mv, e, fill, pd_, p.horizon, mg, trig, cfg)
                tr = {**base, "management": mg, "exit_reason": reason, "mgmt_detail": str(det) if det else None,
                      "unresolved": xi is None}
                if xi is not None:
                    tr.update(exit_ns=int(mv["t"][xi]), exit_norm=px, exit_raw=dec.d * px,
                              **X.accounting(fill, px, pd_, cfg))
                    seg = mv["close"][e:xi + 1]
                    tr["mfe_close_R"] = float((seg.max() - fill) / pd_["worst_risk_D"])
                    tr["mae_close_R"] = float((fill - seg.min()) / pd_["worst_risk_D"])
                    exit_t_for_capacity = int(mv["t"][xi]) if mg == mgmts[0] else exit_t_for_capacity
                trades.append(tr)
            if book == "portfolio":
                active[k] = exit_t_for_capacity
            else:
                open_setup.setdefault((k, dec.d), []).append(
                    (exit_t_for_capacity if exit_t_for_capacity is not None else 2**62, p.fingerprint[1:4]))
    reach = {f"{k}|{d}": E.reach for (k, d), E in engines.items()}
    events = [e for E in engines.values() for e in E.events]
    lineages = [{"lineage": L.lineage, "instrument": L.instrument, "d": L.d, "family": L.pathway_family,
                 "origin_event": L.origin_event, "origin_j": L.origin_j,
                 "boundary": L.boundary.id if L.boundary else None,
                 "significance": L.boundary.significance if L.boundary else None,
                 "state": L.state, "end_reason": L.end_reason, "aliases": str(L.aliases),
                 "fill_j": L.info.get("fill_j")} for E in engines.values() for L in E.lin.values()]
    return {"decisions": decisions, "orders": orders, "trades": trades, "events": events, "lineages": lineages,
            "reach": reach, "shared": shared}


def engines_for(M, cfg, variant):
    """Stand-alone engines (both directions) for step-by-step tests."""
    sh = shared_for(M, cfg)
    return {d: Engine(M, cfg, d, variant, sh) for d in (1, -1)}, sh


def step_to(E, j_last, j_first=1):
    out = []
    for j in range(j_first, j_last + 1):
        out.extend((j, x) for x in E.step(j))
    return out
