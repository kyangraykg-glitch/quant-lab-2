"""Job-isolated, resumable execution of the 16 predefined SSS C2 evaluation runs (H2 computational remediation).

The frozen runner (hist_eval.execute) kept all 16 run results in one process and wrote nothing until the end:
one lost worker hung `Pool.map`, and memory accumulated across runs. Here every predefined run is a JOB in a
fresh process; its outputs are written to `<store>/jobs/<id>.tmp/` and published by one atomic rename to
`<store>/jobs/<id>/`. A completed job is never recomputed. After a crash or container restart, `--resume`
verifies the manifest and every completed job, discards unpublished `.tmp` directories and runs only the jobs
not yet complete. When all 16 are complete, ONE aggregation (hist_eval.aggregate, the frozen statistics) writes
the evaluation output directory, atomically.

Trading behaviour is not touched: the strategy modules (engine, plan, references, book, execution, perception,
structure, types) are unchanged. Two runner-level wrappers, installed in job processes only, bound memory:
  * events spill   each engine's `events` list is replaced by an append-only sink that writes fixed-size
                   chunks to disk in emission order (the engine only appends; book.run's single collection
                   pass receives nothing and the runner reads the sinks in engine order instead);
  * zone eviction  Inventory.zones keeps only the cache entries of the current bar; a request for an evicted
                   bar aborts the job (EvictedZoneAccess) instead of recomputing, so the `_log` side effect
                   cannot repeat and behaviour cannot change silently.
Both are proven byte-identical to the frozen path (tests/test_hist_jobs.py, hist/H2_VERIFICATION.md).

Integrity: a fixed job manifest (the 16 IDs of hist_eval.jobs, in order) with protocol, frozen-record,
dependency, code and input fingerprints; a hash-chained append-only ATTEMPTS.jsonl; aggregation refuses unless
exactly the manifest jobs are present, each once, with verified artifact checksums. Job processes and the
orchestrator log operational facts only (IDs, durations, memory, exit codes, checksums), never performance.

    python -m sss.hist_jobs run STORE OUT (--synthetic N | --historical --dev DIR --authorized-by NAME)
                                          [--max-concurrent 3] [--mem-budget-gb 13] [--job-estimate-gb 6]
    python -m sss.hist_jobs resume STORE OUT [--dev DIR --authorized-by NAME] [...]
    python -m sss.hist_jobs status STORE              # operational status only
    python -m sss.hist_jobs sync STORE [--push]       # commit completed (sealed) jobs to git
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import hist_data as HD

PKG = HD.PKG
PART_BYTES = 45 * 2**20            # files above this are stored as byte parts (GitHub refuses > 100 MB)
SPILL_ROWS = 100_000
POLL_S = 2.0


class StoreError(SystemExit):
    pass


class EvictedZoneAccess(AssertionError):
    pass


# ====================================================================== memory-bounding wrappers (job processes)
class SpillSink:
    """Append-only replacement for Engine.events. Rows are pickled in chunks of SPILL_ROWS, in order."""

    def __init__(self, root, tag):
        self.root, self.tag = Path(root), tag
        self.buf, self.files, self.n, self.iterated = [], [], 0, 0
        self.root.mkdir(parents=True, exist_ok=True)

    def append(self, e):
        self.buf.append(e)
        self.n += 1
        if len(self.buf) >= SPILL_ROWS:
            self._flush()

    def _flush(self):
        p = self.root / f"{self.tag}_{len(self.files):06d}.pkl"
        with open(p, "wb") as f:
            pickle.dump(self.buf, f, protocol=5)
        self.files.append(p)
        self.buf = []

    def __iter__(self):
        # book.run collects `[e for E in engines.values() for e in E.events]` once; the rows stay on disk and
        # are read through EventChain in the same engine order. Counted so that any other reader is detected.
        self.iterated += 1
        return iter(())

    def __len__(self):
        return self.n

    def chunks(self):
        for p in self.files:
            with open(p, "rb") as f:
                yield pickle.load(f)
        if self.buf:
            yield list(self.buf)


class EventChain:
    """The run's events in book.run order: engine by engine, each in emission order."""

    def __init__(self, sinks):
        self.sinks = list(sinks)

    def __len__(self):
        return sum(s.n for s in self.sinks)

    def chunks(self):
        for s in self.sinks:
            yield from s.chunks()


WRAP = {"sinks": [], "spill_root": None, "zone_calls": 0, "zone_evicted_entries": 0, "installed": False}


