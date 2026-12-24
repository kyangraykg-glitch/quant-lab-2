"""Content check of the restored bars against the committed HTCX ledger (entries only; no ERC return): every setup-book fill
must equal the restored 30m open + $0.02, and row counts are compared with the HTCX download log."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stocks"))
import htcx  # noqa: E402

T = pd.read_csv(HERE.parent / "stocks/evidence/trades_setup_dev.csv.gz", usecols=["sym", "entry_time", "fill"])
T["t"] = pd.to_datetime(T["entry_time"], utc=True)
bad, n = [], 0
for s, g in T.groupby("sym"):
    o = htcx.load30(s, 2016, 2021)["open"]
    v = o.reindex(pd.DatetimeIndex(g["t"]).tz_convert(htcx.TZ)).to_numpy() + 0.02
    ok = np.abs(v - g["fill"].to_numpy()) < 1e-6
    n += len(g)
    bad += [(s, str(a), float(b), float(c)) for a, b, c in zip(g["t"][~ok], g["fill"][~ok], v[~ok])]
rows = {(x["symbol"], x["year"]): x["rows"] for x in map(json.loads, (HERE.parent / "stocks/evidence/fetch_log.jsonl").read_text().splitlines())
        if x["kind"] == "bars30"}
diff = {}
for (s, y), r in sorted(rows.items()):
    p = htcx.CACHE / f"bars30/{s}_raw_30m_{y}.parquet"
    if p.exists() and (m := pq.ParquetFile(p).metadata.num_rows) != r:
        diff[f"{s}_{y}"] = m - r
out = {"ledger_fills": n, "matching": n - len(bad), "mismatches": bad[:20], "row_count_differences": diff}
(HERE / "evidence/price_verify.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
