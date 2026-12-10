# Existing Strategy Recovery and Rule Attribution

Date: 2026-12-10. Development data only (SPY/QQQ 2016–2021; IWM for Strategy A and MPO). No new strategy runs, variants, threshold sweeps, validation or holdout access.

Every number below comes from ledgers that already existed: frozen trade files, order logs, matched files and decompositions. `attribution.py` only re-aggregates them. Its output is `evidence/attribution.json`, which is deterministic (bootstrap seed fixed).

Conventions:
- **Gross** is the ledger's R.
- **Net** is R − 0.04/risk, the stressed round-trip cost used by every source book. This identity reproduces the published totals (for example, B1 portfolio +88.38R, corrected portfolio −21.29R, capped portfolio −18.07R).
- CI is a 95% trade-level bootstrap of the mean, used for orientation only. The published week-block CIs are quoted where they exist.

**Opportunity families are kept separate.** They are not equivalent hypotheses:

| Family | Ledger key |
|---|---|
| Immediate structural breakout | Family A, `immediate` |
| Breakout retest | Family A, `retest` |
| Original Family B trend continuation | `area …` notes |
| Strategy A directional continuation | T3 trigger, `continuation_a` |
| MPO early area rejection | `mpo` |

---

## 1. Headline

1. **No existing rule set is executable-profitable with confidence.** Every corrected-execution book has a CI that includes zero or is negative.
2. **The historical B1 edge did not survive execution.** B1 earned +89.7R (setup book). Under the corrected contract the same family earned −20.1R. Three mechanisms account for most of the drop, and they overlap:
   - **(a) Unfillable target gaps.** Capping only the gap targets cut the setup book to +18.1R.
   - **(b) Lost swing and overnight carry.** On identical entries, a same-day exit leaves +12.4R.
   - **(c) Cancelled orders.** The 204 orders cancelled under the 2¢ IOC limit were mostly historical winners: +75.7R historically, 62–71% win rate. The 201 orders that filled were historically near flat (+7.5R).
3. **The breakout retest's historical advantage was almost entirely overnight.** Its same-day value was +3.3R of +47.3R. The retest is negative in both corrected books and in the capped books.
4. **The immediate breakout is the only family with a positive point estimate in both capped-entry books.** It is positive under the capped-entry contract: portfolio +0.033R, setup +0.012R. Its in-session R is positive: +10.8R portfolio, +9.8R setup. Its historical same-day value (+16.8R) was the largest of any family.
   - The evidence is weak: the CI spans zero, and 2016 is −11R.
5. **Strategy A's timing advantage is relative, not absolute.** T3 beats random bars of the same interaction by +0.127R, but the random baseline is −0.070R. Its absolute result depends on the portfolio book (+0.057R) and on the runner leg (+12.8R of +14.4R). The setup book, which takes every setup, is −0.020R.
6. **MPO early rejection is negative under every exit policy** (−0.165R to −0.198R net; CIs entirely below zero).

---

## 2. Performance by opportunity family

Columns are n, gross R per trade, net R per trade and net R total. "—" means the family is absent from that book.

### 2.1 Family A and Family B books

