# ADR 0009: Catalog schema, missing tools and launch errors

Status: proposed (Claude, 2026-12-24; closed password window, `needs`, keywords, hidden entries, installation button: 2026-12-25)

## Context

ADR 0004 decides that a TOML catalog drives Arcana, and `docs/SPEC.md` decides how a tool is chosen for the current desktop. Three things were left to M1: the exact schema, what a missing tool shows, and what to say when a tool does not start or stops with an error.

## Decision

### Schema

One file, `src/arcana/data/catalog.toml`. Every field is required, except `installer`, `keywords`, `needs`, `package`, `appstream` and `desktops`.

```toml
[[installer]]                        # optional, in order of preference: what installs a missing tool
tool = "dnfdragora"
command = ["dnfdragora", "--install", "{package}"]   # {package} or {appstream}, once

[[category]]
id = "disks"
name = "Disks"                       # translated
icon = "drive-harddisk"              # name in the icon theme

[[entry]]
id = "partitions"
category = "disks"
name = "Disks and partitions"        # translated
description = "Create partitions."   # translated, one sentence
keywords = "hard drive;diskdrake"    # optional, translated: other words that find the entry
icon = "drive-harddisk"

[[entry.alternative]]
tool = "GParted"                     # name shown in the messages, never translated
command = ["gparted"]                # argument list; the first item is found in the PATH
needs = ["/usr/lib*/page.so"]        # optional: files or folders that must exist too
package = "gparted"                  # optional: Mageia package to install to get the tool
appstream = "gparted.desktop"        # optional: its name for Emporium, see "Missing tool"
desktops = ["KDE"]                   # optional: values of XDG_CURRENT_DESKTOP
```

- Loading stops at the first mistake, with the file, the entry and the field. An unknown field is a mistake, so that a typing error does not go unseen.
- The names of desktops live only in this file. The code compares texts.
- The alternatives without `desktops` go first in their entry. The rule of `docs/SPEC.md` ("the first installed one, in catalog order") then never opens the settings of another desktop when the neutral tool is there.

### Keywords and search

`keywords` is one text, with ";" between the words, as in a desktop file: a translator can write more or fewer words than the English text has. It holds the usual words and the name of the tool of the current control center (diskdrake, drakfont). Nobody sees them. The search puts first the entries whose name holds the words, then those that also need the keywords, then those that also need the description.

### Installed or not

A tool is installed when its command is in the `PATH` and when everything in its field `needs` exists. This is a look at the files and nothing more: nothing is started, no service is asked. `*` stands for any letters: `lib*` is `lib64` or `lib`, by the architecture.

The command alone was not enough. In the virtual machine of VertOurs (2026-12-25), "Network connections" opened the first page of System Settings, because `systemsettings` was there without the module of the page. So:

- Each page of System Settings needs its module, and its `package` is the one of the module.
- The network settings that talk to NetworkManager need it to run: the page of Plasma, the one of GNOME and nm-connection-editor. Without it they are empty, and `draknetcenter` opens instead (VertOurs, 2026-12-25). NetworkManager installed but stopped counts as absent.
- "NetworkManager runs" is the folder `/sys/fs/cgroup/system.slice/NetworkManager.service`, which systemd keeps for a service as long as it is active. `/run/NetworkManager` was tried first (container with systemd, NetworkManager 1.56, 2026-12-25): it does not exist before the first start, but it stays after a stop, until the next boot. The folder of systemd goes away at once, and everyone can read it.

### Entry without a tool for this desktop

An entry is not shown when none of its alternatives is for the current desktop: every one has `desktops`, and none names it. Night light on Xfce and the login screen outside Plasma are such entries: there is nothing to open and nothing to install. A tool that is only missing stays visible (next section). A category without any entry left is not shown either.

### Missing tool

The entry stays visible and says "Not installed", with the Mageia package of the best alternative: the one of the current desktop, otherwise the first one in catalog order, skipping those that a package cannot bring: no `package` (Emporium is not in the Mageia repositories), or a need under `/run/` or `/sys/` that is not there, which is the state of the running system and not a file of a package.

