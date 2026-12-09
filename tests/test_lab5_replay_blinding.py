"""Protocol deviation PD1: no report may list replay episode ids by fitting or held-out group.

The owner must not learn which official episodes are in which half. Reports give counts only.
Exempt: the ledger and the sealed map and manifest, which are the protected records themselves
(read only by gated scripts), and the defect log, which names the episode a defect was seen in
without naming its group.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lab5 import replay_agreement as ra

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"\b[ER][0-9]{2}\b")
GROUP = re.compile(r"fit(ting)?\b|held[- ]?out|holdout|test half|in[- ]sample", re.I)
EXEMPT = {"results/lab5_ledger.json", "results/lab5_replay_manifest.json",
          "results/lab5_replay_official_map.json", "docs/lab5_replay_defects.md"}
FULL_SET = re.compile(r"\bE01 to E20\b")
# Reports computed on one half only: any episode id in them reveals membership.
HALF_REPORTS = ["docs/lab5_replay_fit_review.md", "results/lab5_replay_fit_review.json",
                "docs/lab5_candidate_rules_draft.md", "results/lab5_candidate_rules_insample.json"]


def _reports():
    for pat in ("docs/*lab5*.md", "results/lab5_*.json", "results/lab5_*.md"):
        for p in ROOT.glob(pat):
            rel = p.relative_to(ROOT).as_posix()
            if rel not in EXEMPT:
                yield rel, p.read_text(encoding="utf-8")


def test_half_specific_reports_name_no_episode():
    for rel in HALF_REPORTS:
        p = ROOT / rel
        if p.exists():
            assert not ID.findall(p.read_text(encoding="utf-8")), rel


def test_no_report_line_pairs_an_episode_id_with_a_group():
    bad = []
    for rel, text in _reports():
        for n, line in enumerate(text.splitlines(), 1):
            if GROUP.search(line) and ID.search(FULL_SET.sub("", line)):
                bad.append(f"{rel}:{n}")
    assert not bad, bad


def test_blind_labels_hide_ids_and_their_order():
    logs = {e: {"episode": e, "records": [{"seq": i}]} for i, e in enumerate(["E01", "E02", "E03", "E04"])}
    lab = ra.blind_labels(logs)
    assert sorted(lab.values()) == ["ep-01", "ep-02", "ep-03", "ep-04"]
    assert not any(ID.search(v) for v in lab.values())
    assert lab == ra.blind_labels(dict(reversed(list(logs.items()))))   # independent of input order


def test_evaluate_output_has_counts_not_membership():
    src = (ROOT / "lab5" / "replay_agreement.py").read_text(encoding="utf-8")
    assert '"fit_episodes"' not in src and '"held_out_episodes"' not in src
    assert '"n_fit_episodes"' in src and '"n_held_out_episodes"' in src


def test_committed_half_outputs_use_blind_labels():
    fr = json.loads((ROOT / "results" / "lab5_replay_fit_review.json").read_text(encoding="utf-8"))
    assert "episodes" not in fr and all(k.startswith("ep-") for k in fr["per_episode"])
    ins = json.loads((ROOT / "results" / "lab5_candidate_rules_insample.json").read_text(encoding="utf-8"))
    for c in ins["candidates"].values():
        assert all(r["episode"].startswith("ep-") for r in c["per_decision"])
