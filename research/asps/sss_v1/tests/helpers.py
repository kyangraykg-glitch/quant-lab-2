"""Shared synthetic fixtures. Absolute prices; the deterministic background oscillates 99.1..99.9."""
from sss import book as B, inherited as I, perception as P, synthetic as SY

cfg = I.load_config()
# commit 99bbdc3 (SSS v1.1) behaviour: every correction-pass flag off; used to pin v1.1 regression tests
CFG11 = {**cfg, "corrections": {k: False for k in cfg["corrections"] if k != "note"},
         "primary_variant": {**cfg["primary_variant"], "management": None}}
FLAGS = [k for k in cfg["corrections"] if k != "note"]


def only(*flags):
    """Config with only the named correction flags on (attribution)."""
    return {**cfg, "corrections": {k: (k in flags) for k in FLAGS}}


c = SY.c
VAR = {"interpretation": "contextual", "cap_policy": "emax", "destination_policy": "primary"}
BASE = dict(VAR, interpretation="structural_baseline")

# Breakout of the 99.95 zone (PD high + 1h swing): dip to 99.45 (15m swing low confirmed two bars later),
# advance, and a close at 100.05 strictly above the zone on scripted bar 6 (j = k0 + 6).
from sss.scenarios import BO, HOLD  # noqa: E402
SPIKES = ((84, 100.9),)


def build(script, mirror=False, spikes=SPIKES, conf=None, **kw):
    m, s, k0 = SY.scenario(script, spikes=spikes, **kw)
    if mirror:
        m = SY.mirror_minutes(m)
    return P.build("SYN", m, s, conf or cfg), m, s, k0


def run(script, variant=VAR, book="setup", mirror=False, spikes=SPIKES, management=None, conf=None, **kw):
    conf = conf or cfg
    M, m, s, k0 = build(script, mirror, spikes, conf, **kw)
    r = B.run({"SYN": M}, conf, variant, book, management=management or (None if book == "setup" else "M0"))
    return M, r, k0


def path(closes, start=100.05):
    return SY.path_candles(closes, start_open=start, wick=0.03).tolist()


def engine(script, variant=VAR, mirror=False, spikes=SPIKES, conf=None, **kw):
    """Step one direction engine over the whole scenario without execution feedback (no fills), so lineage
    state can be inspected. Long scenario -> d=+1; mirrored scenario -> d=-1."""
    conf = conf or cfg
    M, m, s, k0 = build(script, mirror, spikes, conf, **kw)
    Es, sh = B.engines_for(M, conf, variant)
    E = Es[-1 if mirror else 1]
    out = B.step_to(E, len(M.tf["15m"].C) - 1)
    return M, E, out, k0


def fam_t(lineage):
    p = lineage.split("|")
    return p[2], p[3]


def actions(out, k0, family=None, origin_from=None):
    """Normalized decision sequence: (j, family, origin_t, action, branch, event)."""
    res = []
    for j, (dec, extra) in out:
        f, t0 = fam_t(dec.lineage)
        if j < k0 or (family and f != family) or (origin_from is not None and int(t0) < origin_from):
            continue
        res.append((j, f, t0, dec.action, dec.branch, extra.get("event")))
    return res


def both(script, variant=VAR, **kw):
    """Run long and mirrored; assert identical normalized decisions; return the long run."""
    a = engine(script, variant, False, **kw)
    b = engine(script, variant, True, **kw)
    assert actions(a[2], a[3]) == actions(b[2], b[3]), "mirror asymmetry"
    ea = [(e["j"], e["kind"]) for e in a[1].events if e["j"] >= a[3]]
    eb = [(e["j"], e["kind"]) for e in b[1].events if e["j"] >= b[3]]
    assert ea == eb, "mirror asymmetry in events"
    return a


def t_of(M, j):
    return int(M.tf["15m"].end[j])