| Book | Execution | Immediate breakout | Breakout retest | Family B continuation | All |
|---|---|---|---|---|---|
| V3_D setup | historical | 265 / +0.206 / +0.132 / +34.9 | 240 / +0.301 / +0.219 / +52.5 | 59 / +0.070 / −0.016 / −1.0 | 564 / +0.153 net |
| B1 setup | historical | 155 / +0.353 / +0.284 / +44.0 | 204 / +0.309 / +0.232 / +47.3 | 52 / +0.048 / −0.033 / −1.7 | 411 / +0.218 net |
| B1 portfolio | historical | 147 / +0.370 / +0.303 / +44.5 | 184 / +0.298 / +0.222 / +40.8 | 35 / +0.170 / +0.088 / +3.1 | 366 / +0.241 net |
| B1 setup, target cap only | historical entries, unfillable gap targets capped at 1R | 155 / +0.168 / +0.099 / +15.4 | 204 / +0.142 / +0.065 / +13.2 | 52 / −0.122 / −0.203 / −10.5 | 411 / +0.044 net |
| B1 setup, fixed-trade conservative | as above + 2¢ entry debit | 155 / +0.118 / +0.049 / +7.7 | 204 / +0.086 / +0.009 / +1.9 | 52 / −0.187 / −0.267 / −13.9 | 411 / −0.011 net |
| Corrected setup | corrected contract (1-min latency, 2¢ IOC limit) | 81 / −0.046 / −0.106 / −8.6 | 113 / +0.035 / −0.036 / −4.1 | 23 / −0.250 / −0.325 / −7.5 | 217 / −0.093 net |
| Corrected portfolio | corrected | 78 / −0.061 / −0.122 / −9.5 | 104 / +0.006 / −0.064 / −6.7 | 19 / −0.193 / −0.270 / −5.1 | 201 / −0.106 net |
| Capped setup | corrected + cap close+0.25ρ | 149 / +0.075 / **+0.012** / +1.8 | 200 / −0.019 / −0.090 / −18.1 | 38 / −0.142 / −0.214 / −8.2 | 387 / −0.063 net |
| Capped portfolio | corrected + cap | 136 / +0.094 / **+0.033** / +4.4 | 177 / −0.046 / −0.117 / −20.7 | 25 / +0.002 / −0.072 / −1.8 | 338 / −0.053 net |
| Adaptive pathway setup (context rules changed) | corrected | 17 / −0.107 / −0.167 / −2.8 | 73 / +0.137 / **+0.068** / +5.0 | 23 / — / — / −7.5 | — |
| Adaptive integrated, full exit (matched 102) | corrected | 16 / −0.068 / −0.129 / −2.1 | 66 / +0.130 / +0.062 / +4.1 | 20 / −0.235 / −0.314 / −6.3 | 102 / −0.042 net |
| Adaptive, 50% partial + runner (same 102) | corrected | 16 / −0.103 / −0.165 / −2.6 | 66 / +0.236 / +0.167 / +11.1 | 20 / −0.199 / −0.277 / −5.5 | 102 / +0.028 net |

Profit factors and win rates, net:

| Book | Immediate breakout | Breakout retest | Family B |
|---|---|---|---|
| B1 setup | 1.62 / 59.4% | 1.50 / 57.4% | 0.95 / 44.2% |
| Corrected portfolio | 0.80 / 47.4% | 0.88 / 49.0% | 0.58 / 36.8% |
| Capped portfolio | 1.07 / 56.6% | 0.80 / 51.4% | 0.86 / 48.0% |

Bootstrap net CIs for the families of interest:

| Book | Family | CI |
|---|---|---|
| Capped portfolio | Immediate | [−0.143, +0.203] |
| Capped portfolio | Retest | [−0.300, +0.056] |
| Adaptive pathway | Retest | [−0.185, +0.313] |
| Corrected portfolio | Immediate | [−0.368, +0.116] |
| Corrected portfolio | Retest | [−0.275, +0.135] |

### 2.2 Separate families

| Family | Book | n | Gross | Net | Net R | PF | Win | CI |
|---|---|---|---|---|---|---|---|---|
| Strategy A, T3 continuation | setup | 303 | +0.013 | −0.020 | −6.2 | 0.96 | 50.8% | week-block [−0.162, +0.142] |
| Strategy A, T3 continuation | portfolio | 251 | +0.091 | +0.057 | +14.4 | 1.14 | 53.8% | week-block [−0.080, +0.221] |
| MPO, policy A full exit | setup | 736 | −0.142 | −0.198 | −145.8 | 0.70 | 32.3% | [−0.288, −0.106] |
| MPO, policy B partial + runner | setup | 736 | −0.109 | −0.165 | −121.6 | 0.70 | 38.2% | [−0.241, −0.089] |
| MPO, policy C pressure exit | setup | 736 | −0.113 | −0.168 | −124.0 | 0.68 | 33.6% | [−0.243, −0.092] |

Strategy A and MPO were evaluated under corrected-style execution from the start. They have no "historical" counterpart.

### 2.3 Period split (net R)

| Book | Family | 2016–18 | 2019–21 |
|---|---|---|---|
| B1 setup | Immediate | +0.9 | +43.1 |
| B1 setup | Retest | −1.2 | +48.5 |
| B1 setup | Family B | −6.7 | +5.0 |
| Corrected portfolio | Immediate | −12.0 | +2.5 |
| Corrected portfolio | Retest | −14.1 | +7.5 |
| Capped portfolio | Immediate | −8.2 | +12.7 |
| Capped portfolio | Retest | −22.5 | +1.8 |
| Strategy A portfolio | all | +12.2 | +2.2 |
| MPO A setup | all | −33.0 | −112.8 |

