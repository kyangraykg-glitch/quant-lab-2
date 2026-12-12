"""Historical-evaluation preparation (H0): safeguards, mask, runner and statistics on synthetic fixtures and the
saved benchmark records only. No market data is opened by any test."""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sss import book as B, engine as EN, hist_data as HD, hist_eval as HE, inherited as I, perception as P
from sss import synthetic as SY

from helpers import cfg, VAR, BASE

PKG = I.PKG
ASPS = I.ASPS


# ------------------------------------------------------------------ authorization and guard
def test_protocol_authorization_record():
    """H3 (2026-12-12): the owner's conditional authorization is recorded with the H2 and final
    infrastructure commits; the 2026-12-11 authorization and the suspension are preserved as history. The
    guard accepts only the recorded identity; the frozen C2 configuration itself is unchanged."""
    pr = HD.load_protocol()
    assert pr["historical_evaluation_authorized"] is True
    a = pr["authorization"]
    assert a["by"] == "Kyan Gray" and a["date"] == "2026-12-12"
    assert a["h2_commit"] == "745d0ec" and a["final_infrastructure_commit"] == "942d9e6"
    assert pr["authorization_previous"]["by"] == "Kyan Gray" and pr["authorization_previous"]["date"] == "2026-12-11"
    assert pr["authorization_suspension"]["suspended"] is True and pr["authorization_suspension"]["superseded_by"]
    assert HD.guard("Kyan Gray")["authorization"]["date"] == "2026-12-12"
    with pytest.raises(HD.NotAuthorized):
        HD.guard("Someone Else")
    assert I.load_config()["historical_evaluation_authorized"] is False


def test_config_identical_to_c2_record():
    c2 = dict(l.split()[::-1] for l in (PKG / "SHA256SUMS_C2").read_text().splitlines() if l.strip())
    got = hashlib.sha256((PKG / "config/sss_v1.json").read_bytes()).hexdigest()
    assert c2["config/sss_v1.json"] == got == HD.load_protocol()["frozen_candidate"]["config_sha256"]


def test_guard_refuses_by_default():
    with pytest.raises(HD.NotAuthorized):
        HD.guard("someone")
    with pytest.raises(HD.NotAuthorized):
        HD.guard(None)


def test_historical_cli_refused_before_touching_data(tmp_path):
    dev = tmp_path / "does_not_exist"
    with pytest.raises(HD.SafeguardError, match="job-isolated"):        # H2: in-memory path is synthetic-only
        HE.main(["--historical", str(tmp_path / "out"), "--dev", str(dev), "--authorized-by", "x"])
    from sss import hist_jobs as HJ
    with pytest.raises(HD.NotAuthorized):                               # identity must match the record
        HJ.main(["run", str(tmp_path / "store"), str(tmp_path / "out"), "--historical", "--dev", str(dev),
                 "--authorized-by", "Someone Else"])
    assert not (tmp_path / "out").exists() and not (tmp_path / "store").exists()


def _hist_copy(tmp_path, **changes):
    h = tmp_path / "hist"
    shutil.copytree(HD.HIST, h)
    pr = json.loads((h / "protocol.json").read_text())
    pr.update(changes)
    (h / "protocol.json").write_text(json.dumps(pr))
    return h, pr


def test_guard_requires_flag_record_and_name(tmp_path):
    h, _ = _hist_copy(tmp_path, historical_evaluation_authorized=True, authorization=None)
    with pytest.raises(HD.NotAuthorized):
        HD.guard("x", h)
    full = {"by": "Reviewer Name", "date": "2026-12-11", "statement": "test", "source": "test"}
    h2, _ = _hist_copy(tmp_path / "b", historical_evaluation_authorized=True, authorization=full)
    with pytest.raises(HD.NotAuthorized):
        HD.guard(None, h2)
    with pytest.raises(HD.NotAuthorized):                       # identity must match the written record
        HD.guard("Someone Else", h2)
    assert HD.guard("Reviewer Name", h2)["historical_evaluation_authorized"] is True
    h3, _ = _hist_copy(tmp_path / "c", historical_evaluation_authorized=True, authorization={"by": "Reviewer Name"})
    with pytest.raises(HD.NotAuthorized):                       # incomplete record
        HD.guard("Reviewer Name", h3)


