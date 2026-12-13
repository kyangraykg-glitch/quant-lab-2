"""B1 V3 Configuration 1: original A0 entries with only the 15m EMA-classifier consolidation gate removed.
Frozen in C1_SPEC.md / c1_spec.json. Management stays rev.py R3. rev.py is not modified."""
import rev


def intents(R, R3, P, keep_consolidation_gate):
    """A0 decision rows from rev.intents(ema_gates=False), which writes model.confirmed's loop out and records every EMA
    flag at each candidate row. A row is kept when the A0 EMA gates pass: not in warm-up, EMA5 > EMA9, displacement
    (close - EMA20 >= 0.5 ATR15) and, only if keep_consolidation_gate, st15 != consolidation. With the gate kept this must
    reproduce b1v2.intents_a exactly (tested). Pre-trigger events do not depend on EMA gates and are returned unchanged."""
    rows, events = rev.intents(R, R3, P, False)
    out = [r for r in rows if (not r["ema_warm"]) and r["ema_mom"] and r["ema_disp"]
           and (not keep_consolidation_gate or not r["ema_st15_cons"])]
    return out, events


def key(rows):
    return sorted((r["t"], r["instrument"], r["opp"], r["j"], r["jd"], r["T"], r["I"], r["trigger_close"]) for r in rows)
