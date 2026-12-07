"""Descriptive report for the trade journal. No significance tests.

Usage: python journal/report.py [journal/trades.csv] [--out report.md]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

CHECKS = ["chk_1h_uptrend", "chk_4h_uptrend", "chk_key_level", "chk_dip_above_hl", "chk_reclaim_close",
          "chk_1r_room", "chk_stop_before_entry", "chk_exit_plan_written"]
YESNO = ["rule_followed", "exit_rule_followed"] + CHECKS
REQUIRED = ["date", "symbol", "direction", "entry", "stop", "target", "planned_exit", "actual_exit", "reason",
            "confidence_1to5"] + YESNO
SMALL = 20


def _yn(v, col, row):
    s = str(v).strip().lower()
    if s in ("yes", "y", "true", "1"):
        return True
    if s in ("no", "n", "false", "0"):
        return False
    raise ValueError(f"row {row}: column {col} must be yes or no, got {v!r}")


def load(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str).fillna("")
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    rows, incomplete = [], []
    for i, r in df.iterrows():
        n = i + 2  # line number in the file
        need = ["entry", "stop", "actual_exit", "confidence_1to5"] + YESNO
        gaps = [c for c in need if not str(r[c]).strip()]
        if gaps:  # kept out of every number, listed in the report instead
            incomplete.append({"line": n, "date": r["date"], "symbol": r["symbol"], "missing": ", ".join(gaps)})
            continue
        d = r["direction"].strip().lower()
        if d not in ("long", "short"):
            raise ValueError(f"row {n}: direction must be long or short")
        entry, stop, ex = (float(r[c]) for c in ("entry", "stop", "actual_exit"))
        sg = 1.0 if d == "long" else -1.0
        risk = sg * (entry - stop)
        if risk <= 0:
            raise ValueError(f"row {n}: stop must be below entry for a long, above for a short")
        conf = int(float(r["confidence_1to5"]))
        if not 1 <= conf <= 5:
            raise ValueError(f"row {n}: confidence_1to5 must be 1 to 5")
        rec = {"date": pd.Timestamp(r["date"]), "symbol": r["symbol"].strip().upper(), "direction": d,
               "r": sg * (ex - entry) / risk, "confidence": conf, "reason": r["reason"]}
        for c in YESNO:
            rec[c] = _yn(r[c], c, n)
        rec["checklist_score"] = sum(rec[c] for c in CHECKS)
        rows.append(rec)
    out = pd.DataFrame(rows)
    out.attrs["incomplete"] = incomplete
    return out


def table(df: pd.DataFrame, col: str, order=None) -> pd.DataFrame:
    g = df.groupby(col)["r"]
    out = pd.DataFrame({"trades": g.size(), "win_rate_pct": g.apply(lambda x: 100 * (x > 0).mean()),
                        "avg_r": g.mean(), "total_r": g.sum()})
    if order is not None:
        out = out.reindex(order).dropna(how="all")
    out["trades"] = out["trades"].astype(int)
    out["note"] = ["few trades" if n < SMALL else "" for n in out["trades"]]
    return out.round(2)


def md(t: pd.DataFrame) -> str:
    """Plain markdown table, no extra dependency."""
    cols = [t.index.name or ""] + list(t.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for idx, row in t.iterrows():
        out.append("| " + " | ".join([str(idx)] + ["" if pd.isna(v) else str(v) for v in row]) + " |")
    return "\n".join(out)


def report(df: pd.DataFrame) -> str:
    n = len(df)
    lines = ["# Trade journal report (descriptive only, no significance tests)", ""]
    inc = df.attrs.get("incomplete", [])
    tail = []
    if inc:
        lines.append(f"Incomplete rows left out of every number below: {len(inc)} (listed at the end).")
        lines.append("")
        tail = ["", "## Incomplete rows (fill these in to include them)", "",
                md(pd.DataFrame(inc).set_index("line"))]
    if n == 0:
        return "\n".join(lines + ["No complete trades yet."] + tail) + "\n"
    wins = (df.r > 0).sum()
    lines += [f"Trades: {n}. Win rate: {100 * wins / n:.1f}%. Expectancy: {df.r.mean():+.2f}R per trade. "
              f"Total: {df.r.sum():+.2f}R. Average win {df.r[df.r > 0].mean():+.2f}R, "
              f"average loss {df.r[df.r <= 0].mean():+.2f}R." if wins and wins < n else
              f"Trades: {n}. Win rate: {100 * wins / n:.1f}%. Expectancy: {df.r.mean():+.2f}R per trade."]
    if n < 100:
        lines.append(f"Warning: {n} trades. Every number here rests on fewer than 100 trades; splits "
                     f"marked 'few trades' rest on fewer than {SMALL}.")
    lab = lambda s: s.map({True: "followed", False: "broken"})
    d = df.assign(entry_rules=lab(df.rule_followed), exit_rules=lab(df.exit_rule_followed))
    d["entry_and_exit"] = d.entry_rules + " / " + d.exit_rules
    sections = [
        ("Entry rules followed vs broken", table(d, "entry_rules", ["followed", "broken"])),
        ("Exit plan followed vs broken", table(d, "exit_rules", ["followed", "broken"])),
        ("Entry / exit combined", table(d, "entry_and_exit")),
        ("By checklist score (number of the 8 checklist items marked yes)", table(d, "checklist_score", list(range(9)))),
        ("By confidence recorded before entry (1-5)", table(d, "confidence", [1, 2, 3, 4, 5])),
        ("By direction", table(d, "direction")),
        ("By symbol", table(d, "symbol")),
    ]
    for title, t in sections:
        lines += ["", f"## {title}", "", md(t)]
    item = pd.DataFrame({c: {"yes_trades": int(df[c].sum()), "avg_r_yes": df.r[df[c]].mean(),
                             "no_trades": int((~df[c]).sum()), "avg_r_no": df.r[~df[c]].mean()} for c in CHECKS}).T.round(2)
    lines += ["", "## Each checklist item: trades and average R when yes vs no", "", md(item.rename_axis("item"))]
    return "\n".join(lines + tail) + "\n"


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else str(Path(__file__).resolve().parent / "trades.csv")
    text = report(load(path))
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
