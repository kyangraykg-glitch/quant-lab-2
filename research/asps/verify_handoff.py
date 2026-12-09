"""Verify saved records, hashes and scope. This script runs no simulation."""
from collections import Counter
import csv
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "execution_foundation/release_evidence"
PREFIX = "corrected_execution_foundation_portfolio_"
REJECTION_FILE = EVIDENCE / (PREFIX + "qualification_rejections.csv.gz")


def load(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def check_manifest(path, base, skip_raw=False):
    for line in path.read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if skip_raw and name.startswith('./data/cache/lab5/'):
            continue
        item = base / name
        assert item.resolve().is_relative_to(ROOT), str(item)
        assert hashlib.sha256(item.read_bytes()).hexdigest() == digest, str(item)


def main():
    columns, orders = load(EVIDENCE / (PREFIX + "orders.csv.gz"))
    _, trades = load(EVIDENCE / (PREFIX + "trades.csv.gz"))
    rejected = [r for r in orders if r["state"] == "qualification_rejected"]
    submitted = [r for r in orders if r["submitted_ns"]]
    fills = [r for r in submitted if r["state"] == "order_filled"]
    cancels = [r for r in submitted if r["state"] == "order_canceled"]
    assert (len(orders), len(submitted), len(fills), len(cancels), len(rejected), len(trades)) == (3607,405,201,204,820,201)
    assert all(r["opp"] and r["instrument"] and r["t"] and r["reason"] and not r["submitted_ns"] for r in rejected)
    assert all(not r["fill_ns"] and r["reason"] for r in cancels)
    assert {r["reason"] for r in cancels} == {"opening_price_outside_limit"}
    assert all(int(r["submitted_ns"]) == int(r["t"]) + 1 and int(r["arrival_ns"]) == int(r["t"]) + 60_000_000_000 for r in submitted)
    assert all(r["fill_ns"] == r["arrival_ns"] for r in fills)
    key = lambda r: (r["instrument"],r["opp"],r["t"])
    tf, of = {key(r):r for r in trades}, {key(r):r for r in fills}
    assert len(tf) == len(of) == len(trades) and tf.keys() == of.keys()
    for k,tr in tf.items():
        order = of[k]
        assert tr["fill_ns"] == order["fill_ns"] and tr["exit_t"] == order["exit_ns"]
        assert all(Decimal(tr[f]) == Decimal(order[f]) for f in ("fill","risk","limit","stop","target"))
    spec = json.loads((ROOT/"execution_foundation/contract.json").read_text(),parse_float=Decimal)
    cost=spec["stress_round_trip_per_share"]
    net = sum(Decimal(r["R"]) - (cost+2*Decimal(r["extra_cost"]))/Decimal(r["risk"]) for r in trades)
    assert net.quantize(Decimal(".01")) == Decimal("-21.29")
    expected = json.loads((EVIDENCE/"results.json").read_text(),parse_float=Decimal)
    assert abs(net-expected["corrected_execution_foundation"]["portfolio"]["stress"]["net_R_exact"])<Decimal("1e-10")
    if "--extract-rejections" in sys.argv:
        with gzip.open(REJECTION_FILE, "wt", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f,fieldnames=columns)
            writer.writeheader()
            writer.writerows(rejected)
    rejected_fields, packaged = load(REJECTION_FILE)
    assert rejected_fields==columns and packaged==rejected
    print(f"Lifecycle rows: {len(orders)}. Submitted: {len(submitted)}. Filled: {len(fills)}. Canceled: {len(cancels)}.")
    print(f"Executable trades: {len(trades)}. Stressed net R: {net:.12f}. Filled order/trade reconciliation: exact on keys, timestamps, prices and risk.")
    print(f"Qualification rejects: {len(rejected)}, exact row-preserving extract.")
    print("Rejection reasons:",json.dumps(Counter(r["reason"] for r in rejected),sort_keys=True))
    no_data = '--no-market-data' in sys.argv
    source=ROOT/"source"
    for manifest,base in [(source/"continuation_rules.sha256",source),(ROOT/"continuation/final_freeze.sha256",source),
        *[(p,source) for p in (source/"results").glob("*.sha256")],
        (ROOT/"dev/SHA256SUMS",ROOT/"dev"),(ROOT/"foundation_source.sha256",ROOT),
        (ROOT/"execution_foundation/contract.sha256",ROOT),(ROOT/"adaptive_cycle/freeze.sha256",ROOT)]:
        check_manifest(manifest,base,skip_raw=no_data and manifest==ROOT/'dev/SHA256SUMS')
    rawfiles=list((ROOT/"dev/data/cache/lab5").glob("*.csv.gz"))
    expected_files={f"{s}_sip_split_1m_{y}.csv.gz" for s in ("SPY","QQQ") for y in range(2016,2022)}
    if not no_data:
        assert {p.name for p in rawfiles}==expected_files
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        name=str(p.relative_to(ROOT)).lower()
        assert not any(re.search(token,name) for token in (r"(^|/)\.env($|\.)",r"(^|/)\.git/",r"answer[_-]?key",r"sealed",r"holdout",r"reference_(data|results|input)",r"__pycache__"))
    print("Frozen manifests and development metadata verified; raw minutes omitted." if no_data else
          "Frozen manifests and the 12 authorized development minute files verified.")

if __name__=="__main__":
    main()