def test_preflight_refusals(tmp_path):
    h, pr = _hist_copy(tmp_path, historical_evaluation_authorized=True,
                       authorization={"by": "t", "date": "d", "statement": "s", "source": "x"})
    with pytest.raises(HD.SafeguardError):                      # sealed chart-review path
        HD.preflight(ASPS / "results/lab5_chartreview", tmp_path / "o", "t", h)
    (tmp_path / "exists").mkdir()
    with pytest.raises(HD.SafeguardError):                      # existing output directory
        HD.preflight(tmp_path, tmp_path / "exists", "t", h)
    with pytest.raises(SystemExit):                             # dirty tree or (clean) no development data
        HD.preflight(tmp_path, tmp_path / "o2", "t", h)


def test_frozen_record_verifies_and_detects_change(tmp_path):
    rec = HD.verify_frozen_record()
    assert rec["config_equals_c2"] and rec["files_verified"] >= 20
    listed = (HD.HIST / "FROZEN_H0_SHA256SUMS").read_text()
    for f in ("config/sss_v1.json", "sss/engine.py", "sss/hist_eval.py", "sss/hist_data.py", "hist/protocol.json",
              "hist/SCHEMAS.json", "hist/PROTOCOL.md"):
        assert f in listed
    root = tmp_path / "pkg"
    for f in ("config", "sss", "hist"):
        shutil.copytree(PKG / f, root / f, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(PKG / "SHA256SUMS_C2", root)
    HD.verify_frozen_record(root / "hist", root)
    (root / "sss/engine.py").write_text((root / "sss/engine.py").read_text() + "\n# changed\n")
    with pytest.raises(HD.SafeguardError):
        HD.verify_frozen_record(root / "hist", root)


def test_established_preflight_refuses_wrong_file_sets(tmp_path):
    import assembly_check as AC
    dev = tmp_path / "dev"
    (dev / "data/cache/lab5").mkdir(parents=True)
    for s in HD.SYMS:
        for f in HD.data_files(s):
            (dev / "data/cache/lab5" / f).write_bytes(b"x")
    (dev / HD.RESERVED_LIST).write_text("session\n2016-03-01\n")
    (dev / "data/cache/lab5/SPY_sip_split_1m_2022.csv.gz").write_bytes(b"x")     # reference-period file
    with pytest.raises(AC.PreflightError):
        AC.preflight(dev, tmp_path / "c", HD.SYMS)
    (dev / "data/cache/lab5/SPY_sip_split_1m_2022.csv.gz").unlink()
    with pytest.raises(AssertionError):                       # checksums of fake files do not match the pins
        AC.preflight(dev, tmp_path / "c", HD.SYMS)
    with pytest.raises(AC.PreflightError):
        AC.preflight(dev, tmp_path / "c", ("SPY", "QQQ"))


# ------------------------------------------------------------------ benchmarks
def test_saved_benchmarks_checksum_verified(tmp_path):
    pr = HD.load_protocol()
    b = HD.load_benchmarks(pr)
    assert set(b) == {"capped_entry", "revised_breakout_rev4"}
    assert all(v["sha256_verified"] and v["differences"] for v in b.values())
    bad = tmp_path / "r.json"
    bad.write_bytes((ASPS / pr["benchmarks"]["capped_entry"]["path"]).read_bytes() + b" ")
    with pytest.raises(HD.BenchmarkError):
        HD.load_benchmark(bad, pr["benchmarks"]["capped_entry"]["sha256"])


# ------------------------------------------------------------------ data scope and loader (fake files only)
def test_bounds_and_scope():
    with pytest.raises(HD.SafeguardError):
        HD.enforce_bounds(pd.DatetimeIndex(["2022-01-03 14:30"], tz="UTC"))
    with pytest.raises(HD.SafeguardError):
        HD.enforce_bounds(pd.DatetimeIndex(["2015-12-31 14:30"], tz="UTC"))
    HD.enforce_bounds(pd.DatetimeIndex(["2016-01-04 14:30", "2021-12-31 20:59"], tz="UTC"))
    with pytest.raises(HD.SafeguardError):
        HD.check_scope_path("/x/results/lab5_chartreview/answer_key.json")
    with pytest.raises(HD.SafeguardError):
        HD.read_minutes("/nonexistent", "DIA", None)


def _fake_dev(tmp_path, extra_row=None):
    s = SY.session_table("2016-01-04", 3)
    per = SY.bars_per_session(s)
    m = SY.expand(SY.background(int(per.sum()), seed=2, step=0.18), s)
    root = tmp_path / "dev/data/cache/lab5"
    root.mkdir(parents=True)
    for f in HD.data_files("SPY"):
        y = int(f.rsplit("_", 1)[1][:4])
        part = m[m.index.year == y].copy()
        if extra_row is not None and y == 2021:
            part = pd.concat([part, extra_row])
        part.index.name = "start"
        with gzip.open(root / f, "wt") as fh:
            part.to_csv(fh)
    return tmp_path / "dev", s, m


def test_loader_reads_exact_files_and_enforces_bounds(tmp_path):
    dev, s, m = _fake_dev(tmp_path)
    x, rd = HD.read_minutes(dev, "SPY", s)
    assert len(x) == len(m) and rd["duplicates_dropped"] == 0
    M = P.build("SPY", x, s, cfg)
    cov = HD.coverage(M, x, s)
    assert cov["sessions"] == 3 and cov["rth_minutes_missing"] == 0
    assert HD.causal_checks(M, pd.Timestamp("2016-01-01", tz="UTC"), pd.Timestamp("2022-01-01", tz="UTC"))["failures"] == []
    late = pd.DataFrame({"open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0], "volume": [1.0]},
                        index=pd.DatetimeIndex(["2022-01-03 14:30"], tz="UTC"))
    dev2, s2, _ = _fake_dev(tmp_path / "b", extra_row=late)
    with pytest.raises(HD.SafeguardError):
        HD.read_minutes(dev2, "SPY", s2)


def test_allowed_sessions_mask():
    s = SY.session_table("2016-01-04", 20)
    res = pd.DatetimeIndex([s.index[3], s.index[10]])
    a = HD.allowed_sessions(s, res, 3)
    assert not a[3] and not a[10] and a[0] and a[16]
    assert not a[17:].any()                                      # last swing_sessions sessions masked
    assert a.sum() == 20 - 2 - 3


# ------------------------------------------------------------------ mask in the book
@pytest.fixture(scope="module")
def world():
    s = SY.session_table("2016-01-04", 30)
    per = SY.bars_per_session(s)
    m = SY.expand(SY.background(int(per.sum()), seed=7, step=0.18), s)
    return P.build("SPY", m, s, cfg), s


def test_mask_none_is_unchanged(world):
    M, s = world
    a = B.run({"SPY": M}, cfg, VAR, "setup")
    b = B.run({"SPY": M}, cfg, VAR, "setup", allowed={"SPY": np.ones(len(s), bool)})
    strip = lambda r: [{k: v for k, v in t.items()} for t in r["trades"]]
    assert strip(a) == strip(b) and a["orders"] == b["orders"] and a["decisions"] == b["decisions"]


def test_mask_blocks_entries_in_masked_sessions(world):
    M, s = world
    full = B.run({"SPY": M}, cfg, VAR, "setup")
    fill_sess = sorted({int(M.tf["15m"].session[t["decision_j"]]) for t in full["trades"]})
    assert fill_sess, "fixture must produce fills"
    allowed = np.ones(len(s), bool)
    allowed[fill_sess[0]] = False
    r = B.run({"SPY": M}, cfg, VAR, "setup", allowed={"SPY": allowed})
    assert all(allowed[int(M.tf["15m"].session[t["decision_j"]])] for t in r["trades"])
    assert any(o["state"] == "masked_reserved_session" for o in r["orders"])
    none = B.run({"SPY": M}, cfg, VAR, "portfolio", "M1", allowed={"SPY": np.zeros(len(s), bool)})
    assert not none["trades"] and all(o["state"] == "masked_reserved_session" for o in none["orders"])


# ------------------------------------------------------------------ equivalence with the frozen C2 sources
def test_fast_warning_episode_matches_scan(world, monkeypatch):
    M, s = world
    monkeypatch.setattr(EN, "_VERIFY_FAST", True)                # asserts on every call
    for v in (VAR, BASE):
        B.run({"SPY": M}, cfg, v, "setup")


def _git_show(rev, path):
    return subprocess.run(["git", "-C", str(PKG), "show", f"{rev}:research/asps/sss_v1/{path}"],
                          capture_output=True, check=True).stdout


SCRIPT = r'''
import json, sys, pickle
sys.path.insert(0, sys.argv[1])
from sss import book as B, inherited as I, perception as P, synthetic as SY
cfg = I.load_config()
s = SY.session_table("2016-01-04", 45); per = SY.bars_per_session(s)
out = {}
for seed in (3, 11):
    M = P.build("SYN", SY.expand(SY.background(int(per.sum()), seed=seed, step=0.18), s), s, cfg)
    for name, v in (("ctx", {"interpretation": "contextual", "cap_policy": "emax", "destination_policy": "primary"}),
                    ("base", {"interpretation": "structural_baseline", "cap_policy": "emax", "destination_policy": "primary"})):
        for book, mg in (("setup", None), ("portfolio", "M1")):
            r = B.run({"SYN": M}, cfg, v, book, management=mg)
            out[f"{seed}|{name}|{book}"] = {k: r[k] for k in ("decisions", "orders", "trades", "events", "lineages")}
sys.stdout.buffer.write(pickle.dumps(out))
'''


def test_identical_to_c2_sources_from_git(tmp_path):
    """The H0 package (performance-only changes, mask default None) reproduces the 3a21ff9 sources exactly."""
    rev = HD.load_protocol()["frozen_candidate"]["commit"]
    try:
        names = subprocess.run(["git", "-C", str(PKG), "ls-tree", "--full-tree", "--name-only", rev,
                                "research/asps/sss_v1/sss/"],
                               capture_output=True, check=True, text=True).stdout.split()
    except subprocess.CalledProcessError:
        pytest.skip("frozen commit not available in this clone")
    ref = tmp_path / "asps/sss_v1"
    (ref / "sss").mkdir(parents=True)
    for n in names:
        if n.endswith(".py"):
            (ref / "sss" / Path(n).name).write_bytes(_git_show(rev, f"sss/{Path(n).name}"))
    (ref / "config").mkdir()
    (ref / "config/sss_v1.json").write_bytes(_git_show(rev, "config/sss_v1.json"))
    for d in ("source", "execution_foundation"):
        (tmp_path / "asps" / d).symlink_to(ASPS / d)
    sc = tmp_path / "s.py"
    sc.write_text(SCRIPT)
    # minimal environment: no credentials are passed to (or could be echoed by) the child processes
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path), "PYTHONHASHSEED": "0"}
    a = subprocess.run([sys.executable, str(sc), str(ref)], capture_output=True, check=True, env=env).stdout
    b = subprocess.run([sys.executable, str(sc), str(PKG)], capture_output=True, check=True, env=env).stdout
    import pickle
    ra, rb = pickle.loads(a), pickle.loads(b)
    assert "research/asps/sss_v1/sss/engine.py" in names and ra.keys() == rb.keys()
    for k in ra:
        for led in ra[k]:
            assert ra[k][led] == rb[k][led], (k, led)
    assert sum(len(v["trades"]) for v in ra.values()) > 0


