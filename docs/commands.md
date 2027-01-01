# Commands

Run the daemon with `swm [start] [-c PATH] [--log-level debug|info|warn|error]`. The examples assume the Blood binary is first on PATH.

## Queries

```fish
swm query displays
swm query spaces --display 1
swm query windows --space 2
swm query window 123
swm query display
swm query space
```

Singular queries default to the focused object and accept an optional one-based display or Space index, or a window ID. An explicit window ID of `0` returns `null`. Omit the ID to query the focused window. Plural queries accept one of `--display INDEX`, `--space INDEX` or `--window ID`. Selecting a single object returns JSON null if missing. An empty collection returns an empty array. Use indexes for commands even when the JSON includes native IDs.

## Arrangement diagnostics

Run `swm doctor` with the Blood daemon running. It reads the last successful desktop scan without triggering another scan or moving any windows. The report includes the scan age, visible and tiled counts, windows outside tiling and the 16 most recent changes. The history stays in memory, omits window titles and resets when the daemon stops.

A problem must persist across scans for at least three seconds. The report flags missing Accessibility references, unresolved Spaces, missing tiles, frame mismatches and unexpected overlap. It ignores intentional monocle overlap and skips frame checks during drags, animation and pending writes.

For a frame mismatch, compare the expected and observed sizes. A larger observed size may indicate an application minimum. Use `swm query window ID` to inspect that window. The window IDs work directly in commands. Display and Space IDs in the history are native IDs, so look up their indexes before using them in commands.

## Settings

Omit a setting's value to print it. Global changes replace that setting on existing Spaces and set the default for new ones. Add `--space current` or `--space INDEX` to limit a change or read to one Space.

| Setting | Values |
| --- | --- |
| layout | float, master, monocle, dwindle |
| master-placement | left, top, right, bottom, next, prev |
| master-ratio, split-ratio | 0.1 to 0.9 |
| preserve-split | on, off |
| smart-insertion | on, off (default) |
| restore-session | on, off (default) |
| gap | points |
| single-window-max-width, single-window-max-height | points, 0 disables the limit |
| padding | points and/or --top, --bottom, --left, --right with a value each |

Signed values adjust the previous value. For example, `swm config gap +2` increases the gap and `swm config padding 8 --left +4` adds four to the previous left inset while setting the other three to eight.

Three settings are global only. `focus-follows-mouse` accepts off, autofocus or autoraise. `animation-duration` accepts 0 to 1 second. `animation-easing` accepts linear, ease-out-quad, ease-out-cubic, ease-out-circ or ease-in-out-quad. Reduce Motion disables new animations.

### Centring a lone tile

With the Blood client and daemon, set either or both limits. Each defaults to zero.

```fish
swm config single-window-max-width 1600
swm config single-window-max-height --space current 1200
swm config single-window-max-width --space current
```

Master, dwindle and monocle centre a single visible tile inside the padded display. Each unrestricted axis fills the available space. A learned application minimum can raise the limit up to the available size. Floating and minimized windows do not count. A second tile restores the usual layout without changing the saved splits.

### Smart insertion

By default dwindle splits the previously focused tile. Set `swm config smart-insertion on` to choose the visible tile with the most room after allowing for the gap and both windows’ known minimum sizes. Ties favour the usual insertion point. If no tile fits, dwindle uses the usual insertion point and tries its existing minimum-size adjustments. Existing windows keep their order until a new window arrives.

## Layout history and sessions

```fish
swm window swap next
swm undo
swm redo
```

Undo and redo apply to the current display and Space. Each keeps up to 32 tiled swaps and split edits in memory, including mouse swaps, dwindle corner resizes and master divider drags. A new edit clears redo. Changing layout settings that redefine splits, replacing a native tab ID, adding or removing a tile, or restarting the daemon clears the relevant history. Floating moves, focus changes and app launches are outside this history.

To restore layouts on startup, put these commands in your configuration file. Place the restore setting before layout commands to avoid arranging twice.

```fish
swm config restore-session on
swm config layout dwindle
swm config preserve-split on
```

You can scope either new setting with `--space current` or `--space INDEX`. After startup configuration finishes, a matching session restores layout mode, tile order, master placement and ratio, split ratios, reversed splits and manual float overrides. Enable `preserve-split` to retain explicit split directions. Other settings such as gaps and padding come from the current configuration.

The daemon matches display UUID, Space ID, window ID, process ID and bundle ID. Closed windows drop out of the tree and new windows join normally. Restoration does not launch apps or move windows between Spaces. Changing `restore-session` while running affects saving. Loading happens at startup.

