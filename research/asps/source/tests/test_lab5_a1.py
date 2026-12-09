"""Amendment A1 (rules Q63): the review status, the disabled scorer, the sealed files unchanged
(checked by hash only, never by content) and the detector hashes still provisional."""
from __future__ import annotations

import hashlib
import json

import pytest

from lab5 import config as c5

ROOT = c5.ROOT
CFG = c5.load()


def _ledger():
    return json.loads((ROOT / "results" / "lab5_ledger.json").read_text())


def test_review_status_superseded():
    led = _ledger()
    assert led["stage1a_review_status"] == "incomplete_superseded"
    assert led["stage1a_detector_hashes"]["status"] == "provisional"
    assert led["stage1a_detector_hashes"]["validated"] is False
    assert CFG["chart_review.review_status"] == "incomplete_superseded"


def test_scorer_refuses_before_reading_anything(tmp_path):
    from scripts import lab5_chartreview_score as sc
    missing = tmp_path / "does_not_exist"
    with pytest.raises(SystemExit) as e:
        sc.main(["--form", str(missing), "--key", str(missing), "--log", str(missing), "--out", str(missing)])
    assert "Amendment A1" in str(e.value)
    assert not missing.exists()


def test_scorer_refuses_without_a_named_amendment():
    from scripts import lab5_chartreview_score as sc
    class C(dict):
        pass
    with pytest.raises(SystemExit):
        sc.check_enabled(C({"chart_review.scoring_enabled": True, "chart_review.scoring_reenabled_by": None}))
    with pytest.raises(SystemExit):
        sc.check_enabled(C({"chart_review.scoring_enabled": False, "chart_review.scoring_reenabled_by": "A9"}))
    sc.check_enabled(C({"chart_review.scoring_enabled": True, "chart_review.scoring_reenabled_by": "A9"}))


def test_sealed_files_unchanged_by_hash():
    rec = _ledger()["amendment_a1"]["sealed_files_sha256"]
    for path, digest in rec.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest


def test_thresholds_kept_unchanged():
    th = CFG["chart_review.thresholds"]
    assert (th["major_recall"], th["major_precision"], th["trend_state_agreement"],
            th["protected_level_agreement"]) == (0.70, 0.70, 0.75, 0.60)


def test_ledger_allocations_proposed():
    assert CFG["ledgers.A.fwer"] + CFG["ledgers.B.fwer"] == pytest.approx(CFG["ledgers.fwer_combined"])
    for k in ("A", "B"):                        # Amendment A2: 2.5% each, 70/30 split
        hs = CFG[f"ledgers.{k}.holm_split"]
        assert hs["P"] + hs["I"] == pytest.approx(CFG[f"ledgers.{k}.fwer"])
        assert hs["P"] / hs["I"] == pytest.approx(0.035 / 0.015)
    assert CFG["ledgers.status"].startswith("approved_a2")