# ------------------------------------------------------------------ statistics arithmetic
def _trades(vals, alloc_only=False):
    n = len(vals)
    t0 = pd.Timestamp("2016-01-04 15:00", tz="UTC").value
    return pd.DataFrame({"instrument": ["SPY"] * n, "d": [1] * n, "lineage": [f"L{i}" for i in range(n)],
                         "fill_ns": [t0 + i * 86400 * 10**9 for i in range(n)],
                         "exit_ns": [t0 + i * 86400 * 10**9 + 3600 * 10**9 for i in range(n)],
                         "unresolved": [False] * n, "R_alloc_stress": vals, "R_alloc_base": [v + 0.01 for v in vals],
                         "gross_R_alloc": [v + 0.02 for v in vals],
                         "R_actual_stress": [None if alloc_only and i == 0 else v * 2 for i, v in enumerate(vals)],
                         "R_actual_base": [v * 2 for v in vals], "actual_R_undefined": [alloc_only and i == 0 for i in range(n)],
                         "year": [2016] * n})


def test_basic_stats_arithmetic():
    st = HE.basic(_trades([1.0, -0.5, 2.0, -1.0, -1.0]), "R_alloc_stress")
    assert st["n"] == 5 and st["win_rate"] == pytest.approx(0.4)
    assert st["profit_factor"] == pytest.approx(3.0 / 2.5) and st["expectancy_R"] == pytest.approx(0.1)
    assert st["realized_drawdown_R"] == pytest.approx(2.0) and st["max_losing_streak"] == 2


