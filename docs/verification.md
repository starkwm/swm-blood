# Comparing swm implementations

Run `make parity` from the Blood checkout with the Swift repository at `../swm`. This needs Python 3.9 or later, the Swift build tools, a logged-in macOS desktop and access to the pinned dependencies. Keep the display and Space arrangement stable during the comparison.

The check builds a disposable copy of Swift with a private socket path and a read-only snapshot command. It walks the Swift help tree and compares help text, shell completions, typo diagnostics and exit codes. The reference includes the Blood-only commands, settings and rule help. It compares both clients’ JSON and standard output against a temporary listener. Request IDs vary between calls. The listener echoes each ID. No captured window commands go to a window manager.

Next, both clients talk to a Blood control socket backed by a simulated desktop. Each runs a reload script that invokes the other client. The check verifies settings, rule replacement on commit and restoration after failure. It runs the Blood client’s `doctor` command, checks empty history and named lists, verifies errors for missing layouts and scratchpads, adds a memory rule and verifies that the width limit and both layout switches survive a failed reload. Finally, it compares live display and Space queries from the two implementations. This comparison excludes Space window lists because the Swift snapshot skips application discovery.

## Replaying desktop changes

Run `blood test -k replay` to exercise the planner without Accessibility or live windows. The shared [dwindle fixture](../tests/fixtures/dwindle.json) lists successive window IDs, the new focus, minimized IDs and expected frames as `[id, x, y, width, height]`. The display starts at (-1000, 20), measures 1000 × 700 points and uses an 8-point gap. Each step inserts beside the previous focus. Keep IDs synthetic and omit titles.

`make parity` runs the same fixture through the Swift tiling model in the disposable checkout. Both models must match every expected frame. Blood-only replays cover native tab changes, ambiguous observations and temporary changes of split direction.

## Recorded Swift behaviour

Two fixtures store what the Swift implementation did. `make test` compares Blood with them, so this coverage needs no Swift checkout.

- [replies.json](../tests/fixtures/replies.json) holds requests and the replies from a Swift daemon on a simulated desktop with two Spaces and no windows. Blood answers the same requests over a real control socket.
- [edits.json](../tests/fixtures/edits.json) holds layout commands. Each step records whether Swift accepted the command, the window order and every frame.

`make parity` replays both fixtures through Swift and fails if the stored results are out of date. To add a case, append an object with only a `command` and run `python3 tools/compare.py --update`. That rewrites the stored results from Swift, so review the diff before committing.

Replies to commands on real windows, queries and Space changes are not recorded. They depend on the live desktop.

Run `env SWM_LIVE=1 make test` to include the read-only desktop snapshot and display link checks on macOS. These checks do not move windows or send input.

## Manual desktop checks

Use a test login with Accessibility enabled and two resizable windows. Stop any other window manager first. Run each implementation separately with the same empty configuration. Keep a terminal available to stop the daemon with Ctrl-C.

1. Apply master, monocle and dwindle in turn. Compare window frames after opening, minimizing, restoring and closing a third window.
2. Set a gap, asymmetric padding and a per-Space override. Move a window between displays with different resolutions and between Spaces. Confirm membership and position with `swm query windows`.
3. Compare directional and recent focus, pointer warping, autofocus and autoraise. Check that pointer focus pauses during a drag.
4. Put a window on another Space before starting the daemon, then wait a few seconds. Confirm `swm query windows` reports `"has-ax-reference": true` for it. Switch to that Space and check that it tiles, moves and takes focus.
5. Turn on Dock hiding in System Settings and tile a window at the bottom, left and right Dock positions. Compare its frame with Swift.
6. Set `swm config animation-duration 0.2`. Change layouts during a transition, then quit one application. Check that the remaining windows settle at their expected frames.
7. Apply an app or title rule, trigger a failed reload and verify the previous rules and settings remain. Disconnect a display and confirm the daemon still handles queries.
8. In a test login, pause a disposable GUI app in a debugger. Leave a second app running. Query windows repeatedly, open a new window in the healthy app and change the layout. Verify the daemon answers and the healthy app retiles. Resume the paused app and verify its windows return to normal without restarting swm.

