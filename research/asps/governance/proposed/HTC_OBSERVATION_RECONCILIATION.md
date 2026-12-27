# HTC observation: checklist reconciliation and proposed corrections

> **PROPOSED, 2026-12-27. NOT APPROVED (decision A-13).** No frozen file or approved protocol has been edited. Until approval, **do not follow the checklist in section 9 of `HTC_STRATEGY_SPEC.md`.**

## 1. The problem
The checklist describes the first design of HTC. The owner corrected it on 2026-12-19, and the frozen candidate uses a 30-minute trigger instead of a 1-hour one. The specification keeps the old text in several places, with the corrections at the end (section 11).

**Which record governs:** the frozen code (`htc.py`, checksum verified today), then `htc2_contract.json`, then section 11, then the rest of the specification. The automated observation uses the frozen code, so **these errors affect a person following by hand, not the recorded results.**

## 2. Checklist against the frozen rules

| # | The checklist says | The frozen rules do | Risk |
|---|---|---|---|
| **C1** | Wait for a **1-hour** close above the lower high | A completed **30-minute** close above the latest confirmed 30-minute lower high | **High.** Different trades. The 1-hour version was infeasible and never evaluated |
| **C2** | After the first target, move the **stop to entry** | The stop **stays** at its structural level | **High.** Changes the payoff. The owner removed this rule |
| **C3** | "Trail under confirmed 4-hour higher lows" | Raise only for a 4-hour low formed **after entry** and confirmed by a later 4-hour close above the highest high before it | **High.** Easy to raise too early |
| **C4** | "At least 1R above the *expected* trigger" | Checked at the trigger close **and again at the actual entry price**. Failure cancels the trade | **High.** Takes trades HTC would reject |
| **C5** | No cancel rule | Cancel if the entry open is at or above the prior high, or at or below the stop | **High** |
| **C6** | No risk limits | Risk must be 0.4 to 2.5 daily ATR, at the trigger and at entry | Medium |
| **C7** | Silent on repeats | Only the **first** trigger in a correction counts, even if it is then rejected or cancelled | **High.** A person might take the second |
| **C8** | "For each instrument" | SPY and QQQ only | Medium |
| **C9** | "Within 20 sessions" | 1 to 20 sessions after the high. Never on the day of the high | Medium |
| **C10** | "Time exits at 15 and 30 sessions" | 15 applies **only if the prior high has not been reached**; 30 is the overall limit. Counted after the entry session, at the close | Medium |
| **C11** | "Open risk at most 3R" | Also one position per instrument in the account book. With two instruments the 3R limit cannot bind | Low |
| **C12** | "About 10 minutes" a day, after the close | Triggers occur during the session, at any 30-minute close | Medium. Following live needs attention all session |
| **C13** | Limits treated as filled when touched | A limit counts as filled only if price trades $0.01 beyond it. If one bar reaches both stop and target, the stop counts | Low by hand; matters when comparing results |
| **C14** | "Are the last two daily swing highs and lows rising?" | The **prior high** must exceed the swing high before the last higher low, and that low must exceed the one before it | Medium. Usually agrees, but not always |

## 3. The same old text elsewhere

| # | Where | Problem |
|---|---|---|
| **S1** | Specification §1, §2 (prior high and trigger level), §3 (Rule T and "After T1"), §10 ("Runner") | Repeat the 1-hour trigger or the breakeven stop |
| **S2** | Specification, top | Says "Not frozen, not implemented, not evaluated". All three have since happened |
| **S3** | Specification §2, definition of the prior high | Says the highest high "since the bar of SL1", the last higher low. **The frozen code measures from the last confirmed daily swing high,** then takes the last swing low before that high. The two usually agree but need not. The code governs |
| **S4** | Specification §3, uptrend rule | Says the last two confirmed swing highs must rise. The code requires the *prior high itself* to exceed the swing high before the last higher low, and that low to exceed the one before it |
| **S5** | `HTC2_RESULTS.md` §4 | Suggests using the 2025–2026 data later as a final test. That data has since been used |