def test_week_block_ci_deterministic():
    x = np.array([1.0, -1.0, 0.5, 0.2, -0.3] * 8)
    t = [pd.Timestamp("2016-01-04", tz="UTC").value + i * 2 * 86400 * 10**9 for i in range(len(x))]
    a = HE.week_block_ci(x, t, 500, 1)
    assert a == HE.week_block_ci(x, t, 500, 1) and a[0] <= x.mean() <= a[1]


def test_denominators_not_mixed():
    df = _trades([1.0, -0.5, 2.0], alloc_only=True)
    st = HE.book_stats(df, {"reps": 100, "seed": 1, "alpha": 0.05})
    assert st["allocated"]["R_alloc_stress"]["n"] == 3 and st["actual"]["R_actual_stress"]["n"] == 2
    assert st["allocated"]["R_alloc_stress"]["expectancy_R"] == pytest.approx(2.5 / 3)
    assert st["actual"]["R_actual_stress"]["expectancy_R"] == pytest.approx((-1.0 + 4.0) / 2)
    assert st["actual"]["undefined_actual_risk"] == 1
    assert set(st["allocated"]) == set(HE.ALLOC) and set(k for k in st["actual"] if k.startswith("R_")) == set(HE.ACTUAL)


def test_criteria_thresholds_exact_and_separate():
    pr = HD.load_protocol()
    n = 160
    vals = [1.5 if i % 2 == 0 else -1.25 for i in range(n)]             # PF = 120 / 100 = 1.2 exactly
    df = _trades(vals)
    df["instrument"] = ["SPY" if i < 80 else "QQQ" for i in range(n)]
    df["year"] = [2016 + (i % 6) for i in range(n)]
    eq = {"allocated": {"chrono_minute_close_drawdown": 15.0}}
    c = HE.criteria(pr, df, eq)
    by = {x["id"]: x for x in c["criteria"]}
    assert [x["id"] for x in c["criteria"]] == [x["id"] for x in pr["credibility_criteria"]["criteria"]]
    assert by["C1_min_trades"]["pass"] and by["C6_profit_factor"]["pass"] and by["C7_max_drawdown"]["pass"]
    assert by["C6_profit_factor"]["value"] == pytest.approx(1.2)
    eq["allocated"]["chrono_minute_close_drawdown"] = 15.0001
    assert not {x["id"]: x for x in HE.criteria(pr, df, eq)["criteria"]}["C7_max_drawdown"]["pass"]
    assert "aspirational" in c and "win_rate" in c["aspirational"]


