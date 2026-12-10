# Capped-entry contract: H1/H2 discrepancy and owner clarification (2026-12-10)

**Intended contract (owner clarification).** The maximum executable long entry price is the decision close plus 0.25 × the original planned structural risk per share:

    cap = close + 0.25 * rho,   rho = (close + 0.02) - stop

- Cancel if arrival open + 0.02 > cap. Otherwise fill at open + 0.02.
- Planned R, stop and target are unchanged.
- This is what `capped_entry/capped.py` implements, and it is what produced the `capped_entry_025R` evidence.

**Discrepancy.** The H1 and H2 pre-registrations froze a different allowance:

    cap = close + 0.25 * (target - (close + 0.02))

This is 0.25 × the planned *target distance* (`h1_range_fade/freeze.json` "allowance", `h1.ALLOW`; `h2_structure_first/freeze.json`, `h2.ALLOW`).

H2's freeze flagged the wording ambiguity. H1's did not.

**Impact on evidence: none.**
- H1 stopped at its outcome-blind feasibility check. No H1 order was ever simulated.
- H2 ran recognition and feasibility only. The allowance never entered a computation.
- `verify_h1.py` exercised the generic replay with the *frozen control's* functions only.
- No reported number depends on the discrepant rule.

**Handling.**
- The frozen H1 and H2 files and their hashes are preserved unchanged as historical records.
- Any future authorized executable configuration uses the intended contract above (`capped_entry.capped_plan` semantics). That includes any later H2 test, and it must state the contract explicitly in its own pre-registration.
