# ADR 0009: Catalog schema, missing tools and launch errors

Status: proposed (Claude, 2026-12-24)

## Context

ADR 0004 decides that a TOML catalog drives Arcana, and `docs/SPEC.md` decides how a tool is chosen for the current desktop. Three things were left to M1: the exact schema, what a missing tool shows, and what to say when a tool does not start or stops with an error.

## Decision

### Schema

One file, `src/arcana/data/catalog.toml`. Every field is required, except `package` and `desktops`.

```toml
[[category]]
id = "disks"
name = "Disks"                       # translated
icon = "drive-harddisk"              # name in the icon theme

[[entry]]
id = "partitions"
category = "disks"
name = "Disks and partitions"        # translated
description = "Create partitions."   # translated, one sentence
icon = "drive-harddisk"

[[entry.alternative]]
tool = "GParted"                     # name shown in the messages, never translated
command = ["gparted"]                # argument list; the first item is found in the PATH
package = "gparted"                  # optional: Mageia package to install to get the tool
desktops = ["KDE"]                   # optional: values of XDG_CURRENT_DESKTOP
```

- Loading stops at the first mistake, with the file, the entry and the field. An unknown field is a mistake, so that a typing error does not go unseen.
- The names of desktops live only in this file. The code compares texts.
- An alternative without `desktops` goes first in its entry. The rule of `docs/SPEC.md` ("the first installed one, in catalog order") then never opens the settings of another desktop when the neutral tool is there.

### Installed or not

A tool is installed when its command is in the `PATH`. Nothing else is checked: `systemsettings` may be there without the module that an entry opens.

### Missing tool

The entry stays visible and says "Not installed", with the Mageia package of the best alternative: the one of the current desktop, otherwise the first one in catalog order, skipping those without `package` (Emporium is not in the Mageia repositories). There is no installation button in M1: the graphical tool to use is an open question of `docs/SPEC.md`.

### Launch

- The tool starts without a shell, in a session of its own (`start_new_session`), without any link to the input and output of Arcana. It goes on when Arcana closes.
- While Arcana is open, it looks once per second whether the tools it started have ended. It never waits for them.
- A second activation of the same entry within one second is ignored: a double click opens one tool, not two.

| What happens | What Arcana shows |
|---|---|
| The system refuses to start the command | An error with the name of the tool and the reason given by the system |
| The tool ends with status 0 | Nothing |
| Status 126 | Nothing: `pkexec` uses it when the user closes the password window |
| Status 127 | An error: permission refused, or the tool could not start |
| Any other status | An error with the status and the command to run in a terminal to see the details |

126 and 127 come from the manual page of `pkexec` (polkit 127, read on 2026-12-24 in `polkit-127-3.1.mga10`). The scripts of the drak* tools, `gparted` and `timeshift-launcher` pass them on.

## Alternatives

- Show other errors only when the tool ends within a few seconds: fewer false alarms, but the time spent typing a password counts too, so a real failure would often stay silent.
- Let the tools write in the terminal or in the journal of Arcana: useful to find a fault, but a tool can then stop with Arcana when its output disappears.

## Consequences

- A tool that ends with an error status after a normal use shows a false alarm. rpmdrake does it in rare cases (status 255 when a question is answered "no" in its update mode, which Arcana does not use). If a tool of the catalog does it, the rule must change.
- A command that exists but cannot be executed, started by a script, also gives 126 and stays silent.
