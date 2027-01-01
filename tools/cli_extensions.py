"""Add the Blood-only commands to the Swift help and completion templates."""
import re

COMMANDS = {
    "doctor": "Report persistent window arrangement problems.",
    "undo": "Undo the last tiled swap or split edit.",
    "redo": "Reapply the last undone tiled edit.",
}
SWITCHES = {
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
        text = text.replace("\nCONFIGURE SUBCOMMANDS:", controls + "\nCONFIGURE SUBCOMMANDS:")
    commands = {**LIMITS, **SWITCHES} if key else {"doctor": COMMANDS["doctor"]}
    rows = "".join(f"  {name:<{26 if key else 24}}{description}\n" for name, description in commands.items())
    return text.replace("\n  See 'swm help", rows + "\n  See 'swm help")


def extend_completion(shell, text):
    # Copy the argument shapes of the corresponding Swift commands.
    templates = [("rule_list", COMMANDS), ("config_gap", LIMITS), ("config_preserve-split", SWITCHES)]
    if shell == "fish":
        lines = []
        for line in text.splitlines(keepends=True):
            if "case 'help'" in line:
                for name in COMMANDS:
                    lines.append(f"        case '{name}'\n            __swm_parse_subcommand 0 'h/help'\n")
            for template, commands in templates:
                path = template.replace("_", " ")
                anchor = "query" if commands is COMMANDS else path.split()[-1]
                if commands is not COMMANDS and f"case '{anchor}'" in line:
                    line = line.rstrip() + "".join(f" '{key}'" for key in commands) + "\n"
                if f"-fa '{anchor}' -d" in line:
                    for key, desc in commands.items():
                        lines.append(line.split("-fa ")[0] + f"-fa '{key}' -d '{desc}'\n")
                if f'"swm {path}"' in line:
                    prefix = "" if commands is COMMANDS else "config "
                    lines.extend(line.replace(f'{path}"', f'{prefix}{key}"') for key in commands)
            lines.append(line)
        return "".join(lines)

    for sep in (" ", "|"):
        text = text.replace(f"query{sep}help", sep.join(("query", *COMMANDS, "help")))
        text = text.replace(f"gap{sep}padding", sep.join(("gap", *LIMITS, *SWITCHES, "padding")))
    for template, commands in templates:
        block = re.search(rf"^_swm_{template}\(\) \{{.*?^\}}\n", text, re.M | re.S)[0]
        prefix = "" if commands is COMMANDS else "config_"
        copies = [block.replace(f"_swm_{template}", f"_swm_{prefix}{key}") for key in commands]
        text = text.replace(block, "\n".join([block, *copies]))
        if shell == "zsh":
            anchor = template.split("_")[-1] if prefix else "query"
            rows = "".join(f"            '{key}:{desc}'\n" for key, desc in commands.items())
            text = text.replace(f"            '{anchor}:", rows + f"            '{anchor}:")
    return text
