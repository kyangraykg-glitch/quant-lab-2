"""H2 computational remediation: job-isolated, resumable, sealed execution (synthetic data only).

Targeted tests: streaming ledger equivalence, spill sink order, zone-eviction guard, store integrity
(missing / extra / tampered / duplicated / recomputed jobs, broken attempt log, changed implementation) and
recovery (killed job, killed orchestrator, interrupted writes and aggregation). Full-pipeline byte equivalence
against the frozen runner is in hist/H2_VERIFICATION.md (scripted, 40/60/160 sessions and full-scale jobs)."""
from __future__ import annotations

import gzip
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG))
from sss import hist_eval as HE, hist_jobs as HJ  # noqa: E402

N = 40


def _env():
    return {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp"), "PYTHONHASHSEED": "0"}


def _cli(*args, wait=True):
    cmd = [sys.executable, "-W", "ignore", "-m", "sss.hist_jobs", *map(str, args)]
    if wait:
        return subprocess.run(cmd, cwd=PKG, env=_env(), capture_output=True, text=True)
    return subprocess.Popen(cmd, cwd=PKG, env=_env(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            start_new_session=True)


def _tree(d):
    d = Path(d)
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def _events(store):
    return [json.loads(x)["event"] for x in (Path(store) / "ATTEMPTS.jsonl").read_text().splitlines()]


@pytest.fixture(scope="module")
def ref(tmp_path_factory):
    """One uninterrupted job-isolated run (store + output) and the in-memory run_pipeline output."""
    base = tmp_path_factory.mktemp("h2")
    r = _cli("run", base / "store", base / "out", "--synthetic", N, "--no-charts", "--max-concurrent", 2)
    assert r.returncode == 0, r.stderr[-3000:]
    from sss import hist_data as HD
    pr = HD.load_protocol()
    markets, sess, reserved, cfg = HE.synthetic_markets(N)
    allowed, rsid = HE.prepare(markets, sess, reserved, cfg)
    HE.run_pipeline(markets, allowed, rsid, cfg, pr, base / "mem", "synthetic",
                    provenance={"source": "synthetic fixtures (sss.synthetic), no market data", "sessions": len(sess),
                                "reserved_fixture_sessions": [str(x.date()) for x in reserved]},
                    benchmarks=HD.load_benchmarks(pr), charts=False)
    return base


# ------------------------------------------------------------------ equivalence of the infrastructure pieces
def _frozen_events_write(rows, p, pa):
    ev = pd.DataFrame(rows)
    HE._write(ev, p)
    HE._write(ev[ev["kind"].astype(str).str.contains("|".join(HE.AUTH_EVENTS))] if len(ev) else ev, pa)
    return ev.loc[ev["kind"].astype(str).str.contains("|".join(HE.AUTH_EVENTS)), "kind"] \
        .value_counts().to_dict() if len(ev) else {}


def test_streaming_event_writer_byte_identical(tmp_path):
    rng = np.random.default_rng(1)
    rows = []
    for i in range(1000):
        e = {"id": f"X|{i}", "kind": ["touch", "authorization_superseded", "failed_crossing", "window_not_ready"][i % 4],
             "d": 1 if i % 3 else -1, "j": i, "t": 10**18 + i, "ref_version": "" if i % 5 else "Zabc"}
        if i % 7 == 0:
            e["lineage"] = f"L{i}"
        if i > 600:                                    # a column that appears late
            e["renewable"] = bool(i % 2)
        if i % 11 == 0:
            e["significance"] = None
        if i % 13 == 0:
            e["detail"] = {"a": i, "b": [1, 2]}
        if 300 < i < 320:
            e["mixed"] = i if i % 2 else 0.5           # int/float mix
        if i % 17 == 0:
            e["count"] = int(rng.integers(0, 5))       # int with missing rows -> float in the full frame
        rows.append(e)
    def P(tag, name):                                 # same file names (gzip headers carry the name)
        (tmp_path / tag).mkdir(exist_ok=True)
        return tmp_path / tag / name

    ref = _frozen_events_write(rows, P("ref", "events.csv.gz"), P("ref", "auth.csv.gz"))
    for cr in (1, 7, 100, 333, 5000):
        got = HE.write_events(lambda: iter([rows[k:k + 97] for k in range(0, len(rows), 97)]),
                              P(f"s{cr}", "events.csv.gz"), P(f"s{cr}", "auth.csv.gz"), chunk_rows=cr)
        assert got == ref
        for f in ("events.csv.gz", "auth.csv.gz"):
            assert P(f"s{cr}", f).read_bytes() == P("ref", f).read_bytes()
    # empty and auth-free inputs
    assert HE.write_events(lambda: iter([]), P("e", "events.csv.gz"), P("e", "auth.csv.gz")) == \
        _frozen_events_write([], P("f", "events.csv.gz"), P("f", "auth.csv.gz"))
    for f in ("events.csv.gz", "auth.csv.gz"):
        assert P("e", f).read_bytes() == P("f", f).read_bytes()
    plain = [r for r in rows if r["kind"] == "touch"]
    HE.write_events(lambda: iter([plain]), P("g", "events.csv.gz"), P("g", "auth.csv.gz"), chunk_rows=10)
    _frozen_events_write(plain, P("h", "events.csv.gz"), P("h", "auth.csv.gz"))
    for f in ("events.csv.gz", "auth.csv.gz"):
        assert P("g", f).read_bytes() == P("h", f).read_bytes()
    assert gzip.decompress(P("g", "auth.csv.gz").read_bytes()).count(b"\n") == 1     # header only


def test_spill_sink_keeps_order_and_detects_readers(tmp_path, monkeypatch):
    monkeypatch.setattr(HJ, "SPILL_ROWS", 3)
    a, b = HJ.SpillSink(tmp_path, "a"), HJ.SpillSink(tmp_path, "b")
    for i in range(8):
        a.append({"i": i})
    for i in range(2):
        b.append({"i": 100 + i})
    assert list(a) == [] and a.iterated == 1 and len(a.files) == 2
    got = [r["i"] for c in HJ.EventChain([a, b]).chunks() for r in c]
    assert got == list(range(8)) + [100, 101] and len(HJ.EventChain([a, b])) == 10


def test_zone_eviction_aborts_instead_of_recomputing(tmp_path):
    from sss import book as B
    markets, sess, reserved, cfg = HE.synthetic_markets(N)
    inv = B.shared_for(markets["SPY"], cfg)["inv"]
    from sss import references as RF
    orig = RF.Inventory.zones
    HJ.install_wrappers(tmp_path)
    try:
        z5 = inv.zones(50, "inclusive")
        assert inv.zones(50, "strict") is not None and inv.zones(50, "inclusive") is z5
        inv.zones(51)
        assert all(k[0] == 51 for k in inv._cache)
        with pytest.raises(HJ.EvictedZoneAccess):
            inv.zones(50)
    finally:
        HJ.uninstall_wrappers()
    assert RF.Inventory.zones is orig


# ------------------------------------------------------------------ the job store
def test_job_path_equals_in_memory_path(ref):
    assert _tree(ref / "out") == _tree(ref / "mem")


def test_manifest_and_attempts(ref):
    man = HJ.load_manifest(ref / "store")
    assert man["jobs"] == [HE.run_name(*j) for j in HE.jobs(man["groups"])] and len(man["jobs"]) == 16
    ev = _events(ref / "store")
    assert ev[0] == "execution_started" and ev[-1] == "aggregated"
    assert ev.count("job_completed") == 16 and "job_failed" not in ev
    assert HJ.verify_attempts(ref / "store") == len(ev)
    # sealed: the operational log carries no performance fields
    txt = (ref / "store" / "ATTEMPTS.jsonl").read_text()
    assert not any(k in txt for k in ("R_alloc", "expectancy", "profit", "win_rate"))


def _copy(ref, tmp_path):
    shutil.copytree(ref / "store", tmp_path / "store")
    return tmp_path / "store"


def test_aggregation_refuses_incomplete_or_altered_stores(ref, tmp_path):
    s = _copy(ref, tmp_path)
    with pytest.raises(HJ.StoreError, match="already exists"):
        HJ.aggregate_store(s, ref / "out", charts=False)
    # tampered artifact
    jd = HJ.job_dir(s, "primary/contextual/portfolio_M1")
    f = jd / "ledgers" / "trades.csv.gz"
    good = f.read_bytes()
    f.write_bytes(good + b"x")
    with pytest.raises(HJ.StoreError, match="checksum mismatch"):
        HJ.aggregate_store(s, tmp_path / "o1", charts=False)
    f.write_bytes(good)
    # unlisted file
    (jd / "extra.txt").write_text("x")
    with pytest.raises(HJ.StoreError, match="unlisted"):
        HJ.aggregate_store(s, tmp_path / "o2", charts=False)
    (jd / "extra.txt").unlink()
    # job.json naming another job (a duplicate)
    jj = jd / "job.json"
    rec = jj.read_text()
    jj.write_text(rec.replace('"job": "primary/contextual/portfolio_M1"', '"job": "primary/contextual/portfolio_M0"'))
    with pytest.raises(HJ.StoreError, match="names"):
        HJ.aggregate_store(s, tmp_path / "o3", charts=False)
    jj.write_text(rec)
    # an extra, non-manifest job directory
    (s / "jobs" / "primary__contextual__portfolio_M9").mkdir()
    with pytest.raises(HJ.StoreError, match="not manifest jobs"):
        HJ.aggregate_store(s, tmp_path / "o4", charts=False)
    (s / "jobs" / "primary__contextual__portfolio_M9").rmdir()
    # a missing job
    shutil.move(str(jd), str(tmp_path / "moved"))
    with pytest.raises(HJ.StoreError, match="requires all 16"):
        HJ.aggregate_store(s, tmp_path / "o5", charts=False)
    shutil.move(str(tmp_path / "moved"), str(jd))
    # an edited attempt log
    al = s / "ATTEMPTS.jsonl"
    lines = al.read_text().splitlines()
    al.write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    with pytest.raises(HJ.StoreError, match="hash chain"):
        HJ.aggregate_store(s, tmp_path / "o6", charts=False)
    al.write_text("\n".join(lines) + "\n")
    # intact again: aggregation reproduces the output exactly
    HJ.aggregate_store(s, tmp_path / "o7", charts=False)
    assert _tree(tmp_path / "o7") == _tree(ref / "out")


def test_completed_job_never_recomputed_and_changed_code_refused(ref, tmp_path):
    s = _copy(ref, tmp_path)
    r = _cli("job", s, "primary/contextual/setup")
    assert r.returncode != 0 and "never recomputed" in r.stderr
    man = json.loads((s / "MANIFEST.json").read_text())
    man["fingerprints"]["protocol_sha256"] = "0" * 64
    (s / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    r = _cli("resume", s, tmp_path / "o")
    assert r.returncode != 0 and "changed since the manifest" in r.stderr


def _wait_for(store, pred, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        p = Path(store) / "ATTEMPTS.jsonl"
        if p.exists() and pred(_events(store)):
            return
        time.sleep(0.5)
    raise AssertionError("timeout")


def test_recovery_after_killed_orchestrator_and_interrupted_writes(ref, tmp_path):
    s, out = tmp_path / "store", tmp_path / "out"
    p = _cli("run", s, out, "--synthetic", N, "--no-charts", "--max-concurrent", 2, wait=False)
    _wait_for(s, lambda ev: ev.count("job_completed") >= 5)
    os.killpg(p.pid, signal.SIGKILL)                   # orchestrator and its job processes, as on a restart
    p.wait()
    time.sleep(1)
    done_before = HJ.status(s)["completed"]
    assert 5 <= len(done_before) < 16
    # leftovers of interrupted writes: an unpublished job directory and an interrupted aggregation
    pend = HJ.status(s)["pending"][0]
    junk = s / "jobs" / (HJ.safe(pend) + ".tmp")
    junk.mkdir(exist_ok=True)
    (junk / "partial.csv.gz").write_bytes(b"\x1f\x8b partial")
    (s / "aggregate.tmp").mkdir(exist_ok=True)
    r = _cli("resume", s, out, "--no-charts", "--max-concurrent", 2)
    assert r.returncode == 0, r.stderr[-3000:]
    ev = _events(s)
    assert ev.count("discarded_unpublished_tmp") >= 1 and ev.count("resumed") == 1
    assert ev.count("job_completed") + ev.count("job_completed_recovered") == 16 and ev[-1] == "aggregated"
    assert _tree(out) == _tree(ref / "out")
    for n in done_before:                              # completed jobs were not recomputed
        assert sum(1 for x in (s / "ATTEMPTS.jsonl").read_text().splitlines()
                   if json.loads(x)["event"] == "job_started" and json.loads(x).get("job") == n) == 1


def test_recovery_after_killed_job(ref, tmp_path):
    s, out = tmp_path / "store", tmp_path / "out"
    p = _cli("run", s, out, "--synthetic", N, "--no-charts", "--max-concurrent", 1, wait=False)
    _wait_for(s, lambda ev: ev.count("job_started") >= 3)
    last = [json.loads(x) for x in (s / "ATTEMPTS.jsonl").read_text().splitlines()
            if json.loads(x)["event"] == "job_started"][-1]
    try:
        os.kill(last["pid"], signal.SIGKILL)
    except ProcessLookupError:
        pass
    p.wait(timeout=900)
    assert p.returncode == 0
    ev = _events(s)
    assert ev[-1] == "aggregated" and ev.count("job_completed") == 16
    assert _tree(out) == _tree(ref / "out")


def test_second_orchestrator_refused(ref, tmp_path):
    s = _copy(ref, tmp_path)
    fd = HJ._lock(s / "locks" / "orchestrator.lock")
    assert fd is not None
    try:
        r = _cli("resume", s, tmp_path / "o")
        assert r.returncode != 0 and "another orchestrator" in r.stderr
    finally:
        os.close(fd)


def test_large_files_as_parts_and_completion_seals(ref, tmp_path, monkeypatch):
    """Ledgers above PART_BYTES are stored as byte parts and reassembled exactly at aggregation; a job
    published before its completion was logged is recorded on resume; a job.json rewritten consistently with
    its files (or a recomputed job) no longer matches its single completion record and aggregation refuses."""
    s = tmp_path / "store"
    (s / "jobs").mkdir(parents=True)
    shutil.copyfile(ref / "store" / "MANIFEST.json", s / "MANIFEST.json")
    HJ.log_attempt(s, "execution_started", source="synthetic")
    man = HJ.load_manifest(s)
    monkeypatch.setattr(HJ, "PART_BYTES", 64 * 1024)
    from sss import engine as EN, references as RF
    orig = (EN.Engine.__init__, RF.Inventory.zones)
    for name in man["jobs"]:
        HJ.run_job(s, name)
        assert (EN.Engine.__init__, RF.Inventory.zones) == orig     # in-process jobs leave no wrapper behind
        if name != man["jobs"][-1]:                    # the last one: published, completion never logged
            HJ.log_attempt(s, "job_completed", job=name,
                           job_json_sha256=HJ.sha256_file(HJ.job_dir(s, name) / "job.json"))
    jd = HJ.job_dir(s, man["jobs"][0])
    parts = json.loads((jd / "job.json").read_text())["parts"]
    assert "ledgers/events.csv.gz" in parts and len(parts["ledgers/events.csv.gz"]["parts"]) > 1
    assert not (jd / "ledgers" / "events.csv.gz").exists()
    with pytest.raises(HJ.StoreError, match="completion record"):
        HJ.aggregate_store(s, tmp_path / "o0", charts=False)
    HJ.orchestrate(s, tmp_path / "out", charts=False)
    ev = _events(s)
    assert ev.count("job_completed_recovered") == 1 and ev[-1] == "aggregated"
    assert _tree(tmp_path / "out") == _tree(ref / "out")
    # the uncommitted out/runs copies (parts included) are rebuilt exactly from the store
    shutil.rmtree(tmp_path / "out" / "runs")
    assert HJ.rebuild_output(s, tmp_path / "out")["runs_files"] == \
        sum(1 for f in _tree(ref / "out") if f.startswith("runs/"))
    assert _tree(tmp_path / "out") == _tree(ref / "out")
    # a consistent rewrite of one job's files and job.json is refused
    t = HJ.job_dir(s, man["jobs"][1])
    jj = json.loads((t / "job.json").read_text())
    f = t / "aggregate_input.pkl"
    f.write_bytes(f.read_bytes() + b"\0")
    jj["files"]["aggregate_input.pkl"] = HJ.sha256_file(f)
    (t / "job.json").write_text(json.dumps(jj, indent=1, sort_keys=True))
    with pytest.raises(HJ.StoreError, match="completion record"):
        HJ.aggregate_store(s, tmp_path / "o1", charts=False)


# ------------------------------------------------------------------ H3 operational corrections (targeted)
def test_job_processes_run_with_fixed_hash_seed(tmp_path):
    """Correction 1: `-E` made the child ignore PYTHONHASHSEED. Job/aggregation processes now run with the
    seed in effect (identical string hashes across processes) and refuse to run without it."""
    cmd, env = HJ._job_command(["selfcheck"])
    assert "-E" not in cmd and env["PYTHONHASHSEED"] == "0" and set(env) == {"PATH", "HOME", "PYTHONHASHSEED"}
    runs = [json.loads(subprocess.run(cmd, cwd=PKG, env=env, capture_output=True, text=True, check=True).stdout)
            for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]
    assert runs[0]["hash_randomization"] == 0 and runs[0]["pythonhashseed"] == "0"
    old = [json.loads(subprocess.run([sys.executable, "-E", "-s", "-m", "sss.hist_jobs", "selfcheck"], cwd=PKG,
                                     env=env, capture_output=True, text=True, check=True).stdout) for _ in range(2)]
    assert old[0]["hash_randomization"] == 1                  # the defect: the seed was not in effect
    no_seed = {k: v for k, v in env.items() if k != "PYTHONHASHSEED"}
    for args in (["job", str(tmp_path / "s"), "primary/contextual/setup"], ["aggregate", str(tmp_path / "s"),
                                                                            str(tmp_path / "o")]):
        r = subprocess.run([sys.executable, "-s", "-m", "sss.hist_jobs", *args], cwd=PKG, env=no_seed,
                           capture_output=True, text=True)
        assert r.returncode != 0 and "PYTHONHASHSEED=0" in r.stderr


def test_admission_requires_measured_headroom_and_respects_failures():
    """Correction 2: one job first; a second only after a measured completion, within the projected budget,
    never beside a retried job, never above the limit."""
    G = 2**20
    st = {"peak_kb": 0, "container_peak_kb": 0, "measured_jobs": 0, "fails": {}, "limit": 2}
    one = {"a": {"rss": 3 * G, "peak": 3 * G}}
    assert HJ.admit({}, "b", st, 12 * G, 13 * G, 6 * G)                 # the first job always starts
    assert not HJ.admit(one, "b", st, 4 * G, 13 * G, 6 * G)             # nothing measured yet
    st.update(peak_kb=4 * G, measured_jobs=1)
    assert HJ.admit(one, "b", st, 4 * G, 13 * G, 6 * G)                 # 4 - 3 + 4 + 4 = 9 <= 13
    assert not HJ.admit(one, "b", st, 9 * G, 13 * G, 6 * G)             # 9 - 3 + 4 + 4 = 14 > 13
    assert not HJ.admit(one, "b", {**st, "fails": {"b": 1}}, 4 * G, 13 * G, 6 * G)
    assert not HJ.admit(one, "b", {**st, "fails": {"a": 1}}, 4 * G, 13 * G, 6 * G)
    assert not HJ.admit(one, "b", {**st, "limit": 1}, 4 * G, 13 * G, 6 * G)


def test_preemption_lowers_concurrency_once_and_state_survives_resume(ref, tmp_path):
    """Correction 3: a memory preemption lowers the limit permanently (no preemption loop); peaks, failure
    counts and the limit are restored from the attempt log on resume; repeated failures stay stopped."""
    s, out = tmp_path / "store", tmp_path / "out"
    r = _cli("run", s, tmp_path / "unused", "--synthetic", N, "--no-charts", "--max-concurrent", 1)
    # (the CLI run above aggregates too; reuse only its manifest for a fresh store driven in-process)
    s2 = tmp_path / "store2"
    (s2 / "jobs").mkdir(parents=True)
    shutil.copyfile(s / "MANIFEST.json", s2 / "MANIFEST.json")
    HJ.log_attempt(s2, "execution_started", source="synthetic")
    G = 2**20

    def reader():                                         # the container is "over budget" while 2 jobs run
        ev = _events(s2)
        running = ev.count("job_started") - ev.count("job_completed") - ev.count("job_preempted_memory")
        return 20 * G if running >= 2 else 1 * G
    HJ.orchestrate(s2, out, max_concurrent=2, mem_budget_gb=13, charts=False, mem_reader=reader)
    ev = _events(s2)
    assert ev.count("job_preempted_memory") == 1 and ev.count("concurrency_reduced") == 1
    assert ev.count("job_completed") == 16 and ev[-1] == "aggregated"
    assert _tree(out) == _tree(ref / "out")
    st = HJ.scheduler_state(s2, 2)
    assert st["limit"] == 1 and st["measured_jobs"] == 16 and st["peak_kb"] > 0
    # repeated failures recorded in the log keep the execution stopped across resumes
    s3 = _copy(ref, tmp_path / "c3")
    last = HJ.load_manifest(s3)["jobs"][-1]
    shutil.rmtree(HJ.job_dir(s3, last))
    for k in (1, 2):
        HJ.log_attempt(s3, "job_failed", job=last, exit_code=-9, peak_rss_kb=1, failures=k)
    assert HJ.scheduler_state(s3, 2)["fails"] == {last: 2}
    with pytest.raises(HJ.StoreError, match="report the bottleneck"):
        HJ.orchestrate(s3, tmp_path / "o3", charts=False)


def test_sync_pushes_verified_checkpoints_and_package_is_reconstructable(ref, tmp_path, monkeypatch):
    """Corrections 4 and 5: a checkpoint counts only when the remote reports the commit; everything kept out of
    git (runs/ copies, part-stored files) is rebuilt from a clone of the remote alone, byte for byte."""
    def git(*a, cwd=None):
        return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True)
    remote, wt = tmp_path / "remote.git", tmp_path / "wt"
    git("init", "-q", "--bare", str(remote))
    git("init", "-q", "-b", "h3test", str(wt))
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init", cwd=wt)
    git("remote", "add", "origin", str(remote), cwd=wt)
    shutil.copytree(ref / "store", wt / "run" / "store")
    shutil.copytree(ref / "out", wt / "run" / "out")
    monkeypatch.setattr(HJ, "PART_BYTES", 4096)          # force part-stored evidence files
    res = HJ.sync(wt / "run" / "store", wt / "run" / "out", push=True)
    assert res["pushed_verified"] and res["out_parts"] > 0 and res["sealed_files_verified"] > 16
    assert git("status", "--porcelain", cwd=wt).stdout == ""
    clone = tmp_path / "clone"
    git("clone", "-q", "-b", "h3test", str(remote), str(clone))
    assert not (clone / "run" / "out" / "runs").exists()
    got = HJ.rebuild_output(clone / "run" / "store", clone / "run" / "out")
    assert got["verified"] == len((ref / "out" / "SHA256SUMS").read_text().splitlines())
    assert _tree(clone / "run" / "out") == _tree(ref / "out")
    # an unconfirmed push is an error, never a silent success
    git("remote", "set-url", "origin", str(tmp_path / "missing.git"), cwd=wt)
    monkeypatch.setattr(HJ.time, "sleep", lambda x: None)
    with pytest.raises(HJ.StoreError, match="not confirmed"):
        HJ.sync(wt / "run" / "store", push=True)


def test_historical_code_path_with_substituted_data_layer(ref, tmp_path, monkeypatch):
    """The historical branches of job, context and aggregation (never run on synthetic stores) exercised with
    the data layer replaced by the synthetic fixtures: identical run ledgers; input and provenance checks
    (numpy scalars in the provenance compare as the manifest encoded them) refuse changed inputs."""
    from sss import hist_data as HD, inherited as I
    markets, sess, reserved, cfg = HE.synthetic_markets(N)
    dev = tmp_path / "dev"
    root = dev / "data/cache/lab5"
    root.mkdir(parents=True)
    files = {}
    for sym in markets:
        (root / f"{sym}_fixture.bin").write_bytes(sym.encode() * 100)
        files[f"{sym}_fixture.bin"] = HJ.sha256_file(root / f"{sym}_fixture.bin")
    dprov = {sym: {"rows": np.int64(1000 + i), "complete": np.bool_(True), "ratio": np.float64(0.5),
                   "first": pd.Timestamp("2016-01-04 14:30", tz="UTC")} for i, sym in enumerate(markets)}
    pr = HD.load_protocol()
    monkeypatch.setattr(HD, "guard", lambda by, hist=None: pr)
    monkeypatch.setattr(HD, "credential_free", lambda: {})
    monkeypatch.setattr(HD, "data_files", lambda sym: [f"{sym}_fixture.bin"])
    monkeypatch.setattr(HD, "sessions", lambda: sess)
    monkeypatch.setattr(HD, "reserved_sessions", lambda d: reserved)
    monkeypatch.setattr(HD, "build_markets", lambda d, syms, se, c: ({x: markets[x] for x in syms},
                                                                     {x: dprov[x] for x in syms}))
    monkeypatch.setattr(I, "load_config", lambda: cfg)
    groups = {g: [x for x in syms if x in markets] for g, syms in pr["runs"]["groups"].items()}
    s = tmp_path / "store"
    man = HJ.start(s, tmp_path / "out", "historical", groups, {},
                   {"authorized_by": "fixture", "data": dprov, "input_sha256": files}, pr)
    for name in man["jobs"]:
        HJ.run_job(s, name, dev)
        HJ.log_attempt(s, "job_completed", job=name,
                       job_json_sha256=HJ.sha256_file(HJ.job_dir(s, name) / "job.json"))
    HJ.aggregate_store(s, tmp_path / "out", dev, charts=False)
    runs = lambda d: {k: v for k, v in _tree(d).items() if k.startswith("runs/")}     # noqa: E731
    assert runs(tmp_path / "out") == runs(ref / "out") and len(runs(ref / "out")) == 144
    monkeypatch.setattr(HD, "build_markets", lambda d, syms, se, c: (
        {x: markets[x] for x in syms}, {x: {**dprov[x], "rows": np.int64(1)} for x in syms}))
    with pytest.raises(HJ.StoreError, match="provenance differs"):
        HJ.context(man, ["SPY"], dev)
    (root / "SPY_fixture.bin").write_bytes(b"changed")
    with pytest.raises(HJ.StoreError, match="checksum differs"):
        HJ.historical_job_checks(man, dev, ["SPY"])
