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

## Desktop events

```fish
swm subscribe
swm subscribe | jq --unbuffered '.focus'
```

The Blood client prints one JSON object immediately and another when the desktop state changes. Each line is a complete snapshot. Use Control-C to stop. Reconnect after a daemon restart to get a fresh snapshot. The daemon accepts up to 16 subscribers and disconnects stalled readers when their socket queue fills.

- `focus` is the focused window ID and `active` is the active Space ID. Zero indicates no selection.
- `windows` lists IDs, display and Space IDs, frames as `[x,y,width,height]`, visibility, minimized state and the reason a window is outside tiling. The stream omits titles.
- `layouts` describes the current Space on each display. It includes the mode, master placement, gap, padding in clockwise order from the top, the tree with stack memberships and the pending insertion. IDs are native IDs.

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
| focus-border, insertion-preview, stack-indicator | on, off (default) |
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

## Window feedback

```fish
swm config focus-border on
swm config insertion-preview on
swm config stack-indicator --space current on
swm layout stacks
```

These switches default to off. Each accepts `--space current` or a one-based Space index. Use `off` to disable a switch or omit the value to read it.

- A blue outline follows the focused window.
- A green preview marks the expected tile after `swm layout insert`. Cancelling the insertion or opening a tiled window clears the preview. An app’s minimum size can change the final frame.
- Dots at the top of a stack represent visible members in cycle order. Blue marks the focused member. `swm layout stacks` lists groups on the current display and Space as JSON, including each window’s ID, app, focus and hidden state.

## Arranging tiles

The Blood client and daemon support these commands on the current display and Space.

```fish
swm layout insert left
swm layout balance
swm layout stack right
swm layout cycle next
swm layout unstack
```

In dwindle, `insert left|right|up|down` chooses which side of the focused tile receives the next new tiled window. It overrides smart insertion once. Floating windows do not consume it. Use `insert cancel` to clear it. Hiding or closing the anchor or leaving dwindle also clears it.

In dwindle, `balance` divides each split in proportion to the number of visible tiles on either side. Gaps, minimum sizes and the usual ratio limits still apply. In master, it resets the master share to half.

In master or dwindle, `stack` puts the focused window on the same tile as a target. Specify `left`, `right`, `up`, `down`, `recent` or a window ID. The windows share a frame and remain open. Use `cycle next|prev` to raise another visible member. A stack counts as one tile for balance and swaps. Use `unstack` to return the focused member to its own slot.

### Named layouts

```fish
swm layout save coding
swm layout list
swm layout load coding
swm layout remove coding
```

Save records the master or dwindle mode, visible tiled window IDs and app bundle IDs, stack membership, master placement and ratio, and split tree. Reusing a name replaces the saved layout. List prints a JSON array of names.

Load requires a tiled layout with the same number of visible tiled windows, counting stack members individually. Matching IDs keep their slots. Other windows fill the vacancies in current tile order. A count mismatch leaves the layout unchanged. Load does not launch apps, move windows between Spaces or change padding and gaps.

Use `swm layout launch coding` when you want to start missing apps. Save older layouts again to include bundle IDs. Launch needs a tiled desktop and a valid bundle ID for each saved window. It first matches surviving windows by ID and app, then assigns replacements from the same app in tile order. Extra or unrelated tiles prevent recall.

The client asks macOS to open each missing app once in the background, up to 32 apps. It waits up to 12 seconds for the expected windows after sending the open requests. Some apps need you to open a document or additional windows. Switching display or Space, starting another launch, or interrupting the client can stop recall. Apps that already opened stay open. The saved arrangement applies in one undoable edit once all windows match.

Named layouts are independent of `restore-session`. The daemon writes them atomically beside its socket with the suffix `.layouts.json`. They survive daemon restarts while this file exists. The default temporary directory may be cleared. Use a private directory for a custom socket. The file omits window titles.

## Scratchpads

```fish
swm scratchpad add notes
swm scratchpad toggle notes
swm scratchpad list
swm scratchpad remove notes
```

Add gives the focused window a name and floats it. Use `hide NAME` to minimize it, `show NAME` to restore and focus it on its Space, or `toggle NAME` to switch between the two. List prints a JSON object mapping names to window IDs. Remove releases the window, restores it if minimized and lets its previous floating policy apply again. Names expire when the window closes or the daemon exits.

Layout and scratchpad names must contain a non-whitespace character, fit in 128 bytes and start with a character other than a dash.

## Layout history and sessions

```fish
swm window swap next
swm undo
swm redo
```

Undo and redo apply to the current display and Space. History keeps up to 32 edits in memory, including swaps, split changes, mouse edits, balancing, stacking, unstacking and loading named layouts. A new edit clears redo. Changing layout settings that redefine splits, replacing a native tab ID, adding or removing a tile, or restarting the daemon clears the relevant history. Floating moves, focus changes and app launches are outside this history.

To restore layouts on startup, put these commands in your configuration file. Place the restore setting before layout commands to avoid arranging twice.

```fish
swm config restore-session on
swm config layout dwindle
swm config preserve-split on
```

You can scope either new setting with `--space current` or `--space INDEX`. After startup configuration finishes, a matching session restores layout mode, tile order, stacks, master placement and ratio, split ratios, reversed splits and manual float overrides. Enable `preserve-split` to retain explicit split directions. Other settings such as gaps and padding come from the current configuration.

The daemon matches display UUID, Space ID, window ID, process ID and bundle ID. Closed windows drop out of the tree and new windows join normally. Restoration does not launch apps or move windows between Spaces. Changing `restore-session` while running affects saving. Loading happens at startup.

When restoration or an app memory rule is enabled, swm checks for changes every two seconds and on normal shutdown. It saves a versioned JSON file atomically beside the socket, appending `.session.json` to the socket path. The default location is the user’s temporary directory. A custom `SWM_SOCKET` gives the daemon its own file. Use a private directory. The file contains window identities, layout data and any remembered app geometry. It omits titles, rule patterns and undo history. To forget the automatic session, stop the daemon and remove that file.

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

`split-ratio` sets the selected window’s own share of its split, on either side of the divider. After a swap, the next window opens beside the one you swapped until focus changes.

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