## 4. Observation materials against the frozen rules

| # | Finding | Effect | Proposed correction |
|---|---|---|---|
| **O1** | **A partial bar could be saved permanently.** The download stops 16 minutes before the current time and later downloads never go back. Run at 16:05, its window ends at 15:49, inside the 15:30–16:00 bar. *Found by reading the code. Not tested, because that needs a data request* | **High.** A wrong closing bar could alter signals and exits, with no warning | Run only **after 17:00 New York time** (after 14:00 on early-close days). Never during a session |
| **O2** | The daily script checks `htc.py` only. `bars.py`, which builds the bars, is also frozen but is not checked | Medium. A change there could go unnoticed | Before each run: `sha256sum -c htc2_freeze.sha256`. All seven files matched today. That list does not cover the recording script, the download script, the access gate or the configuration, so record their checksums in the addendum when it is approved |
| **O3** | The script records **every** qualifying setup. HTC's headline figures (72 trades) come from the one-position-per-instrument book. History has 75 against 72 | Medium. "30 trades" could be read two ways | State that the 30 are setups, as the protocol says, with the account book beside them |
| **O4** | Signals that are later cancelled are not recorded | Low | Note it. No change to the script |
| **O5** | The protocol says the January 2025 to June 2026 bars were "never requested" and outcomes "remain unread" | Records only. True when written; since used by the consolidated evaluation | Dated note (D-11) |
| **O6** | The configuration says "no replay exposure after 2024". Five replay sessions fall in 2025–26 | None for trades from 2027 | Dated note (D-19) |
| **O7** | Observation credits no dividends. The 2016–2021 results did | Low; slightly conservative | State it in reports |
| **O8** | The protocol calls HTC-A PROMISING. Its latest class is REMAIN_CLOSED | Labels only | Decision A-5 |
| **O9** | The script runs after the close, using the full day's bars | It tests the rules. **It does not test whether a person can follow them in real time** | State this limit plainly |
| **O10** | The script does not check for **missing** bars or sessions | Medium. A gap in the data could pass unnoticed | After each run, confirm that every session since the start has a full set of bars: 13 on a normal day, 7 on a 13:00 close |
| **O11** | No script produces the one-position-per-instrument account book | Low | Prepare it by hand from the ledger for the review, or approve a small reporting script later |

---

## 5. Proposed corrected card: HTC-A by hand

> *Proposed. For study and paper observation only. No live orders. If this card and the frozen code differ, the code governs.*

**Chart settings:** SPY and QQQ only. Regular session, prices not adjusted for dividends. Daily, 4-hour (09:30–13:30 and 13:30–16:00) and 30-minute bars. Daily ATR(14), Wilder, from the last completed day.

**Swing point:** a high above the two bars before it and at least equal to the two after. A low is the reverse. It counts only once the second bar after it has **closed**.

**After the close: is there a setup?**
1. **Mark the prior high:** the highest price since the last confirmed daily swing high.
2. **Mark the last higher low:** the last confirmed daily swing low before that high. Is it above the swing low before it? Is the prior high above the swing high that came before this low? If not, **no trade.**
3. Will the **next** session be 1 to 20 sessions after the day of the prior high? (The first session after it counts as 1.)
4. Has price fallen at least one daily ATR from the prior high? If not yet, it may still do so during the next session: see step 8.
5. Since the day of the prior high, has any day **closed** below the last higher low? If so, **no trade.**

**During the next session: is it ready?**

6. Mark the latest confirmed **30-minute** swing high formed after the prior high, and below it. This is the trigger level.
7. **Wait** for a completed 30-minute bar to **close** above it.
8. At that close, check the following:
    - the lowest price since the prior high, *including today*, is at least one daily ATR below it;
    - today has **not** traded above the prior high.
    - On the day's last bar, also check that it did not close below the last higher low.
    - *If any of these fails, this close does not count. Keep waiting. If today has traded above the prior high, stop for today and start again at step 1 after the close.*