def install_wrappers(spill_root):
    from . import engine as EN, references as RF
    WRAP.update(sinks=[], spill_root=Path(spill_root), zone_calls=0, zone_evicted_entries=0)
    if WRAP["installed"]:
        return
    orig_init, orig_zones = EN.Engine.__init__, RF.Inventory.zones
    WRAP["orig"] = (orig_init, orig_zones)

    def init(self, *a, **k):
        orig_init(self, *a, **k)
        if self.events:
            raise AssertionError("engine emitted events during construction")
        self.events = SpillSink(WRAP["spill_root"], f"e{len(WRAP['sinks']):02d}")
        WRAP["sinks"].append(self.events)

    def zones(self, j, mode="inclusive"):
        WRAP["zone_calls"] += 1
        lo = self.__dict__.get("_h2_current_j")
        if lo is None or j > lo:
            old = [k for k in self._cache if k[0] < j]
            for k in old:
                del self._cache[k]
            WRAP["zone_evicted_entries"] += len(old)
            self._h2_current_j = j
        elif j < lo:
            raise EvictedZoneAccess(f"zones({j}) requested after bar {lo}; evicted entries are never recomputed")
        return orig_zones(self, j, mode)

    EN.Engine.__init__ = init
    RF.Inventory.zones = zones
    WRAP["installed"] = True


def uninstall_wrappers():
    from . import engine as EN, references as RF
    if WRAP.get("orig"):
        EN.Engine.__init__, RF.Inventory.zones = WRAP["orig"]
        WRAP.update(installed=False, orig=None)


