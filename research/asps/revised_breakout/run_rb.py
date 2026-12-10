"""Runner scaffolding for the revised breakout (prepared, NOT run).

Historical testing requires separate owner authorization after independent code review. The runner
refuses to start unless BOTH spec.json says historical_testing_authorized = true (which changes the
frozen spec hash, so it needs a new freeze) AND --authorized-by is given. Nothing in this package calls it.

When authorized it would produce, per SPEC.md section 9:
  setup books        every lineage, intraday and swing independently, structural management
  portfolio          capacity-aware, one plan per lineage
  comparison 1       the unchanged capped immediate-breakout benchmark (frozen; capped_entry/, reported as is)
  comparison 2 / 3   the identical revised fills under benchmark management vs structural management
  observation        C retest records, A and D records (never traded)"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYMS = ("SPY", "QQQ", "IWM")


class NotAuthorized(SystemExit):
    pass


def guard(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--authorized-by", default=None)
    ap.add_argument("--dev", default=None)
    ap.add_argument("--cache", default=None)
    a = ap.parse_args(argv)
    spec = json.loads((HERE / "spec.json").read_text())
    if not spec.get("historical_testing_authorized") or not a.authorized_by:
        raise NotAuthorized("Historical testing is not authorized (spec.json and --authorized-by required).")
    return a


def main(argv=None):  # pragma: no cover - not executed without authorization
    a = guard(argv)
    import model as F
    import rb
    from adapter import build_ctx
    from lab2 import config, data
    from load import load
    Cn = F.Contract(**json.loads((HERE.parent / "execution_foundation/contract.json").read_text()))
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c5)
    ctxs, opps = {}, {}
    for s in SYMS:
        D = load(Path(a.dev), s, a.cache)
        for d in (1, -1):
            X = build_ctx(D, sess, c5, d, s)
            ctxs[(s, d)], opps[(s, d)] = X, rb.recognize(X, s)
    out = {"setup": {}, "portfolio": None, "same_entry": []}
    for key, X in ctxs.items():
        for h in ("intraday", "swing"):
            out["setup"][f"{key}|{h}"] = rb.setup_book(X, opps[key], h, Cn)
    out["portfolio"] = rb.portfolio(ctxs, opps, Cn)
    for tr in out["portfolio"][1]:
        out["same_entry"] += rb.same_entry_comparison(ctxs[(tr["sym"], tr["d"])], [tr], Cn)
    return out


if __name__ == "__main__":
    sys.exit(main())
