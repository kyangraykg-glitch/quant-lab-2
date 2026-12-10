# MPO feasibility (outcome-blind), 2026-12-10

**Geometry screen reproduced exactly from `interactions.csv`:** 1,244 (SPY 476, QQQ 422, IWM 346; long 685, short 559). The medians are:
- reward 2.51R;
- risk $0.61;
- risk 0.85 ATR;
- cost 6.6%.

The same-session excursion shares are 64.4% (reaching 1R) and 27.5% (reaching the opposing area).

**Implementation:**
- Interaction ids are identical to the CSV (14,635).
- The geometry-pass set is identical to the screen (1,244).
- 114 setups fall outside the decision window, leaving **1,130 qualified**: SPY 424, QQQ 386, IWM 320; long 622, short 508.
- The threshold of 150 and 30 per symbol passes.

**Duplicate flags:** none. No opposite-side same-bar signals, and no same-side signals within 15 minutes.

**Year distribution is skewed** by the fixed $0.40 risk floor:

| Year | Qualified |
|---|---|
| 2016 | 65 |
| 2017 | 27 |
| 2018 | 182 |
| 2019 | 149 |
| 2020 | 328 |
| 2021 | 379 |

2017 has SPY 4, QQQ 8 and IWM 15.

**Planned geometry (medians):**
- risk $0.60 (0.84 ATR);
- T at 2.44R;
- stressed cost 6.4% of ρ.

The cap binds at 0.25ρ in 870 cases and at the 1R-room midpoint in 260.

**Context (recorded only):**
- router: transition 521, trend 450, range 159;
- 1H with the side: 362.

**Prefix invariance** (`check_prefix_mpo.py`): 1,503 interactions identical.

**Charts:** inspected. The interaction bar's wick is hidden behind the decision line. Its numbers were checked: IWM short extreme 136.83, stop 136.85; QQQ long extreme 214.35, stop 214.33.