def test_market_conditions_are_causal(world):
    M, s = world
    tr, vol = HE.session_conditions(M, HD.load_protocol())
    assert (tr[:20] == "unknown").all() and (vol[:20] == "unknown").all()
    M2 = P.build("SPY", SY.expand(SY.background(int(SY.bars_per_session(s).sum()), seed=7, step=0.18), s), s, cfg)
    # changing the last session's prices leaves every earlier session's condition unchanged
    M2.m1["close"][-10:] += 5.0
    M2.m1["high"][-10:] += 5.0
    tr2, vol2 = HE.session_conditions(M2, HD.load_protocol())
    assert (tr2 == tr).all() and (vol2 == vol).all()


# ------------------------------------------------------------------ full pipeline on synthetic fixtures
@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    out = tmp_path_factory.mktemp("h") / "run"
    markets, sess, reserved, conf = HE.synthetic_markets(40)
    allowed, rsid = HE.prepare(markets, sess, reserved, conf)
    pr = HD.load_protocol()
    s = HE.run_pipeline(markets, allowed, rsid, conf, pr, out, "synthetic", benchmarks=HD.load_benchmarks(pr),
                        charts=False)
    return out, s, markets, sess, reserved, rsid, pr


def test_pipeline_outputs_and_schemas(synth):
    out, s, *_ = synth
    assert s["schema_check"]["ok"]
    for name in HE.jobs({"primary": 0, "secondary": 0}):
        d = out / "runs" / HE.run_name(*name)
        for f in ("decisions", "orders", "trades", "events", "opportunities", "rejections", "cancellations",
                  "authorization_history"):
            assert (d / f"{f}.csv.gz").is_file()
    assert len(s["runs"]) == 16 and (out / "criteria.json").is_file() and (out / "REPORT.md").is_file()
    assert "SYNTHETIC FIXTURE RUN" in (out / "REPORT.md").read_text()
    for line in (out / "SHA256SUMS").read_text().splitlines():
        h, f = line.split(maxsplit=1)
        assert hashlib.sha256((out / f).read_bytes()).hexdigest() == h


