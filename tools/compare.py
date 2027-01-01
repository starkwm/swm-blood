import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile

from cli_extensions import PAGES, extend_completion, extend_help


CASES = """query displays
query windows
query spaces
query window
query space 2
query display 1
query windows --display 2
query spaces --window 37
query windows --window 4294967295
query displays --space 1
query spaces --display 1
query window 42
query window 0
query spaces --window 0
query windows --window 0
query display 9223372036854775807
query windows --display=2
query windows --space 1
config gap
config gap -3
config gap 9223372036854775807
config padding --top +4294967296
config master-ratio +2.5
config split-ratio -2
window split-ratio +4
window move --absolute -4294967296 4294967296
window resize 2147483648 300
window grid 4294967296 2 0 0 1 1
config padding 8 --top +4
config padding
config layout --space current dwindle
config master-ratio +0.1
config master-placement prev
config master-placement bottom
config split-ratio --space 1 0.4
config preserve-split on
config animation-easing ease-out-circ
config animation-duration 0.12
config focus-follows-mouse autofocus
rule add label=docs app=Editor manage=off
rule remove 1
rule clear
rule list
space activate 2
display focus prev
display focus left
display focus mouse
display focus 2
window focus master
window focus next
window focus recent
window focus prev
window focus down
window focus up
window focus right
window focus 7
window focus left
window warp
window warp recent
window minimize
window unminimize 7
window float on
window float off
window float toggle --window 7
window swap master
window swap left
window swap prev
window toggle-split
window swap-split
window split-ratio +0.05
window move --window recent -10 16
window move --display 2
window move --space prev
window resize -20 30
window move --absolute -200 10
window resize --absolute 500 400
window grid 3 3 1 1 3 3""".splitlines()


