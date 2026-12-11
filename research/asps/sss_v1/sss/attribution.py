"""Correction-pass attribution (synthetic only). Runs every scenario (long and mirrored) and the random worlds
under: v1.1 (all correction flags off = commit 99bbdc3), each correction flag alone, and the frozen C1
configuration; both interpretations. Reports entry decisions, submitted orders, fills and unique lineages
separately, and the paired decision differences of each configuration against v1.1.

    python -m sss.attribution --out output_c1
"""
import argparse
import collections
import json
from pathlib import Path

from . import inherited as I, synthetic as SY
from .run import RANDOM_SEEDS, VARIANTS, _json, _write, guard, run_world
from .scenarios import SCENARIOS


C2_FLAGS = ("window_readiness", "retest_stop_zone_edge")


def configs(cfg, stage="c1"):
    """stage c1: v1.1, each C1 flag alone, C1 (the C2 flags off; reproduces output_c1). stage c2: C1, C1 plus each
    C2 flag, C2 (the frozen configuration)."""
    c1 = {**cfg, "corrections": {**cfg["corrections"], **{k: False for k in C2_FLAGS}}}
    if stage == "c2":
        out = {"C1": c1}
        for f in C2_FLAGS:
            out[f"C1+{f}"] = {**cfg, "corrections": {**c1["corrections"], f: True}}
        out["C2"] = cfg
        return out
    flags = [k for k in cfg["corrections"] if k != "note" and k not in C2_FLAGS]
    off = {k: False for k in flags + list(C2_FLAGS)}
    out = {"v1.1": {**cfg, "corrections": off, "primary_variant": {**cfg["primary_variant"], "management": None}}}
    for f in flags:
        out[f"only:{f}"] = {**cfg, "corrections": {**off, f: True}}
    out["C1"] = c1
    return out


def worlds():
    for name, (script, spikes, _) in SCENARIOS.items():
        m, s, k0 = SY.scenario(script, spikes=spikes)
        yield f"{name}/long", m, s
        yield f"{name}/short_mirror", SY.mirror_minutes(m), s
    for seed in RANDOM_SEEDS:
        bg = SY.background(26 * 14, seed=seed, step=0.18)
        m, s, _ = SY.world(bg, warm_sessions=6)
        yield f"random_{seed}", m, s


SUBMITTED = ("filled", "cancelled_")


def counts(r):
    dec = r["decisions"]
    ent = [x for x in dec if x["action"] == "enter"]
    sub = [o for o in r["orders"] if o["state"].startswith(SUBMITTED)]
    fil = [o for o in r["orders"] if o["state"] == "filled"]
    nofill = collections.Counter(o["state"] for o in r["orders"] if o["state"] != "filled")
    stop_na = sum(1 for x in dec if x["branch"] == "5_plan_or_economics" and "stop" in str(x["reason"]))
    stop5 = sum(1 for o in fil if "|5m_" in str(next((x.get("plan_stop_ref") for x in ent
                                                      if x["lineage"] == o["lineage"] and x["j"] == o["j"]), "")))
    return {
        "entry_decisions": len(ent),
        "entry_decisions_by_event": dict(collections.Counter(str(x.get("event")) for x in ent)),
        "submitted_orders": len(sub),
        "fills": len(fil),
        "orders_not_submitted_or_not_filled": dict(nofill),
        "lineages_recognized": len({x["lineage"] for x in r["lineages"]}),
        "lineages_with_entry_decision": len({x["lineage"] for x in ent}),
        "lineages_with_fill": len({o["lineage"] for o in fil}),
        "wait_or_block_by_branch": dict(collections.Counter(x["branch"] for x in dec if x["action"] in ("wait", "block"))),
        "plan_waits_stop_unavailable": stop_na,
        "fills_with_5m_stop": stop5,
    }


def paired(a, b, ref="v1.1"):
    """Decision-level (d, j, lineage) action differences of run a against reference run b; fill set changes."""
    k = lambda x: (x["d"], x["j"], x["lineage"])
    A = {k(x): x for x in a["decisions"]}
    B = {k(x): x for x in b["decisions"]}
    diff, rows = collections.Counter(), []
    for key in sorted(set(A) | set(B), key=str):
        xa, xb = A.get(key), B.get(key)
        aa = f"{xa['action']}:{xa['branch']}" if xa else "none"
        bb = f"{xb['action']}:{xb['branch']}" if xb else "none"
        if aa.split(":")[0] != bb.split(":")[0]:
            diff[f"{aa} | {ref} {bb}"] += 1
            rows.append({"d": key[0], "j": key[1], "lineage": key[2], "action": aa, f"action_{ref}": bb,
                         "event": (xa or {}).get("event"), f"event_{ref}": (xb or {}).get("event")})
    fa = {(o["d"], o["j"], o["lineage"]) for o in a["orders"] if o["state"] == "filled"}
    fb = {(o["d"], o["j"], o["lineage"]) for o in b["orders"] if o["state"] == "filled"}
    la = {x[2] for x in fa}
    lb = {x[2] for x in fb}
    return {"decision_action_differences": dict(diff), "fills_added": len(fa - fb), "fills_removed": len(fb - fa),
            "filled_lineages_added": len(la - lb), "filled_lineages_removed": len(lb - la)}, rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(I.PKG / "output_c1"))
    ap.add_argument("--stage", default="c1", choices=("c1", "c2"))
    a = ap.parse_args(argv)
    cfg = I.load_config()
    guard(cfg, "synthetic")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cf = configs(cfg, a.stage)
    base = next(iter(cf))
    rep = {"configs": {}, "notes": "setup book; counts summed over scenarios (long + mirror) and random worlds"}
    ledger = []
    W = list(worlds())
    for cname, conf in cf.items():
        tot = {v: collections.Counter() for v in VARIANTS}
        sub = {v: collections.Counter() for v in VARIANTS}
        per_world = {}
        for wname, m, s in W:
            _, res = run_world(wname, m, s, conf, None)
            if cname == base:
                per_world[wname] = res
                ref = res
            else:
                ref = REF[wname]
            for v in VARIANTS:
                cnt = counts(res[v])
                for kk, vv in cnt.items():
                    if isinstance(vv, dict):
                        sub[v].update({f"{kk}:{x}": y for x, y in vv.items()})
                    else:
                        tot[v][kk] += vv
                if cname != base:
                    p, rows = paired(res[v], ref[v], base)
                    for kk in ("fills_added", "fills_removed", "filled_lineages_added", "filled_lineages_removed"):
                        tot[v][f"vs_{base}:{kk}"] += p[kk]
                    sub[v].update({f"vs_{base}:{x}": y for x, y in p["decision_action_differences"].items()})
                    ledger += [{"config": cname, "variant": v, "world": wname, **r} for r in rows]
        if cname == base:
            REF.update(per_world)
        rep["configs"][cname] = {v: {**dict(tot[v]), "detail": dict(sorted(sub[v].items()))} for v in VARIANTS}
    _write(ledger, out / "attribution_differences.csv.gz")
    json.dump(rep, open(out / "attribution.json", "w"), indent=1, default=_json)
    short = {c: {v: {k: x[v][k] for k in ("entry_decisions", "submitted_orders", "fills", "lineages_with_fill")
                     if k in x[v]} for v in VARIANTS} for c, x in rep["configs"].items()}
    print(json.dumps(short, indent=1))


REF = {}

if __name__ == "__main__":
    main()
