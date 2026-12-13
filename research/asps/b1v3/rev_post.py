"""Post-run descriptive measure (B1 V3 revisions): giveback after TP1 with uncapped MFE.
results.json's giveback field used the inherited trade_diagnostics MFE, which is capped at TP1 when the first exit
is a target, so it does not measure runner giveback; this supersedes it. No rule or selection depends on it.
Run from research/asps/source: python ../b1v3/rev_post.py ../b1v3/evidence/revisions"""
import json
import sys
from pathlib import Path

import pandas as pd

ASPS = Path(__file__).resolve().parent.parent


def main(out):
    import b1v2 as B
    out = Path(out)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    res = {}
    for a in ("R0", "R1", "R2", "R3"):
        for bk in ("setup", "portfolio"):
            x = pd.read_csv(out / f"{a}_{bk}_trades.csv.gz")
            pk = [(P[r.instrument][1]["high"][r.e:r.xi + 1].max() - r.fill) / r.risk for r in x.itertuples()]
            x["mfe_uncapped_R"] = pk
            t = x[x.tp1_hit]
            g = t.mfe_uncapped_R - t.R
            res[f"{a}_{bk}"] = {"tp1_trades": int(len(t)), "giveback_median_R": round(float(g.median()), 3),
                                "giveback_sum_R": round(float(g.sum()), 2), "mfe_uncapped_median_R": round(float(t.mfe_uncapped_R.median()), 3),
                                "realized_median_R_tp1_trades": round(float(t.R.median()), 3)}
    (out / "giveback_uncapped.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