def capture(binary, listener, command):
    env = dict(os.environ, SWM_SOCKET=listener.getsockname(), SWM_RELOAD_TOKEN="fixture")
    with subprocess.Popen([binary, *shlex.split(command)], env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        try:
            conn, _ = listener.accept()
            with conn:
                conn.settimeout(3)
                request = json.loads(conn.makefile().readline())
                key = request.pop("id")
                assert key
                message = "[]"
                if command.startswith("window float "):
                    message = {"on": "float", "off": "tile", "toggle": "toggle"}[command.split()[2]]
                response = dict(id=key, ok=True, message=message)
                conn.sendall((json.dumps(response) + "\n").encode())
            out, err = proc.communicate(timeout=3)
            assert proc.returncode == 0, (command, err)
            return request, out
        except Exception:
            proc.kill()
            raise RuntimeError((binary, command, proc.communicate()))


def compare_cli(reference):
    def check(args):
        def run(binary):
            result = subprocess.run([binary, *args], capture_output=True, timeout=3)
            return result.returncode, result.stdout, result.stderr

        expected = run(reference)
        actual = run("./swm")
        original = expected[1].decode()
        if args[-1] == "--help":
            expected = (expected[0], extend_help(" ".join(args[:-1]), original).encode(), expected[2])
        elif args[0] == "--generate-completion-script":
            expected = (expected[0], extend_completion(args[1], original).encode(), expected[2])
        assert actual == expected, (args, expected, actual)
        return original

    paths = [[]]
    for path in paths:
        page = check([*path, "--help"])
        if "SUBCOMMANDS:" in page:
            paths.extend([*path, name] for name in re.findall(r"^  ([a-z][a-z-]*)  +", page, re.M))
    for path, page in PAGES.items():
        assert subprocess.check_output(["./swm", *path.split(), "--help"], text=True) == page + "\n"
    for shell in ("fish", "bash", "zsh"):
        check(["--generate-completion-script", shell])
    errors = ["windo", "help windo", "window focs", "config ga 6", "config bogus", "version"]
    errors.extend([
        "start --log-level verbose", "start --log-level", "window focus 0", "window focus",
        "window grid 0 1 0 0 1 1", "window move 1", "window resize 1", "window move abc 2",
        "query window -1", "query windows --window -1",
        "query display 9223372036854775808", "query windows --space 9223372036854775808",
        "query window 4294967296", "query display 0", "query windows --display 0",
        "config layout bogus", "config gap bad", "config master-ratio 2", "space activate 0",
        "window swap --window 1 next", "query windows --space 1 --display 2",
        "query windows --window 4294967296", "window grid 1 1 1 1 1", "window focus left foo",
        "config preserve-split bad", "window float bad", "display focus bad",
    ])
    for command in errors:
        check(command.split())
    print(f"{len(paths)} help pages, 3 completion scripts and {len(errors)} CLI errors matched")


def compare(reference):
    compare_cli(reference)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, socket.socket(socket.AF_UNIX) as server:
        server.bind(f"{tmp}/test.sock")
        server.listen()
        server.settimeout(3)
        for command in CASES:
            expected = capture(reference, server, command)
            actual = capture("./swm", server, command)
            assert actual == expected, (command, expected, actual)
        print(f"{len(CASES)} Swift and Blood requests and outputs matched")


def replay_recording(root, name, test):
    """Run a fixture through Swift and check the stored results, or store them with --update."""
    fixture = Path("tests/fixtures") / name
    output = root / name
    subprocess.run(["swift", "test", "--skip-build", "--filter", test], cwd=root, check=True,
                   env=dict(os.environ, SWM_REPLAY=str(fixture.resolve()), SWM_RECORD=str(output)))
    actual = json.loads(output.read_text())
    if "--update" in sys.argv:
        lines = (json.dumps(step, sort_keys=True) for step in actual)
        fixture.write_text("[\n" + ",\n".join(lines) + "\n]\n")
        return
    expected = json.loads(fixture.read_text())
    assert len(actual) == len(expected), name
    for i, (swift, stored) in enumerate(zip(actual, expected), 1):
        assert swift == stored, (name, i, swift, stored)
    print(f"{len(actual)} steps in {name} matched")


def capture_replies(reference):
    """Keep the stored requests in step with what the Swift client sends."""
    path = Path("tests/fixtures/replies.json")
    steps = json.loads(path.read_text())
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, socket.socket(socket.AF_UNIX) as server:
        server.bind(f"{tmp}/test.sock")
        server.listen()
        server.settimeout(3)
        for i, step in enumerate(steps):
            if "command" not in step:
                continue
            request, _ = capture(reference, server, step["command"])
            request.pop("transaction", None)
            request["id"] = f"request-{i + 1}"
            if "--update" in sys.argv:
                step["request"] = request
            assert step["request"] == request, (step, request)
    if "--update" in sys.argv:
        path.write_text(json.dumps(steps))


def integration(root):
    swift = root / ".build/debug/swm"
    blood = Path.cwd() / "swm"
    (root / "commit").write_text("""#!/bin/sh
set -eu
"$BLOOD_CLIENT" config single-window-max-width 1600
"$BLOOD_CLIENT" config restore-session on
"$BLOOD_CLIENT" config smart-insertion on
"$BLOOD_CLIENT" config gap +4
"$BLOOD_CLIENT" rule add label=committed manage=off
""")
    (root / "rollback").write_text("""#!/bin/sh
set -eu
"$BLOOD_CLIENT" config single-window-max-width 0
"$BLOOD_CLIENT" config restore-session off
"$BLOOD_CLIENT" config smart-insertion off
"$SWIFT_CLIENT" config gap 40
"$SWIFT_CLIENT" rule clear
exit 1
""")
    (root / "clients").write_text("""#!/bin/sh
set -eu
"$SWIFT_CLIENT" config gap 8
test "$("$BLOOD_CLIENT" config gap)" = 8
"$SWIFT_CLIENT" reload --config "$SWM_PARITY_DIR/commit"
test "$("$SWIFT_CLIENT" config gap)" = 12
test "$("$BLOOD_CLIENT" config single-window-max-width)" = 1600
"$BLOOD_CLIENT" doctor | grep -q 'swm doctor'
if "$BLOOD_CLIENT" reload --config "$SWM_PARITY_DIR/rollback" 2>/dev/null; then exit 1; fi
test "$("$BLOOD_CLIENT" config gap)" = 12
test "$("$BLOOD_CLIENT" config single-window-max-width)" = 1600
test "$("$BLOOD_CLIENT" config restore-session)" = on
test "$("$BLOOD_CLIENT" config smart-insertion)" = on
"$SWIFT_CLIENT" rule list | grep -q committed
"$BLOOD_CLIENT" rule add bundle-id=com.example.app manage=off remember=on
"$BLOOD_CLIENT" rule list | grep -q remember
"$BLOOD_CLIENT" rule remove 2
for setting in focus-border insertion-preview stack-indicator; do
    test "$("$BLOOD_CLIENT" config "$setting")" = off
    "$BLOOD_CLIENT" config "$setting" on
    test "$("$BLOOD_CLIENT" config "$setting")" = on
done
python3 - "$BLOOD_CLIENT" <<'PYTHON'
import json, select, subprocess, sys
with subprocess.Popen([sys.argv[1], "subscribe"], stdout=subprocess.PIPE) as stream:
    try:
        assert select.select([stream.stdout], [], [], 5)[0]
        assert set(json.loads(stream.stdout.readline())) == {"focus", "active", "windows", "layouts"}
    finally:
        stream.terminate()
PYTHON
if "$BLOOD_CLIENT" layout launch missing 2>"$SWM_PARITY_DIR/error"; then exit 1; fi
grep -q "Unknown layout 'missing'" "$SWM_PARITY_DIR/error"
test "$("$BLOOD_CLIENT" layout list)" = "[]"
test "$("$BLOOD_CLIENT" scratchpad list)" = "{}"
for group in layout scratchpad; do
    if "$BLOOD_CLIENT" "$group" remove missing 2>"$SWM_PARITY_DIR/error"; then exit 1; fi
    grep -q "Unknown $group 'missing'" "$SWM_PARITY_DIR/error" || { cat "$SWM_PARITY_DIR/error"; exit 1; }
done
for op in undo redo; do
    if "$BLOOD_CLIENT" "$op" 2>"$SWM_PARITY_DIR/error"; then exit 1; fi
    grep -q "Nothing to $op" "$SWM_PARITY_DIR/error" || { cat "$SWM_PARITY_DIR/error"; exit 1; }
done
""")
    env = dict(os.environ, SWM_PARITY_DIR=str(root), SWM_SOCKET=str(root / "control.sock"),
               SWIFT_CLIENT=str(swift), BLOOD_CLIENT=str(blood), BLOOD_NO_VERDICT_CACHE="1")
    subprocess.run([env.get("BLOOD", "blood"), "test", "-k", "Swift parity"],
                   env=env, check=True, timeout=120)
    reference = subprocess.check_output([swift, "--snapshot"], text=True)
    assert len(reference.splitlines()) == 2
    for name, line in zip(("displays", "spaces"), reference.splitlines()):
        expected = json.loads(line)
        actual = json.loads((root / f"{name}.json").read_text())
        if name == "spaces":
            # Swift discovery is disabled in this read-only reference process.
            for row in actual:
                row["windows"] = []
        assert actual == expected, (name, actual, expected)
        print(f"{len(actual)} {name} matched")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        root = Path(tmp)
        for name in ("Sources", "Tests"):
            shutil.copytree(Path("../swm") / name, root / name)
        for name in ("Package.swift", "Package.resolved"):
            shutil.copy(Path("../swm") / name, root)
        # Override only the socket location in the disposable Swift build.
        (root / "Sources/SwmLib/IPC/UnixSocket.swift").write_text("""
import Foundation
enum UnixSocket {
    static func filePath() -> String { ProcessInfo.processInfo.environment["SWM_SOCKET"]! }
}
""")
        with (root / "Sources/SwmLib/IPC/Queries/QuerySnapshot.swift").open("a") as f:
            f.write("""
@MainActor public func printTopology() throws {
    let windows = Windows(workspace: Workspace(events: Events()), focusedWindowID: nil)
    let snapshot = QuerySnapshot(windows: windows)
    snapshot.spaceSnapshot = try WindowServerClient.shared.spaceSnapshot()
    snapshot.windows = []
    let encoder = JSONEncoder()
    print(String(decoding: try encoder.encode(DisplaySerializer.all(snapshot: snapshot)), as: UTF8.self))
    print(String(decoding: try encoder.encode(SpaceSerializer.all(snapshot: snapshot)), as: UTF8.self))
}
""")
        main = root / "Sources/Swm/main.swift"
        main.write_text(main.read_text().replace("import SwmLib", """import SwmLib
if CommandLine.arguments.dropFirst().first == "--snapshot" {
    try printTopology()
    exit(0)
}"""))
        tests = root / "Tests/SwmCoreTests"
        shutil.copy("tools/ReplayTests.swift", tests)
        shutil.copy("tools/ReplyTests.swift", root / "Tests/SwmLibTests")
        subprocess.run(["swift", "build", "--build-tests"], cwd=root, check=True)
        replay = Path("tests/fixtures/dwindle.json").resolve()
        subprocess.run(["swift", "test", "--skip-build", "--filter", "bloodLayoutReplay"], cwd=root,
                       env=dict(os.environ, SWM_REPLAY=str(replay)), check=True)
        capture_replies(root / ".build/debug/swm")
        replay_recording(root, "replies.json", "bloodReplyReplay")
        replay_recording(root, "edits.json", "bloodEditReplay")
        if "--update" in sys.argv:
            sys.exit()
        compare(root / ".build/debug/swm")
        integration(root)