Every Family A result depends on 2019–21. Strategy A is the reverse: most of its net comes from 2018.

---

## 3. Historical versus corrected execution: where the B1 edge went

### Setup book, identical 411 entries unless stated

| Step | Net R | Δ |
|---|---|---|
| B1 frozen (historical fills, swing hold) | +89.7 | |
| Cap unfillable favourable gap targets at 1R | +18.1 | −71.6 |
| + 2¢ entry debit (fixed-trade conservative) | −4.4 | −22.5 |
| Corrected contract (1-min latency, IOC limit, cancellations, re-qualification) | −20.1 (217 trades) | |

All 50 favourable gaps were first-RTH-minute fills on new sessions after extended hours had already printed through the target. They are not executable at the ledger price.

### What the corrected contract removed (portfolio, matched to frozen B1)

Each cell is n / frozen B1 net / corrected net.

| Category | Immediate breakout | Breakout retest | Family B |
|---|---|---|---|
| Excluded winners | 45 / +49.8 / 0 | 57 / +70.6 / 0 | 11 / +13.0 / 0 |
| Excluded non-winners | 21 / −22.9 / 0 | 36 / −41.0 / 0 | 8 / −10.3 / 0 |
| Same entry, deteriorated | 23 / +11.3 / −3.3 | 28 / +3.7 / −14.1 | 4 / −1.5 / −2.3 |
| Same entry, improved | 50 / −5.4 / −2.5 | 57 / +0.5 / +4.6 | 7 / −0.8 / −0.4 |
| Delayed entry | 8 / +11.8 / +2.0 | 6 / +6.9 / +4.1 | 3 / +3.0 / +1.0 |
| New | 5 / 0 / −3.7 | 5 / 0 / −3.2 | 3 / 0 / −3.1 |

---

## 4. Entry cancellation and price-sacrifice effects

### Corrected contract: all 405 submitted orders (portfolio)

Each order is joined to its frozen B1 setup-book outcome where one exists.

| State | Family | n | Arrival open vs trigger close (R) | Matched to B1 | B1 historical net | Same, target-capped | B1 win rate |
|---|---|---|---|---|---|---|---|
| Cancelled | Immediate | 72 | **+0.100** | 70 | **+39.3** | +25.9 | **71.4%** |
| Cancelled | Retest | 112 | +0.092 | 93 | +33.0 | +13.3 | 62.4% |
| Cancelled | Family B | 20 | +0.076 | 17 | +3.5 | +0.9 | 52.9% |
| Filled | Immediate | 78 | −0.059 | 75 | +7.8 | −7.5 | 50.7% |
| Filled | Retest | 104 | −0.067 | 85 | +4.3 | −3.6 | 50.6% |
| Filled | Family B | 19 | −0.064 | 13 | −4.6 | −5.4 | 30.8% |

**Reading.** This is the single largest piece of evidence in the archive.
- The 2¢ limit is adversely selective: it fills the trades that come back (price at arrival is below the trigger close) and cancels the ones that run.
- Even after capping unfillable gap targets, the cancelled set is worth +40.1R and the filled set −16.5R.
- **The historical edge lived mainly in opportunities that the corrected order could not buy.**

### Capped entry (cap = close + 0.25ρ): what paying up recovered (portfolio, control → capped)

| Family | Newly admitted fills | Newly admitted net R | Of which winners | Unchanged same-entry trades |
|---|---|---|---|---|
| Immediate | 53 | **+8.75** | 35 winners, +30.2 | 75, −8.1 |
| Retest | 84 | **−12.07** | 46 winners, +39.4 | 87, −9.7 |
| Family B | 10 | −0.49 | 5 winners, +4.3 | 12, −1.9 |

- Published total: 146 newly admitted, −4.65R.
- Mean price sacrifice: +0.075R per admitted fill (12.4R cumulative). Realized reward/risk about 0.86.

**The price sacrifice pays for itself on immediate breakouts and not on retests.** The retest entries that ran away were not worth chasing: 38 of the 84 lost −51.5R.

### Other families

