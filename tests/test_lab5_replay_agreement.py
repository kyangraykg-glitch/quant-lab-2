"""Part 5 rule-elicitation evaluation, on synthetic episodes and synthetic hash-chained logs only.
No official episode, log or manifest is read by these tests."""
from __future__ import annotations

import hashlib
import json

import pytest

from lab5 import config as c5
from lab5 import replay_agreement as ra
from scripts import lab5_replay_agreement as cli
from scripts.lab5_replay_verify import GENESIS, canon

CFG = c5.load()
SESSION_OPEN, SESSION_CLOSE = 570, 960


def _bars(tf_min, sessions, price=lambda g: 100.0, width=1.0):
    out = {k: [] for k in ("s", "t", "e", "o", "h", "l", "c")}
    for s in sessions:
        for t in range(SESSION_OPEN, SESSION_CLOSE, tf_min):
            p = price(ra.G(s, t))
            for k, v in zip(("s", "t", "e", "o", "h", "l", "c"), (s, t, t + tf_min, p, p + width, p - width, p)):
                out[k].append(v)
    return out


def episode(eid, slope=0.0):
    ss = list(range(-3, 0)) + [1, 2]
    f = lambda g: 100.0 + slope * (g - ra.G(1, SESSION_OPEN)) / 60.0
    return {"id": eid, "kind": "official", "bars": {"15m": _bars(15, ss, f), "1h": _bars(60, ss, f)}}


class Log:
    def __init__(self, eid):
        self.eid, self.records, self.clock = eid, [], ra.G(1, SESSION_OPEN + 30)

    def add(self, action, params, clock=None):
        prev = self.records[-1]["hash"] if self.records else GENESIS
        c = {"seq": len(self.records), "clock": clock or self.clock, "clock_label": "x", "wall": "w",
             "action": action, "params": params, "snapshot": {"position": None, "queue": [], "ended": False}}
        self.records.append({**c, "prev": prev, "hash": hashlib.sha256((prev + canon(c)).encode()).hexdigest()})
        return len(self.records) - 1

    def out(self):
        return {"schema": "lab5-replay-log-1", "episode": self.eid, "kind": "official",
                "head": self.records[-1]["hash"], "records": self.records}


def make_log(eid, labels, stop=99.0, target=102.0, fill=100.0, drawings=()):
    lg = Log(eid)
    lg.add("start", {"episode": eid})
    for i, lab in enumerate(labels):
        cp = f"S1-c{i}"
        if lab.startswith("enter"):
            seq = lg.add("enter", {"dir": 1 if lab == "enter_long" else -1, "checkpoint": cp, "stop": stop, "target": target})
            lg.add("fill", {"kind": "entry", "price": fill, "order_seq": seq})
        elif lab == "exit":
            lg.add("exit", {"checkpoint": cp, "text": "x"})
        else:
            lg.add("decide", {"checkpoint": cp, "kind": lab, "text": "x"})
    for i, (kind, pts) in enumerate(drawings):
        lg.add("draw_create", {"id": f"d{i}", "kind": kind, "points": pts, "tf": "5m"})
    return lg.out()


class Copycat:
    """A test rule that answers whatever its table says, by checkpoint."""
    def __init__(self, table, levels=(), anchors=(), prices=None):
        self.table, self.lv, self.an, self.pr, self.seen = table, list(levels), list(anchors), prices or {}, None

    def fit(self, rows, logs, episodes):
        self.seen = sorted(logs)
        return None

    def decide(self, model, row, ep):
        return {"label": self.table.get((row["episode"], row["checkpoint"]), "wait"), **self.pr}

    def levels(self, model, ep):
        return {"levels": self.lv, "anchors": self.an}


SPLIT = {"A": "fit", "B": "fit", "C": "held_out", "D": "held_out"}
EPS = {k: episode(k, slope=0.1) for k in SPLIT}


def test_fit_sees_fitting_half_only_and_scores_held_out_only():
    logs = {k: make_log(k, ["wait", "skip"]) for k in SPLIT}
    rule = Copycat({})
    out = ra.evaluate(CFG, logs, EPS, SPLIT, rule)
    assert rule.seen == ["A", "B"]
    assert out["held_out_episodes"] == ["C", "D"] and out["n_decisions"] == 4


def test_overlapping_split_refused():
    with pytest.raises(ValueError):
        ra.evaluate(CFG, {}, EPS, _overlap(), Copycat({}))


def _overlap():
    class D(dict):
        def items(self):
            return [("A", "fit"), ("A", "held_out")]
    return D()