Opening the entry shows a message with a button "Install" (VertOurs, 2026-12-25: Emporium first, dnfdragora otherwise):

1. Emporium, on the page of the application: `emporium --application appstream:<name>`, when Emporium is installed and the catalog has the field `appstream` for the tool. One colon and no `//`: with `//`, the name would become a host name, which Qt writes in small letters, and `org.gnome.DiskUtility.desktop` could be missed. Read in Emporium 1.0.0 (`discover/main.cpp`), not run yet.
2. dnfdragora, the graphical dnf tool of Mageia: `dnfdragora --install <package>`, for everything else and when Emporium is not there. It shows the list of the packages, waits for OK or Cancel, and asks for the password itself (polkit). After a cancellation its main window stays open, and its status is 0 when it is closed (read in its `ui.py`, 2.99.7).

Never urpmi, gurpmi nor rpmdrake. Both commands are in the catalog, not in the code. When neither tool is there, or when a package cannot bring the tool, the message has no button and names the package.

**Which tools have an `appstream` name.** Emporium prefers Flatpak: with Flathub enabled, it would open the Flatpak version of an application that exists on both sides. A Flatpak adds no command to the `PATH`: Arcana would say "Not installed" for ever. So a tool that is on Flathub has no name in the catalog and goes through dnfdragora: BleachBit, Skanpage, Simple Scan, GNOME Logs, GNOME Fonts (github.com/flathub, 2026-12-25). Check Flathub before adding a name. The names come from the AppStream data of Mageia 10 (core), `.desktop` included.

The entry follows without a new start of Arcana: the list is read again when a tool started by Arcana ends, and when the window becomes active again. If Emporium is already open, the second command hands over and ends at once: only the return to the window tells that something was installed. Cancelling shows nothing.

### Launch

- The tool starts without a shell, in a session of its own (`start_new_session`), without any link to the input and output of Arcana. It goes on when Arcana closes.
- While Arcana is open, it looks once per second whether the tools it started have ended. It never waits for them.
- A second activation of the same entry within one second is ignored: a double click opens one tool, not two.

| What happens | What Arcana shows |
|---|---|
| The system refuses to start the command | An error with the name of the tool and the reason given by the system |
| The tool ends with status 0 | Nothing |
| Status 126 or 127 | A short notification that goes away by itself: "{tool} was not opened." Never an error |
| Any other status | An error with the status and the command to run in a terminal to see the details |

By the manual page of `pkexec` (polkit 127, read on 2026-12-24 in `polkit-127-3.1.mga10`), 126 means that the user closed the password window, and 127 that the permission was refused or that an error happened. The scripts of the drak* tools, `gparted` and `timeshift-launcher` pass them on.

On Plasma, closing the password window gives 127, not 126. Seen by VertOurs on 2026-12-17 in a Mageia 10 virtual machine (Escape in the window of `pkexec true`: "Not authorized", status 127), and read in the sources: `PolicyKitListener::dialogCanceled()` of polkit-kde-agent-1 6.5.5 ends without an error, so polkitd does not mark the request as dismissed. The two statuses cannot be told apart from "the user changed their mind", and that is by far the most common case: the user is told what happened, without an alarm.

## Alternatives

- Show other errors only when the tool ends within a few seconds: fewer false alarms, but the time spent typing a password counts too, so a real failure would often stay silent.
- Let the tools write in the terminal or in the journal of Arcana: useful to find a fault, but a tool can then stop with Arcana when its output disappears.

## Consequences

- A tool that ends with an error status after a normal use shows a false alarm. rpmdrake does it in rare cases (status 255 when a question is answered "no" in its update mode, which Arcana does not use). If a tool of the catalog does it, the rule must change. The acceptance test (`scripts/acceptance/`) opens and closes every tool and writes its status and the message of Arcana in its report. On its first run (2026-12-25), every tool closed normally gave 0.
- A tool that really cannot start, behind a script (refused permission, missing program), also gives 126 or 127: the notification says that it was not opened, but not why. The command must then be run in a terminal.