def test_pipeline_setup_book_identical_fills_and_masks(synth):
    out, s, markets, sess, reserved, rsid, pr = synth
    for g in ("primary", "secondary"):
        t = pd.read_csv(out / f"runs/{g}/contextual/setup/trades.csv.gz")
        keys = {m: set(HE._key(t[t.management == m])) for m in HE.MGMTS}
        assert keys["M0"] == keys["M1"] == keys["M2"]
        for f in out.glob(f"runs/{g}/*/*/trades.csv.gz"):
            tt = pd.read_csv(f)
            assert not pd.DatetimeIndex(tt["decision_session"]).isin(reserved).any()
    states = sum((pd.read_csv(f)["state"] == "masked_reserved_session").sum() for f in out.glob("runs/*/*/*/orders.csv.gz"))
    assert states > 0


def test_pipeline_comparisons_and_benchmarks(synth):
    out, s, *_ = synth
    c = s["comparisons"]["primary"]
    for k in ("contextual_vs_baseline_setup", "contextual_vs_baseline_portfolio", "management_identical_entries_contextual",
              "portfolio_by_management_contextual", "displaced_opportunities_contextual"):
        assert k in c
    assert c["management_identical_entries_contextual"]["M1-M0"]["n_pairs"] > 0
    assert set(s["benchmarks"]) == {"capped_entry", "revised_breakout_rev4"}
    assert all(v["sha256_verified"] for v in s["benchmarks"].values())
    assert len(s["criteria"]["criteria"]) == 10


def test_chart_sampling_deterministic_and_excludes_reserved(synth):
    out, s, markets, sess, reserved, rsid, pr = synth
    tdf = {}
    for f in out.glob("runs/*/*/*/trades.csv.gz"):
        tdf[f.parent.relative_to(out / "runs").as_posix()] = pd.read_csv(f)
    for f in out.glob("runs/*/*/*/orders.csv.gz"):
        tdf["orders:" + f.parent.relative_to(out / "runs").as_posix()] = pd.read_csv(f)
    m1, e1 = HE.sample_charts(pr, tdf, markets, rsid)
    m2, e2 = HE.sample_charts(pr, tdf, markets, rsid)
    assert m1.equals(m2) and e1 == e2 and len(m1) > 0
    for r in m1.itertuples():
        w = pd.DatetimeIndex(sess.index)
        win = w[(w >= pd.Timestamp(r.window_first_session)) & (w <= pd.Timestamp(r.window_last_session))]
        assert not win.isin(reserved).any()
    for cat, g in m1.groupby("category"):
        assert list(g["hash"]) == sorted(g["hash"]) and len(g) <= pr["chart_sampling"]["n_per_category"]


# ------------------------------------------------------------------ H1 integrity checks
def test_reserved_list_identity(tmp_path):
    pr = HD.load_protocol()
    rp = pr["reserved_sessions_list"]
    assert rp["sha256"] == "441175a1c531dee50a2e64e7d5936ab458d872e132ad4c57811075ca7f682d30"
    fake = tmp_path / "dev"
    fake.mkdir()
    (fake / HD.RESERVED_LIST).write_text("session\n2016-03-01\n")
    with pytest.raises(HD.SafeguardError):
        HD.verify_reserved_list(fake, pr)
    real = ASPS / "dev"
    if (real / HD.RESERVED_LIST).is_file():
        assert HD.verify_reserved_list(real, pr)["identical"]


def test_dependencies_identical_to_approved_commit(tmp_path):
    pr = HD.load_protocol()
    r = HD.verify_dependencies(pr)
    assert r["files_verified"] >= 40 and r["identical_to_approved_commit"] == pr["approved_commit"]
    h = tmp_path / "hist"
    shutil.copytree(HD.HIST, h)
    lines = (h / "DEPENDENCIES_SHA256SUMS").read_text().splitlines()
    lines[0] = "0" * 64 + lines[0][64:]
    (h / "DEPENDENCIES_SHA256SUMS").write_text("\n".join(lines) + "\n")
    with pytest.raises(HD.SafeguardError):
        HD.verify_dependencies(pr, h)
    pk = json.loads((HD.HIST / "PACKAGES.json").read_text())
    (h / "DEPENDENCIES_SHA256SUMS").write_text((HD.HIST / "DEPENDENCIES_SHA256SUMS").read_text())
    (h / "PACKAGES.json").write_text(json.dumps({**pk, "numpy": "0.0"}))
    with pytest.raises(HD.SafeguardError):
        HD.verify_dependencies(pr, h)