def test_perfect_rule_and_baselines():
    labels = {"C": ["enter_long", "wait", "skip"], "D": ["wait", "wait", "enter_short"]}
    logs = {"A": make_log("A", ["wait", "wait", "skip"]), "B": make_log("B", ["wait"]),
            **{k: make_log(k, v) for k, v in labels.items()}}
    table = {(k, f"S1-c{i}"): lab for k, v in labels.items() for i, lab in enumerate(v)}
    out = ra.evaluate(CFG, logs, EPS, SPLIT, Copycat(table, prices={"stop": 99.0, "target": 102.0}))
    assert out["agreement"] == 1.0 and out["agreement_fine_labels"] == 1.0
    b = out["baselines"]
    assert b["majority_class"] == pytest.approx(3 / 6)          # fitting-half majority is wait
    assert b["always_wait"] == pytest.approx(3 / 6) and b["always_skip"] == pytest.approx(1 / 6)
    # the 1h trend is up (slope > 0), so the trend baseline says enter at every checkpoint
    assert b["trend_1h_direction"] == pytest.approx(2 / 6)
    assert out["long_accuracy"] == {"n": 1, "accuracy": 1.0} and out["short_accuracy"] == {"n": 1, "accuracy": 1.0}
    assert out["per_class"]["enter"]["recall"] == 1.0 and out["per_class"]["enter"]["balanced_accuracy"] == 1.0
    assert out["prices"]["stop"]["within_tolerance"] == 1.0 and out["prices"]["stop"]["n"] == 2
    assert out["prices"]["entry"]["n"] == 0                       # the rule gave no entry price


def test_per_class_metrics_by_hand():
    y = ["enter", "enter", "wait", "skip", "wait"]
    p = ["enter", "wait", "wait", "enter", "skip"]
    m = ra.one_vs_rest(y, p, "enter")
    assert m["precision"] == 0.5 and m["recall"] == 0.5
    assert m["balanced_accuracy"] == pytest.approx((0.5 + 2 / 3) / 2)
    assert ra.one_vs_rest(y, p, "skip")["recall"] == 0.0
    assert ra.one_vs_rest(["wait"], ["wait"], "enter")["recall"] is None


def test_wrong_direction_counts_against_long_accuracy():
    logs = {"A": make_log("A", ["wait"]), "B": make_log("B", ["wait"]),
            "C": make_log("C", ["enter_long"]), "D": make_log("D", ["enter_long"])}
    out = ra.evaluate(CFG, logs, EPS, SPLIT, Copycat({("C", "S1-c0"): "enter_short", ("D", "S1-c0"): "enter_long"}))
    assert out["agreement"] == 1.0                                # coarse labels both say enter
    assert out["agreement_fine_labels"] == 0.5
    assert out["long_accuracy"] == {"n": 2, "accuracy": 0.5}


def test_atr15_and_level_tolerance():
    ep = episode("F", slope=0.0)
    g = ra.G(1, SESSION_OPEN + 30)
    assert ra.atr15_at(ep, g) == pytest.approx(2.0)                # flat bars of range 2, no gaps
    tol = CFG["replay.agreement.level_atr15"] * 2.0                 # 0.5
    m = ra.match_levels([100.0, 101.0], [100.4, 100.6, 105.0], tol)
    assert m["matched"] == 2 and m["recall"] == 1.0 and m["precision"] == pytest.approx(2 / 3)
    assert ra.match_levels([100.0], [100.6], tol)["matched"] == 0


def test_drawings_undo_redo_delete():
    lg = Log("C")
    lg.add("draw_create", {"id": "d0", "kind": "hline", "points": [{"g": 1, "p": 100.0}]})
    lg.add("draw_create", {"id": "d1", "kind": "hline", "points": [{"g": 1, "p": 101.0}]})
    lg.add("undo", {})
    lg.add("draw_edit", {"id": "d0", "before": [{"g": 1, "p": 100.0}], "after": [{"g": 1, "p": 99.0}]})
    lg.add("redo", {})                                              # redo stack was cleared by the edit
    lg.add("draw_create", {"id": "d2", "kind": "trend", "points": [{"g": 1, "p": 98.0}, {"g": 5, "p": 99.0}]})
    lg.add("draw_delete", {"id": "d2"})
    lg.add("undo", {})                                              # d2 comes back
    d = {x["id"]: x for x in ra.drawings_at_end(lg.out())}
    assert sorted(d) == ["d0", "d2"] and d["d0"]["points"][0]["p"] == 99.0
    assert ra.level_prices(list(d.values())) == [99.0] and len(ra.anchors(list(d.values()))) == 2


def test_anchor_agreement_uses_time_and_price():
    g0 = ra.G(1, SESSION_OPEN)
    owner = [{"g": g0, "p": 100.0}, {"g": g0 + 600, "p": 101.0}]
    rule = [{"g": g0 + 60, "p": 100.1}, {"g": g0 + 600 + 240, "p": 101.0}]
    m = ra.match_anchors(owner, rule, 0.5, CFG["replay.agreement.anchor_bars"] * 60)
    assert m["matched"] == 1


def test_cli_refuses_before_official_replay_completed(tmp_path, monkeypatch):
    # The real ledger has been marked complete since 2026-12-09; the refusal is tested on a copy without the flag.
    ledger = json.loads(cli.LEDGER.read_text())
    ledger["replay"].pop(CFG["replay.agreement_completed_flag"], None)
    with pytest.raises(cli.Refused, match="not complete"):
        cli.gate(CFG, ledger)
    fake = tmp_path / "ledger.json"
    fake.write_text(json.dumps(ledger))
    monkeypatch.setattr(cli, "LEDGER", fake)
    with pytest.raises(SystemExit):
        cli.main(["--logs", str(tmp_path), "--rule", "nonexistent:X"])   # refused before the rule is imported


