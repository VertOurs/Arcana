# ADR 0009: Catalog schema, missing tools and launch errors

Status: accepted (VertOurs, 2026-12-28; written by Claude on 2026-12-24; closed password window, `needs`, keywords, hidden entries, installation button: 2026-12-25; another tool: 2026-12-28; French names of the tools, `root_window`: 2026-12-29; rule of the search, folders of the commands: VertOurs, 2026-12-30; no icon for the entries, no button on the lines, field `view`: VertOurs, 2026-12-29, in 0.9.0; window of the tools, tool opened after its installation: VertOurs, 2026-12-29, in 0.10.0; fields `asks_password`, `note`, `about_change`, `change_is_risky` and `cancel_status`, thirty minutes of waiting: Claude, 2026-12-30, accepted by VertOurs, 2027-01-02; field `steps`, message of a missing component, "closed before the end", fields `advice` and `advice_without`: Claude, 2026-12-31, in 0.10.2, accepted by VertOurs the same day)

## Context

ADR 0004 decides that a TOML catalog drives Arcana, and `docs/SPEC.md` decides how a tool is chosen for the current desktop. Three things were left to M1: the exact schema, what a missing tool shows, and what to say when a tool does not start or stops with an error.

## Decision

### Schema

One file, `src/arcana/data/catalog.toml`. Every field is required, except `installer`, `steps`, `keywords`, `about_change`, `change_is_risky`, `advice`, `advice_without`, `needs`, `package`, `appstream`, `desktops`, `elsewhere`, `root_window`, `asks_password`, `cancel_status` and `note`.

```toml
[[installer]]                        # optional, in order of preference: what installs a missing tool
tool = "dnfdragora"
command = ["dnfdragora", "--install", "{package}"]   # {package} or {appstream}, once
steps = "click Ok"                   # optional, translated: what the user does in its window, after a colon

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
about_change = "Make a backup first." # optional, translated: what to know before another tool is chosen
change_is_risky = true               # optional, only with "about_change": it is then a warning
advice = "Switch the disk on."       # optional, translated: said when the tool opens, see "Launch"
advice_without = "/run/disk"         # only with "advice": ... while this file or folder is not there

[[entry.alternative]]
tool = "GParted"                     # name shown in the window of the tools and the messages, translated
command = ["gparted"]                # argument list; the first item is a name, found in the folders of the system
needs = ["/usr/lib*/page.so"]        # optional: files or folders that must exist too
package = "gparted"                  # optional: Mageia package to install to get the tool
appstream = "gparted.desktop"        # optional: its name for Emporium, see "Missing tool"
desktops = ["KDE"]                   # optional: values of XDG_CURRENT_DESKTOP
elsewhere = true                     # optional, only with "desktops": see "Another tool"
root_window = true                   # optional: its window runs as root, see "Launch"
asks_password = true                 # optional: it asks for a password when it opens (ADR 0012)
cancel_status = 255                  # optional, 1 to 255: its status when the user gives up, see "Launch"
note = "For experienced users"       # optional, translated: a few words under its name, see "Another tool"
```

- Loading stops at the first mistake, with the file, the entry and the field. An unknown field is a mistake, so that a typing error does not go unseen.
- An entry has no field `icon` since 0.9.0. Its drawing is the file `src/arcana/ui/images/entries/<id>.svg`, found by the `id` (ADR 0011). A category keeps the name of an icon of the theme.
- The names of desktops live only in this file. The code compares texts.
- `tool` is translated when it is displayed, and only then (Claude, 2026-12-29; confirmed by VertOurs on 2026-12-29; before, it was never translated). In French, the menu said "Plasma System Settings" and the window had the title "Configuration du système". A translation is the `Name` of the desktop file of the tool in that language, with the desktop in brackets when the English name tells it. The settings of the user and the choice of the tool use the command, never this name.
- In one entry, no two alternatives start with the same command (the first item of `command`): the settings of the user name a tool by it ("Another tool").
- The alternatives without `desktops` go first in their entry. The rule of `docs/SPEC.md` ("the first installed one, in catalog order") then never opens the settings of another desktop when the neutral tool is there.

### Keywords and search