- **Strategy A:** 71 setup-book cancellations at the cap (63 in the portfolio). There is no matched historical counterpart, so the outcome of those cancellations is **unavailable**.
- **MPO:**
  - 394 of 1,130 qualified setups were cancelled: 215 above the cap and 179 below the floor.
  - Mean price sacrifice was −$0.022, so fills were slightly better than planned.
  - MPO's losses are not an execution artefact.

---

## 5. Intraday versus overnight contribution

### Historical B1 setup book, identical entries: swing hold vs same-day liquidation (root-audit duration-only pairs)

| Family | n | Swing net | Same-day net | Swing / overnight contribution |
|---|---|---|---|---|
| Immediate | 155 | +44.0 | **+16.8** | +27.3 |
| Retest | 204 | +47.3 | **+3.3** | **+44.0** |
| Family B | 52 | −1.7 | −7.7 | +6.0 |
| All | 411 | +89.7 | +12.4 | +77.2 |

### Corrected-execution decompositions (gross R)

| Book / family | n | Held overnight | In-session | Overnight | Exit slippage | Expected drift | Intraday-only trades | Overnight-held trades |
|---|---|---|---|---|---|---|---|---|
| Corrected portfolio, immediate | 78 | 31 | −5.8 | +2.4 | −1.4 | +6.8 | −7.2 | +2.4 |
| Corrected portfolio, retest | 104 | 33 | −2.2 | +4.8 | −2.0 | +7.5 | −5.0 | +5.5 |
| Corrected portfolio, Family B | 19 | 7 | −3.8 | +0.6 | −0.5 | +0.4 | −3.7 | +0.1 |
| Capped portfolio, immediate | 136 | 47 | **+10.8** | +4.1 | −2.0 | +7.5 | **+4.0** | +8.8 |
| Capped portfolio, retest | 177 | 60 | −2.4 | −2.6 | −3.2 | +11.7 | −8.3 | +0.1 |
| Capped portfolio, Family B | 25 | 5 | −0.6 | +1.2 | −0.5 | −0.2 | −1.6 | +1.7 |
| Capped setup, immediate | 149 | 53 | **+9.8** | +3.8 | −2.3 | +9.4 | +4.5 | +6.7 |
| Capped setup, retest | 200 | 64 | +0.8 | −1.0 | −3.6 | +13.3 | −7.9 | +4.1 |

Totals:
- **Capped portfolio:** overnight +2.6R against passive drift of +19.0R (excess −16.4R, CI [−42.4, +7.2]).
- **Corrected portfolio:** overnight +7.7R against drift of +14.7R.

**Reading.**
- Under executable prices, overnight holding earns less than the passive drift that the same exposure would have collected. The historical overnight contribution was mostly unfillable gap targets plus market drift in the 2019–21 advance. It was not a rule-specific edge.
- The capped **immediate** breakout is the only family whose **in-session** contribution is positive under corrected execution.
- **Adaptive matched (102):** flattening overnight cost +2.87 → +1.49R overall. By family:

  | Family | Partial + runner | Same, flat overnight |
  |---|---|---|
  | Retest | +11.1 | +7.5 |
  | Immediate | −2.6 | −0.8 |

- **Strategy A** holds across two sessions (163 of 251 portfolio trades held overnight), but no overnight decomposition exists. Its intraday/overnight split is **unavailable**.
- **MPO** is same-session only.

---

## 6. Matched rule-change effects

### 6.1 Historical sequence V3_D → A1 → A2 → B1 (setup book, matched by opportunity and trigger time)

"Target-capped" re-prices the same trades with the root-audit gap cap. It is a price-only sensitivity; the definition reproduces the published +18.08R for B1.

| Step (rule added) | Removed: n / net / capped | Added (shifted entries): n / net / capped | Book Δ net / capped | Removed by family (n, net) |
|---|---|---|---|---|
| V3_D → A1: trigger candle closes in upper half | 61 / **−8.40** / −11.21 | 21 / −6.63 / −7.93 | +1.76 / +3.29 | immediate 60, −10.85; retest 1, +2.45 |
| A1 → A2: breakout bar body ≥ 0.3 and upper-half close | 29 / **−5.39** / −5.39 | 6 / −2.56 / −2.56 | +2.83 / +2.83 | immediate 29, −5.39 |
| A2 → B1: natural stop risk > 1 ATR | 116 / +0.44 / −6.73 | 25 / +0.15 / −3.84 | −0.32 / +2.86 | immediate 37, +3.77; retest 69, −3.19; continuation 10, −0.13 |