Record the macOS version, display arrangement and any difference in window IDs, frames, focus or Space membership. Command parity alone cannot verify these desktop effects.

### Blood-specific checks

- Try Ghostty, Terminal and Safari in turn. Tile the app beside a second window in dwindle. Set a distinctive split with `swm window split-ratio 0.4` and switch native tabs with the keyboard. Resize the split, then click back to the first tab. Check the window IDs and frames with `swm query windows`. If the ID changes, the tile should stay put. Repeat with the terminal floating, then tile it again.
- With `preserve-split` on, tile two apps with minimum widths side by side. Increase left and right padding until the apps can fit only one above the other. Check the gap and restore the original padding. The original split and ratio should return.
- In dwindle with three windows, drag the inside corner of a smaller tile. Release and change focus. Check both dividers keep their new positions. Drag its title bar onto another tile and check only those two windows swap. Repeat over a gap and check the layout stays put.
- In master, set the master placement to left and resize the main divider from the stack side. Check `swm config master-ratio --space current`. Focus the bottom stack window, then run `swm window focus left` followed by `swm window focus right`. Focus should return to the bottom window.
- Leave one tiled window and set `swm config single-window-max-width 800` and `swm config single-window-max-height 600`. Check centring within the padding. Open a second tile and minimize it again. Set each limit back to zero and verify the tile fills the padded display.
- Run `swm doctor` after changing layouts and floating a window. Check the window IDs and reasons against `swm query windows`. Wait for two scans at least three seconds apart. Check that settled windows show no persistent problems, the history omits titles and reading it leaves the arrangement unchanged.
- With three windows in dwindle, focus a small tile and enable `swm config smart-insertion on`. Open a fourth window. Check that it splits the roomier tile. Resize a divider and swap two tiles. Run `swm undo` twice, then `swm redo` twice, checking the order and divider after each command.
- Put `swm config restore-session on` and `swm config preserve-split on` in the test configuration. Restart, adjust a split, swap tiles and float one window. Stop and restart the daemon with the same socket and configuration. Check the frames and float override. Repeat after closing a window while the daemon is stopped.
- Add a `manage=off remember=on` rule for a test app with a bundle ID. Move and resize its sole window, wait for a scan, then close it and open a new one. Confirm the size and position return. Open another document and confirm swm does not stack it over the first.

### Layout and scratchpad checks

- With three tiled windows in dwindle, run `swm layout insert up` and open a fourth window. Check it appears above the previously focused tile. Run `swm layout balance` and check the split shares follow the visible tile counts.
- Run `swm layout stack right` from a left tile. Cycle with `swm layout cycle next` and check focus changes within the shared frame. Save with `swm layout save test`, unstack, load with `swm layout load test` and undo. Check the individual frames return. Remove the test layout.
- Run `swm scratchpad add notes` on a tiled window. Toggle twice and check it minimizes, then returns focused and floating. Remove the scratchpad and check the window tiles again.

### Feedback, app launch and subscriptions

- Enable `focus-border`, `stack-indicator` and `insertion-preview`. Stack two windows and cycle focus. Check the highlighted dot against `swm layout stacks`. Click through the border and dots. Move focus to a second display, then disable all three switches and check the overlays disappear.
- In dwindle, use `swm layout insert left` and cancel it. Repeat with `up` and open a window. Check that the preview disappears and the new window occupies the indicated area.
- Save a layout containing two apps with one window each. Quit one app, run `swm layout launch NAME` and check both apps return to their slots. Undo and check that the app stays open.
- Run `swm subscribe` in another terminal. Focus a window, edit a split and change Spaces. Check each JSON line for updated IDs and geometry, then stop the client and check the daemon still answers queries.
