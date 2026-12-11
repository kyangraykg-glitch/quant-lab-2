"""Named synthetic scenarios (spec 7.1) shared by the runner and the charts. Absolute long-space prices on the
deterministic oscillation background (99.1..99.9, one sine cycle per session, 7 warm sessions, scripted bars
start on synthetic 2014-01-13). Mirrored copies are produced by `synthetic.mirror_minutes`."""
from .synthetic import c, path_candles

BO = [c(99.50, 99.66, 99.48, 99.65), c(99.65, 99.80, 99.62, 99.78), c(99.78, 99.79, 99.45, 99.50),
      c(99.50, 99.70, 99.47, 99.68), c(99.68, 99.85, 99.66, 99.84), c(99.84, 99.93, 99.80, 99.90),
      c(99.90, 100.10, 99.88, 100.05)]
HOLD = [c(100.05, 100.12, 100.00, 100.08)] * 4
SPIKE = ((84, 100.9),)
SPIKE_INTERMEDIATE = ((84, 100.9), (140, 100.45))


def path(closes, start=100.05):
    return path_candles(closes, start_open=start, wick=0.03).tolist()


STAIRS = [100.20, 100.35, 100.50, 100.40, 100.30, 100.25, 100.22, 100.36, 100.28, 100.20, 100.15, 100.45, 100.50]
M2A = [c(100.05, 100.30, 100.03, 100.28), c(100.42, 100.55, 100.40, 100.52), c(100.52, 100.62, 100.40, 100.45),
       c(100.45, 100.48, 100.36, 100.38), c(100.38, 100.70, 100.37, 100.68), c(100.68, 100.93, 100.66, 100.80),
       c(100.80, 100.82, 100.60, 100.62), c(100.62, 100.64, 100.30, 100.33)]
SIDE = [c(100.40, 100.42, 100.31, 100.33)] + [c(100.33, 100.35, 100.30, 100.32)] * 6 + \
       [c(100.32, 100.33, 100.29, 100.30), c(100.30, 100.31, 100.20, 100.22)]
M2B = [c(100.05, 100.30, 100.03, 100.28), c(100.40, 100.50, 100.40, 100.45), c(100.45, 100.46, 100.30, 100.35),
       c(100.35, 100.37, 100.28, 100.33), c(100.33, 100.36, 100.32, 100.35), c(100.35, 100.49, 100.34, 100.40)] + SIDE
M2B_RESET = M2B[:6] + [c(100.40, 100.56, 100.39, 100.53)] + SIDE
MULTI = [c(99.50, 99.66, 99.48, 99.65), c(99.65, 100.00, 99.62, 99.92), c(99.92, 99.93, 99.80, 99.85),
         c(99.85, 99.98, 99.80, 99.88), c(99.88, 99.89, 99.60, 99.62), c(99.62, 99.63, 99.35, 99.38),
         c(99.38, 99.40, 99.18, 99.20), c(99.20, 99.22, 98.98, 99.00), c(99.00, 99.99, 98.99, 99.97)]

# name -> (script, spikes, what it demonstrates)
SCENARIOS = {
    "breakout_initial_crossing": (BO + HOLD, SPIKE, "initial crossing of the strength-5 zone at 99.95 enters"),
    "crossing_below_prior_wick": (BO[:5] + [c(99.84, 100.20, 99.80, 99.90), c(99.90, 100.10, 99.88, 100.05)] + HOLD,
                                  SPIKE, "crossing close below the prior candle's high still enters"),
    "equality_not_crossing": (BO[:6] + [c(99.90, 100.10, 99.88, 99.95)] + HOLD, SPIKE,
                              "close equal to the edge is not a crossing; next strict close is"),
    "negative_body_gap": (BO[:6] + [c(100.30, 100.32, 100.05, 100.10)] + HOLD, SPIKE,
                          "gap crossing with a negative body but favorable closing progress enters"),
    "contested_then_reclaim": (BO + [c(100.05, 100.07, 99.93, 99.95), c(99.95, 99.99, 99.90, 99.97)] + HOLD, SPIKE,
                               "close back inside the frozen zone is contested (not invalidation) until reclaim"),
    "failed_crossing_new_lineage": (BO + [c(100.05, 100.07, 99.90, 99.94)] + HOLD, SPIKE,
                                    "close below the adverse edge fails the lineage; re-crossing is a new lineage"),
    "single_retreat": (BO + path([100.20, 100.35, 100.50, 100.40, 100.50, 100.60, 100.70]), SPIKE,
                       "a single retreat is not a correction"),
    "correction_conflict_recovery": (BO + path(STAIRS), SPIKE,
                                     "two-close correction aliases the breakout; local break waits (branch 2); "
                                     "recovery beyond the internal swing resolves and enters on the same close"),
    "multi_zone_one_bar": (MULTI + HOLD, SPIKE, "one bar crossing several zones is one opportunity (aliases)"),
    "intermediate_vs_strong": (BO + HOLD, SPIKE_INTERMEDIATE,
                               "lone 1h level at 100.48 is intermediate; primary target is the strength-3 zone"),
    "m2a_destination_rejection": (BO + M2A, SPIKE, "M2-A: touch of 100.93 without trade-through, rejection, "
                                                   "then support break with positive profit"),
    "m2b_stalled_advancement": (BO + M2B, SPIKE_INTERMEDIATE, "M2-B: two stalled attempts at 100.48, support "
                                                              "break with opposing fast EMA"),
    "m2b_recovery_reset": (BO + M2B_RESET, SPIKE_INTERMEDIATE, "M2-B counterexample: recovery close beyond the "
                                                               "first attempt clears the warning"),
}