Other matched historical comparisons, all against B1 in the strategy development report:

| Change | Result |
|---|---|
| D1: breakeven at 0.5R | Net Δ −56.2R (loss saved +64.9, wins lost −121.0) |
| D2: structural trailing | Net Δ −10.3R |
| G1: same-day exit, 1.5 ATR cap | 275 trades, +0.048 vs swing +0.277 |
| C1/C2: retest filters | +0.230/+0.231; failed only the +0.02R improvement gate |
| E1: continuation change | Family B 52 → 11 trades at −0.309 |
| F1/F2: bearish side | Both negative (−31.5 / −27.0R setup). By F2 path: immediate −0.088, retest −0.140, continuation +0.523 (n = 11) |

### 6.2 Corrected and capped comparisons

| Comparison | Effect |
|---|---|
| Control → capped (same signals; only the entry limit changes) | Portfolio −21.3 → −18.1R. Immediate +8.75R from newly admitted fills; retest −12.07R |
| Adaptive full exit → 50% partial + runner (identical 102 entries) | −4.24 → +2.87R (+7.11). Retest +6.95, immediate −0.56, Family B +0.73. Win rate 50.0% → 46.1% |
| Strategy A, same fills | All at TP1 +0.013 < 50/50 +0.057 < all runner +0.102 (portfolio). Setup book −0.042 < −0.020 < +0.002 |
| MPO, identical entries | B − A +0.033 [−0.011, +0.072] adjusted; C − A +0.030. All three policies negative |

---

## 7. Component classification

| Component | Classification | Evidence and reason |
|---|---|---|
| **HTF directional context** | **(3) Confounded** | No on/off matched test exists for long-side HTF gating. Adding the bearish side (F1/F2) was negative, but that tests short-side opportunity, not HTF gating. The root audit found expectancy improved in **all** 1H states from 2016–18 to 2019–21, so context does not explain the regime shift. The adaptive cycle changed context rules together with the pathway split and the execution contract. |
| **Structural breakout logic (immediate)** | **(1) Positive, weak** | Historical: positive in every book (+0.284 B1 setup) and the largest same-day value (+16.8R). Corrected: it survives only with capped entry (+0.012 setup, +0.033 portfolio; in-session +9.8 / +10.8R). The CI spans zero and 2016 is −11R. Under the plain 2¢ limit it is negative (−0.122). |
| **Breakout retest logic** | **(2) Negative under executable conditions** (historical positive was overnight) | Same-day value was +3.3 of +47.3R. Negative in the corrected portfolio (−0.064), capped portfolio (−0.117) and capped setup (−0.090). Paying up for retests lost −12.1R. Positive only in the adaptive cycle (+0.068, n = 73), where context rules also changed, so that result is **confounded**. |
| **Original Family B continuation** | **(2) Negative** | Negative or near zero in every book, historical (−0.033 setup) and corrected (−0.27 to −0.33). E1 narrowing made it worse. |
| **EMA5/9 momentum** | **(4) Insufficient** | Only the V2_6 diagnostic exists, and its sign flipped between periods (rejected in the V3 plan). No matched test. |
| **EMA20 displacement** (V3_A) | **(3) Confounded**; the individual result is **unavailable** | The V3 cycle-1 per-config results (`strategy_v3_design.json`) are not in the package. Displacement entered V3_D together with the structural stop and the opposing-only exit. The only standalone figure is the V2_6 diagnostic bucket: trigger within 0.5 ATR of EMA20, n 103 at −0.09R and n 51 at −0.12R in the two periods. That is descriptive, not matched. |
| **Original breakout candle quality** (A2) | **(1) Positive**, small, historical only | Removed 29 immediate trades, −5.39R (unchanged by target capping); book +2.83R. No separate corrected-execution test; every corrected book inherits it. |
| **Trigger candle quality** (A1) | **(1) Positive**, small, historical only | Removed 61 trades (60 immediate), −8.40R (−11.21 capped). Shifted replacement entries gave back most of it (−6.63); book +1.76 (+3.29 capped). The rule-level evidence agrees: lower-half trigger closes were −0.02R vs +0.19R (n 107). |
| **Entry timing and price sacrifice** | Immediate **(1) positive**; retest **(2) negative** | The corrected IOC limit cancelled the historical winners (+75.7R, about 62–71% win rate). Capping the entry at +0.25ρ recovered immediate breakouts (+8.75R) and hurt retests (−12.07R). Strategy A's T3 timing beats same-interaction random bars by +0.127R, but against a negative baseline. MPO price sacrifice was negligible. |
| **Natural stop distance** (B1, > 1 ATR) | **(4) Insufficient** (neutral) | Removed 116 trades worth +0.44R at ledger prices (−6.73R target-capped); book Δ −0.32 / +2.86. B1's per-trade gain came from fewer trades, not from removing losers. The corrected funnel's 303 natural-minimum rejections have no outcome. |
| **Minimum structural reward** (no significant opposing area inside 1R) | **(4) Insufficient** | 359 corrected-contract rejections, with no outcome recorded for rejected rows. MPO and Strategy A use their own room rules, with no on/off comparison. |
| **Full target vs partial and runner** | Breakeven and trailing **(2) negative**. Keeping a runner vs taking everything early: **(1) positive in direction, insufficient in size** | D1 −56.2R; D2 −10.3R. A runner beat full or TP1 exits on identical entries in three independent samples: adaptive +7.11R, Strategy A all-runner > 50/50 > all-TP1 in both books, MPO B − A +0.033. None has an adjusted CI above zero. |
| **Overnight exposure** | **(3) Confounded** with market drift and unfillable gaps | The historical swing contribution was +77R. Under executable prices, overnight R is below passive drift (capped +2.6 vs +19.0; corrected +7.7 vs +14.7). The adaptive overnight-flat test cost −1.38R. |
| **Execution costs and cancellations** | **(2) Negative**, decisive | Target cap −71.6R; 2¢ debit −22.5R; the IOC limit cancelled the trades that carried the historical edge. Cost ≥ 10% of ρ on 217 qualification rows. |

