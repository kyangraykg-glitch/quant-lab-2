"""Lab 5 Stage 1A (outcome-blind): data coverage, structure detectors S0 to S6 at their defaults,
lag and move-before-usable table, the 24-chart packet, the blank form, the answer key (written,
not shown) and the selection log. Refuses to run unless the Lab 5 rules hash matches.

No forward return, outcome, control comparison or p-value is computed anywhere in this script."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import chartreview as cr  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import structure as st  # noqa: E402
from lab5.structure import common, state as stt  # noqa: E402

ROOT = c5.ROOT
OUT = ROOT / "results" / "lab5_chartreview"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lag_rows(sym, sid, role, sw):
    if len(sw) == 0:
        return []
    q = lambda s, p: float(np.nanpercentile(s, p)) if len(s) else float("nan")
    rows = []
    for tf, g in sw.groupby("tf"):
        rows.append({"symbol": sym, "definition": sid, "role": role, "timeframe": tf, "swings": int(len(g)),
                     "lag_min_median": q(g["lag_min"], 50), "lag_min_p25": q(g["lag_min"], 25),
                     "lag_min_p75": q(g["lag_min"], 75), "lag_min_mean": float(g["lag_min"].mean()),
                     "lag_bar_close_min_median": q(g["lag_bar_close_min"], 50),
                     "move_atr15_median": q(g["move_atr15"], 50), "move_atr15_mean": float(g["move_atr15"].mean()),
                     "move_own_atr_median": q(g["move_own_atr"], 50),
                     "move_own_atr_mean": float(g["move_own_atr"].mean())})
    return rows


def form_text(cfg, picks) -> str:
    lines = [
        "# Lab 5 chart review form",
        "",
        "Mark each chart on the blank packet (`packet.pdf`) first. Bar numbers are printed under each",
        "panel: 0 is the last closed bar, -1 the bar before it, and so on. Type one line per chart.",
        "Leave a field as `?` if you are unsure, or `none` where nothing applies.",
        "",
        "Fields (separated by `|`):",
        "- `1h:` trend on the 1h panel: up, down or none. `15m:` trend on the 15m panel: up, down or none.",
        "- `1h swings:` the 1h-panel bar numbers of the major swing highs (H) and lows (L) you consider",
        "  significant, e.g. `H-12 L-30`. Optional: add `@` and the bar number at which you would have",
        "  recognised the swing, e.g. `H-12@-9`.",
        "- `15m swings:` the same on the 15m panel.",
        "- `protected:` the protected low or high as a bar number on the 1h panel, e.g. `L-30`; write",
        "  `15m L-8` for a 15m-panel bar; or `none`.",
        "- `break:` optional, the latest break you see, e.g. `BOS up 15m-3` or `CHoCH down 1h-5`, or `none`.",
        "- `late:` one line: is any swing you would use only visible after it is too late?",
        "",
        "Example:",
        "",
        "`C00 | 1h: up | 15m: down | 1h swings: H-12@-9 L-30 H-41 | 15m swings: L-8@-6 H-20 | "
        "protected: L-30 | break: BOS up 15m-3 | late: no`",
        "",
        "## Your answers",
        "",
    ]
    for p in picks:
        lines.append(f"{p['chart_id']} | 1h: ? | 15m: ? | 1h swings: ? | 15m swings: ? | protected: ? | "
                     "break: ? | late: ?")
    return "\n".join(lines) + "\n"


def main() -> None:
    c5.check_rules_hash()
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    OUT.mkdir(parents=True, exist_ok=True)
    bars, raw, tls, cov, splits, lag, counts, cands, measured = {}, {}, {}, {}, {}, [], [], {}, {}
    for sym in cfg["instruments.primary"]:
        m = data.load_minutes(cfg, sym)
        b = data.build_bars(cfg, m, sess)
        bars[sym] = b
        cov[sym] = data.coverage(cfg, b, sess)
        splits[sym] = data.split_check(cfg, sym)
        raw[sym] = st.detect_all(cfg, b)
        tls[sym] = {}
        for sid in st.IDS:
            tl, ev = stt.timeline(raw[sym][sid]["major"], b["15m"], cfg["events.break_buffer_atr"],
                                  cfg["structure.trend_default"])
            tls[sym][sid] = (tl, ev)
            for role in st.ROLES:
                sw = raw[sym][sid][role]
                if len(sw) == 0:
                    continue
                ms = common.measures(sw, b["1m"], b["15m"])
                measured[(sym, sid, role)] = ms
                lag += lag_rows(sym, sid, role, ms)
            kinds = pd.Series([f"{x['kind']}_{'up' if x['dir'] == 1 else 'down'}" for x in ev]).value_counts()
            counts.append({"symbol": sym, "definition": sid,
                           **{f"{r}_swings": int(len(raw[sym][sid][r])) for r in st.ROLES},
                           **{f"{r}_swings_alternated": int(len(common.alternate(raw[sym][sid][r])[0])) for r in st.ROLES},
                           **{k: int(v) for k, v in kinds.items()},
                           "share_15m_closes_bullish": float((tl["state"] == "bullish").mean()),
                           "share_15m_closes_bearish": float((tl["state"] == "bearish").mean())})
        votes = cr.vote_table(cfg, b, raw[sym])
        cands[sym] = cr.candidates(cfg, b, votes, sym)

    # Lag table, pooled over both symbols as well
    allrows = []
    for (sym, sid, role), ms in measured.items():
        pass
    for sid in st.IDS:
        for role in st.ROLES:
            parts = [measured[k] for k in measured if k[1] == sid and k[2] == role]
            if parts:
                allrows += lag_rows("SPY+QQQ", sid, role, pd.concat(parts, ignore_index=True))
    lag_df = pd.DataFrame(lag + allrows)
    lag_df.to_csv(ROOT / "results" / "lab5_structure_lag.csv", index=False, float_format="%.4f")

    # Selection, packet, key
    picks, slog = cr.select(cfg, cands)
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    page = cfg["stage1a.chart.page_in"]
    meta = {"Creator": "lab5", "Producer": "lab5", "CreationDate": None}
    keys = []
    with PdfPages(OUT / "packet.pdf", metadata=meta) as pdf:
        for p in picks:
            pn = cr.panels(cfg, bars[p["symbol"]], p["t_ns"])
            fig = plt.figure(figsize=page)
            cr.draw_page(fig, cfg, pn, p["chart_id"])
            pdf.savefig(fig, dpi=cfg["stage1a.chart.dpi"])
            plt.close(fig)
    with PdfPages(OUT / "key_charts.pdf", metadata=meta) as pdf:
        for p in picks:
            b = bars[p["symbol"]]
            pn = cr.panels(cfg, b, p["t_ns"])
            k = cr.key_for_chart(cfg, b, raw[p["symbol"]], tls[p["symbol"]], p, pn)
            keys.append(k)
            for sid in st.IDS:
                d = k["definitions"][sid]
                ov = {"1h": [(s["bar"], s["price"], s["type"], f"{'H' if s['type'] == 1 else 'L'}{s['bar']}") for s in d["major"]],
                      "15m": [(s["bar"], s["price"], s["type"], f"{'H' if s['type'] == 1 else 'L'}{s['bar']}") for s in d["internal"]],
                      "4h": [(s["bar"], s["price"], s["type"], f"{'H' if s['type'] == 1 else 'L'}{s['bar']}") for s in d["context"]]}
                fig = plt.figure(figsize=page)
                prot = d["protected"]
                cr.draw_page(fig, cfg, pn, p["chart_id"], overlay=ov,
                             title_extra=f"  ANSWER KEY {sid}: state {d['state']}, protected "
                                         f"{'none' if prot is None else ('L' if prot['type'] == -1 else 'H') + str(prot['bar_1h'])}")
                pdf.savefig(fig, dpi=cfg["stage1a.chart.dpi"])
                plt.close(fig)
    (OUT / "answer_key.json").write_text(json.dumps(keys, indent=1, default=str) + "\n")
    (OUT / "form.md").write_text(form_text(cfg, picks))
    # Sealed: which symbol, session and stratum each chart is. Not shown until scoring, like the key.
    detail = {"charts": [{"chart_id": p["chart_id"], "symbol": p["symbol"],
                          "t": str(pd.Timestamp(p["t_ns"], tz="UTC").tz_convert(cfg["lock.tz"])),
                          "stratum": p["stratum"], "year_slot": p["year_slot"], "fell_back": p["fell_back"]}
                         for p in picks], "slots": slog}
    (OUT / "selection_detail.json").write_text(json.dumps(detail, indent=1) + "\n")
    # Public: procedure, seed, totals and the SHA-256 of every file, so nothing can change unseen.
    sel = {"seed": cfg["chart_review.seed"], "rule": "rules section 11, Q27 (revised), Q59",
           "procedure": cr.select.__doc__.strip(),
           "strata": cfg["chart_review.strata"], "vote_min": cfg["chart_review.state_vote_min"],
           "candidates": {s: {k: int(v) for k, v in c["stratum"].value_counts().items()} for s, c in cands.items()},
           "charts": len(picks), "fell_back": int(sum(bool(p["fell_back"]) for p in picks)),
           "sealed_files": ["answer_key.json", "key_charts.pdf", "selection_detail.json"],
           "packet_sha256": sha(OUT / "packet.pdf"), "form_sha256": sha(OUT / "form.md"),
           "answer_key_sha256": sha(OUT / "answer_key.json"), "key_charts_sha256": sha(OUT / "key_charts.pdf"),
           "selection_detail_sha256": sha(OUT / "selection_detail.json")}
    (OUT / "selection_log.json").write_text(json.dumps(sel, indent=1) + "\n")
    summary = {"coverage": cov, "split_check": splits, "swing_counts": counts,
               "rules_hash": c5.read_hash_file(), "packet_sha256": sel["packet_sha256"]}
    (ROOT / "results" / "lab5_stage1a_data.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(json.dumps({"packet_sha256": sel["packet_sha256"], "charts": len(picks)}, indent=1))


if __name__ == "__main__":
    main()
