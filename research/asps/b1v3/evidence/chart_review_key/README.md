# Chart-review key (keep separate from the blind set until the review is returned)

**Do not send this folder, `../chart_package/`, or `../chart_package/outcome_ledger.csv` to the reviewer before the assessment is returned.**

| File | Content |
|---|---|
| `KEY.csv` | Blind id (B01–B45) → original example number, selection category, all category memberships, instrument, opportunity id, decision time, original decision chart, outcome chart (in `../chart_package/`) |
| `../chart_package/outcome_ledger.csv` | Outcomes, by original example number |
| `../chart_package/outcome/` | Outcome charts |
| `../chart_package/decision/` | The labelled decision charts: identical panels, but the title carries the category |

**How the blind set was made** (`chart_blind.py`)
- `chart_pkg.py` was re-run, and its decision ledger was asserted equal to the committed package.
- Each decision chart was re-drawn with:
  - a neutral title;
  - a blind id from a seeded permutation (seed 20261213);
  - no opportunity id;
  - no natural-risk figure (it would have identified the five natural-rejected examples).
- Panels, levels, bands and the other footer fields are unchanged.

## Comparison plan, fixed before the review is returned (descriptive only; no filter follows from it)
1. Against outcomes, cross-tabulate:
   - `expected_quality` (high / medium / low);
   - `meaningful_structural_progression`;
   - `boundary_type`.

   Use net R for executed examples (categories 1–7: A0 × R3), and the subsequent path for the rest, reported apart.
2. Agreement between `boundary_type` and the audit's mechanical classes:
   - internal vs at the 30-session high;
   - previously violated vs fresh;
   - polarity.
3. Answer: did the reviewer rank fast failures (category 2) and 2016 failures (category 4) lower than successful trades (category 1), at better than chance?
   - Five examples per category; report counts, not significance.
4. Any recognisable pattern becomes a **hypothesis** for owner review. It is not converted into an entry rule without a separately frozen and authorized evaluation.
