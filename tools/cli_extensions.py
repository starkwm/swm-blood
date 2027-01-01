"""Add the Blood-only commands to the Swift help and completion templates."""
import re

COMMANDS = {
    "subscribe": "Stream desktop changes as newline-delimited JSON.",
    "doctor": "Report persistent window arrangement problems.",
    "undo": "Undo the last tiled layout edit.",
    "redo": "Reapply the last undone tiled edit.",
}
SWITCHES = {
    "focus-border": "Outline the focused window.",
    "insertion-preview": "Preview the next directed dwindle split.",
    "stack-indicator": "Show stack members and highlight the focused one.",
    "smart-insertion": "Split the dwindle tile with the most available room.",
    "restore-session": "Restore saved layouts when the daemon starts.",
}
LIMITS = {
    f"single-window-max-{axis}": f"Limit the {axis} of a lone tile in points."
    for axis in ("width", "height")
}
PAGES = {"doctor": f"""OVERVIEW: {COMMANDS['doctor']}

Read the latest desktop scan and recent changes from the running Blood daemon.
The in-memory history omits window titles and resets on restart.

USAGE: swm doctor

OPTIONS:
  -h, --help              Show help information.
"""}
PAGES["subscribe"] = f"""OVERVIEW: {COMMANDS['subscribe']}

Receive an initial snapshot and updates when windows, focus or layouts change.
Press Control-C to stop.

USAGE: swm subscribe

OPTIONS:
  -h, --help              Show help information.
"""
for name in ("undo", "redo"):
    PAGES[name] = f"""OVERVIEW: {COMMANDS[name]}

Applies to the current display and Space. History holds 32 tiled edits and
resets when the set of windows changes or the daemon restarts.

USAGE: swm {name}

OPTIONS:
  -h, --help              Show help information.
"""
for name, description in SWITCHES.items():
    PAGES[f"config {name}"] = f"""OVERVIEW: {description}

Defaults to off. Omit the value to read the setting.

USAGE: swm config {name} [--space <space>] [<state>]

ARGUMENTS:
  <state>                 Enable or disable this setting. (values: on, off)

OPTIONS:
  --space <space>         Select current or a positive one-based Space index.
                          Omit for global defaults and all Spaces.
  -h, --help              Show help information.
"""
for name, description in LIMITS.items():
    PAGES[f"config {name}"] = f"""OVERVIEW: {description}

A single visible tile is centred within the padded display. Zero disables this
limit. Omit the value to read the current setting.

USAGE: swm config {name} [--space <space>] [<points>]

ARGUMENTS:
  <points>                Points to set, or a signed change such as +2 or -2.

OPTIONS:
  --space <space>         Select current or a positive one-based Space index.
                          Omit for global defaults and all Spaces.
  -h, --help              Show help information.
"""


GROUPS = {
    "layout": "Arrange tiles and manage saved layouts.",
    "scratchpad": "Manage named floating windows.",
}
ACTIONS = {
    "layout": {
        "insert": ("side", "Place the next dwindle tile beside the focused tile, or cancel."),
        "balance": ("", "Balance visible dwindle tiles or reset the master split to half."),
        "stack": ("target", "Share the target tile with the focused window."),
        "stacks": ("", "List stack members on this display and Space as JSON."),
        "unstack": ("", "Return the focused window to its own tile."),
        "cycle": ("direction", "Focus another visible window in this stack."),
        "save": ("name", "Save or replace a layout for the visible tiles."),
        "launch": ("name", "Open missing apps and match their windows to the saved layout."),
        "load": ("name", "Recall a layout with the same visible window count."),
        "list": ("", "Print saved layout names as JSON."),
        "remove": ("name", "Delete a saved layout."),
    },
    "scratchpad": {
        "add": ("name", "Float the focused window under a name until removed or closed."),
        "show": ("name", "Restore and focus the window on its Space."),
        "hide": ("name", "Minimize the window."),
        "toggle": ("name", "Hide a visible window or show a hidden one."),
        "list": ("", "Print scratchpad names and window IDs as JSON."),
        "remove": ("name", "Release the window and restore its previous floating policy."),
    },
}
VALUES = {
    "side": "left right up down cancel",
    "target": "left right up down recent",
    "direction": "next prev",
}
ARGUMENTS = {
    "name": "A nonempty name of up to 128 bytes without a leading dash.",
    "side": "Insertion side.",
    "target": "Direction, recent, or window ID on this display and Space.",
    "direction": "Cycle direction.",
}
for group, actions in ACTIONS.items():
    rows = "".join(f"  {verb:<24}{desc}\n" for verb, (_, desc) in actions.items())
    PAGES[group] = f"""OVERVIEW: {GROUPS[group]}

USAGE: swm {group} <subcommand>

OPTIONS:
  -h, --help              Show help information.

SUBCOMMANDS:
{rows}
  See 'swm help {group} <subcommand>' for detailed help.
"""
    for verb, (arg, desc) in actions.items():
        usage = f"swm {group} {verb}"
        if arg:
            usage += f" <{arg}>\n\nARGUMENTS:\n  {f'<{arg}>':<24}{ARGUMENTS[arg]}"
            if arg in ("side", "direction"):
                usage += f" (values: {', '.join(VALUES[arg].split())})"
        PAGES[f"{group} {verb}"] = f"""OVERVIEW: {desc}

USAGE: {usage}

OPTIONS:
  -h, --help              Show help information.
"""


