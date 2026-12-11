"""SSS decision engine (spec sections 2-4) for one instrument and one direction, in normalized prices.

Step at each completed 15m bar j (time t):
  0. data check (unknown data blocks affected decisions; it is never neutral)
  1. existing lineages: thesis invalidation / ending (failed crossing, protected invalidation, origin breach)
  2. recognition: breakout crossings of significant boundaries, continuation impulse/correction episodes,
     reversal attempts at significant locations
  3. per lineage: contextual state (branch 2 local conflict, branch 3 contested), actionable event,
     branch 4 warning, branch 5 plan/economics -> enter / wait / block / abandon

`interpretation='structural_baseline'` uses the identical recognition, lineage, segmentation, stop, target,
horizon, costs and execution and omits only the contextual waits of branches 2-4 (spec 7.1)."""
from __future__ import annotations

import numpy as np

from . import plan as PL
from .references import Structure15, k1_of, rejection_then_advance, trendline
from .structure import at_time
from .types import Boundary, EntryDecision, Opportunity, ge, gt, le, lt

MIN = 60 * 10**9


class Engine:
    def __init__(self, M, cfg, d, variant, shared):
        self.M, self.cfg, self.d, self.v = M, cfg, d, variant
        self.ctx = variant["interpretation"] == "contextual"
        # correction pass C1 (see CORRECTIONS.md); every flag False reproduces commit 99bbdc3 exactly
        fl = dict(cfg.get("corrections", {}))
        fl.update(variant.get("corrections", {}))
        self.AUTH = bool(fl.get("authorization"))          # C1/C2 unique authorizations; economics vs execution
        self.WEP = bool(fl.get("warning_episodes"))        # C3 warnings tied to their episode / leg
        self.NO_B3 = bool(fl.get("branch3_removed"))       # C4 branch 3 is an observation, not a gate
        self.EMA_NV = bool(fl.get("ema_unknown_no_veto"))  # C5 unknown EMA does not veto
        self.STOP5 = bool(fl.get("stop_5m_fallback"))      # R2 spec 5.1: 15m or 5m supporting extreme
        self.CSPEC = bool(fl.get("proposal_continuation_after_fill_same_impulse"))  # review item (f): NOT adopted
        # final pass C2: every flag False reproduces C1 (commit b24f3b9) exactly
        self.WR = bool(fl.get("window_readiness"))        # C2-1 readiness at the window opening
        self.RSZ = bool(fl.get("retest_stop_zone_edge"))  # C2-2 zone reclaim stop at the adverse edge
        self._cur_j = None
        self._in_window = True
        self._warn_hist = []
        self.T1, self.T4, self.T15 = shared["T1h"], shared["T4h"], shared["T15m"]
        self.inv, self.S15 = shared["inv"], shared["S15"]
        b = M.tf["15m"]
        self.b15 = b
        self.O = d * b.O
        self.C = d * b.C
        self.H = d * b.H if d == 1 else -b.L
        self.L = d * b.L if d == 1 else -b.H
        e = M.ema["15m"]
        self.fast = d * (e["e5"] - e["e9"])
        self.ema_known = e["known"]
        self.sup_px, self.sup_ref = self.S15.sup[d]
        self.res_px, self.res_ref = self.S15.res[d]
        self.dest = PL.Destinations(self)
        self.lin = {}             # lineage id -> Opportunity
        self.consumed_fill_j = []
        self.ep = {"state": None}
        self.rev_active = None
        self.events = []
        self.reach = {"branch2_wait": 0, "branch3_wait": 0, "branch4_wait": 0, "branch4_block": 0,
                      "branch2_resolved_same_bar_entry": 0}
        X = cfg["execution"]
        h0, m0 = map(int, X["decision_window_et"][0].split(":"))
        h1, m1 = map(int, X["decision_window_et"][1].split(":"))
        self.win = (h0 * 60 + m0, h1 * 60 + m1)
        import pandas as pd
        et = pd.DatetimeIndex(b.end, tz="UTC").tz_convert("America/New_York")
        self.tod = (et.hour * 60 + et.minute).to_numpy()

    # ------------------------------------------------------------ helpers
    def t(self, j):
        return int(self.b15.end[j])

    def avail_j(self, ns):
        c = self.__dict__.setdefault("_aj_cache", {})     # memo (performance only): b15.end is static
        v = c.get(ns)
        if v is None:
            v = c[ns] = int(np.searchsorted(self.b15.end, ns, "left"))
        return v

    def protected_refs(self, j, inclusive=True, sides=None):
        """Opposing-side (and optionally own-side) 1H/4H protected references, normalized."""
        t = self.t(j)
        out = []
        for T, tfb in ((self.T1, self.M.tf["1h"]), (self.T4, self.M.tf["4h"])):
            i = at_time(tfb, t if inclusive else t - 1)
            for side in (sides or (-self.d,)):
                p = T.protection(side, i)
                if p is not None:
                    out.append((p["id"], self.d * p["price"]))
        return out

    def prot_own(self, j):
        """Own-direction 1H protection after ingesting every bar completed at t (atomic close)."""
        i = at_time(self.M.tf["1h"], self.t(j))
        return self.T1.protection(self.d, i)

    def emerging_unassigned(self, j):
        """Spec 5.1 emerging swing: the latest completed 1H break was a closing break in direction d, and an
        intact confirmed 1H supporting swing of that transition leg exists, even if it was not yet formally
        assigned protected status (it was confirmed after the break). None otherwise."""
        b1 = self.M.tf["1h"]
        i = at_time(b1, self.t(j))
        if i < 0 or self.T1.last_break[i] != self.d:
            return None
        brk = [tr for tr in self.T1.transitions if tr["kind"] in ("BOS", "CHoCH") and tr["d"] == self.d
               and tr["i"] <= i]
        if not brk:
            return None
        tr = brk[-1]
        b_ext = next((s.ext_idx for s in self.M.swings["1h"] if s.id == tr["broken"]), None)
        if b_ext is None:
            return None
        t = self.t(j)
        C = self.d * b1.C
        cand = [s for s in self.M.swings["1h"] if s.side == -self.d and s.avail_ns <= t and b_ext < s.ext_idx <= i
                and not np.any(C[s.ext_idx + 1:i + 1] < self.d * s.price - 1e-9)]
        if not cand:
            return None
        s = max(cand, key=lambda s: (s.ext_idx, s.id))
        return {"id": s.id, "price": float(s.price), "status": "emerging_unassigned", "ext_ns": int(s.ext_ns)}

    def accepted_boundaries(self):
        """Frozen boundaries accepted by a non-failed lineage of this direction (spec 5.2: an accepted boundary
        is excluded as a destination or inside-wait unless challenged by a later rejection; a rejection back
        through the adverse edge is a failed crossing, which removes it from this set)."""
        return tuple(L.boundary.id for L in self.lin.values()
                     if L.pathway_family == "breakout" and L.boundary is not None and L.info.get("accepted")
                     and L.state in ("active", "consumed") and not L.info.get("failed_after_fill"))

    def ev(self, kind, j, ref="", **detail):
        e = {"id": f"{self.M.instrument}|{self.d}|{kind}|{self.t(j)}|{ref}", "kind": kind, "d": self.d, "j": j,
             "t": self.t(j), "ref_version": ref, **detail}
        self.events.append(e)
        return e["id"]

    def significance(self, lo, hi, j, below=False):
        """Boundary significance at decision j (evidence uses bars before j): inherited strength >= 2, a
        protected reference, or a lone level with prior completed rejection + opposing structural advancement.
        `below`: a support below price (reversal location): evidence evaluated in the opposite normalization."""
        prot = [p for _, p in self.protected_refs(j, inclusive=False, sides=(1, -1))]
        if any(lo - 1e-9 <= p <= hi + 1e-9 for p in prot):
            return "protected"
        return None

    # ------------------------------------------------------------ stops
    def breakout_stop(self, L, j):
        """Latest intact causal supporting 15m swing of the breakout leg; an older swing only if it is the
        actual leg origin (rev-3 approved resolution A-R3-1). Leg origin: the lowest low since the latest
        preknown confirmed swing high at or above the boundary's favorable edge (start of data if none)."""
        i = L.info
        j0, u = i["j0"], i["u0"]
        t0 = self.t(j0)
        peaks = [s for s in self.M.swings["15m"] if s.side == self.d and s.avail_ns < t0
                 and ge(self.d * s.price, u) and s.ext_idx < j0]
        start = (max(peaks, key=lambda s: (s.ext_idx, s.id)).ext_idx + 1) if peaks else 0
        if start > j0:
            return None, None, None
        o_idx = start + int(np.argmin(self.L[start:j0 + 1]))
        origin_px = float(self.L[o_idx])
        t = self.t(j)
        cand = [s for s in self.M.swings["15m"] if s.side == -self.d and s.avail_ns <= t
                and o_idx <= s.ext_idx < j]
        cand.sort(key=lambda s: (s.ext_idx, s.id), reverse=True)
        for rank, s in enumerate(cand):
            p = self.d * s.price
            intact = not np.any(self.C[s.ext_idx + 1:j + 1] < p - 1e-9)
            is_origin = p <= float(self.L[s.ext_idx:j + 1].min()) + 1e-9
            if intact and (rank == 0 or is_origin):
                return p, f"{s.id}|{'latest_intact' if rank == 0 else 'older_leg_origin'}", origin_px
        if self.STOP5:
            r5 = self._stop_5m(o_idx, j)
            if r5 is not None:
                return r5[0], r5[1], origin_px
        return None, None, origin_px

    def _stop_5m(self, o_idx, j):
        """Spec 5.1 'intraday 15m or 5m supporting extreme directly linked to the actionable event': when the
        breakout leg has no confirmed intact 15m supporting swing, the latest intact confirmed 5m supporting
        swing inside the same leg (an older one only if it is the actual leg origin)."""
        b5 = self.M.tf["5m"]
        t, t0 = self.t(j), int(self.b15.start[o_idx])
        C5 = self.d * b5.C
        L5 = self.d * b5.L if self.d == 1 else -b5.H
        k_end = int(np.searchsorted(b5.end, t, "right"))          # 5m bars completed by t
        cand = [s for s in self.M.swings["5m"] if s.side == -self.d and s.avail_ns <= t
                and int(b5.start[s.ext_idx]) >= t0 and s.ext_idx < k_end]
        cand.sort(key=lambda s: (s.ext_idx, s.id), reverse=True)
        for rank, s in enumerate(cand):
            p = self.d * s.price
            intact = not np.any(C5[s.ext_idx + 1:k_end] < p - 1e-9)
            is_origin = p <= float(L5[s.ext_idx:k_end].min()) + 1e-9
            if intact and (rank == 0 or is_origin):
                return p, f"{s.id}|5m_{'latest_intact' if rank == 0 else 'older_leg_origin'}"
        return None

    # ------------------------------------------------------------ main step
    def step(self, j):
        out = []
        if j < 1:
            return out
        t = self.t(j)
        b = self.b15
        self._cur_j = j
        data_ok = bool(b.valid[j] and b.valid[j - 1] and not b.gap_before[j] and np.isfinite(b.A[j]))
        active = [L for L in self.lin.values() if L.state in ("active", "consumed")]
        if not data_ok:
            for L in active:
                if L.state == "active":
                    out.append(self._dec(L, j, "block", "1_required_data", "missing_or_invalid_bar_or_atr"))
            return out
        # 1. thesis invalidation / ending
        for L in active:
            self._update_end(L, j)
        # 2. recognition
        self._recognize_breakouts(j)
        self._continuation(j)
        self._reversal(j)
        # 3. decisions
        in_window = self.win[0] <= self.tod[j] <= self.win[1] and t + MIN < int(self.M.m1["flat_ns"][b.session[j]])
        self._in_window = in_window
        for L in list(self.lin.values()):
            if L.state != "active":
                continue
            self._update_context(L, j)
            evt = self._actionable(L, j)
            if evt is None:
                continue
            if not in_window:
                out.append(self._dec(L, j, "observe", "1_outside_decision_window", evt["event"]))
                if self.AUTH and self.WR and L.info.get("auth") is not None \
                        and L.info["auth"]["status"] in ("open", "deferred"):
                    L.info["auth"]["status"] = "window_pending"
                    L.info["ctx_wait"] = None
                    self.ev("authorization_awaits_window", j, L.info["auth"]["id"], lineage=L.lineage)
                elif self.AUTH:
                    self._close_auth(L, "observed_outside_window")
                continue
            r = self._decide(L, j, evt)
            if r is not None:
                out.append(r)
        for L in list(self.lin.values()):
            if L.info.get("complete_after_step") and L.state == "active":
                L.state, L.end_reason = "ended", "impulse_cycle_complete"
        return out

    # ------------------------------------------------------------ 1. ending
    def _edges(self, L, j):
        bd = L.boundary
        if bd.line is None:
            return bd.lo, bd.hi
        return bd.edges(k1_of(self.M, j))

    def _update_end(self, L, j):
        p = L.pathway_family
        if p == "breakout":
            l, u = self._edges(L, j)
            if lt(self.C[j], l):
                if L.state == "active":
                    L.state, L.end_reason = "failed", "failed_crossing"
                else:
                    L.info["failed_after_fill"] = True
                self.ev("failed_crossing", j, L.boundary.id, lineage=L.lineage)
        elif p == "continuation":
            pr = self.prot_own(j)
            if pr is None:
                if L.state == "active":
                    L.state, L.end_reason = "ended", "protected_invalidation"
                self.ep = {"state": None}
        elif p == "reversal":
            if lt(self.C[j], L.info["rev_ext"]):
                if L.state == "active":
                    L.state, L.end_reason = "ended", "origin_breached"
                if self.rev_active == L.lineage:
                    self.rev_active = None

    # ------------------------------------------------------------ 2. recognition
    def _boundary_sig(self, z_lo, z_hi, strength, j, since_j, below=False):
        sig = self.cfg["zones"]["significant_strength"]
        if strength >= sig:
            return "strength"
        s = self.significance(z_lo, z_hi, j)
        if s:
            return s
        if below:
            ok, _ = rejection_then_advance(self.M, self.S15, -self.d, -z_hi, since_j, j - 1)
        else:
            ok, _ = rejection_then_advance(self.M, self.S15, self.d, z_lo, since_j, j - 1)
        return "rejection_then_advance" if ok else None

    def _open_boundary(self, bnd):
        """An existing non-failed lineage whose frozen boundary is this version, or a version sharing a
        constituent reference (spec 4: reuse the active lineage when the event relates to that boundary)."""
        cs = set(bnd.constituents)
        for L in self.lin.values():
            if L.boundary is None or L.info.get("failed_after_fill") or L.state not in ("active", "consumed"):
                continue
            if L.boundary.id == bnd.id or (L.boundary.kind == bnd.kind == "zone"
                                           and cs & set(L.boundary.constituents)):
                return L
        return None

    def _new_lineage(self, family, j, origin_event, boundary=None, **info):
        lid = f"{self.M.instrument}|{'L' if self.d == 1 else 'S'}|{family}|{origin_event.split('|')[3]}|" \
              f"{boundary.id if boundary is not None else origin_event.split('|')[2]}"
        L = Opportunity(lid, self.M.instrument, self.d, family, origin_event, j, boundary)
        L.pathway_family = family
        L.info.update(info)
        L.info.update(conflict=None, contested=False, reassess=None, orders=[], last_event_j=None)
        self.lin[lid] = L
        return L

    def _recognize_breakouts(self, j):
        C = self.C
        cands = []
        crossed_zone = []
        for z in self.inv.zones(j, "strict"):
            lo, hi = sorted((self.d * z.lo, self.d * z.hi))
            if le(C[j - 1], hi) and gt(C[j], hi):
                cands.append((z.normalized(self.d), self.avail_j(z.first_avail_ns), z.strength))
                crossed_zone.append((lo, hi))
        for rid, p in self.protected_refs(j, inclusive=False):
            if le(C[j - 1], p) and gt(C[j], p) and not any(lo - 1e-9 <= p <= hi + 1e-9 for lo, hi in crossed_zone):
                cands.append((Boundary(rid, "protected", p, p, (rid,), 0.0, "protected"), self._ref_since(rid), 0.0))
        bd, v = trendline(self.M, self.cfg, j, self.d, "strict")
        if bd is not None:
            v0 = bd.edges(k1_of(self.M, j - 1))[0]
            if le(C[j - 1], v0) and gt(C[j], v):
                cands.append((bd, self._ref_since(bd.constituents[-1]), 0.0))
        new = []
        for bnd, since, strength in cands:
            rel = self._open_boundary(bnd)
            if rel is not None:
                if rel.boundary.id != bnd.id:
                    rel.aliases.append({"alias": bnd.id, "j": j, "kind": "related_boundary_version"})
                    self.ev("crossing_related_version_alias", j, bnd.id, lineage=rel.lineage)
                continue
            if bnd.kind == "zone":
                sig = self._boundary_sig(bnd.lo, bnd.hi, strength, j, since)
            else:
                sig = bnd.kind          # protected reference or eligible trendline
            if not sig:
                self.ev("crossing_insignificant", j, bnd.id)
                continue
            bnd = Boundary(bnd.id, bnd.kind, bnd.lo, bnd.hi, bnd.constituents, bnd.strength, sig, bnd.line)
            new.append((self._edges_b(bnd, j)[1], bnd, since))
        if not new:
            return
        # One completed close crossing several significant boundaries is one opportunity (spec 4: atomic
        # snapshot, deduplicate the same opportunity). The lineage freezes the crossed boundary nearest the
        # close (highest favorable edge, then stable id); the others are logged as same-bar aliases.
        new.sort(key=lambda x: (-x[0], x[1].id))
        u0, bnd, since = new[0]
        e = self.ev("crossing", j, bnd.id, significance=bnd.significance)
        L = self._new_lineage("breakout", j, e, bnd, j0=j, u0=u0, since_j=since, cross_high=float(self.H[j]),
                              hw=float(self.H[j]), touch_j=None, accepted=False, last_pathway="breakout")
        for _, other, _ in new[1:]:
            L.aliases.append({"alias": other.id, "j": j, "kind": "same_bar_crossing"})
            self.ev("crossing_same_bar_alias", j, other.id, lineage=L.lineage, significance=other.significance)

    def _ref_since(self, rid):
        for tf in ("1h", "4h"):
            for sw in self.M.swings[tf]:
                if sw.id == rid:
                    return self.avail_j(sw.avail_ns)
        return 0

    def _edges_b(self, bnd, j):
        return (bnd.lo, bnd.hi) if bnd.line is None else bnd.edges(k1_of(self.M, j))

    def _continuation(self, j):
        """Impulse/correction segmentation under intact *established* own-direction 1H protection."""
        C, H, L_ = self.C, self.H, self.L
        pr = self.prot_own(j)
        ep = self.ep
        if pr is None or pr["status"] != "established":
            self.ep = {"state": None}
            return
        res = self.res_ref[j]
        res_px = self.res_px[j]
        exp_swing = res is not None and gt(C[j], res_px) and res.id != ep.get("exp_ref")
        if ep["state"] is None:
            if exp_swing:
                self.ep = {"state": "impulse", "e_j": j, "Ce": C[j], "imp_ext": H[j], "imp_ext_j": j,
                           "origin": self.ev("expansion", j, res.id), "origin_j": j, "exp_ref": res.id,
                           "broke_px": res_px, "first_retreat": None, "lineage": None}
            return
        if ep["state"] == "impulse" and ep.get("lineage") is not None and gt(C[j], ep["imp_ext"]):
            ep["state"] = "correction_recovered"
        if ep["state"] == "impulse":
            if exp_swing or gt(C[j], ep["imp_ext"]):
                if ep.get("lineage") is None:
                    ep.update(e_j=j, Ce=C[j], exp_ref=res.id if exp_swing else ep["exp_ref"],
                              broke_px=res_px if exp_swing else ep["broke_px"])
                    if H[j] > ep["imp_ext"]:
                        ep.update(imp_ext=H[j], imp_ext_j=j)
                    ep["first_retreat"] = None
                    return
            if H[j] > ep["imp_ext"]:
                ep.update(imp_ext=H[j], imp_ext_j=j)
            if ep["first_retreat"] is None and j > ep["e_j"] and lt(C[j], C[j - 1]):
                ep["first_retreat"] = j
            corr = None
            if np.isfinite(self.sup_px[j]) and lt(C[j], self.sup_px[j]):
                corr = "internal_swing_break"
            elif j - 1 > ep["e_j"] and lt(C[j - 1], ep["Ce"]) and lt(C[j], C[j - 1]):
                corr = "two_close_retreat"
            if corr:
                fr = ep["first_retreat"] if ep["first_retreat"] is not None else j
                ep.update(state="correction", corr_ext=float(L_[fr:j + 1].min()), corr_kind=corr,
                          corr_j=j, reclaim_j=None, closed_below_boundary=False)
                e = self.ev("correction", j, ep["origin"], kind2=corr)
                if ep.get("lineage") is None or ep["lineage"] not in self.lin or \
                        self.lin[ep["lineage"]].state != "active":
                    ep["lineage"] = self._attach_continuation(j, ep, e)
            return
        if ep["state"] in ("correction", "correction_recovered"):
            L = self.lin.get(ep["lineage"]) if ep.get("lineage") else None
            evt = None
            if gt(C[j], ep["imp_ext"]):
                evt = ("renewed_expansion", ep["imp_ext"])
            elif res is not None and res.ext_idx > ep["imp_ext_j"] and gt(C[j], res_px):
                evt = ("recovery_internal_swing", res_px)
            else:
                if lt(C[j], ep["broke_px"]):
                    ep["closed_below_boundary"] = True
                if ep["closed_below_boundary"] and ep["reclaim_j"] is None and gt(C[j], ep["broke_px"]):
                    ep["reclaim_j"] = j
                elif ep["reclaim_j"] is not None and gt(C[j], H[ep["reclaim_j"]]):
                    evt = ("recovery_reclaim_followthrough", float(H[ep["reclaim_j"]]))
            if evt is None:
                ep["corr_ext"] = min(ep["corr_ext"], float(L_[j]))
                return
            self.ev(evt[0], j, ep["origin"])
            if L is not None:
                L.info["cont_event"] = {"j": j, "event": evt[0], "ref_px": evt[1], "corr_ext": ep["corr_ext"]}
            if evt[0] == "renewed_expansion":
                if L is not None:
                    L.info["complete_after_step"] = True
                self.ep = {"state": "impulse", "e_j": j, "Ce": C[j], "imp_ext": H[j], "imp_ext_j": j,
                           "origin": self.ev("expansion", j, "renewed"), "origin_j": j, "exp_ref": ep.get("exp_ref"),
                           "broke_px": ep["imp_ext"], "first_retreat": None, "lineage": None}
            else:
                ep["state"] = "impulse"
                ep["first_retreat"] = None

    def _attach_continuation(self, j, ep, corr_event):
        e_j = ep["e_j"]
        # a completed impulse/correction after a consumed lineage forms a new lineage only if the impulse's
        # expansion occurred after the original fill (new favorable structural advancement)
        if any(fj >= self.avail_j(int(ep["origin"].split("|")[3])) for fj in self.consumed_fill_j):
            self.ev("continuation_not_entitled_after_fill", j, ep["origin"])
            return None
        # the impulse leg starts at the latest preknown 15m supporting swing before its first expansion close
        sref = self.sup_ref[ep["origin_j"]]
        leg0 = sref.ext_idx if sref is not None else ep["origin_j"]
        for L in self.lin.values():
            ok_state = ("active",) if self.CSPEC else ("active", "consumed")
            if L.pathway_family == "breakout" and L.state in ok_state \
                    and not L.info.get("failed_after_fill") and leg0 <= L.info["j0"] <= e_j:
                # the correction belongs to the impulse leg containing this breakout's crossing: same
                # opportunity (earliest origin). A consumed lineage stays consumed: no second entitlement.
                if not any(a.get("alias") == ep["origin"] for a in L.aliases):
                    L.aliases.append({"alias": ep["origin"], "pathway": "continuation", "j": j})
                    self.ev("lineage_alias" if L.state == "active" else "continuation_alias_consumed_lineage",
                            j, L.lineage, alias=ep["origin"])
                L.info["cont_ep"] = True
                return L.lineage
        L = self._new_lineage("continuation", j, ep["origin"], None, j0=j, since_j=ep["e_j"],
                              last_pathway="continuation")
        return L.lineage

    def _reversal(self, j):
        if self.rev_active is not None and self.lin[self.rev_active].state == "active":
            L = self.lin[self.rev_active]
            L.info["rev_ext"] = min(L.info["rev_ext"], float(self.L[j]))
            return
        self.rev_active = None
        res = self.res_ref[j]
        if res is None or res.ext_idx + 1 > j - 1:
            return
        Lp = float(self.L[res.ext_idx + 1:j].min())
        if not (lt(self.L[j], Lp) and gt(self.C[j], Lp)):
            return
        lo_r, hi_r = float(self.L[j]), float(self.H[j])
        loc = None
        for z in self.inv.zones(j, "strict"):
            lo, hi = sorted((self.d * z.lo, self.d * z.hi))
            if le(lo, hi_r) and ge(hi, lo_r):
                s = self._boundary_sig(lo, hi, z.strength, j, self.avail_j(z.first_avail_ns), below=True)
                if s:
                    loc = (z.id, s)
                    break
        if loc is None:
            for rid, p in self.protected_refs(j, inclusive=False, sides=(1, -1)):
                if le(lo_r, p) and ge(hi_r, p):
                    loc = (rid, "protected")
                    break
        if loc is None:
            return
        e = self.ev("reversal_attempt", j, loc[0], significance=loc[1])
        pr_opp = self.T1.protection(-self.d, at_time(self.M.tf["1h"], self.t(j)))
        L = self._new_lineage("reversal", j, e, None, j0=j, rev_ext=float(self.L[j]), location=loc,
                              broken=set(), countertrend=pr_opp is not None, last_pathway="reversal", since_j=j)
        self.rev_active = L.lineage

    # ------------------------------------------------------------ 3. contextual state
    def _update_context(self, L, j):
        i = L.info
        i["resolved_now"] = False
        if j <= L.origin_j:
            return
        C = self.C
        cf = i["conflict"]
        if cf is not None:
            cf["resolved_now"] = False
            res = self.res_ref[j]
            internal = res is not None and res.ext_idx > cf["peak_j"]
            if gt(C[j], cf["broken_px"]) or (internal and gt(C[j], self.res_px[j])):
                i["conflict"] = None
                self.ev("conflict_resolved", j, cf["ref"], lineage=L.lineage,
                        how="reclaim" if gt(C[j], cf["broken_px"]) else "opposing_leg_internal_swing")
                i["resolved_now"] = True
                cf = None
        if np.isfinite(self.sup_px[j]) and lt(C[j], self.sup_px[j]):
            if cf is None or lt(self.sup_px[j], cf["broken_px"]):
                peak = L.origin_j + int(np.argmax(self.H[L.origin_j:j + 1]))
                i["conflict"] = {"broken_px": float(self.sup_px[j]), "ref": self.sup_ref[j].id, "j": j,
                                 "peak_j": peak, "resolved_now": False}
                i["resolved_now"] = False
                self.ev("opposing_local_break", j, self.sup_ref[j].id, lineage=L.lineage)
        if L.pathway_family == "breakout":
            l, u = self._edges(L, j)
            if ge(C[j], l) and le(C[j], u):
                if not i["contested"]:
                    self.ev("contested_close_inside", j, L.boundary.id, lineage=L.lineage)
                i["contested"] = True
            elif gt(C[j], u):
                i["contested"] = False

    def _actionable(self, L, j):
        """The actionable pathway event at j for lineage L, or a reassessment of a changed plan."""
        i = L.info
        C, H, Lw = self.C, self.H, self.L
        fam = L.pathway_family
        evt = None
        if fam == "breakout":
            l, u = self._edges(L, j)
            if j == i["j0"]:
                evt = {"event": "initial_crossing", "pathway": "breakout", "ref_px": u}
            else:
                if i["touch_j"] is None and le(Lw[j], u):
                    i["touch_j"] = j
                    self.ev("touch", j, L.boundary.id, lineage=L.lineage)
                if i["touch_j"] is not None and gt(C[j], u):
                    evt = {"event": "retest_reclaim", "pathway": "retest", "ref_px": u,
                           "retest_ext": float(Lw[i["touch_j"]:j + 1].min()), "touch_j": i["touch_j"]}
                    i["touch_j"] = None
                elif not i["accepted"] and gt(C[j], i["cross_high"]):
                    evt = {"event": "acceptance", "pathway": "breakout", "ref_px": i["cross_high"]}
                    i["accepted"] = True
                elif i["accepted"] and gt(C[j], i["hw"]):
                    evt = {"event": "renewed_expansion", "pathway": "breakout", "ref_px": i["hw"]}
                i["hw"] = max(i["hw"], float(H[j]))
            ce = i.get("cont_event")
            if evt is None and ce is not None and ce["j"] == j:
                evt = {"event": ce["event"], "pathway": "continuation", "ref_px": ce["ref_px"],
                       "corr_ext": ce["corr_ext"]}
        elif fam == "continuation":
            ce = i.get("cont_event")
            if ce is not None and ce["j"] == j:
                evt = {"event": ce["event"], "pathway": "continuation", "ref_px": ce["ref_px"],
                       "corr_ext": ce["corr_ext"]}
        elif fam == "reversal":
            res = self.res_ref[j]
            if j > i["j0"] and res is not None and res.id not in i["broken"] and gt(C[j], self.res_px[j]):
                i["broken"].add(res.id)
                evt = {"event": "opposing_swing_break", "pathway": "reversal", "ref_px": float(self.res_px[j]),
                       "rev_ext": float(min(i["rev_ext"], Lw[j]))}
        if evt is not None:
            evt["new_event"] = True
            i["last_evt"] = evt
            i["last_event_j"] = j
            if self.AUTH:
                self._new_auth(L, j, evt, "event")
            return evt
        cw = i.get("ctx_wait")
        if cw is not None and self.WEP and cw["branch"] == "4" and cw.get("leg_support") is not None \
                and lt(C[j], cw["leg_support"]):
            # the warning's approach leg failed: the deferral loses its authority (C3)
            i["ctx_wait"] = None
            self.ev("warning_episode_failed_deferral_void", j, L.lineage, lineage=L.lineage)
            if self.AUTH:
                self._close_auth(L, "deferral_void_episode_failed")
            cw = None
        if cw is not None and self.AUTH and (i.get("auth") is None or i["auth"]["status"] != "deferred"):
            i["ctx_wait"] = None
            cw = None
        if cw is not None and i.get("last_evt") is not None:
            ok = ((cw["branch"] == "2" and i.get("conflict") is None and i.get("resolved_now"))
                  or (cw["branch"] == "3" and not i.get("contested"))
                  or (cw["branch"] == "4" and gt(C[j], cw["ref"])))
            if ok:
                i["ctx_wait"] = None
                e = dict(i["last_evt"])
                e.update(event=f"context_resolved_branch{cw['branch']}", new_event=True)
                if e["pathway"] == "retest":
                    e["retest_ext"] = min(e["retest_ext"], float(Lw[j]))
                if e["pathway"] == "reversal":
                    e["rev_ext"] = float(min(i["rev_ext"], Lw[j]))
                if e["pathway"] == "continuation" and L.pathway_family == "continuation":
                    e["corr_ext"] = min(e["corr_ext"], float(Lw[j]))
                if self.AUTH:
                    e["auth"] = i["auth"]["id"] if i.get("auth") else None
                    if i.get("auth"):
                        i["auth"]["status"] = "open"
                return e
        if self.AUTH:
            return self._renewal(L, j)
        if i.get("reassess") is not None and i.get("last_evt") is not None:
            e = dict(i["last_evt"])
            e.update(event="reassess_changed_plan", new_event=False)
            if e["pathway"] == "retest":
                e["retest_ext"] = min(e["retest_ext"], float(Lw[j]))
            if e["pathway"] == "reversal":
                e["rev_ext"] = float(min(i["rev_ext"], Lw[j]))
            return e
        return None

    # ------------------------------------------------------------ branch 4
    def _warning(self, L, j, r):
        """Compression or exhaustion warning at the exact entry boundary r, recognized before j and unresolved.
        Window: from the lineage's reference availability (`since_j`) to j - 1; no other lookback is imposed.
        Exhaustion: two attempts (high reaches r, close not beyond r) separated by a retreat (a lower close);
        the second has no greater high and closes farther from r. Resolved by a close beyond the first
        attempt's extreme. Compression: bars k-2..k with overlapping ranges, strictly decreasing range and no
        close beyond the running high, whose range contains r; resolved by a close beyond its high or an
        opposing structural break. Returns (kind, reference_extreme, bars) or None; never fires if the decision
        close is already beyond the reference extreme."""
        C, H, Lw = self.C, self.H, self.L
        lo_j = max(1, min(int(L.info.get("since_j", L.origin_j)), L.origin_j))
        sup = self.sup_px
        found = None
        if self.WEP:
            return self._warning_episode(j, r, lo_j)
        att = [k for k in range(lo_j, j) if ge(H[k], r) and le(C[k], r)]
        for a2i in range(len(att) - 1, 0, -1):
            a2 = att[a2i]
            for a1 in reversed(att[:a2i]):
                retreat = any(lt(C[k], C[k - 1]) for k in range(a1 + 1, a2 + 1))
                if retreat and le(H[a2], H[a1]) and (r - C[a2]) > (r - C[a1]) + 1e-9:
                    ext = float(H[a1])
                    if not any(gt(C[k], ext) for k in range(a2 + 1, j)):
                        found = ("exhaustion", ext, (int(a1), int(a2)))
                    break
            if found:
                break
        if found is None:
            for k in range(j - 1, max(lo_j, 2) - 1, -1):
                w = (k - 2, k - 1, k)
                rng = [H[i] - Lw[i] for i in w]
                ov = all(le(Lw[i], H[i - 1]) and ge(H[i], Lw[i - 1]) for i in (k - 1, k))
                dec = rng[1] < rng[0] - 1e-9 and rng[2] < rng[1] - 1e-9
                noadv = le(C[k - 1], H[k - 2]) and le(C[k], max(H[k - 2], H[k - 1]))
                hi_c, lo_c = float(max(H[i] for i in w)), float(min(Lw[i] for i in w))
                if ov and dec and noadv and le(lo_c, r) and ge(hi_c, r):
                    resolved = any(gt(C[i], hi_c) or (np.isfinite(sup[i]) and lt(C[i], sup[i]))
                                   for i in range(k + 1, j))
                    if not resolved:
                        found = ("compression", hi_c, (k - 2, k))
                    break
        if found is None or gt(C[j], found[1]):
            return None
        return found

    def _warning_episode(self, j, r, lo_j):
        """Vectorized form of `_warning_episode_scan` (performance only; identical results, including
        `_warn_hist`). Uses the same tick-exact comparisons (a/TICK vs b/TICK +- EPS) in float64. Setting the
        environment variable SSS_VERIFY_FAST=1 runs both forms and asserts equality."""
        out, hist = _warn_fast(self.C, self.H, self.L, self.sup_px, j, r, lo_j)
        if _VERIFY_FAST:
            ref = self._warning_episode_scan(j, r, lo_j)
            assert _same(ref, out) and self._warn_hist == hist, ("warning_episode mismatch", j, r, lo_j)
        self._warn_hist = hist
        return out

    def _warning_episode_scan(self, j, r, lo_j):
        """C3: the same exhaustion / compression patterns, each tied to its interaction episode and the
        directional leg that approached r. Only the latest episode of each kind carries authority; it loses it
        when resolved (close beyond its extreme), failed (close below the approach leg's supporting 15m swing,
        i.e. the leg that produced the attempts no longer exists) or superseded by a later episode. Inactive
        episodes stay as historical context in `_warn_hist`. No numerical lookback is used."""
        C, H, Lw, sup = self.C, self.H, self.L, self.sup_px
        hist, found = [], None
        att = [k for k in range(lo_j, j) if ge(H[k], r) and le(C[k], r)]
        exh = None
        for a2i in range(len(att) - 1, 0, -1):
            a2 = att[a2i]
            for a1 in reversed(att[:a2i]):
                retreat = any(lt(C[k], C[k - 1]) for k in range(a1 + 1, a2 + 1))
                if retreat and le(H[a2], H[a1]) and (r - C[a2]) > (r - C[a1]) + 1e-9:
                    exh = (int(a1), int(a2))
                    break
            if exh:
                break
        if exh is not None:
            a1, a2 = exh
            ext = float(H[a1])
            leg = float(sup[a1]) if np.isfinite(sup[a1]) else None
            if any(gt(C[k], ext) for k in range(a2 + 1, j)):
                hist.append({"kind": "exhaustion", "bars": [a1, a2], "end": "resolved"})
            elif leg is not None and any(lt(C[k], leg) for k in range(a1 + 1, j)):
                hist.append({"kind": "exhaustion", "bars": [a1, a2], "end": "approach_leg_failed"})
            else:
                found = ("exhaustion", ext, (a1, a2), leg)
        if found is None:
            for k in range(j - 1, max(lo_j, 2) - 1, -1):
                w = (k - 2, k - 1, k)
                rng = [H[i] - Lw[i] for i in w]
                ov = all(le(Lw[i], H[i - 1]) and ge(H[i], Lw[i - 1]) for i in (k - 1, k))
                dec = rng[1] < rng[0] - 1e-9 and rng[2] < rng[1] - 1e-9
                noadv = le(C[k - 1], H[k - 2]) and le(C[k], max(H[k - 2], H[k - 1]))
                hi_c, lo_c = float(max(H[i] for i in w)), float(min(Lw[i] for i in w))
                if ov and dec and noadv and le(lo_c, r) and ge(hi_c, r):
                    leg = float(sup[k - 2]) if np.isfinite(sup[k - 2]) else None
                    if any(gt(C[i], hi_c) for i in range(k + 1, j)):
                        hist.append({"kind": "compression", "bars": [k - 2, k], "end": "resolved"})
                    elif any(np.isfinite(sup[i]) and lt(C[i], sup[i]) for i in range(k + 1, j)):
                        hist.append({"kind": "compression", "bars": [k - 2, k], "end": "approach_leg_failed"})
                    else:
                        found = ("compression", hi_c, (k - 2, k), leg)
                    break
        if found is not None and gt(C[j], found[1]):
            hist.append({"kind": found[0], "bars": list(found[2]), "end": "resolved_by_decision_close"})
            found = None
        self._warn_hist = hist
        return found

    # ------------------------------------------------------------ decision
    def _dec(self, L, j, action, branch, reason, plan=None, **extra):
        d = EntryDecision(self.M.instrument, self.d, j, self.t(j), L.lineage, L.info.get("last_pathway", ""),
                          action, branch, reason, plan)
        return (d, extra)

    def _decide(self, L, j, evt):
        i = L.info
        pathway = evt["pathway"]
        i["last_pathway"] = pathway
        extra = {"event": evt["event"], "new_event": evt["new_event"]}
        if self.ctx:
            if i.get("conflict") is not None:
                i["ctx_wait"] = {"branch": "2"}
                if self.AUTH:
                    i["auth"]["status"] = "deferred"
                self.reach["branch2_wait"] += 1
                return self._dec(L, j, "wait", "2_local_conflict", "opposing_local_break_unresolved", **extra)
            if i.get("contested") and self.NO_B3:
                extra["contested_observed"] = True
            elif i.get("contested"):
                i["ctx_wait"] = {"branch": "3"}
                self.reach["branch3_wait"] += 1
                return self._dec(L, j, "wait", "3_contested", "close_back_inside_frozen_zone", **extra)
            w = self._warning(L, j, evt["ref_px"])
            if self.WEP and self._warn_hist:
                extra["warning_history"] = self._warn_hist[-3:]
            if w is not None:
                extra["warning"] = {"kind": w[0], "ref": w[1], "bars": w[2]}
                if not self.ema_known[j] and self.EMA_NV:
                    extra["warning_ema"] = "unknown_no_veto"
                elif not self.ema_known[j]:
                    i["ctx_wait"] = {"branch": "4", "ref": w[1]}
                    if self.AUTH:
                        i["auth"]["status"] = "deferred"
                    self.reach["branch4_block"] += 1
                    return self._dec(L, j, "block", "4_warning_ema_unknown", "unknown_required_input_ema", **extra)
                elif self.fast[j] < -1e-12:
                    i["ctx_wait"] = {"branch": "4", "ref": w[1], "leg_support": w[3] if len(w) > 3 else None}
                    if self.AUTH:
                        i["auth"]["status"] = "deferred"
                    self.reach["branch4_wait"] += 1
                    return self._dec(L, j, "wait", "4_warning_opposing_ema", f"{w[0]}_at_entry_boundary", **extra)
                else:
                    extra["warning_ema"] = "not_opposing"
            if i.get("resolved_now"):
                self.reach["branch2_resolved_same_bar_entry"] += 1
        plans = {}
        reasons = {}
        for hz in ("intraday", "swing"):
            p, why, log = self._plan(L, j, evt, hz)
            plans[hz], reasons[hz] = p, (why, log)
        t = self.t(j)
        final2 = t >= int(self.M.m1["sess_close"][self.b15.session[j]]) - \
            self.cfg["execution"]["final_hours_prefer_swing"] * 3600 * 10**9
        if plans["intraday"] is not None and plans["swing"] is not None:
            hz = "swing" if final2 else "intraday"
        elif plans["intraday"] is not None:
            hz = "intraday"
        elif plans["swing"] is not None:
            hz = "swing"
        else:
            if self.AUTH:
                # an economics / plan rejection consumes this authorization (C2): fresh development required
                extra["plan_log"] = {k: v[1] for k, v in reasons.items()}
                extra["auth"] = i["auth"]["id"]
                self._close_auth(L, "rejected_" + ("economics" if any("economics" in str(v[0]) for v in reasons.values())
                                                   else "plan_unavailable"))
                return self._dec(L, j, "wait", "5_plan_or_economics",
                                 f"intraday:{reasons['intraday'][0]}|swing:{reasons['swing'][0]}", **extra)
            fp = ("no_plan", reasons["intraday"][0], reasons["swing"][0],
                  tuple(sorted((k, str(v[1].get("stop"))) for k, v in reasons.items())))
            prev = i.get("reassess")
            for v in reasons.values():
                ff = v[1].get("failed_fingerprint")
                if ff is not None:
                    i.setdefault("failed_fps", set()).add(ff)
            if not evt["new_event"] and prev == fp:
                return None
            i["reassess"] = fp
            extra["plan_log"] = {k: v[1] for k, v in reasons.items()}
            return self._dec(L, j, "wait", "5_plan_or_economics",
                             f"intraday:{reasons['intraday'][0]}|swing:{reasons['swing'][0]}", **extra)
        p = plans[hz]
        if self.AUTH:
            extra["alternatives"] = {k: (v.fingerprint if v else reasons[k][0]) for k, v in plans.items()}
            extra["plan_log"] = reasons[hz][1]
            extra["auth"] = i["auth"]["id"]
            i["auth"]["status"] = "submitted"
            return self._dec(L, j, "enter", "5_actionable", "plan_viable", p, **extra)
        seen = i.get("failed_fps", set())
        cmp_fp = p.fingerprint if p.cap_policy == "emax" else p.fingerprint[:4] + (None,)
        if not evt["new_event"] and (i.get("reassess") == p.fingerprint or p.fingerprint in seen or cmp_fp in seen):
            return None
        if any(o == p.fingerprint for o in i["orders"]) and not evt["new_event"]:
            return None
        extra["alternatives"] = {k: (v.fingerprint if v else reasons[k][0]) for k, v in plans.items()}
        extra["plan_log"] = reasons[hz][1]
        return self._dec(L, j, "enter", "5_actionable", "plan_viable", p, **extra)

    def _plan(self, L, j, evt, hz):
        i = L.info
        pw = evt["pathway"]
        own = ((L.boundary.id,) if L.boundary is not None else ()) + self.accepted_boundaries()
        if hz == "intraday":
            if pw == "breakout":
                stop, ref, origin = self.breakout_stop(L, j)
                inval = "failed_crossing_close_below_adverse_edge"
            elif pw == "retest":
                stop, ref = float(min(evt["retest_ext"], self.L[j])), "retest_extreme|developing"
                origin, inval = stop, "failed_crossing_close_below_adverse_edge"
                bd = L.boundary
                if self.RSZ and bd is not None and bd.kind == "zone" and bd.line is None and lt(bd.lo, stop):
                    # C2-2: the zone reclaim is invalidated only by a close below the zone's adverse edge, so the
                    # raw stop is that edge (the protective buffer is applied once, in make_plan). The structural
                    # origin stays the observed retest extreme.
                    stop, ref = float(bd.lo), "retest_zone_adverse_edge|frozen"
            elif pw == "continuation":
                stop, ref = float(evt["corr_ext"]), "correction_extreme|developing"
                origin, inval = stop, "1h_protected_invalidation"
            else:
                stop, ref = float(evt["rev_ext"]), "reversal_extreme|developing"
                origin, inval = stop, "close_below_reversal_extreme"
        else:
            pr = self.prot_own(j) or self.emerging_unassigned(j)
            if pr is None:
                return None, "swing_no_1h_protection", {}
            stop, ref = self.d * pr["price"], f"{pr['id']}|1h_{pr['status']}"
            origin = {"breakout": None, "retest": evt.get("retest_ext"), "continuation": evt.get("corr_ext"),
                      "reversal": evt.get("rev_ext")}[pw]
            if pw == "breakout":
                _, _, origin = self.breakout_stop(L, j)
            inval = "1h_protected_invalidation"
        return PL.make_plan(self, j, pw, hz, ref, stop, origin, self.v["cap_policy"], self.v["destination_policy"],
                            own, L.lineage, inval)

    # ------------------------------------------------------------ feedback from execution
    def notify(self, lineage, outcome, plan=None, j=None):
        L = self.lin[lineage]
        if outcome == "filled":
            L.state = "consumed"
            L.info["fill_j"] = j
            self.consumed_fill_j.append(j)
            L.info["orders"].append(plan.fingerprint)
            if self.AUTH and L.info.get("auth") is not None:
                L.info["auth"]["status"] = "used_filled"
        elif outcome in ("cancelled", "capacity_blocked", "not_selected", "duplicate_blocked") and self.AUTH:
            a = L.info.get("auth")
            if a is not None and (outcome == "duplicate_blocked" or a["kind"] == "renewal"):
                # an equivalent open position already represents the opportunity; a renewal is granted once
                # per actionable event (a renewed authorization that again fails to execute is closed)
                self._close_auth(L, "execution_" + outcome + ("_after_renewal" if a["kind"] == "renewal" else ""))
                self.ev("execution_not_filled", self._cur_j, a["id"], lineage=lineage, outcome=outcome, renewable=False)
            elif a is not None:
                a.update(status="renewal_pending", cancel_j=self._cur_j, cancel_reason=outcome)
                self.ev("execution_not_filled", self._cur_j, a["id"], lineage=lineage, outcome=outcome)
        elif outcome in ("cancelled", "capacity_blocked", "not_selected", "duplicate_blocked"):
            L.info["reassess"] = plan.fingerprint
            if outcome == "cancelled":
                L.info["orders"].append(plan.fingerprint)

    # ------------------------------------------------------------ authorizations (C1, C2)
    def _new_auth(self, L, j, evt, kind):
        a = {"id": f"{L.lineage}|{kind}|{evt['event']}|{self.t(j)}", "j": j, "kind": kind, "status": "open",
             "evt": dict(evt)}
        prev = L.info.get("auth")
        if prev is not None and prev["status"] in ("open", "deferred", "renewal_pending", "window_pending"):
            self.ev("authorization_superseded", j, prev["id"], lineage=L.lineage, by=a["id"])
        L.info["auth"] = a
        L.info["ctx_wait"] = None if kind == "event" else L.info.get("ctx_wait")
        evt["auth"] = a["id"]
        return a

    def _close_auth(self, L, status):
        a = L.info.get("auth")
        if a is not None and a["status"] not in ("used",) and not a["status"].startswith("closed"):
            a["status"] = "closed_" + status
            L.info["ctx_wait"] = None

    def _renewal(self, L, j):
        """After an execution cancellation (IOC cancel, capacity, not selected, equivalent open position), the
        next completed bar may renew authorization if it establishes continued readiness: close strictly beyond
        the event's reference, no unresolved local conflict, thesis intact (the lineage is active). A price or
        plan change alone never renews; a failed observation ends the authorization."""
        i = L.info
        a = i.get("auth")
        if a is not None and a["status"] == "window_pending":
            return self._window_readiness(L, j, a)
        if a is None or a["status"] != "renewal_pending":
            return None
        if j != a["cancel_j"] + 1:
            self._close_auth(L, "renewal_window_passed")
            return None
        e0 = a["evt"]
        if not (gt(self.C[j], e0["ref_px"]) and i.get("conflict") is None):
            self.ev("renewal_not_ready", j, a["id"], lineage=L.lineage)
            self._close_auth(L, "renewal_not_ready")
            return None
        e = dict(e0)
        Lw = self.L
        if e["pathway"] == "retest":
            e["retest_ext"] = min(e["retest_ext"], float(Lw[j]))
        if e["pathway"] == "reversal":
            e["rev_ext"] = float(min(i["rev_ext"], Lw[j]))
        if e["pathway"] == "continuation" and L.pathway_family == "continuation":
            e["corr_ext"] = min(e["corr_ext"], float(Lw[j]))
        e.update(event="readiness_renewal", new_event=True, renews=a["id"])
        a["status"] = "closed_renewed"
        self._new_auth(L, j, e, "renewal")
        return e

    def _window_readiness(self, L, j, a):
        """C2-1. An actionable event observed outside the decision window keeps its authorization pending. A
        fresh pathway event takes precedence (it supersedes the pending authorization when it occurs). At the
        first in-window completed bar without one, readiness is continued acceptance: close strictly beyond the
        pending event's reference, thesis intact (lineage active), no unresolved local conflict. Otherwise the
        authorization closes and the lineage waits for fresh development (a retest reclaim or recovery is such
        development; uninterrupted expansion beyond the original reference is never required)."""
        if not self._in_window:
            return None
        i = L.info
        e0 = a["evt"]
        if not (gt(self.C[j], e0["ref_px"]) and i.get("conflict") is None):
            self.ev("window_not_ready", j, a["id"], lineage=L.lineage)
            self._close_auth(L, "window_not_ready")
            return None
        e = dict(e0)
        Lw = self.L
        if e["pathway"] == "retest":
            e["retest_ext"] = min(e["retest_ext"], float(Lw[j]))
        if e["pathway"] == "reversal":
            e["rev_ext"] = float(min(i["rev_ext"], Lw[j]))
        if e["pathway"] == "continuation" and L.pathway_family == "continuation":
            e["corr_ext"] = min(e["corr_ext"], float(Lw[j]))
        e.update(event="window_readiness", new_event=True, renews=a["id"])
        a["status"] = "closed_window_renewed"
        self._new_auth(L, j, e, "window")
        return e


