"""Synthetic-only runner (spec 7, 8). Historical evaluation is refused: the frozen config carries
`historical_evaluation_authorized: false` and this module has no market-data input path at all.

    python -m sss.run --out output

Writes, per named scenario (long and price-mirrored) and per random synthetic world, both interpretations
(contextual SSS and the structural baseline) on the setup book (identical fills for M0/M1/M2):
decision, event, lineage, order and trade ledgers, 1h protection transitions and zone version lineage;
the paired contextual-vs-baseline action-difference report; the resolved inherited manifest; charts."""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import book as B, inherited as I, perception as P, synthetic as SY
from .scenarios import SCENARIOS

VARIANTS = {"contextual": {"interpretation": "contextual", "cap_policy": "emax", "destination_policy": "primary"},
            "structural_baseline": {"interpretation": "structural_baseline", "cap_policy": "emax",
                                    "destination_policy": "primary"}}
RANDOM_SEEDS = (3, 5, 7, 9, 11)


class HistoricalRefused(RuntimeError):
    pass


def guard(cfg: dict, mode: str) -> None:
    """Only synthetic runs are permitted until a separate written authorization changes the frozen config."""
    if mode != "synthetic" or cfg.get("historical_evaluation_authorized") is not False:
        raise HistoricalRefused("SSS v1.1: historical evaluation is not authorized; synthetic verification only")


def _json(x):
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (tuple, set)):
        return list(x)
    return str(x)


def _write(df_rows, path: Path):
    df = pd.DataFrame(df_rows)
    if path.suffix == ".gz":
        with gzip.GzipFile(path, "wb", mtime=0) as f:      # deterministic bytes for checksums
            f.write(df.to_csv(index=False).encode())
    else:
        df.to_csv(path, index=False)


def run_world(name, minutes, sess, cfg, outdir: Path | None, ext=".csv.gz"):
    M = P.build("SYN", minutes, sess, cfg)
    res = {}
    for vname, v in VARIANTS.items():
        r = B.run({"SYN": M}, cfg, v, "setup")
        res[vname] = r
        if outdir is not None:
            d = outdir / vname
            d.mkdir(parents=True, exist_ok=True)
            for key in ("decisions", "events", "lineages", "orders", "trades"):
                _write(r[key], d / f"{key}{ext}")
            json.dump(r["reach"], open(d / "reach.json", "w"), indent=1, default=_json)
    if outdir is not None:
        sh = res["contextual"]["shared"]["SYN"]
        _write(sh["T1h"].transitions, outdir / f"protection_1h{ext}")
        _write(sh["T4h"].transitions, outdir / f"protection_4h{ext}")
        _write(sh["T15m"].transitions, outdir / f"protection_15m{ext}")
        _write([{**z, "constituents": "|".join(z["constituents"]), "parents": "|".join(z["parents"])}
                for z in sh["inv"].lineage], outdir / f"zone_lineage{ext}")
    return M, res


def compare(res):
    """Paired action differences on the shared recognition stream (same lineage ids, same bars)."""
    key = lambda x: (x["d"], x["j"], x["lineage"])
    a = {key(x): x for x in res["contextual"]["decisions"]}
    b = {key(x): x for x in res["structural_baseline"]["decisions"]}
    diff = collections.Counter()
    lin = collections.defaultdict(set)
    rows = []
    for k in sorted(set(a) | set(b), key=str):
        xa, xb = a.get(k), b.get(k)
        aa = (xa["action"], xa["branch"]) if xa else ("none", "")
        bb = (xb["action"], xb["branch"]) if xb else ("none", "")
        if aa[0] != bb[0]:
            tag = f"{aa[1] or 'none'} vs baseline {bb[0]}"
            diff[tag] += 1
            lin[aa[1] or "none"].add(k[2])
            rows.append({"d": k[0], "j": k[1], "lineage": k[2], "contextual": f"{aa[0]}:{aa[1]}",
                         "baseline": f"{bb[0]}:{bb[1]}", "event": (xa or xb).get("event")})
    fills = {v: sorted((o["d"], o["j"], o["lineage"]) for o in res[v]["orders"] if o["state"] == "filled")
             for v in res}
    only = {"contextual_only": [x for x in fills["contextual"] if x not in fills["structural_baseline"]],
            "baseline_only": [x for x in fills["structural_baseline"] if x not in fills["contextual"]]}
    reach = collections.Counter()
    for rr in res["contextual"]["reach"].values():
        reach.update(rr)
    return {"decision_action_differences": dict(diff),
            "distinct_lineages_with_action_difference": {k: len(v) for k, v in lin.items()},
            "fills": {k: len(v) for k, v in fills.items()},
            "fill_differences": {k: len(v) for k, v in only.items()},
            "contextual_branch_reach": dict(reach)}, rows


def sha_tree(root: Path, rel_to: Path, pats=("*.py", "*.json", "*.md", "*.csv", "*.gz", "*.png")):
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and any(p.match(x) for x in pats) and "__pycache__" not in p.parts:
            out[str(p.relative_to(rel_to))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(I.PKG / "output"))
    ap.add_argument("--no-charts", action="store_true")
    a = ap.parse_args(argv)
    cfg = I.load_config()
    guard(cfg, "synthetic")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man = I.check(cfg)
    json.dump(man, open(out / "inherited_manifest.json", "w"), indent=1, default=_json)
    report = {"scenarios": {}, "random_worlds": {}, "totals": collections.Counter()}
    diffs = []
    worlds = {}
    for name, (script, spikes, what) in SCENARIOS.items():
        m, s, k0 = SY.scenario(script, spikes=spikes)
        for side, mm in (("long", m), ("short_mirror", SY.mirror_minutes(m))):
            M, res = run_world(name, mm, s, cfg, out / "scenarios" / name / side, ext=".csv.gz")
            comp, rows = compare(res)
            report["scenarios"][f"{name}/{side}"] = {"what": what, "first_scripted_bar": int(k0), **comp}
            diffs += [{"world": f"{name}/{side}", **r} for r in rows]
            if side == "long":
                worlds[name] = (M, res, k0, what)
    for seed in RANDOM_SEEDS:
        bg = SY.background(26 * 14, seed=seed, step=0.18)
        m, s, _ = SY.world(bg, warm_sessions=6)
        M, res = run_world(f"random_{seed}", m, s, cfg, out / "random" / f"seed_{seed}", ext=".csv.gz")
        comp, rows = compare(res)
        report["random_worlds"][str(seed)] = comp
        diffs += [{"world": f"random_{seed}", **r} for r in rows]
        for k, v in comp["decision_action_differences"].items():
            report["totals"][k] += v
    _write(diffs, out / "action_differences.csv.gz")
    json.dump(report, open(out / "comparison.json", "w"), indent=1, default=_json)
    if not a.no_charts:
        from .charts import chart
        (out / "charts").mkdir(exist_ok=True)
        for name, (M, res, k0, what) in worlds.items():
            chart(M, res, k0, f"{name}: {what}", out / "charts" / f"{name}.png")
    sums = sha_tree(out, out)
    (out / "SHA256SUMS").write_text("".join(f"{h}  {p}\n" for p, h in sums.items() if p != "SHA256SUMS"))
    print(json.dumps({"totals_random": dict(report["totals"]),
                      "scenario_fills": {k: v["fills"] for k, v in report["scenarios"].items() if "/long" in k}},
                     indent=1, default=_json))


if __name__ == "__main__":
    sys.exit(main())
