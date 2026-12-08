# Lab 5 replay (practice build): how to use it

The file is `tools/lab5_replay/dist/replay_practice.html`. It is one self-contained page and
makes no network calls. It holds the two practice episodes only. Symbols, dates and real prices
are hidden: prices are rescaled so that the last close before the episode is 100. Times read
`D1 10:30`, which means episode session 1 at 10:30 ET; history sessions are `D-1`, `D-2` and so on.

## Opening it

- **Mac.** Double-click the file. It opens in Safari or any browser.
- **iPad.** The Files app previews HTML without running its scripts, so the page will not work if
  opened from there. Instead, on the Mac, in the folder holding the file, run
  `python3 -m http.server 8000`. Then open `http://<the Mac's local address>:8000/replay_practice.html`
  in iPad Safari, on the same Wi-Fi. The page itself still makes no network calls.
- **Orientation.** Use landscape on the iPad (1180 × 820). For full screen, add the page to the
  Home Screen.

## Gestures (each panel separately)

| Gesture | Effect |
| --- | --- |
| Drag on the chart | Pan in time (and in price once the price scale is manual) |
| Pinch | Zoom in time |
| Drag on the price axis (right edge) | Zoom the price scale (switches off auto-scale) |
| Double-tap | Reset the panel: auto-scale, latest bars |
| ⤢ / ⤡ (top right of a panel) | Show that timeframe alone / back to four panels |
| Mouse wheel (Mac) | Zoom; shift-wheel to pan |

## Drawing (bottom-left buttons)

1. Pick a tool: **―** horizontal line (one tap), **▭** zone (two taps: two prices; it extends to
   the right), **╱** trendline (two taps).
2. **Snap** toggles snapping to the nearest candle high or low.

Drawings are stored in time and price and appear on all four panels. To edit one, tap it in cursor
mode (**↖**) and drag its round handles. **✕** deletes it. **↶ / ↷** undo and redo. Every create,
edit, delete, undo and redo is kept in the log, and nothing is overwritten.

## Trading and checkpoints

**Advancing.** **+5m / +15m / +1h** reveal the next completed bar. A step stops early at a
required checkpoint, at a stop or target fill, or at the session close. The checkpoints come after
the first 5m bar of each session, at 10:00, at 14:00 and at the last 5m bar. At a checkpoint the
advance buttons lock until you record **Wait**, **Skip**, **Hold** (with a position open) or an
action, each with a one-line reason.

**Long / Short.** These open the ticket. Pick the intent (intraday or swing), entry type, context,
one or more reasons and a confidence of 1 to 5, then write one line of reasoning. **Tap chart**
next to Stop, Target or Planned entry and then tap a price on any panel. A stop is expected; "no
stop" is allowed but flagged.

- **Fills.** Orders fill at the next 1-minute open. A bar that opens beyond your stop or target
  fills at that open ("gap through stop"). If one bar touches both the stop and the target, the
  stop fills first and is flagged.
- **Other buttons.** **Add** adds to the position. **Exit** closes it at the next 1-minute open.
  **SL / TP** changes the stop or target, with a reason tag and a line of text; the change applies
  from the next 1-minute bar.
- **Holding over sessions.** Use **Hold** at the session's last bar. An open position at the
  episode's end is recorded as *unresolved*.
- **No performance shown.** The page never shows profit, loss or totals: only fills.

## Saving, exporting, resuming

**Export** downloads the whole log as `replay_<episode>_<records>.json`. On the iPad it goes to
Files › Downloads. You can export at any time, and an export is required when an episode ends.

To resume, choose **Import** and pick an exported file. The page checks the hash chain and replays
the log to the exact same state; a changed file is refused. The page also autosaves in the
browser and offers to resume, but that is only a convenience, so keep your exported files.

**Log** shows the execution messages and the chain head. Please send me your exported logs and any
notes on how the interface feels. The official episodes start only after you approve it.