def group_completions(shell, text):
    def template(name):
        return re.search(rf"^_swm_{name}\(\) \{{.*?^\}}\n", text, re.M | re.S)[0]

    blocks = []
    for group, actions in ACTIONS.items():
        root = template("rule").replace("_swm_rule", f"_swm_{group}")
        for sep in (" ", "|"):
            root = root.replace(sep.join(("add", "list", "remove", "clear")), sep.join(actions))
        if shell == "zsh":
            rows = "".join(f"            '{verb}:{desc}'\n" for verb, (_, desc) in actions.items())
            root = re.sub(r"^            '.*?\n(?=        \))", rows, root, flags=re.M | re.S)
        blocks.append(root)
        for verb, (arg, _) in actions.items():
            source = "window_warp" if arg in VALUES else "rule_remove" if arg else "rule_list"
            block = template(source).replace(f"_swm_{source}", f"_swm_{group}_{verb}")
            if arg in VALUES:
                sep = r"'$'\n''" if shell == "bash" else "' '"
                block = block.replace(sep.join(VALUES["target"].split()), sep.join(VALUES[arg].split()))
                block = block.replace(":target:", f":{arg}:")
            elif arg:
                block = block.replace(":rule:", f":{arg}:")
            blocks.append(block)
    return text.replace(template("rule"), "\n".join([*blocks, template("rule")]))


def fish_groups(text):
    cases, lines = [], []
    for group, actions in ACTIONS.items():
        cases.append(f"        case '{group}'\n            __swm_parse_subcommand 0 'h/help'\n            switch $unparsed_tokens[1]\n")
        for verb, (arg, desc) in actions.items():
            cases.append(f"            case '{verb}'\n                __swm_parse_subcommand {int(bool(arg))} 'h/help'\n")
            lines.append(f"""complete -c 'swm' -n '__swm_should_offer_completions_for_positional "swm {group}" -eq 1' -fa '{verb}' -d '{desc}'""")
            lines.append(f"""complete -c 'swm' -n '__swm_should_offer_completions_for_flags_or_options "swm {group} {verb}" h help' -s 'h' -l 'help' -d 'Show help information.'""")
            if arg in VALUES:
                lines.append(f"""complete -c 'swm' -n '__swm_should_offer_completions_for_positional "swm {group} {verb}" -eq 1' -fka '{VALUES[arg]}'""")
        cases.append("            end\n")
    text = text.replace("        case 'rule'", "".join(cases) + "        case 'rule'")
    return text.replace("complete -c ", "\n".join(lines) + "\ncomplete -c ", 1)


def extend_help(key, text):
    if key == "rule add":
        return text.replace(
            "display=index|uuid, or space=index. A rule sets",
            "display=index|uuid, space=index, or remember=on|off.\nA rule sets",
        ).replace("Examples:", "Use remember=on to reuse the last floating frame for an app bundle.\n\nExamples:")
    if key not in ("", "config"):
        return text
    if not key:
        controls = "".join(f"  {name:<24}{COMMANDS[name]}\n" for name in ("undo", "redo"))
        controls += "".join(f"  {name:<24}{desc}\n" for name, desc in GROUPS.items())
        text = text.replace("\nCONFIGURE SUBCOMMANDS:", controls + "\nCONFIGURE SUBCOMMANDS:")
    commands = {**LIMITS, **SWITCHES} if key else {key: COMMANDS[key] for key in ("doctor", "subscribe")}
    rows = "".join(f"  {name:<{26 if key else 24}}{description}\n" for name, description in commands.items())
    return text.replace("\n  See 'swm help", rows + "\n  See 'swm help")


def extend_completion(shell, text):
    # Copy the argument shapes of the corresponding Swift commands.
    top = {**COMMANDS, **GROUPS}
    templates = [("rule_list", top), ("config_gap", LIMITS), ("config_preserve-split", SWITCHES)]
    if shell == "fish":
        lines = []
        for line in text.splitlines(keepends=True):
            if "case 'help'" in line:
                for name in COMMANDS:
                    lines.append(f"        case '{name}'\n            __swm_parse_subcommand 0 'h/help'\n")
            for template, commands in templates:
                path = template.replace("_", " ")
                anchor = "query" if commands is top else path.split()[-1]
                if commands is not top and f"case '{anchor}'" in line:
                    line = line.rstrip() + "".join(f" '{key}'" for key in commands) + "\n"
                if f"-fa '{anchor}' -d" in line:
                    for key, desc in commands.items():
                        lines.append(line.split("-fa ")[0] + f"-fa '{key}' -d '{desc}'\n")
                if f'"swm {path}"' in line:
                    prefix = "" if commands is top else "config "
                    lines.extend(line.replace(f'{path}"', f'{prefix}{key}"') for key in commands)
            lines.append(line)
        return fish_groups("".join(lines))

    for sep in (" ", "|"):
        text = text.replace(f"query{sep}help", sep.join(("query", *top, "help")))
        text = text.replace(f"gap{sep}padding", sep.join(("gap", *LIMITS, *SWITCHES, "padding")))
    for template, commands in templates:
        block = re.search(rf"^_swm_{template}\(\) \{{.*?^\}}\n", text, re.M | re.S)[0]
        prefix = "" if commands is top else "config_"
        copies = [block.replace(f"_swm_{template}", f"_swm_{prefix}{key}") for key in commands if key not in GROUPS]
        text = text.replace(block, "\n".join([block, *copies]))
        if shell == "zsh":
            anchor = template.split("_")[-1] if prefix else "query"
            rows = "".join(f"            '{key}:{desc}'\n" for key, desc in commands.items())
            text = text.replace(f"            '{anchor}:", rows + f"            '{anchor}:")
    return group_completions(shell, text)
