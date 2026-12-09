"""The fitting-half review opens fitting-half logs only (synthetic logs; no official file is read)."""
from __future__ import annotations

import json

from lab5 import config as c5
from scripts import lab5_replay_fit_review as fr
from tests.test_lab5_replay_agreement import make_log


def test_only_fitting_half_logs_are_opened(tmp_path, monkeypatch):
    split = {"R1": "fit", "R2": "held_out"}
    id_map = {"E01": "R1", "E02": "R2"}
    log = make_log("E01", ["wait"])
    (tmp_path / "E01.json").write_text(json.dumps(log))   # no E02 file: opening it would fail
    monkeypatch.setattr(fr, "LOG_DIR", tmp_path)
    out = fr.fit_logs(c5.load(), split, id_map)
    assert list(out) == ["E01"]