def test_credential_free_refuses_without_revealing(monkeypatch):
    monkeypatch.setenv("FAKE_TEST_API_KEY", "not-a-real-value")
    with pytest.raises(HD.SafeguardError) as ex:
        HD.credential_free()
    assert "FAKE_TEST_API_KEY" not in str(ex.value) and "not-a-real-value" not in str(ex.value)


def test_equivalence_wrappers_identical_and_detect_divergence(world):
    M, s = world
    ref = B.run({"SPY": M}, cfg, VAR, "setup")
    HE.install_equivalence({"rejection_then_advance": 1, "warning_episode": 1, "barriers_swings": 1, "avail_j": 1})
    try:
        got = B.run({"SPY": M}, cfg, VAR, "setup")
        assert got["trades"] == ref["trades"] and got["decisions"] == ref["decisions"]
        assert all(v["checked"] > 0 and v["checked"] == v["calls"] for v in HE.EQ.values())
    finally:
        HE.uninstall_equivalence()
    from sss import references as RF
    real = RF._rejection_then_advance_scan
    try:
        RF._rejection_then_advance_scan = lambda *a: (True, {"rejection_j": -1, "advance_j": -1})
        HE.install_equivalence({"rejection_then_advance": 1, "warning_episode": 0, "barriers_swings": 0, "avail_j": 0})
        with pytest.raises(HE.EquivalenceError):
            B.run({"SPY": M}, cfg, VAR, "setup")
    finally:
        HE.uninstall_equivalence()
        RF._rejection_then_advance_scan = real
    assert B.run({"SPY": M}, cfg, VAR, "setup")["trades"] == ref["trades"]


def test_execution_audit_passes_and_detects(synth):
    out, s, markets, sess, reserved, rsid, pr = synth
    assert s["execution_audit_all_pass"]
    assert sum(a["trades_checked"] for a in s["execution_audit"].values()) > 0
    t = pd.read_csv(out / "runs/primary/contextual/setup/trades.csv.gz")
    o = pd.read_csv(out / "runs/primary/contextual/setup/orders.csv.gz")
    allowed, _ = HE.prepare(markets, sess, reserved, cfg)
    bad = t.copy()
    bad.loc[bad.index[0], "R_alloc_stress"] += 0.5
    bad.loc[bad.index[1], "fill_ns"] = bad.loc[bad.index[1], "decision_t"]
    a = HE.execution_audit(bad, o, markets, cfg, allowed)
    assert not a["all_pass"] and a["violations"]["cost_identity"] >= 1 and a["violations"]["latency"] >= 1


def test_integrity_sensitivities_reported(synth):
    out, s, *_ = synth
    c = s["criteria"]
    d = c["intraminute_drawdown_sensitivity"]
    assert d["approx_adverse_intraminute_drawdown"] >= d["primary_chrono_minute_close_drawdown"] - 1e-12
    assert "n_unresolved" in c["unresolved_sensitivity"]
    r = c["reserved_session_sensitivity"]
    assert "n_exposed" in r and "not unseen" in r["note"].replace("NOT", "not")
    assert len(r["excluding_exposed"]["criteria"]) == 10
    assert s["equivalence_assertions"]["coverage"]["rejection_then_advance"]["checked"] > 0
    assert "BOTH" in s["missed_opportunity_scope"]


def test_unresolved_conservative_sensitivity():
    pr = HD.load_protocol()
    df = _trades([1.0] * 160)
    df["instrument"] = ["SPY" if i < 80 else "QQQ" for i in range(160)]
    df["year"] = [2016 + (i % 6) for i in range(160)]
    df["trade_id"] = [f"t{i}" for i in range(160)]
    df["horizon"] = "intraday"
    df["exit_reason"] = "target"
    df["R_alloc_stress_conservative"] = None
    df.loc[0, ["unresolved", "exit_reason", "R_alloc_stress", "R_alloc_stress_conservative"]] = \
        [True, "unresolved_deadline_beyond_available_sessions", None, -40.0]
    eq = {"allocated": {"chrono_minute_close_drawdown": 0.0}}
    base = HE.criteria(pr, df, eq)
    u = HE.unresolved_sensitivity(pr, df, eq, base)
    assert u["n_unresolved"] == 1 and u["material"] and "C7_max_drawdown" in u["pass_fail_changes"]
