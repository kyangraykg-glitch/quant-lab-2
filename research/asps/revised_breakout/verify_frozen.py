"""Frozen-file verification for the revised breakout package (no market data is opened).

1. Every committed checksum manifest under research/asps (outside this directory) is re-verified.
   Entries that point at market data (data/, dev/, *.csv.gz, *.pkl, the re-download manifests) are
   reported as skipped and never opened.
2. git: no file outside research/asps/revised_breakout differs from the audit baseline commit.
3. The same check against the revision-1 package commit (REV1 = aa47ea8).
4. The same check against the revision-2 package commit (REV2 = 1ff017e).
5. This package's spec records (never overwritten): spec.sha256 must equal the revision-1 spec as committed at REV1;
   spec_rev2.sha256 must equal the revision-2 spec as committed at REV2; the record named by spec.json
   revision.record must equal the current spec.json.
6. The frozen capped benchmark results file must match the sha256 pinned in spec.json (benchmark.sha256).
Writes a plain-text log to stdout; exit status 1 on any mismatch."""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parents[1]
BASELINE = "6a69f0b"
REV1 = "aa47ea8"
REV2 = "1ff017e"
LEDGER = "docs/research_ledger.md"
MANIFESTS = ["SHA256SUMS", "adaptive_cycle/freeze.sha256", "adaptive_playbook_v1/evidence/SHA256SUMS",
             "adaptive_playbook_v1/freeze.sha256", "continuation/final_freeze.sha256",
             "execution_foundation/contract.sha256", "foundation_source.sha256",
             "source/continuation_rules.sha256", "source/results/strategy_v2_prospective_protocol.sha256",
             "source/results/strategy_v2_rules.sha256", "source/results/strategy_v3_rules.sha256",
             "source/results/strategy_v4_rules.sha256"]
SKIP_MANIFESTS = {"adaptive_playbook_v1/data_verification/REDOWNLOAD_CONTENT_SHA256SUMS": "market data manifest",
                  "adaptive_playbook_v1/data_verification/REDOWNLOAD_GZ_SHA256SUMS": "market data manifest",
                  "playbook_review/IWM_SHA256SUMS": "market data manifest"}


def market_data(rel: str) -> bool:
    return rel.startswith(("data/", "dev/")) or "/data/" in rel or rel.endswith((".csv.gz", ".pkl", ".parquet"))


