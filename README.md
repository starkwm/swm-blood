<p align="center">
    <img src="docs/swm-blood-banner.png" alt="swm-blood" width="600">
</p>

# swm-blood

Experimental [Blood](https://blood-lang.org) port of [swm](https://github.com/starkwm/swm), the tiling window manager for macOS. For everyday use, install the supported Swift version.

The executable is called `swm`. One process runs the daemon. Other invocations send commands to it. It starts in floating mode and supports master, monocle and dwindle layouts, per-Space settings, rules, JSON queries and window commands.

## Requirements

- Apple silicon Mac with macOS 26 or later
- Blood 0.0.22
- Accessibility permission for the built executable

The source is Blood. It uses [stark-blood](https://github.com/starkwm/stark-blood) for macOS services, IPC and SkyLight queries, with additional native bindings for window control and Space operations. Private APIs can change between macOS releases.

## Try it

From this checkout, build the binary and start with an empty configuration. Stop any other window manager first. Swift and Blood share the per-user socket and lock file. Starting one while the other holds the lock will fail.

```fish
blood pkg fetch
make build
./swm start --config /dev/null
```

If macOS denies access, grant the built `swm` executable Accessibility permission in System Settings and restart it. On newer macOS versions see the [Swift project's permission guide](https://github.com/starkwm/swm/blob/main/docs/getting-started.md#grant-accessibility-permission).

In a second terminal, with two resizable windows on the same desktop, try these commands.

```fish
./swm query windows
./swm config gap 8
./swm config padding 8
./swm config layout --space current master
./swm window swap next
./swm config layout --space current dwindle
./swm config preserve-split on
./swm window toggle-split
./swm config layout float
```

Press Ctrl-C in the daemon terminal to stop it. Switching to float or stopping leaves windows at their last frames.

## Configuration

Without `--config`, startup reads `~/.config/swm/swmrc` if present. Only use a trusted file. It executes with the daemon's permissions and can run arbitrary programs. The launcher makes regular files executable for their owner. Use a shebang to choose the interpreter. The script gets the directory containing the Blood binary first on PATH.

```sh
#!/bin/sh
set -e
swm config padding 8 --top 12
swm config gap 8
swm config layout dwindle
swm rule add label=settings bundle-id=com.apple.systempreferences manage=off
```

Run `./swm reload` to reread the default file, or `./swm reload --config PATH` for another file. A successful reload replaces the old rules. A failed reload discards the staged rules and restores settings. Window moves and programs started by the script cannot be undone.

To keep your layout across daemon restarts, add `swm config restore-session on` to the configuration file. Use `swm config smart-insertion on` to split the dwindle tile with the most room. Both settings default to off. A rule with `remember=on` can restore an app’s floating window position and size independently.

Use [`swm layout`](docs/commands.md#arranging-tiles) to choose where the next tile opens, balance splits, stack windows or save and recall a named layout. Use [`swm scratchpad`](docs/commands.md#scratchpads) to toggle a named floating window.

Enable [window feedback](docs/commands.md#window-feedback) with `swm config focus-border on`, `swm config insertion-preview on` or `swm config stack-indicator on`. Run `swm layout launch coding` to open the apps for a [saved layout](docs/commands.md#named-layouts). Use [`swm subscribe`](docs/commands.md#desktop-events) to follow changes in another tool.

Use `swm undo` and `swm redo` for tiled edits, including mouse edits and named layout recalls. See [layout history and sessions](docs/commands.md#layout-history-and-sessions) or run `./swm --help`.

## Differences from Swift swm

- The client and daemon use Swift’s version 2 JSON protocol. For isolated testing, set `SWM_SOCKET` to an absolute path ending in `.sock` in a private directory. Never run two daemons against the same desktop.
- Workspace, Accessibility and SkyLight events trigger scans. A periodic scan catches missed notifications. Applications can omit windows from their Accessibility list, such as those on other Spaces. The daemon probes for them in steps of about 50 ms per application, and they appear as pending until found.
- To centre a lone tile, set `swm config single-window-max-width 1600` or `swm config single-window-max-height 1200`. Each limit defaults to zero (off). Use `--space current` to limit the change to one Space.
- Run [`swm doctor`](docs/commands.md#arrangement-diagnostics) to see persistent problems and recent changes. These commands require the Blood client and daemon.
- A native tab switch can change a window ID. When a focused replacement matches the application, display, Space and frame, the daemon keeps its tile and manual float setting. If both IDs remain visible, it waits up to two more scans before treating them as separate windows.
- In master and dwindle, resize a tiled window to adjust a shared divider or drag its title bar onto another tile to swap. The layout changes on release. See [mouse controls](docs/commands.md#mouse-controls).
- Master and dwindle remember refused tile sizes. When dwindle cannot fit them, it tries changing split directions temporarily. The saved splits return when space permits. Windows can still overlap if neither arrangement fits.
- Animation writes run in per-application batches on dispatch workers at up to 60 Hz. Each active display uses an NSScreen display link. A timer takes over if a link is unavailable or stalls for two seconds. Window discovery and focus reads run on independent per-app workers. New reads share a 12 ms wait budget per scan. While an app is slow, the daemon can reuse its last snapshot for up to 200 ms and defers automatic frame writes. After that, windows known only to the window server appear as pending until discovery recovers. Frame changes, focus and minimize requests run on workers in application order. A timed-out action can still finish in the application. Query its state before retrying. Pointer focus uses a listen-only event tap with a polling fallback. Desktop focus uses private SkyLight calls.
- Rule patterns use Foundation’s NSRegularExpression. Use `swm --generate-completion-script fish`, `bash` or `zsh` for command and subcommand completion.
- Space operations use private Objective-C methods. The daemon checks signatures and waits for confirmation. After a timeout, query state before trying again.

Use `swm start --log-level debug` to trace application events, display and Space changes, focus and IPC commands. The daemon writes UTC timestamps and severity labels to standard error. The default level is `info`. Use `warn` for timeouts and failed operations or `error` for errors only.

## Development

```fish
make check
make lint
make test
make build
```

Run `make parity` to compare a sibling Swift checkout with this build. See the [verification guide](docs/verification.md) for the checks and manual desktop scenarios.

Tests use synthetic desktop state and temporary sockets. To include a read-only snapshot of the logged-in desktop, run `env SWM_LIVE=1 blood test -k 'desktop snapshot'`. This does not grant Accessibility or move windows.

## License

BSD 3-Clause. See [LICENSE](LICENSE).