`keywords` is one text, with ";" between the words, as in a desktop file: a translator can write more or fewer words than the English text has. It holds the usual words and the name of the tool of the current control center (diskdrake, drakfont). Nobody sees them.

The search takes a whole sentence, "ajouter un utilisateur" for example (`core/search.py`; VertOurs, 2026-12-30). Before, every word typed had to be somewhere in the texts of the entry, as a run of letters: an article was enough to find nothing, and "ram" was found in "programme".

1. The query and the texts are cut into words, at the apostrophes and the hyphens too, without regard to capital letters and accents. "œ" is "oe".
2. The small words of the query are left out: articles, pronouns, prepositions, negations. One list for the two languages. "son" is not in it: it is the French for "his" and for "sound". When nothing is left, the words count as typed.
3. A word typed counts when a word of the entry starts with it. The middle of a word does not count.
4. When entries have every word, only they are shown. Otherwise, those that have the most words.
5. Among them, in this order: those that have the most words exactly as typed; the name before the keywords before the description, by the last text that is needed; the order of the catalog.

So a plural finds nothing in a singular ("drivers" in "driver"): the keywords have both when people type both.

### Installed or not

A tool is installed when the system has its command and when everything in its field `needs` exists. This is a look at the files and nothing more: nothing is started, no service is asked. `*` stands for any letters: `lib*` is `lib64` or `lib`, by the architecture.

**Which folders** (VertOurs, 2026-12-30; `core/commands.py`). Arcana opens the tools of the system, not the ones of the home of the user. It looks in the folders of the `PATH`, in their order, without those that are in the home, by their name or behind a link, and without the empty and the relative ones, which mean the current folder. On Mageia 10 the `PATH` of a user ends with `~/.local/bin` and `~/bin`: a program put there with the name of a missing tool would have been opened in its place. `/usr/local/bin` stays accepted: only the administrator writes there. The tool starts by the full path that was found, by the same function that says "installed". The messages keep the short name.

The command alone was not enough. In the virtual machine of VertOurs (2026-12-25), "Network connections" opened the first page of System Settings, because `systemsettings` was there without the module of the page. So:

- Each page of System Settings needs its module, and its `package` is the one of the module.
- The network settings that talk to NetworkManager need it to run: the page of Plasma, the one of GNOME and nm-connection-editor. Without it they are empty, and `draknetcenter` opens instead (VertOurs, 2026-12-25). NetworkManager installed but stopped counts as absent.
- "NetworkManager runs" is the folder `/sys/fs/cgroup/system.slice/NetworkManager.service`, which systemd keeps for a service as long as it is active. `/run/NetworkManager` was tried first (container with systemd, NetworkManager 1.56, 2026-12-25): it does not exist before the first start, but it stays after a stop, until the next boot. The folder of systemd goes away at once, and everyone can read it.

### Entry without a tool for this desktop

An entry is not shown when none of its alternatives is for the current desktop: every one has `desktops`, and none names it. Night light on Xfce and the login screen outside Plasma are such entries: there is nothing to open and nothing to install. A tool that is only missing stays visible (next section). A category without any entry left is not shown either.

### Missing tool

The entry stays visible and says "Not installed", with the Mageia package of the best alternative: the one of the current desktop, otherwise the first one in catalog order, skipping those that a package cannot bring: no `package` (Emporium is not in the Mageia repositories), or a need under `/run/` or `/sys/` that is not there, which is the state of the running system and not a file of a package.

Opening the entry shows a message with a button "Install" (VertOurs, 2026-12-25: Emporium first, dnfdragora otherwise):

1. Emporium, on the page of the application: `emporium --application appstream:<name>`, when Emporium is installed and the catalog has the field `appstream` for the tool. One colon and no `//`: with `//`, the name would become a host name, which Qt writes in small letters, and `org.gnome.DiskUtility.desktop` could be missed. Read in Emporium 1.0.0 (`discover/main.cpp`), and seen in the virtual machine since 2026-12-26.
2. dnfdragora, the graphical dnf tool of Mageia: `dnfdragora --install <package>`, for everything else and when Emporium is not there. It shows the list of the packages, waits for OK or Cancel, and asks for the password itself (polkit). After a cancellation its main window stays open, and its status is 0 when it is closed (read in its `ui.py`, 2.99.7). Tried in a Mageia 10 container on 2026-12-30, with the repositories that a new system has switched on: GParted and Timeshift, accepted, are installed; Skanpage, cancelled, is not. `dnf` knows every package that the catalog names.