---

## 8. Recovering the strongest opportunities

### Winners vs losers vs excluded vs delayed vs cancelled

- **Cancelled orders.**
  - The cancelled set is where B1's winners were: 71% of cancelled immediate breakouts and 62% of cancelled retests were historical winners.
  - Arrival price was +0.09–0.10R beyond the trigger close.
  - The filled set was historically about break-even (50.7% / 50.6% win).
- **Delayed corrected entries** kept positive value (17 trades: frozen +21.7R → corrected +7.0R).
- **Same-entry trades:**
  - deteriorated mainly in the retest (+3.7 → −14.1R) through stop gaps and lost gap targets;
  - immediate same-entry trades lost less (+11.3 → −3.3).
- **Newly admitted capped fills:**
  - Immediate: 35 winners at +30.2R against 18 losers at −21.4R.
  - Retest: 46 winners at +39.4R against 38 losers at −51.5R.

### Did the breakout and retest advantages survive corrected execution?

| Family | Survived? | Detail |
|---|---|---|
| Immediate breakout | **Partially** | Only with the capped entry: positive in-session, small and unconfirmed |
| Retest | **No** | Its historical advantage was overnight carry and gap-target fills. Corrected and capped retests are negative. The adaptive +0.068 is under different context rules and management (confounded). |

### Reconciling Strategy A

Two different questions are involved:
- **Timing** compares the T3 bar against other readiness-passing bars of the same interaction under identical execution and management.
- **Management** compares exits on identical fills.

Points:
1. T3 is better than a random bar (+0.127R, p = 0.006). The pool itself is negative (−0.070R), so the advantage moves a losing opportunity to around zero.
2. The runner carries the result.
   - Portfolio: the runner leg is +12.81R and the TP1 leg +1.61R. All-runner gives +0.102R per trade.
   - Setup book: all-runner gives only +0.002R per trade.
3. The +0.077R gap between the portfolio (+0.057) and the setup book (−0.020) comes from capacity and duplicate selection, not from a trading rule. It is concentrated in 2018 and SPY (+13.3R; IWM −3.0R).

**Conclusion:** the timing rule has relative value. Full-runner management does not turn the family into executable profit in the book that takes every setup.

---

## 9. Rules worth preserving (evidence-supported)

