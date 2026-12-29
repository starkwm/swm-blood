# Comparing swm implementations

Run `make parity` from the Blood checkout with the Swift repository at `../swm`. This needs Python 3.9 or later, the Swift build tools, a logged-in macOS desktop and access to the pinned dependencies. Keep the display and Space arrangement stable during the comparison.

The check builds a disposable copy of Swift with a private socket path and a read-only snapshot command. It walks the Swift help tree and compares help text, shell completions, typo diagnostics and exit codes byte for byte. It compares both clients’ JSON and standard output against a temporary listener. Request IDs vary between calls. The listener echoes each ID. No captured window commands go to a window manager.

Next, both clients talk to a Blood control socket backed by a simulated desktop. Each runs a reload script that invokes the other client. The check verifies settings, rule replacement on commit and restoration after failure. It also compares live display and Space queries from the two implementations. This comparison excludes Space window lists because the Swift snapshot skips application discovery.

## Manual desktop checks

Use a test login with Accessibility enabled and two resizable windows. Stop any other window manager first. Run each implementation separately with the same empty configuration. Keep a terminal available to stop the daemon with Ctrl-C.

1. Apply master, monocle and dwindle in turn. Compare window frames after opening, minimizing, restoring and closing a third window. Drag a divider and check that the split survives a focus change.
2. Set a gap, asymmetric padding and a per-Space override. Move a window between displays with different resolutions and between Spaces. Confirm membership and position with `swm query windows`.
3. Compare directional and recent focus, pointer warping, autofocus and autoraise. Check that pointer focus pauses during a drag.
4. Put a window on another Space before starting the daemon, then wait a few seconds. Confirm `swm query windows` reports `"has-ax-reference": true` for it. Switch to that Space and check that it tiles, moves and takes focus.
5. Turn on Dock hiding in System Settings and tile a window at the bottom, left and right Dock positions. Compare its frame with Swift.
6. Set `swm config animation-duration 0.2`. Change layouts during a transition, then quit one application. Check that the remaining windows settle at their expected frames.
7. Apply an app or title rule, trigger a failed reload and verify the previous rules and settings remain. Disconnect a display and confirm the daemon still handles queries.
8. In a test login, pause a disposable GUI app in a debugger. Leave a second app running. Query windows repeatedly, open a new window in the healthy app and change the layout. Verify the daemon answers and the healthy app retiles. Resume the paused app and verify its windows return to normal without restarting swm.

Record the macOS version, display arrangement and any difference in window IDs, frames, focus or Space membership. Command parity alone cannot verify these desktop effects.