Opened with a key, the message gives the keyboard to its button "Install", which a screen reader then says. Escape closes the message and goes back to the entry. After a click, the keyboard stays where it was.

**What the message says** (Claude, 2026-12-31, in 0.10.2; accepted by VertOurs the same day). One sentence for what is missing, one for what to do:

- The command is not there: "{tool} is not installed."
- The command is there, and something of `needs` is not: 'A component is missing for "{entry}".' On Plasma without print-manager, "Printers" said that System Settings, which the user may open every day, was not installed. The window of the tools says "A component is missing" too, and the messages after the installation speak of the component.
- With a button: `"Install" opens {installer}`, then the `steps` of the installer in the catalog. dnfdragora opens a window named "Transaction result", which is in fact a question, then the password window. Emporium has a page with its own button, so it has no `steps`.
- In French, "L'outil «&nbsp;{tool}&nbsp;»" before each participle: right for every name, feminine or plural too. Only in `po/fr.po`.

A missing tool is not an error: its message is an information, with or without the button (VertOurs, 2026-12-29). It was red until 0.8.1. `Answer` (`core/control_center.py`) says which of the two it is. The real errors stay red: a tool that does not start, a Wayland session that refuses it, a choice that cannot be saved.

Never urpmi, gurpmi nor rpmdrake. Both commands are in the catalog, not in the code. When neither tool is there, or when a package cannot bring the tool, the message has no button and names the package.

**Which tools have an `appstream` name.** Emporium prefers Flatpak: with Flathub enabled, it would open the Flatpak version of an application that exists on both sides. A Flatpak adds no command to the `PATH`: Arcana would say "Not installed" for ever. So a tool that is on Flathub has no name in the catalog and goes through dnfdragora: BleachBit, Skanpage, Simple Scan, GNOME Logs, GNOME Fonts (github.com/flathub, 2026-12-25). Check Flathub before adding a name. The names come from the AppStream data of Mageia 10 (core), `.desktop` included.

**Then the tool opens by itself** (VertOurs, 2026-12-29, in 0.10.0; `core/awaited.py`). dnfdragora has no option to close at the end (read in 2.99.7), and Emporium stays open too: Arcana does not wait for them. Once an installer was started, it looks each second, with the timer that already looks at the open tools, whether the tool counts as installed. It is a look at the files, 8 ms, without starting anything.

- Three times in a row: the tool opens, once, and a message says so, that a password may be asked for (`asks_password`), and that the installer can be closed. The message stays, because the window of the installer may be in front. An installer puts the files one after the other: one look could see a tool that is only half there.
- Arcana stops looking when the tool opened, when the user opened the entry before, when another tool was asked for (the last one wins), and after 30 minutes (Claude, 2026-12-30; accepted by VertOurs, 2027-01-02): later, a window that opens by itself would be a surprise.
- An installer that is cancelled or closed: nothing happens, and nothing is said. Arcana closed: nothing either.
- A tool that cannot open in this session gives its usual message ("Launch").

The entry follows without a new start of Arcana: the list is read again when a tool started by Arcana ends, and when the window becomes active again. If Emporium is already open, the second command hands over and ends at once: only the return to the window tells that something was installed. Cancelling shows nothing.

### Another tool

The user may prefer another tool than the default one for an entry, and go back to the default choice (VertOurs, 2026-12-25 and 2026-12-28), in a window that has all of them (VertOurs, 2026-12-29). Without a choice of the user, nothing changes: every entry opens the same tool as before.

**Which tools are there.** The tool that opens the entry now is always there. An entry is in the window only with two tools or more:

1. The installed tools ("Installed or not") that the user can choose, and the missing ones that a package of Mageia brings: those can be installed from there, not chosen. In the order of the default choice: the tools of the current desktop, then the others in catalog order. Emporium has no package: it is not there when it is missing.
2. A tool with `desktops` is there on its desktops only: the keyboard settings of Xfce change nothing on Plasma, and gnome-control-center refuses to open elsewhere. Some applications work everywhere, and say so with `elsewhere = true`: KDE Partition Manager, GNOME Disks, Skanpage, KSystemLog and Filelight. The field changes what is offered, never the default tool.
3. When an installed tool needs a running service (a path of `needs` under `/run/` or `/sys/`), only the tools in that case are there. So drakfirewall is never there while firewalld runs (Arcana never switches firewalls), nor draknetcenter while NetworkManager runs.
4. One line for each tool name.

`tests/core/test_shipped_catalog.py` names the tools of each entry on each desktop.

**Where the choice is kept.** In `$XDG_CONFIG_HOME/arcana/settings.json`, or `~/.config/arcana/settings.json` when the variable is not set or holds a relative path ([XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/)). The shared catalog never changes.

```json
{"tools": {"disks": "gparted"}, "view": "list"}
```

In `tools`, the id of the entry, then the first item of `command` of the tool. `view` is the view of the entries, `"icons"` or `"list"` (ADR 0011): missing or unknown, it means the icons. The rules below are the same for both. JSON, because the standard library of Python writes it; it reads TOML but does not write it.

- Reading: once for each list displayed, and once when an entry opens. A file that is missing, unreadable or damaged means no choice, without a message.
- Writing: the file is read again just before (two windows of Arcana may be open), what Arcana does not know in it is kept, and the new content is written next to the file and then put in its place. When the system refuses, the window shows an error with its reason.
- A preferred tool that is removed, or not offered any more: the default tool opens, and the choice stays written. It serves again when the tool comes back.
- The default tool is not a choice to keep: choosing it removes the line of the entry. A better default tool may come later.
- "Back to the default choices" removes `tools`, and keeps the rest of the file.

**The window "Choose the tools"** (VertOurs, 2026-12-29, in 0.10.0). It takes the place of the button that each line had until 0.8.1, and of the menu that 0.9.0 still had on each entry. It opens from the general menu, and on an entry with the right button of the mouse, the Menu key or Shift+F10: the entry is then the line that is open. On an entry with only one tool, they do nothing.

- One line for each entry, with the tool that opens it now. One line is open at a time and shows its tools: round buttons, with a mark on the one that opens.
- Under each name, a few words: the `note` of the catalog, otherwise "Tool of your desktop" (`desktops` has this desktop), "Tool of Mageia" (`root_window`) or "Works on every desktop". Then "Default", "Not installed" and the padlock (ADR 0012).
- Under the tools, `about_change`: a warning when `change_is_risky` is there, otherwise a small text. Without it: "Changing the tool changes no setting of the computer."
- A choice counts at once, and opens nothing. A choice that could not be saved is said in the window, and the mark stays where it was.
- "Install" on a missing tool starts the same installer as the message of an entry. Once installed, the tool is chosen and does not open: the user is choosing.
- It is read line by line by a screen reader, unlike the other small windows, which are one text.

### Launch

- The tool starts without a shell, in a session of its own (`start_new_session`), without any link to the input and output of Arcana. It goes on when Arcana closes.
- While Arcana is open, it looks once per second whether the tools it started have ended. It never waits for them.
- A second activation of the same entry within one second is ignored: a double click opens one tool, not two.

- A tool with `root_window` is not opened in a Wayland session that refuses the windows of root (Claude, 2026-12-29; the field and its message confirmed by VertOurs on 2026-12-29). Arcana says so, and to use an X11 session. See below.

- An entry may have an `advice`, said when its tool opens while the file or folder `advice_without` is not there (Claude, 2026-12-31, in 0.10.2; accepted by VertOurs the same day). Only "Printers" has one. Mageia installs the print service and leaves it off, and the page of Plasma sends the user to a button that cannot help: Arcana says where to switch it on. The sign is `/run/cups/cups.sock`, which is there only while the service listens (seen in both states in a container). The page opens all the same, the message stays until the next entry is opened, and Arcana switches nothing on.