9. The first close that passes step 8 is **the** trigger. There is only one per correction. If it then fails step 10 or 11, this correction is finished.
    - **Correction low** = the lowest price since the prior high, up to this close. It is now fixed.
    - **Stop** = correction low minus 0.10 daily ATR.

**Enter or cancel?**

10. **At the trigger close:** risk = closing price minus stop. Reject if risk is outside 0.4 to 2.5 daily ATR, or if the prior high is less than one full risk away.
11. **At the next 30-minute open** (the next morning's open if the trigger was the day's last bar):
    - Cancel if the open is at or above the prior high, or at or below the stop.
    - Entry price = open plus $0.02. Repeat the two checks in step 10 with this price. Cancel if either fails.
12. Otherwise record a paper entry.

**In the trade**

*If price touches the stop, record everything still held as sold, at the stop or at the open if it gaps through, less $0.02. A target counts only if price trades at least $0.01 beyond it, or if a bar after entry opens at or beyond it. If one bar reaches both, the stop counts first.*

13. **Leave the stop alone** until the prior high is reached. **Never move it to the entry price.**
14. At the prior high, record half sold.
15. Then, and only then, raise the stop when a 4-hour higher low is confirmed:
    - the low is a 4-hour swing low in a bar *after* the 4-hour bar that contains the entry; and
    - the second bar after that low, or a later one, **closes above** the highest 4-hour high from the entry's own bar up to the bar before the low.
    - The new stop is that low minus 0.10 daily ATR (the ATR at entry). Never lower it.
    - *If one was already confirmed before the prior high was reached, apply it as soon as half is sold.*
16. Sell the rest at the measured move: prior high + (prior high − correction low).
17. **Time limits:** if the prior high has not been reached by the close of the 15th session after entry, exit everything. Exit any remainder at the close of the 30th.

**Unclear at any step? Wait, or no trade. Write down why.**

*Status: fewer than 100 historical trades, class REMAIN_CLOSED, not validated. The card has never been tested with a person.*

---

## 6. Proposed supersession notice

> **To be saved as `htc/HTC_CHECKLIST_SUPERSESSION_NOTICE.md` if approved.** The specification is checksummed, so the notice is a new file and the specification is not edited.
>
> **HTC checklist superseded.** Section 9 of `HTC_STRATEGY_SPEC.md`, and the matching text in its sections 1, 2, 3 (including Rule T) and 10, describe an earlier design and must not be used to trade or observe HTC-A. They use a 1-hour trigger and a stop moved to entry. The frozen candidate uses a 30-minute trigger and never moves the stop to entry. Use the corrected card. The original stays in place as a historical record. No rule, parameter, result or class has changed.
>
> *Effective date: ____. Approved by the owner: ____.*

## 7. Proposed addendum to the observation protocol

> **To be saved as `htc/PAPER_OBSERVATION_ADDENDUM_1.md` if approved.** It explains how to run the approved protocol. It does not change it.
>
> 1. Fetch and record after 17:00 New York time (14:00 on early-close days), never during a session.
> 2. Before each run, check all frozen files with `sha256sum -c htc2_freeze.sha256`, and the recording script, download script, access gate and configuration against the checksums listed here on approval: ____. If any differ, do not run. After each run, confirm that no bar or session is missing.
> 3. The 30 closed trades are recorded setups. The account book is prepared from the ledger and shown beside them at the review.
> 4. Reports state that no dividends are credited and cancelled signals are not recorded.
> 5. The protocol's description of the 2025–2026 data was correct on 2026-12-20. Later approved work used SPY and QQQ data to 2026-12-18.
> 6. This observation tests the frozen rules, not manual execution.

## 8. What needs approval
(a) The supersession notice. (b) The corrected card. (c) The protocol addendum. Each can be accepted separately. **Items 1 and 2 of the addendum matter most before 2027-01-04,** because a bad first bar could not be repaired without breaking the rule that saved files are never overwritten.