# ====================================================================== files, hashes, atomicity
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def _fsync_tree(root):
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            with open(p, "rb") as f:
                os.fsync(f.fileno())
    for p in sorted([Path(root)] + [q for q in Path(root).rglob("*") if q.is_dir()]):
        fd = os.open(p, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _fsync_dir(p):
    fd = os.open(p, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def split_large(root):
    """Replace every file above PART_BYTES by numbered byte parts `<name>.part000...` (concatenation restores
    it exactly). Returns {relative path: {"sha256", "bytes", "parts": [...]}}."""
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file() or p.stat().st_size <= PART_BYTES:
            continue
        whole, size, parts = sha256_file(p), p.stat().st_size, []
        with open(p, "rb") as f:
            i = 0
            while True:
                b = f.read(PART_BYTES)
                if not b:
                    break
                q = p.with_name(f"{p.name}.part{i:03d}")
                q.write_bytes(b)
                parts.append(q.name)
                i += 1
        p.unlink()
        out[p.relative_to(root).as_posix()] = {"sha256": whole, "bytes": size, "parts": parts}
    return out


def join_file(src_dir, rel, info, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with open(dst, "wb") as w:
        for name in info["parts"]:
            b = (Path(src_dir) / Path(rel).parent / name).read_bytes()
            h.update(b)
            w.write(b)
    if h.hexdigest() != info["sha256"]:
        raise StoreError(f"reassembled {rel} does not match its recorded checksum")


# ====================================================================== store: manifest, attempts, jobs
def safe(name):
    return name.replace("/", "__")


def code_fingerprint():
    files = sorted((PKG / "sss").glob("*.py")) + [PKG / "config/sss_v1.json"]
    return {p.relative_to(PKG).as_posix(): sha256_file(p) for p in files}


def fingerprints(protocol_path=None):
    hp = Path(protocol_path or HD.HIST / "protocol.json")
    return {"protocol_sha256": sha256_file(hp),
            "frozen_record_sha256": sha256_file(HD.HIST / "FROZEN_H0_SHA256SUMS"),
            "dependency_record_sha256": sha256_file(HD.HIST / "DEPENDENCIES_SHA256SUMS"),
            "code_sha256": code_fingerprint()}


def manifest_for(source, groups, params, provenance, protocol):
    from . import hist_eval as HE
    return {"name": "sss_c2_h2_job_manifest", "source": source, "params": params, "groups": groups,
            "jobs": [HE.run_name(*j) for j in HE.jobs(groups)], "fingerprints": fingerprints(),
            "equivalence_sampling_every": (protocol.get("integrity") or {}).get("equivalence_sampling_every"),
            "provenance": provenance}


def _line_sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def log_attempt(store, event, **kw):
    """Append-only, hash-chained operational log (no performance values are ever passed here)."""
    p = Path(store) / "ATTEMPTS.jsonl"
    lines = p.read_text().splitlines() if p.exists() else []
    rec = {"seq": len(lines), "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event,
           **kw, "prev_sha256": _line_sha(lines[-1]) if lines else None}
    with open(p, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return rec


def verify_attempts(store):
    p = Path(store) / "ATTEMPTS.jsonl"
    lines = p.read_text().splitlines() if p.exists() else []
    prev = None
    for i, ln in enumerate(lines):
        r = json.loads(ln)
        if r["seq"] != i or r["prev_sha256"] != prev:
            raise StoreError(f"ATTEMPTS.jsonl hash chain broken at line {i}")
        prev = _line_sha(ln)
    return len(lines)


COMPLETION_EVENTS = ("job_completed", "job_completed_recovered")


def completion_records(store):
    """{job: [job.json sha256, ...]} from the attempt log's completion records."""
    out = {}
    p = Path(store) / "ATTEMPTS.jsonl"
    for ln in (p.read_text().splitlines() if p.exists() else []):
        r = json.loads(ln)
        if r["event"] in COMPLETION_EVENTS:
            out.setdefault(r["job"], []).append(r["job_json_sha256"])
    return out


def verify_completions(store, man):
    """Every manifest job has exactly one completion record, and it seals the job.json that is present now."""
    recs = completion_records(store)
    for name in man["jobs"]:
        h = sha256_file(job_dir(store, name) / "job.json")
        if recs.get(name) != [h]:
            raise StoreError(f"{name}: job.json does not match a single completion record in ATTEMPTS.jsonl")


def load_manifest(store):
    p = Path(store) / "MANIFEST.json"
    if not p.exists():
        raise StoreError(f"no job manifest in {store}")
    return json.loads(p.read_text())


def check_manifest_current(man):
    """Resume and aggregation require the strategy, protocol, frozen record, dependencies and code unchanged."""
    now = fingerprints()
    bad = [k for k in now if now[k] != man["fingerprints"].get(k)]
    if bad:
        raise StoreError(f"implementation or protocol changed since the manifest was written: {bad}")
    from . import hist_eval as HE
    if man["jobs"] != [HE.run_name(*j) for j in HE.jobs(man["groups"])]:
        raise StoreError("manifest job list differs from the predefined jobs")


def job_dir(store, name):
    return Path(store) / "jobs" / safe(name)


def verify_job(store, name):
    """A job is complete iff jobs/<id>/job.json exists, names this job and every listed artifact matches."""
    d = job_dir(store, name)
    jj = d / "job.json"
    if not jj.exists():
        return None
    rec = json.loads(jj.read_text())
    if rec.get("job") != name:
        raise StoreError(f"{d}: job.json names {rec.get('job')!r}, expected {name!r}")
    listed = set(rec["files"])
    present = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file() and p.name != "job.json"}
    if listed != present:
        raise StoreError(f"{d}: files differ from job.json (missing {sorted(listed - present)}, "
                         f"unlisted {sorted(present - listed)})")
    for rel, h in rec["files"].items():
        if sha256_file(d / rel) != h:
            raise StoreError(f"{d}/{rel}: checksum mismatch")
    return rec


def store_state(store, man):
    jobs = Path(store) / "jobs"
    present = sorted(p.name for p in jobs.iterdir()) if jobs.exists() else []
    expected = {safe(n): n for n in man["jobs"]}
    extra = [p for p in present if not p.endswith(".tmp") and p not in expected]
    if extra:
        raise StoreError(f"job store holds directories that are not manifest jobs: {extra}")
    done = {n: verify_job(store, n) for n in man["jobs"]}
    return {n for n, r in done.items() if r is not None}, [p for p in present if p.endswith(".tmp")]


# ====================================================================== context (identical inputs per process)
def context(man, syms, dev=None):
    """Markets, entry masks and reserved ordinals for `syms`, rebuilt deterministically in this process."""
    from . import hist_eval as HE, inherited as I
    if man["source"] == "synthetic":
        markets, sess, reserved, cfg = HE.synthetic_markets(man["params"]["sessions"])
        markets = {k: markets[k] for k in syms}
        allowed, rsid = HE.prepare(markets, sess, reserved, cfg)
        return markets, allowed, rsid, cfg
    cfg = I.load_config()                                              # pragma: no cover - market data
    sess = HD.sessions()                                               # pragma: no cover
    reserved = HD.reserved_sessions(dev)                               # pragma: no cover
    markets, dprov = HD.build_markets(dev, list(syms), sess, cfg)      # pragma: no cover
    for s in syms:                                                     # pragma: no cover
        if json.loads(json.dumps(dprov[s], default=str)) != json.loads(json.dumps(
                man["provenance"]["data"][s], default=str)):
            raise StoreError(f"{s}: rebuilt market provenance differs from the manifest")
    allowed, rsid = HE.prepare(markets, sess, reserved, cfg)           # pragma: no cover
    return markets, allowed, rsid, cfg                                 # pragma: no cover


def historical_job_checks(man, dev, syms):  # pragma: no cover - authorized historical runs only
    """Every job process re-applies the guard, the credential check, the frozen record and the input checksums
    of its instruments before opening market data."""
    HD.guard(man["provenance"]["authorized_by"])
    HD.credential_free()
    HD.verify_frozen_record()
    root = Path(dev) / "data/cache/lab5"
    for s in syms:
        for f in HD.data_files(s):
            HD.check_scope_path(root / f)
            if sha256_file(root / f) != man["provenance"]["input_sha256"][f]:
                raise StoreError(f"input {f}: checksum differs from the manifest")


def _peak_rss_kb():
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


# ====================================================================== one job (fresh process)
def run_job(store, name, dev=None):
    from . import hist_eval as HE
    t0 = time.time()
    store = Path(store)
    man = load_manifest(store)
    check_manifest_current(man)
    if name not in man["jobs"]:
        raise StoreError(f"{name} is not a manifest job")
    if verify_job(store, name) is not None:
        raise StoreError(f"{name} is already complete; completed jobs are never recomputed")
    g = name.split("/")[0]
    syms = man["groups"][g]
    if man["source"] == "historical":
        historical_job_checks(man, dev, syms)                          # pragma: no cover
    markets, allowed, rsid, cfg = context(man, syms, dev)
    protocol = HD.load_protocol()
    (store / "locks").mkdir(exist_ok=True)
    if _lock(_job_lock_path(store, name)) is None:
        raise StoreError(f"{name} is being computed by another live process")
    tmp = Path(store) / "jobs" / (safe(name) + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    spill = tmp / "_spill"
    install_wrappers(spill)
    HE._CTX.update(markets=markets, allowed=allowed, reserved_sid=rsid, cfg=cfg, protocol=protocol,
                   groups=man["groups"])
    every = man.get("equivalence_sampling_every")
    if every:
        HE.install_equivalence(every)
    job = next(j for j in HE.jobs(man["groups"]) if HE.run_name(*j) == name)
    try:
        _, r = HE._job(job)
    finally:
        HE.uninstall_equivalence()
        uninstall_wrappers()                          # the process state is restored even when run in-process
    sinks = list(WRAP["sinks"])
    if len(sinks) != 2 * len(syms) or any(s.iterated != 1 for s in sinks) or r["events"] != []:
        raise AssertionError("event sinks were not collected exactly once by book.run")
    r["events"] = EventChain(sinks)
    n_events = len(r["events"])
    rec, trades, orders = HE.write_run(name, r, tmp / "ledgers")
    with open(tmp / "aggregate_input.pkl", "wb") as f:
        pickle.dump({"name": name, "rec": rec, "trades": r["trades"], "orders": r["orders"],
                     "equivalence": r.get("equivalence")}, f, protocol=5)
    shutil.rmtree(spill)
    parts = {f"ledgers/{k}": v for k, v in split_large(tmp / "ledgers").items()}
    files = {p.relative_to(tmp).as_posix(): sha256_file(p) for p in sorted(tmp.rglob("*")) if p.is_file()}
    rec_job = {"job": name, "manifest_sha256": sha256_file(store / "MANIFEST.json"), "files": files,
               "parts": parts,
               "deterministic": {"events": n_events, "decisions": len(r["decisions"]), "orders": len(r["orders"]),
                                 "trades": len(r["trades"]), "zone_calls": WRAP["zone_calls"],
                                 "zone_evicted_entries": WRAP["zone_evicted_entries"]},
               "operational": {"seconds": round(time.time() - t0, 1), "peak_rss_kb": _peak_rss_kb(),
                               "pid": os.getpid()}}
    (tmp / "job.json").write_text(json.dumps(rec_job, indent=1, sort_keys=True))
    _fsync_tree(tmp)
    final = job_dir(store, name)
    os.rename(tmp, final)                                              # the single publication step
    _fsync_dir(final.parent)
    return rec_job


# ====================================================================== aggregation (once, after all jobs)
def aggregate_store(store, out, dev=None, charts=True):
    from . import hist_eval as HE
    store, out = Path(store), Path(out)
    man = load_manifest(store)
    check_manifest_current(man)
    verify_attempts(store)
    done, tmps = store_state(store, man)
    if done != set(man["jobs"]) or len(man["jobs"]) != len(set(man["jobs"])):
        raise StoreError(f"aggregation requires all {len(man['jobs'])} manifest jobs; missing "
                         f"{sorted(set(man['jobs']) - done)}")
    verify_completions(store, man)
    if out.exists():
        raise StoreError(f"evaluation output {out} already exists")
    if man["source"] == "historical":
        historical_job_checks(man, dev, HD.SYMS)                       # pragma: no cover
    syms = [s for g in man["groups"].values() for s in g]
    markets, allowed, rsid, cfg = context(man, syms, dev)
    protocol = HD.load_protocol()
    tmp = store / "aggregate.tmp"                    # inside the store: an interrupted aggregation is discarded
    if tmp.exists():
        shutil.rmtree(tmp)
    HE.start_output(tmp, protocol, man["provenance"])
    items = []
    for name in man["jobs"]:
        jd = job_dir(store, name)
        rec = json.loads((jd / "job.json").read_text())
        dst = tmp / "runs" / name
        for rel in rec["files"]:
            if rel.startswith("ledgers/") and ".part" not in rel:
                (dst / rel[8:]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(jd / rel, dst / rel[8:])
        for rel, info in rec["parts"].items():
            if rel.startswith("ledgers/"):
                join_file(jd, rel, info, dst / rel[8:])
        with open(jd / "aggregate_input.pkl", "rb") as f:
            a = pickle.load(f)
        import pandas as pd
        items.append((name, a["rec"], pd.DataFrame(a["trades"]), pd.DataFrame(a["orders"]), a["equivalence"]))
    HE.aggregate(items, markets, allowed, rsid, cfg, protocol, tmp, man["source"], man["groups"],
                 HD.load_benchmarks(protocol), charts)
    _fsync_tree(tmp)
    os.rename(tmp, out)
    _fsync_dir(out.parent)
    return sha256_file(out / "SHA256SUMS")


# ====================================================================== orchestrator
def _rss_kb(pid):
    try:
        for ln in Path(f"/proc/{pid}/status").read_text().splitlines():
            if ln.startswith("VmRSS:"):
                return int(ln.split()[1])
    except (FileNotFoundError, ProcessLookupError):
        pass
    return 0


def _child_env():
    return {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp"), "PYTHONHASHSEED": "0"}


def _die_with_parent():
    """Linux PR_SET_PDEATHSIG: a job process is killed when its orchestrator dies, so no orphan can publish
    while a later resume runs the same job."""
    import ctypes
    import signal
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGKILL)


def _spawn(args, err):
    return subprocess.Popen([sys.executable, "-E", "-s", "-W", "ignore", "-m", "sss.hist_jobs", *args],
                            cwd=str(PKG), env=_child_env(), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=err, preexec_fn=_die_with_parent)


def _lock(path):
    """Exclusive, non-blocking advisory lock held for the life of the process (fd kept open)."""
    import fcntl
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def _job_lock_path(store, name):
    return Path(store) / "locks" / f"{safe(name)}.lock"


def orchestrate(store, out, dev=None, max_concurrent=3, mem_budget_gb=13.0, job_estimate_gb=6.0,
                max_failures=2, charts=True):
    """Run every pending manifest job in its own process, memory-aware, then aggregate once.
    Admission: the first job always starts; another starts only if (running + 1) x estimate <= budget, where
    the estimate is the largest of `job_estimate_gb` and every peak observed so far (measured, not assumed).
    Safety valve: if the running jobs together exceed the budget, the most recently started one is terminated
    and requeued (deterministic, so nothing is lost; logged). A failed job is retried once, alone; a second
    failure stops the execution (no silent omission)."""
    store, out = Path(store), Path(out)
    man = load_manifest(store)
    check_manifest_current(man)
    verify_attempts(store)
    (store / "locks").mkdir(exist_ok=True)
    if _lock(store / "locks" / "orchestrator.lock") is None:
        raise StoreError("another orchestrator holds this job store")
    done, tmps = store_state(store, man)
    shutil.rmtree(store / "aggregate.tmp", ignore_errors=True)
    for t in tmps:
        fd = _lock(store / "locks" / (t[:-4] + ".lock"))
        if fd is None:
            raise StoreError(f"{t}: a live process still computes this job")
        os.close(fd)
        shutil.rmtree(store / "jobs" / t)
        log_attempt(store, "discarded_unpublished_tmp", job_dir=t)
    recs = completion_records(store)
    for name in man["jobs"]:          # published before its completion was logged (orchestrator killed between)
        if name in done and name not in recs:
            log_attempt(store, "job_completed_recovered", job=name,
                        job_json_sha256=sha256_file(job_dir(store, name) / "job.json"))
    pending = [n for n in man["jobs"] if n not in done]
    budget_kb, est_kb = mem_budget_gb * 2**20, job_estimate_gb * 2**20
    running, fails, seq = {}, {}, 0
    extra = ["--dev", str(dev)] if dev else []
    (store / "logs").mkdir(exist_ok=True)
    log_attempt(store, "orchestrator_started", completed=len(done), pending=len(pending),
                max_concurrent=max_concurrent, mem_budget_gb=mem_budget_gb, job_estimate_gb=job_estimate_gb)
    while pending or running:
        while pending and len(running) < max_concurrent:
            name = pending[0]
            if running and (fails.get(name) or any(fails.get(n) for n in running)):
                break                                   # a retried job runs alone
            if running and (len(running) + 1) * est_kb > budget_kb:
                break
            pending.pop(0)
            err = open(store / "logs" / f"{safe(name)}.stderr", "ab")
            p = _spawn(["job", str(store), name, *extra], err)
            running[name] = {"p": p, "peak": 0, "seq": seq, "err": err}
            seq += 1
            log_attempt(store, "job_started", job=name, pid=p.pid)
        time.sleep(POLL_S)
        tot = 0
        for r in running.values():
            rss = _rss_kb(r["p"].pid)
            r["peak"] = max(r["peak"], rss)
            tot += rss
            est_kb = max(est_kb, r["peak"])
        if tot > budget_kb and len(running) > 1:
            name = max(running, key=lambda n: running[n]["seq"])
            r = running.pop(name)
            r["p"].kill()
            r["p"].wait()
            r["err"].close()
            shutil.rmtree(store / "jobs" / (safe(name) + ".tmp"), ignore_errors=True)
            log_attempt(store, "job_preempted_memory", job=name, total_rss_kb=tot)
            pending.insert(0, name)
            continue
        for name in list(running):
            r = running[name]
            rc = r["p"].poll()
            if rc is None:
                continue
            r["err"].close()
            del running[name]
            if rc == 0 and verify_job(store, name) is not None:
                jr = json.loads((job_dir(store, name) / "job.json").read_text())
                est_kb = max(est_kb, jr["operational"]["peak_rss_kb"])
                log_attempt(store, "job_completed", job=name, seconds=jr["operational"]["seconds"],
                            peak_rss_kb=jr["operational"]["peak_rss_kb"],
                            job_json_sha256=sha256_file(job_dir(store, name) / "job.json"))
                continue
            fails[name] = fails.get(name, 0) + 1
            shutil.rmtree(store / "jobs" / (safe(name) + ".tmp"), ignore_errors=True)
            log_attempt(store, "job_failed", job=name, exit_code=rc, peak_rss_kb=r["peak"], failures=fails[name],
                        stderr_tail=_scrub((store / "logs" / f"{safe(name)}.stderr").read_text(errors="replace")[-4000:]))
            if fails[name] >= max_failures:
                for o in running.values():
                    o["p"].terminate()
                    o["p"].wait()
                log_attempt(store, "execution_stopped", reason=f"{name} failed {fails[name]} times")
                raise StoreError(f"{name} failed {fails[name]} times; execution stopped (see ATTEMPTS.jsonl)")
            pending.insert(0, name)
    log_attempt(store, "all_jobs_complete", jobs=len(man["jobs"]))
    with open(store / "logs" / "aggregate.stderr", "ab") as err:
        p = _spawn(["aggregate", str(store), str(out), *extra] + ([] if charts else ["--no-charts"]), err)
        rc = p.wait()
    if rc != 0:
        log_attempt(store, "aggregation_failed", exit_code=rc,
                    stderr_tail=_scrub((store / "logs" / "aggregate.stderr").read_text(errors="replace")[-4000:]))
        raise StoreError("aggregation failed (see ATTEMPTS.jsonl)")
    sums = sha256_file(out / "SHA256SUMS")
    log_attempt(store, "aggregated", output=str(out), sha256sums_sha256=sums)
    return sums


def _scrub(s):
    """stderr tails go to the log: keep only the final exception line(s), never environment contents."""
    keep = [ln for ln in s.splitlines() if ln and not any(m in ln.upper() for m in HD.CREDENTIAL_MARKERS)]
    return "\n".join(keep[-5:])


# ====================================================================== start / resume
def start(store, out, source, groups, params, provenance, protocol):
    store = Path(store)
    if store.exists():
        raise StoreError(f"job store {store} already exists: use resume")
    if Path(out).exists():
        raise StoreError(f"evaluation output {out} already exists")
    (store / "jobs").mkdir(parents=True)
    man = manifest_for(source, groups, params, provenance, protocol)
    from . import hist_eval as HE
    (store / "MANIFEST.json").write_text(json.dumps(man, indent=1, default=HE._json))
    _fsync_dir(store)
    log_attempt(store, "execution_started", source=source, jobs=len(man["jobs"]),
                manifest_sha256=sha256_file(store / "MANIFEST.json"))
    return man


def status(store):
    store = Path(store)
    man = load_manifest(store)
    done, tmps = store_state(store, man)
    return {"jobs": len(man["jobs"]), "completed": sorted(done), "pending": [n for n in man["jobs"] if n not in done],
            "unpublished_tmp": tmps, "attempt_log_lines": verify_attempts(store)}


def sync(store, out=None, push=False):  # pragma: no cover - git side effect, used by the operator
    """Durable storage: commit the manifest, the attempt log, the job logs and every completed (sealed) job
    directory, never `.tmp` directories. With `out` (after aggregation) also the evaluation output except
    `<out>/runs/` (byte copies of the committed job ledgers: `rebuild-runs` restores them, verified against
    <out>/SHA256SUMS) and any other file above PART_BYTES; both are listed in `<out>/../.gitignore`. Run from
    the operator's shell (git identity and network), never from the credential-free runner; commit messages
    carry no results."""
    store = Path(store).resolve()
    man = load_manifest(store)
    done, _ = store_state(store, man)
    (store / ".gitignore").write_text("/locks/\n/aggregate.tmp/\n/jobs/*.tmp/\n")   # operational, never committed
    paths = [store / ".gitignore", store / "MANIFEST.json", store / "ATTEMPTS.jsonl"] + \
            ([store / "logs"] if (store / "logs").exists() else []) + \
            [job_dir(store, n) for n in man["jobs"] if n in done]
    if out is not None and Path(out).exists():
        out = Path(out).resolve()
        big = [f"{out.name}/runs"] + sorted(
            p.relative_to(out.parent).as_posix() for p in out.rglob("*")
            if p.is_file() and p.stat().st_size > PART_BYTES and "runs" not in p.relative_to(out).parts[:1])
        gi = out.parent / ".gitignore"
        have = gi.read_text().splitlines() if gi.exists() else []
        gi.write_text("\n".join(have + [f"/{b}" for b in big if f"/{b}" not in have]) + "\n")
        paths += [gi, out]
    root = subprocess.run(["git", "-C", str(store), "rev-parse", "--show-toplevel"], capture_output=True,
                          text=True, check=True).stdout.strip()
    subprocess.run(["git", "-C", root, "add", "--", *map(str, paths)], check=True)
    msg = (f"SSS C2 job store checkpoint: {len(done)}/{len(man['jobs'])} jobs complete"
           f"{' and aggregated output' if out is not None else ''} (sealed; no results in this message)\n\n"
           f"Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
           f"Claude-Session: https://claude.ai/code/session_01RiXNTGWaHHa4tq1wQmEaVR")
    r = subprocess.run(["git", "-C", root, "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com",
                        "commit", "-q", "-m", msg], capture_output=True, text=True)
    pushed = False
    if push and r.returncode == 0:
        for i in range(4):
            if subprocess.run(["git", "-C", root, "push", "-q"]).returncode == 0:
                pushed = True
                break
            time.sleep(2 ** (i + 1))
    return {"completed": len(done), "committed": r.returncode == 0, "pushed": pushed}


def rebuild_runs(store, out):
    """Restore <out>/runs/ (not committed: identical to the job ledgers) from a verified job store, and check
    every restored file against <out>/SHA256SUMS. Needs no market data."""
    store, out = Path(store), Path(out)
    man = load_manifest(store)
    verify_attempts(store)
    done, _ = store_state(store, man)
    if done != set(man["jobs"]):
        raise StoreError("rebuild-runs requires every manifest job")
    verify_completions(store, man)
    sums = {f: h for h, f in (ln.split(maxsplit=1) for ln in (out / "SHA256SUMS").read_text().splitlines()
                              if ln.strip())}
    n = 0
    for name in man["jobs"]:
        jd = job_dir(store, name)
        rec = json.loads((jd / "job.json").read_text())
        dst = out / "runs" / name
        for rel in rec["files"]:
            if rel.startswith("ledgers/") and ".part" not in rel:
                (dst / rel[8:]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(jd / rel, dst / rel[8:])
        for rel, info in rec["parts"].items():
            if rel.startswith("ledgers/"):
                join_file(jd, rel, info, dst / rel[8:])
    for f, h in sums.items():
        if f.startswith("runs/"):
            if sha256_file(out / f) != h:
                raise StoreError(f"rebuilt {f} does not match {out}/SHA256SUMS")
            n += 1
    return n


# ====================================================================== CLI
def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("run", "resume"):
        a = sp.add_parser(c)
        a.add_argument("store")
        a.add_argument("out")
        if c == "run":
            m = a.add_mutually_exclusive_group(required=True)
            m.add_argument("--synthetic", type=int, metavar="SESSIONS")
            m.add_argument("--historical", action="store_true")
        a.add_argument("--dev")
        a.add_argument("--authorized-by")
        a.add_argument("--max-concurrent", type=int, default=3)
        a.add_argument("--mem-budget-gb", type=float, default=13.0)
        a.add_argument("--job-estimate-gb", type=float, default=6.0)
        a.add_argument("--no-charts", action="store_true")
    j = sp.add_parser("job")
    j.add_argument("store")
    j.add_argument("name")
    j.add_argument("--dev")
    g = sp.add_parser("aggregate")
    g.add_argument("store")
    g.add_argument("out")
    g.add_argument("--dev")
    g.add_argument("--no-charts", action="store_true")
    s = sp.add_parser("status")
    s.add_argument("store")
    b = sp.add_parser("rebuild-runs")
    b.add_argument("store")
    b.add_argument("out")
    y = sp.add_parser("sync")
    y.add_argument("store")
    y.add_argument("--out")
    y.add_argument("--push", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "job":
        run_job(a.store, a.name, a.dev)
        return 0
    if a.cmd == "aggregate":
        aggregate_store(a.store, a.out, a.dev, charts=not a.no_charts)
        return 0
    if a.cmd == "status":
        print(json.dumps(status(a.store), indent=1))
        return 0
    if a.cmd == "rebuild-runs":
        print(json.dumps({"runs_files_verified": rebuild_runs(a.store, a.out)}))
        return 0
    if a.cmd == "sync":
        print(json.dumps(sync(a.store, a.out, a.push)))
        return 0
    protocol = HD.load_protocol()
    kw = dict(dev=a.dev, max_concurrent=a.max_concurrent, mem_budget_gb=a.mem_budget_gb,
              job_estimate_gb=a.job_estimate_gb, charts=not a.no_charts)
    if a.cmd == "run" and a.synthetic:
        from . import hist_eval as HE
        markets, sess, reserved, cfg = HE.synthetic_markets(a.synthetic)
        groups = {g: [s for s in syms if s in markets] for g, syms in protocol["runs"]["groups"].items()}
        prov = {"source": "synthetic fixtures (sss.synthetic), no market data", "sessions": len(sess),
                "reserved_fixture_sessions": [str(x.date()) for x in reserved]}
        start(a.store, a.out, "synthetic", groups, {"sessions": a.synthetic}, prov, protocol)
    elif a.cmd == "run":                                               # pragma: no cover - authorized runs only
        prov = historical_preflight(a.dev, a.out, a.authorized_by, a.store)
        groups = {g: list(syms) for g, syms in protocol["runs"]["groups"].items()}
        start(a.store, a.out, "historical", groups, {}, prov, protocol)
    else:
        man = load_manifest(a.store)
        check_manifest_current(man)
        if man["source"] == "historical":                              # pragma: no cover
            HD.preflight(a.dev, a.out, a.authorized_by, resume_store=a.store)
        log_attempt(a.store, "resumed")
    orchestrate(a.store, a.out, **kw)
    return 0


def historical_preflight(dev, out, authorized_by, store):  # pragma: no cover - market data
    """Full H1 preflight, then the market build once for the provenance record (coverage and causal checks),
    exactly as the frozen main() assembled it; the markets are discarded (each job rebuilds its own)."""
    import pandas as pd
    from . import hist_eval as HE, inherited as I
    prov = HD.preflight(dev, out, authorized_by, resume_store=store)
    cfg = I.load_config()
    sess = HD.sessions()
    reserved = HD.reserved_sessions(dev)
    markets, dprov = HD.build_markets(dev, HD.SYMS, sess, cfg)
    prov["data"] = dprov
    prov["reserved_sessions_in_period"] = int(pd.DatetimeIndex(sess.index).isin(reserved).sum())
    allowed, rsid = HE.prepare(markets, sess, reserved, cfg)
    prov["entry_sessions_allowed"] = {k: int(v.sum()) for k, v in allowed.items()}
    return prov


if __name__ == "__main__":
    sys.exit(main())