1. **Trigger candle quality** (A1) and **breakout candle quality** (A2). Both are matched-positive historically. The trades they remove are immediate breakouts that lose with or without gap targets.
2. **The immediate structural breakout as the entry hypothesis**, bought with a **capped marketable entry** (close + 0.25ρ) rather than a 2¢ IOC. This is the only entry-execution pairing whose matched effect is positive under the corrected contract.
3. **No breakeven or trailing stop.** D1 and D2 are matched-negative.
4. **Keeping a runner rather than taking everything early**, as a direction only. It is consistent across three samples but never significant, so it should not be treated as an established rule.
5. **The corrected execution contract itself** (1-min latency, target cap, stop slippage, stressed cost) as the only acceptable accounting.

## 10. Rules that should remain rejected

| Rule | Reason |
|---|---|
| Original Family B trend continuation (and the E1 narrowing) | Negative in every book |
| Bearish side as built (F1/F2) | Negative |
| Breakeven at 0.5R (D1) and structural trailing (D2) | Negative |
| Same-day exit as a rescue for swing B1 (G1) | Removed most historical value without addressing execution |
| Buying retests at a capped premium | −12.07R on admitted fills |
| MPO early area rejection, all three policies | Negative with CIs below zero |
| Strategy A as a standalone strategy | Failed its frozen gates; setup book negative |
| Any result that relies on historical zero-latency fills or uncapped gap targets | These are not executable |

## 11. Unresolved questions

1. **EMA20 displacement, structural stop and opposing-only exit individually.** The V3 cycle-1 per-config results are not in the package, so these effects are **unavailable** and remain confounded inside V3_D.
2. **HTF context gating** has no matched on/off test on the long side.
3. **Minimum structural reward and natural-minimum stop rejections.** The 359 and 303 rejected rows have no recorded outcomes. Whether these rules remove winners or losers is unknown.
4. **Regime dependence.** Every Family A result is negative in 2016–18 and positive in 2019–21 under both historical and corrected execution. The root audit could not attribute this to context or EMA state. It is unresolved whether any Family A rule works outside a rising market.
5. **Corrected-execution outcome of cancelled orders.** We know their historical value and the capped-entry result for some of them. A capped entry for retests was negative, but no partial-runner version of the capped immediate breakout exists.
6. **Strategy A's overnight split** and the **historical counterpart of its cancellations** are unavailable.
7. **Instrument dependence.** The capped immediate breakout is QQQ +7.4R vs SPY −3.0R (portfolio). The B1 historical split was balanced. Whether this asymmetry is real is unknown.

---

## 12. Recommended foundation (one)

**Immediate structural breakout (Family A `immediate`, B1 qualification including A1/A2 candle rules) under the corrected contract with the capped entry (close + 0.25ρ) — the `capped_entry` immediate subset.**

This is the least-refuted existing rule set, not a validated strategy.

**Supporting evidence.**
- It is the only family with a positive point estimate in both capped-entry books: setup +0.012R (149 trades), portfolio +0.033R (136, PF 1.07).
- Its in-session contribution is positive (+9.8 / +10.8R), so it does not depend on overnight drift. It also had the largest same-day value historically (+16.8R).
- The cancellation evidence explains why it failed under the 2¢ IOC limit: cancelled immediate breakouts were 71% historical winners, and paying up to 0.25ρ recovered +8.75R net on 53 admitted fills.
- Both candle-quality rules that protect it are matched-positive.

**Limitations.**
- The CI spans zero widely: portfolio [−0.143, +0.203].
- Positive in 4 of 6 years: 2016 −11.0R; 2019 −0.3R.
- Instrument-asymmetric: QQQ +7.4, SPY −3.0.
- Under the adaptive cycle's uncapped corrected execution it was negative (17 trades, −2.8R).
- Its overnight portion (+4.1R) is below drift (+7.5R).
- Every expectancy figure here is development-period evidence, already examined several times. **No historical result in this report is evidence of executable profitability.** Any increment on this foundation needs its own pre-registered matched comparison against the capped immediate-breakout control.

---

### Files

- `attribution.py` — re-aggregation of existing ledgers (no strategy code, no market data).
- `evidence/attribution.json` — every table in this report.

Sources:
- `reconciled/`
- `execution_foundation/release_evidence/`
- `capped_entry/evidence/{run,overnight}/`
- `root_audit/evidence/duration_only_pairs.csv.gz`
- `adaptive_cycle/evidence/`
- `continuation_a/evidence/standalone/`
- `mpo/evidence/run/`
- the published reports for D1/D2/C/E/F/G and the Strategy A random benchmark.
