"""Add the Blood-only commands to the Swift help and completion templates."""
import re

DOCTOR = "Report persistent window arrangement problems."
LIMITS = {
    f"single-window-max-{axis}": f"Limit the {axis} of a lone tile in points."
    for axis in ("width", "height")
}
PAGES = {"doctor": f"""OVERVIEW: {DOCTOR}

Read the latest desktop scan and recent changes from the running Blood daemon.
The in-memory history omits window titles and resets on restart.

USAGE: swm doctor

OPTIONS:
  -h, --help              Show help information.
"""}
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
    if key not in ("", "config"):
        return text
    commands = LIMITS if key else {"doctor": DOCTOR}
    rows = "".join(f"  {name:<{26 if key else 24}}{description}\n" for name, description in commands.items())
    return text.replace("\n  See 'swm help", rows + "\n  See 'swm help")


def extend_completion(shell, text):
    # The limits take the same arguments as gap. Doctor takes only --help.
    if shell == "fish":
        lines = []
        for line in text.splitlines(keepends=True):
            lines.append(line)
            if "case 'gap'" in line:
                lines[-1] = line.rstrip() + "".join(f" '{key}'" for key in LIMITS) + "\n"
            elif "case 'help'" in line:
                lines.insert(-1, "        case 'doctor'\n            __swm_parse_subcommand 0 'h/help'\n")
            elif "-fa 'query' -d" in line:
                lines.append(line.split("-fa ")[0] + f"-fa 'doctor' -d '{DOCTOR}'\n")
            elif '"swm rule list"' in line:
                lines.append(line.replace('"swm rule list"', '"swm doctor"'))
            elif "-fa 'gap' -d" in line:
                for key, desc in LIMITS.items():
                    lines.append(line.split("-fa ")[0] + f"-fa '{key}' -d '{desc}'\n")
            elif '"swm config gap"' in line:
                lines.extend(line.replace('config gap"', f'config {key}"') for key in LIMITS)
        return "".join(lines)

    for sep in (" ", "|"):
        text = text.replace(f"query{sep}help", sep.join(("query", "doctor", "help")))
        text = text.replace(f"gap{sep}padding", sep.join(("gap", *LIMITS, "padding")))
    for template, commands in [("rule_list", {"doctor": DOCTOR}), ("config_gap", LIMITS)]:
        block = re.search(rf"^_swm_{template}\(\) \{{.*?^\}}\n", text, re.M | re.S)[0]
        prefix = "config_" if template == "config_gap" else ""
        copies = [block.replace(f"_swm_{template}", f"_swm_{prefix}{key}") for key in commands]
        text = text.replace(block, "\n".join([block, *copies]))
        if shell == "zsh":
            anchor = "gap" if prefix else "query"
            rows = "".join(f"            '{key}:{desc}'\n"
                           for key, desc in commands.items())
            text = text.replace(f"            '{anchor}:", rows + f"            '{anchor}:")
    return text
