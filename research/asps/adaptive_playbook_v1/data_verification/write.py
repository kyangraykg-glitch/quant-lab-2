import pickle, gzip, io, sys
from pathlib import Path
import pandas as pd
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for p in sorted(Path("raw").glob("*.pkl")):
    s, y = p.stem.split("_"); df = pickle.loads(p.read_bytes())
    txt = df.to_csv(date_format="%Y-%m-%d %H:%M:%S.%f%z").encode()
    (out / f"{s}_sip_split_1m_{y}.csv.gz").write_bytes(gzip.compress(txt, mtime=0))
    back = pd.read_csv(out / f"{s}_sip_split_1m_{y}.csv.gz", index_col="start", float_precision="round_trip")
    back.index = pd.to_datetime(back.index, utc=True)
    assert back.index.equals(df.index) and (back.values == df.values).all()
print("ok")
