"""Trade journal report on a made-up journal (never written to journal/ or results/)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("journal_report", ROOT / "journal" / "report.py")
jr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jr)

HEADER = (ROOT / "journal" / "trades_template.csv").read_text().strip()


def write(tmp_path, rows):
    p = tmp_path / "t.csv"
    p.write_text(HEADER + "\n" + "\n".join(rows) + "\n")
    return p


def row(direction, entry, stop, target, exit_, rf, xf, conf, checks):
    return ",".join(["2026-01-05", "SPY", direction, str(entry), str(stop), str(target), "target", str(exit_),
                     "target", rf, xf, str(conf)] + checks)


def test_r_score_and_groups(tmp_path):
    y8, n8 = ["yes"] * 8, ["no"] * 8
    p = write(tmp_path, [
        row("long", 100, 99, 102, 102, "yes", "yes", 4, y8),          # +2R, score 8
        row("short", 100, 101, 98, 101, "no", "yes", 2, n8),          # -1R, score 0
        row("long", 100, 99, 102, 100.5, "yes", "no", 4, ["yes"] * 6 + ["no"] * 2),  # +0.5R, score 6
    ])
    df = jr.load(p)
    assert list(df.r.round(6)) == [2.0, -1.0, 0.5]
    assert list(df.checklist_score) == [8, 0, 6]
    text = jr.report(df)
    assert "Entry rules followed vs broken" in text and "By confidence" in text and "By checklist score" in text
    assert "fewer than 100 trades" in text
    assert "p-value" not in text.lower()


def test_validation(tmp_path):
    with pytest.raises(ValueError):
        jr.load(write(tmp_path, [row("long", 100, 101, 102, 102, "yes", "yes", 3, ["yes"] * 8)]))  # stop above entry
    with pytest.raises(ValueError):
        jr.load(write(tmp_path, [row("long", 100, 99, 102, 102, "maybe", "yes", 3, ["yes"] * 8)]))
    with pytest.raises(ValueError):
        jr.load(write(tmp_path, [row("long", 100, 99, 102, 102, "yes", "yes", 6, ["yes"] * 8)]))


def test_empty_template_reports_no_trades():
    assert "No complete trades yet" in jr.report(jr.load(ROOT / "journal" / "trades_template.csv"))


def test_incomplete_rows_listed_not_counted(tmp_path):
    p = write(tmp_path, [
        row("long", 100, 99, 102, 102, "yes", "yes", 4, ["yes"] * 8),
        row("long", 100, "", "", 101, "", "no", "", [""] * 8),
    ])
    df = jr.load(p)
    assert len(df) == 1 and df.attrs["incomplete"][0]["line"] == 3
    text = jr.report(df)
    assert "Incomplete rows left out of every number below: 1" in text and "stop" in text