def test_cli_end_to_end_on_synthetic(tmp_path):
    ledger = {"replay": {CFG["replay.agreement_completed_flag"]: True, "holdout_split_by_id": SPLIT}}
    ld, ed = tmp_path / "logs", tmp_path / "eps"
    ld.mkdir(); ed.mkdir()
    for k in SPLIT:
        (ld / f"{k}.json").write_text(json.dumps(make_log(k, ["wait", "enter_long"])))
        (ed / f"{k}.json").write_text(json.dumps(EPS[k]))
    out = cli.run(CFG, ledger, ld, Copycat({}), ed)
    assert out["n_decisions"] == 4 and out["agreement"] == 0.5 and out["excluded_practice_logs"] == []


def test_cli_maps_neutral_ids_and_excludes_practice(tmp_path):
    ledger = {"replay": {CFG["replay.agreement_completed_flag"]: True, "holdout_split_by_id": SPLIT}}
    ld, ed = tmp_path / "logs", tmp_path / "eps"
    ld.mkdir(); ed.mkdir()
    id_map = {"E01": "A", "E02": "B", "E03": "C", "E04": "D"}
    for e, k in id_map.items():
        (ld / f"{e}.json").write_text(json.dumps(make_log(e, ["wait", "enter_long"])))
        (ed / f"{k}.json").write_text(json.dumps(EPS[k]))
    pr = make_log("P1", ["enter_long", "enter_long"]); pr["kind"] = "practice"
    (ld / "P1.json").write_text(json.dumps(pr))
    rule = Copycat({})
    out = cli.run(CFG, ledger, ld, rule, ed, id_map)
    assert out["excluded_practice_logs"] == ["P1"] and rule.seen == ["A", "B"]
    assert out["held_out_episodes"] == ["C", "D"] and out["n_decisions"] == 4


def test_cli_refuses_tampered_and_foreign_logs(tmp_path):
    ledger = {"replay": {CFG["replay.agreement_completed_flag"]: True, "holdout_split_by_id": SPLIT}}
    lg = make_log("C", ["wait"])
    lg["records"][1]["params"]["kind"] = "skip"
    (tmp_path / "C.json").write_text(json.dumps(lg))
    with pytest.raises(cli.Refused, match="hash-chain"):
        cli.load_logs(tmp_path, SPLIT)
    (tmp_path / "C.json").write_text(json.dumps(make_log("P1", ["wait"])))
    with pytest.raises(cli.Refused, match="not an official"):
        cli.load_logs(tmp_path, SPLIT)


def test_no_single_stopping_number():
    logs = {k: make_log(k, ["wait"]) for k in SPLIT}
    out = ra.evaluate(CFG, logs, EPS, SPLIT, Copycat({}))
    assert "stopping criterion" in out["note"] and "pass" not in json.dumps(out).lower()


def test_episode_level_decisions_counted_and_auto_checkpoints_not():
    lg = Log("E")
    lg.add("start", {"episode": "E"})
    lg.add("decide", {"checkpoint": None, "kind": "wait", "text": "x"})
    lg.add("decide", {"checkpoint": "S1-first_bar", "kind": "wait", "text": "x"})
    seq = lg.add("enter", {"dir": -1, "checkpoint": None, "stop": 101.0, "target": 98.0, "plannedEntry": 99.5})
    lg.add("autoplay", {"text": "play to end"})
    lg.add("auto_checkpoint", {"checkpoint": "S1-10:00"})
    lg.add("fill", {"kind": "entry", "price": 99.5, "order_seq": seq})
    lg.add("auto_checkpoint", {"checkpoint": "S1-14:00"})
    lg.add("decide", {"checkpoint": None, "kind": "skip", "text": "x"})
    log = lg.out()
    rows = ra.decisions(log)
    assert [(r["level"], r["checkpoint"], r["label"]) for r in rows] == [
        ("episode", None, "wait"), ("checkpoint", "S1-first_bar", "wait"),
        ("episode", None, "enter_short"), ("episode", None, "skip")]
    assert rows[2]["entry"] == 99.5 and rows[2]["planned_entry"] == 99.5
    assert ra.auto_passed(log) == ["S1-10:00", "S1-14:00"]


def test_evaluate_reports_decision_levels_and_auto_passes():
    logs = {k: make_log(k, ["wait"]) for k in SPLIT}
    for k in ("C", "D"):
        lg = Log(k)
        lg.add("start", {"episode": k})
        lg.add("decide", {"checkpoint": None, "kind": "skip", "text": "x"})
        lg.add("auto_checkpoint", {"checkpoint": "S1-c0"})
        logs[k] = lg.out()
    out = ra.evaluate(CFG, logs, EPS, SPLIT, Copycat({}))
    assert out["n_decisions"] == 2
    assert out["n_decisions_by_level"] == {"checkpoint": 0, "episode": 2}
    assert out["n_checkpoints_skipped_over_by_play_to_end"] == 2
