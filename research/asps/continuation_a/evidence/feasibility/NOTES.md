# Strategy A feasibility (outcome-blind), 2026-12-10

- 374 distinct qualified decisions (IWM 131, QQQ 130, SPY 113; long 155, short 219). Threshold of 150 and 30 per symbol: **pass**.
- Consistency with the playbook review:
  - Interaction ids are identical (14,635).
  - T3 is identical wherever it fired here.
  - The evidence has 1,124 T3s that don't fire here. All 1,124 have an acceptance recorded before their T3; the pre-registered search stops at acceptance. 1,122 are labelled "rejected"; the other 2 are labelled "accepted" (acceptance on bar k+1, neither with-trend).
  - The code comment in `feasibility.py` says the difference is "acceptance after a rejection". It is any acceptance, which is the frozen rule.
- Prefix invariance (`check_prefix_a.py`, SPY 2016–2018 cut at 2017-11-15): 1,503 interactions identical before the horizon.
- Time-masked charts (`charts/`) were inspected; the trigger, stop, TP1, cap and runner match the rules.