When restoration or an app memory rule is enabled, swm checks for changes every two seconds and on normal shutdown. It saves a versioned JSON file atomically beside the socket, appending `.session.json` to the socket path. The default location is the user’s temporary directory. A custom `SWM_SOCKET` gives the daemon its own file. Use a private directory. The file contains window identities, layout data and any remembered app geometry. It omits titles, rule patterns and undo history. To forget all saved data, stop the daemon and remove that file.

## Windows and displays

`swm window float on|off|toggle` prints `float`, `tile` or `toggle` on success. The selected window must be eligible for automatic tiling on a single desktop Space. Floating preserves its position in the layout. Directional swaps between floating windows stay within the same display and Space.

```fish
swm window focus next
swm window focus 123
swm window warp recent
swm window minimize
swm window unminimize 123
swm window float on
swm window move --absolute 40 60
swm window resize -20 0
swm window grid 2 1 1 0 1 1
swm window move --display next
swm window move --space 2
swm display focus prev
swm space activate 2
```

Explicit focus by window ID or `recent` asks the application to focus the window even if minimized. The application can refuse. Use `swm window unminimize 123` to request restoration explicitly. Directional focus and cycling skip minimized windows.

Focus by ID, recent, master, next, prev, left, right, up or down. When several tiles share the nearest edge, directional focus prefers the window you just left. For example, move left from the bottom of a stack to the master, then right to return to the same tile. Directional swaps and pointer warps still use geometry alone. Warp moves the pointer. Minimize and unminimize accept a window ID or recent. Display focus accepts an index, first, last, next, prev, recent, mouse or a direction.

Move, resize, grid and tiling commands default to the focused window. Use `--window ID` or `--window recent` for another window. Coordinate moves, resizes and grids require a floating window. Grid arguments are columns, rows, zero-based x and y, then width and height in cells. Display and Space transfers accept an index, next or prev. Activation requires normal desktop Spaces on the target display.

```fish
swm window float off
swm window swap master
swm window swap left
swm window swap next
swm window split-ratio +0.05
swm window swap-split
swm window toggle-split
```

Cycle swaps use the focused tiled window. Split commands affect the nearest dwindle split. Enable preserve-split before toggling its direction.

## Mouse controls

In master and dwindle, use the normal macOS title bar and resize handles. Release the mouse to apply the change.

- Drag a tile's title bar and release the pointer over another visible tile on the same display and Space to swap their positions. Dropping in a gap or over a floating window leaves the layout unchanged.
- In dwindle, resize a window along a shared edge to adjust that split. Drag a corner to adjust two splits at once.
- In master, resize either side of the main divider to change the current Space's master ratio. The stack still divides its remaining space automatically.

Ratios stay between 0.1 and 0.9. Window minimum sizes can limit how far a divider moves. If the listen-only event tap is unavailable, the daemon detects drags during desktop scans and may miss short gestures.

## Rules

```fish
swm rule add label=finder app='^Finder$' manage=off display=1 grid=2:1:1:0:1:1
swm rule add label=chat bundle-id=com.tinyspeck.slackmacgap space=2
swm rule list
swm rule remove finder
swm rule clear
```

Filters are app and title regular expressions and exact bundle-id matches. Use `!=` to invert a filter. All filters must match. Later matching actions override earlier ones independently. A rule can choose a display or a Space. Grid placement waits for a floating, resizable window. A manual float setting takes precedence over management rules. Remove by label or one-based index.

### Remembering floating windows

```fish
swm rule add label=documents bundle-id=com.apple.TextEdit manage=off remember=on
```

Add this rule to your configuration to reuse the last floating size and position for a bundle across launches. The first eligible window supplies the initial frame. Later moves and resizes update it. A new window uses the saved size in points and relative position within its current display, clamped to the available area. A second document opening beside an existing floating window keeps its own frame. An explicit grid takes priority.

`remember=on` works independently of session restoration. It needs a bundle ID on the window, ignores dialogs and tiled windows, and never forces a window to float. A later matching `remember=off` disables the behaviour.

## Client compatibility

Swift and Blood use version 2 newline-delimited JSON on the per-user Unix socket. The daemon holds a POSIX record lock for its lifetime. Stop the existing daemon before switching implementations. Both clients can issue commands to the same daemon, including reload scripts that pass a transaction token to child processes.

Generate completions with `swm --generate-completion-script fish`, `swm --generate-completion-script bash` or `swm --generate-completion-script zsh`. Blood embeds help and completions generated from the Swift CLI with the Blood-only commands added by the generator. Refresh them with `python3 tools/update_cli.py` after building the sibling Swift checkout. The Blood binary has no runtime dependency on Swift. Validation messages may differ.