# ---------------------------------------------------------------- exact vectorized helpers (performance only)
import os as _os

from .types import EPS as _EPS, TICK as _TICK

_VERIFY_FAST = _os.environ.get("SSS_VERIFY_FAST") == "1"


def _same(a, b):
    if a is None or b is None:
        return a is None and b is None
    return tuple(a) == tuple(b)


def _vgt(a, b):
    return (np.asarray(a, float) / _TICK) > (np.asarray(b, float) / _TICK + _EPS)


def _vlt(a, b):
    return (np.asarray(a, float) / _TICK) < (np.asarray(b, float) / _TICK - _EPS)


def _warn_fast(C, H, Lw, sup, j, r, lo_j):
    hist, found = [], None
    r = float(r)
    if j > lo_j:
        ks = np.arange(lo_j, j)
        m = (~_vlt(H[lo_j:j], r)) & (~_vgt(C[lo_j:j], r))
        att = ks[m]
    else:
        att = np.zeros(0, int)
    exh = None
    if len(att) >= 2:
        dn = np.zeros(len(C), bool)
        dn[1:] = _vlt(C[1:], C[:-1])
        cum = np.concatenate([[0], np.cumsum(dn)])      # cum[x] = sum dn[0..x-1]
        Ha, Ca = H[att], C[att]
        for a2i in range(len(att) - 1, 0, -1):
            a2 = att[a2i]
            a1s = att[:a2i]
            retreat = (cum[a2 + 1] - cum[a1s + 1]) > 0
            okH = ~_vgt(H[a2], Ha[:a2i])
            okC = (r - C[a2]) > (r - Ca[:a2i]) + 1e-9
            hit = np.nonzero(retreat & okH & okC)[0]
            if len(hit):
                exh = (int(a1s[hit[-1]]), int(a2))
                break
    if exh is not None:
        a1, a2 = exh
        ext = float(H[a1])
        leg = float(sup[a1]) if np.isfinite(sup[a1]) else None
        if a2 + 1 < j and np.any(_vgt(C[a2 + 1:j], ext)):
            hist.append({"kind": "exhaustion", "bars": [a1, a2], "end": "resolved"})
        elif leg is not None and a1 + 1 < j and np.any(_vlt(C[a1 + 1:j], leg)):
            hist.append({"kind": "exhaustion", "bars": [a1, a2], "end": "approach_leg_failed"})
        else:
            found = ("exhaustion", ext, (a1, a2), leg)
    if found is None:
        k0 = max(lo_j, 2)
        if j - 1 >= k0:
            k = np.arange(k0, j)
            def ovi(i):
                return (~_vgt(Lw[i], H[i - 1])) & (~_vlt(H[i], Lw[i - 1]))
            ov = ovi(k - 1) & ovi(k)
            rg = H - Lw
            dec = (rg[k - 1] < rg[k - 2] - 1e-9) & (rg[k] < rg[k - 1] - 1e-9)
            noadv = (~_vgt(C[k - 1], H[k - 2])) & (~_vgt(C[k], np.maximum(H[k - 2], H[k - 1])))
            hi_c = np.maximum(np.maximum(H[k - 2], H[k - 1]), H[k])
            lo_c = np.minimum(np.minimum(Lw[k - 2], Lw[k - 1]), Lw[k])
            ok = ov & dec & noadv & (~_vgt(lo_c, r)) & (~_vlt(hi_c, r))
            idx = np.nonzero(ok)[0]
            if len(idx):
                kk = int(k[idx[-1]])
                hc = float(hi_c[idx[-1]])
                leg = float(sup[kk - 2]) if np.isfinite(sup[kk - 2]) else None
                seg = slice(kk + 1, j)
                if kk + 1 < j and np.any(_vgt(C[seg], hc)):
                    hist.append({"kind": "compression", "bars": [kk - 2, kk], "end": "resolved"})
                elif kk + 1 < j and np.any(np.isfinite(sup[seg]) & _vlt(C[seg], np.where(np.isfinite(sup[seg]), sup[seg], 0.0))):
                    hist.append({"kind": "compression", "bars": [kk - 2, kk], "end": "approach_leg_failed"})
                else:
                    found = ("compression", hc, (kk - 2, kk), leg)
    if found is not None and gt(C[j], found[1]):
        hist.append({"kind": found[0], "bars": list(found[2]), "end": "resolved_by_decision_close"})
        found = None
    return found, hist
