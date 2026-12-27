# HTC-A by hand: observation card

> *Approved 2026-12-27 (decision A-13). For study and paper observation only. No live orders. If this card and the frozen code differ, the code governs.*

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