| What happens | What Arcana shows |
|---|---|
| The system refuses to start the command | An error with the name of the tool and the reason given by the system |
| The tool ends with status 0 | Nothing |
| Status 126 or 127 | A short notification that goes away by itself: "{tool} was not opened." Never an error |
| The `cancel_status` of the tool | The same kind of notification: "{tool} closed before the end." |
| Any other status | An error with the status and the command to run in a terminal to see the details |

By the manual page of `pkexec` (polkit 127, read on 2026-12-24 in `polkit-127-3.1.mga10`), 126 means that the user closed the password window, and 127 that the permission was refused or that an error happened. The scripts of the drak* tools, `gparted` and `timeshift-launcher` pass them on.

On Plasma, closing the password window gives 127, not 126. Seen by VertOurs on 2026-12-17 in a Mageia 10 virtual machine (Escape in the window of `pkexec true`: "Not authorized", status 127), and read in the sources: `PolicyKitListener::dialogCanceled()` of polkit-kde-agent-1 6.5.5 ends without an error, so polkitd does not mark the request as dismissed. The two statuses cannot be told apart from "the user changed their mind", and that is by far the most common case: the user is told what happened, without an alarm.

**A status for "never mind"** (Claude, 2026-12-30; accepted by VertOurs, 2027-01-02). `drakrpm-update` gives 255 when the user answers "no" to its first question, or closes it, and Arcana showed a red error. The field `cancel_status` names this status for one tool. Tried in containers on 2026-12-30: with an update source, "no" to the question about the network; without any (a system installed from the ISO only has the sources of the ISO), the question about the list of mirrors refused, closed, or accepted and the list closed. It is 255 each time, after a window of its own that says why, and 0 when its list is closed or when nothing is to update. The limit: its real failures give 255 too. Those that it sees itself were shown in its window (`fatal_msg` in `rpmdrake.pm`); a crash looks the same. So Arcana does not say "was not opened" there, since the window did open, but "closed before the end" (Claude, 2026-12-31, in 0.10.2; accepted by VertOurs the same day): true in both cases. `system-config-printer` does the same with the status 1: Mageia made it ask first for the packages `task-printing-server` and `task-printing-hp`, and it ends when the answer is "no" or when the question is closed (tried in a container on 2026-12-31). It is a program in Python, and a crash of Python gives 1 too: the same limit, the same words.

**Windows of root on Wayland.** The drak* tools run as root through `pkexec` and use X11. In a Wayland session, the X server (Xwayland) lets in the user, and root only with the key in the file that the variable `XAUTHORITY` names. Plasma and GNOME set it. A session with the compositor labwc does not (Xfce on Wayland, LXQt on Wayland). Tried in containers on 2026-12-29, as root, with and without the variable: with it (KWin), drakclock, drakboot, drakrpm, drakproxy, drakinvictus, drakuser and draknetcenter open their window; without it (labwc), none does, "Authorization required, but no authorization protocol specified". They then end with status 0, except drakboot and drakproxy, which stay without a window: Arcana saw nothing wrong, and the user saw nothing at all. So it looks at the variable just before, only for the tools that the catalog names. GParted is not one of them: its script opens the access by itself (`xhost`). Arcana does not do the same for the drak* tools: letting root in is a decision about security, not one for a launcher. A user who ran `xhost` alone is refused too, although the tool would open.

## Alternatives

- Offer every installed tool of an entry, whatever its desktop: simpler, but most of the settings of another desktop do nothing here, and the user would choose a tool that seems broken.
- A menu on each entry (until 0.9.0): nothing on the entry said that there was a choice, and a menu has no room for what a tool is good for, what is missing, and what to know before a change.
- Show other errors only when the tool ends within a few seconds: fewer false alarms, but the time spent typing a password counts too, so a real failure would often stay silent.
- Let the tools write in the terminal or in the journal of Arcana: useful to find a fault, but a tool can then stop with Arcana when its output disappears.

## Consequences

- A tool that ends with an error status after a normal use shows a false alarm. If a tool of the catalog does it, give it a `cancel_status`. The acceptance test (`scripts/acceptance/`) opens and closes every tool and writes its status and the message of Arcana in its report. On its first run (2026-12-25), every tool closed normally gave 0.
- A tool that really cannot start, behind a script (refused permission, missing program), also gives 126 or 127: the notification says that it was not opened, but not why. The command must then be run in a terminal.