def main() -> int:
    bad = 0
    for man, why in SKIP_MANIFESTS.items():
        print(f"SKIP manifest {man}: {why} (not opened)")
    for man in MANIFESTS:
        mp = ASPS / man
        ok = sk = miss = fail = pre = 0
        for line in mp.read_text().splitlines():
            if not line.strip():
                continue
            h, rel = line.split(None, 1)
            rel = rel.lstrip("*").strip()
            if market_data(rel):
                sk += 1
                continue
            cands = [mp.parent / rel, ASPS / rel, ASPS / "source" / rel, REPO / rel]
            f = next((c for c in cands if c.is_file()), None)
            if f is None:
                miss += 1
                print(f"  MISSING {man}: {rel}")
                continue
            if hashlib.sha256(f.read_bytes()).hexdigest() == h:
                ok += 1
                continue
            same = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", BASELINE, "--", str(f)]).returncode == 0
            if same:
                pre += 1
                print(f"  PRE-EXISTING {man}: {rel} (differs from the manifest but identical to baseline {BASELINE})")
            else:
                fail += 1
                print(f"  MISMATCH {man}: {rel} (changed since baseline {BASELINE})")
        bad += fail + miss
        print(f"{man}: ok={ok} mismatch={fail} pre_existing={pre} missing={miss} skipped_market_data={sk}")
    ex = [":(exclude)research/asps/revised_breakout", f":(exclude){LEDGER}"]
    diff = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", BASELINE, "--", ".", *ex],
                          capture_output=True, text=True, check=True).stdout
    untracked = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", ".", *ex],
                               capture_output=True, text=True, check=True).stdout
    base = subprocess.run(["git", "-C", str(REPO), "show", f"{BASELINE}:{LEDGER}"], capture_output=True,
                          check=True).stdout
    append_only = (REPO / LEDGER).read_bytes().startswith(base)
    print(f"{LEDGER} (append-only living log): baseline content is a prefix: {append_only}")
    bad += not append_only
    print(f"git diff vs {BASELINE} outside revised_breakout: {'none' if not diff.strip() else diff.strip()}")
    diff1 = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", REV1, "--", ".", *ex],
                           capture_output=True, text=True, check=True).stdout
    print(f"git diff vs {REV1} outside revised_breakout: {'none' if not diff1.strip() else diff1.strip()}")
    bad += bool(diff1.strip())
    base1 = subprocess.run(["git", "-C", str(REPO), "show", f"{REV1}:{LEDGER}"], capture_output=True, check=True).stdout
    ok1 = (REPO / LEDGER).read_bytes().startswith(base1)
    print(f"{LEDGER}: revision-1 content is a prefix: {ok1}")
    bad += not ok1
    print(f"git status outside revised_breakout: {'clean' if not untracked.strip() else untracked.strip()}")
    bad += bool(diff.strip()) + bool(untracked.strip())
    rel = HERE.relative_to(REPO).as_posix()
    rec1 = (HERE / "spec.sha256").read_text().split()[0]
    rec1_committed = subprocess.run(["git", "-C", str(REPO), "show", f"{REV1}:{rel}/spec.sha256"], capture_output=True,
                                    text=True, check=True).stdout.split()[0]
    spec1 = subprocess.run(["git", "-C", str(REPO), "show", f"{REV1}:{rel}/spec.json"], capture_output=True,
                           check=True).stdout
    g1 = hashlib.sha256(spec1).hexdigest()
    print(f"spec.sha256 (revision 1) unchanged since {REV1}: {rec1 == rec1_committed}; "
          f"revision-1 spec.json at {REV1} sha256 {g1} {'matches' if g1 == rec1 else 'DOES NOT MATCH'}")
    bad += (rec1 != rec1_committed) + (g1 != rec1)
    diff2 = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", REV2, "--", ".", *ex],
                           capture_output=True, text=True, check=True).stdout
    print(f"git diff vs {REV2} outside revised_breakout: {'none' if not diff2.strip() else diff2.strip()}")
    bad += bool(diff2.strip())
    base2 = subprocess.run(["git", "-C", str(REPO), "show", f"{REV2}:{LEDGER}"], capture_output=True, check=True).stdout
    ok2 = (REPO / LEDGER).read_bytes().startswith(base2)
    print(f"{LEDGER}: revision-2 content is a prefix: {ok2}")
    bad += not ok2
    rec2 = (HERE / "spec_rev2.sha256").read_text().split()[0]
    rec2_committed = subprocess.run(["git", "-C", str(REPO), "show", f"{REV2}:{rel}/spec_rev2.sha256"],
                                    capture_output=True, text=True, check=True).stdout.split()[0]
    spec2 = subprocess.run(["git", "-C", str(REPO), "show", f"{REV2}:{rel}/spec.json"], capture_output=True,
                           check=True).stdout
    g2 = hashlib.sha256(spec2).hexdigest()
    print(f"spec_rev2.sha256 (revision 2) unchanged since {REV2}: {rec2 == rec2_committed}; "
          f"revision-2 spec.json at {REV2} sha256 {g2} {'matches' if g2 == rec2 else 'DOES NOT MATCH'}")
    bad += (rec2 != rec2_committed) + (g2 != rec2)
    import json
    sp = json.loads((HERE / "spec.json").read_text())
    for prev in sp["revision"].get("previous", []):
        if prev["n"] < 3:
            continue                                             # revisions 1 and 2 are checked above
        rn, cm = prev["record"], prev["commit"]
        recn = (HERE / rn).read_text().split()[0]
        recn_c = subprocess.run(["git", "-C", str(REPO), "show", f"{cm}:{rel}/{rn}"], capture_output=True,
                                text=True, check=True).stdout.split()[0]
        specn = subprocess.run(["git", "-C", str(REPO), "show", f"{cm}:{rel}/spec.json"], capture_output=True,
                               check=True).stdout
        gn = hashlib.sha256(specn).hexdigest()
        print(f"{rn} (revision {prev['n']}) unchanged since {cm}: {recn == recn_c}; spec.json at {cm} sha256 {gn} "
              f"{'matches' if gn == recn else 'DOES NOT MATCH'}")
        bad += (recn != recn_c) + (gn != recn)
    rec_name = sp["revision"]["record"]
    want = (HERE / rec_name).read_text().split()[0]
    got = hashlib.sha256((HERE / "spec.json").read_bytes()).hexdigest()
    print(f"spec.json (revision {sp['revision']['n']}) sha256 {got} {'matches' if got == want else 'DOES NOT MATCH'} "
          f"{rec_name}")
    bad += got != want
    bp = (HERE / sp["benchmark"]["results_path"]).resolve()
    bg = hashlib.sha256(bp.read_bytes()).hexdigest()
    print(f"frozen capped benchmark {bp.relative_to(REPO)} sha256 {bg} "
          f"{'matches' if bg == sp['benchmark']['sha256'] else 'DOES NOT MATCH'} spec.json benchmark.sha256")
    bad += bg != sp["benchmark"]["sha256"]
    rec_ev = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", "5894182", "--",
                             str(bp.parent.relative_to(REPO))], capture_output=True, text=True, check=True).stdout
    print(f"frozen capped benchmark evidence directory unchanged since 5894182: {not rec_ev.strip()}")
    bad += bool(rec_ev.strip())
    print("RESULT:", "PASS" if not bad else "FAIL")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
