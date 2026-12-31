# ADR 0012: The tools that come with Arcana, and how to choose them

Status: accepted (tools of a new Mageia, window of the tools, opening after an installation, warnings: VertOurs, 2026-12-29; Emporium recommended and never required: VertOurs, 2026-12-30; written by Claude on 2026-12-30). To confirm by VertOurs: the first tool of an entry, the list of the recommended packages, the 30 minutes, the right button of the mouse, the padlock (`docs/internal/STATE.md`, "Decisions waiting for VertOurs")

## Context

Until 0.9.0, the package of Arcana brought no tool. On a new Mageia with Plasma, several entries said "Not installed", and VertOurs had to install the tools one by one, and to open each entry again after each installation. The first tool of three entries was not one for a new user: SystemdGenie, whose texts are nearly all in English, BleachBit, which deletes files for good, and a program for the terminal. And nothing on the window told that an entry had other tools.

Arcana stays a launcher: it installs nothing itself, asks for no password, and opens only tools of the system.

## Decision

### The first tool of an entry

The default tool is the one that a new user of this desktop expects (Claude, 2026-12-30, to confirm; `docs/SPEC.md`, principle 3):

1. the tool of the desktop, when it does the job;
2. otherwise the one of Mageia;
3. otherwise a neutral one.

The others stay a choice of the user. What changed with it: "System services" opens drakxservices, which every Mageia has, in the language of the user, instead of SystemdGenie; "Free up space" opens the disk usage tool of the desktop instead of BleachBit. "Old kernels" is gone: it opened a terminal, for a job that needs to know what a kernel is (VertOurs, 2026-12-29).

### The package recommends the tools

`packaging/arcana.spec` recommends (`Recommends`) the packages that the default tools need and that a new Mageia does not have. A condition says for which desktop: `(filelight if plasma-workspace)`. The list and its size: `docs/DEPENDENCIES.md`, "The tools".

- Recommended, not required: dnf installs them by default, `--setopt=install_weak_deps=False` leaves them out, and the user may remove one of them and keep Arcana. An update of Arcana also installs what a new version recommends (tried with dnf 5 in a Mageia 10 container, 2026-12-30).
- **Emporium is recommended, never required**, even on the day when Mageia has it (VertOurs, 2026-12-30). The two programs stay independent. It is in no repository today: dnf passes over the name without an error. The way without Emporium (dnfdragora, rpmdrake) counts as much as the other one: it is the one of most users.
- Two tools are left to the button "Install": Skanpage on Plasma (28 MB) and Simple Scan outside GNOME (149 MB). Not everyone has a scanner.
- `tests/core/test_new_system.py` compares the spec file with the catalog. A recommended package must be the one of the default tool of an entry on that desktop, and every other default tool must be on a new Mageia, except the ones named there.

### A tool opens once it is installed

After "Install", Arcana looks each second whether the tool is there, and opens it. The rules are in ADR 0009, "Missing tool". The user asked for the tool, not for its installation.

### The window "Choose the tools"

One window has every entry that several tools can open, instead of a menu on each entry. The rules are in ADR 0009, "Another tool". It is the place for what a menu cannot say: what a tool is good for, which one is the default, which one is missing, and what to know before a change. A change of tool never changes a setting of the computer: the warnings are about what the new tool can do ("System services", "Free up space").

### The padlock

A padlock shows on what asks for a password when it opens: on the card or the row of an entry, and beside each tool in the window of the tools. A screen reader says "Asks for a password". The notification of the opening says "A password may be asked for": a system may have rules of its own. With the ones of Mageia, it is asked for at each opening, also when the rule says that the answer is kept for a few minutes (`auth_admin_keep`): polkit keeps it for one process, and each opening is a new one (seen in a container on 2026-12-31).

It comes from the field `asks_password` of the catalog, written from the rules of polkit in the packages (`docs/INVENTORY.md`, "Passwords"). It cannot come from `root_window`: drakclock and draknetcenter run as root without a password, and GParted, which asks for one, is not a tool of Mageia. Arcana does not read the rules itself: a distribution or an administrator can change them, and the padlock would then be wrong for a time, which harms nobody. The acceptance test compares it with the passwords really asked for, in both directions.

## Alternatives

- **Hard dependencies** (`Requires`), Emporium included: nothing would be missing, but nobody could remove a tool that they do not want, and Arcana could not be installed at all while Emporium is in no repository.
- **One package for each desktop** (`arcana-plasma`, `arcana-gnome`): clear, but six packages to maintain, and the user must know which one to take. The conditions of RPM do it in one.
- **Install the missing tools at the first start**: Arcana would become an installer, with a password to ask for before the user did anything.
- **One password for all the tools**: a program of Arcana that runs as root, with one action of polkit that keeps the password. It needs a security review of its own: after version 1 (`ROADMAP.md`).
- **Read the rules of polkit** to know where to put the padlock: `pkaction` gives the rule of an action, but nothing says which action a tool will ask for.
- **Wait for the end of the installer** before opening the tool: dnfdragora and Emporium stay open after an installation.

## Consequences

- `dnf remove arcana` also removes the tools that came with it and that nobody asked for since. dnf shows the list before the user accepts. `dnf mark user <package>` keeps one: tried on 2026-12-30 in a Mageia 10 container, with a test package that had the same recommended packages: Filelight, marked, stayed, and KSystemLog, not marked, left with it.
- A double-click on the RPM opens gurpmi on the desktops of Mageia. It ignores the conditions, without a word: the tools of one desktop do not come, and the button "Install" brings them. The conditions stay all the same: without them, each desktop would get the tools of the others.
- On Plasma, print-manager brings Avahi and CUPS. Seen on 2026-12-30 and 31 in a container with systemd, started again after the installation:
  - Avahi is switched on (`avahi-daemon.service` and its socket). It starts with the computer, or as soon as a program asks for it, and listens on UDP port 5353. It tells the local network the name of the computer, and that SSH answers on port 22, even without an SSH server (`/etc/avahi/services/ssh.service`, a file of the package avahi).
  - CUPS is installed but stays off: its package asks for the preset of `cups.service`, and no rule of Mageia switches that one on. The page "Printers" of Plasma then says that the print services are not available, until the user switches `cups` on in "System services". CUPS then listens on TCP port 631, on every network card (`Listen *:631` in the file of Mageia).
  - Arcana switches nothing on by itself: a service that listens on the network is a choice of the user, and a launcher sets nothing. To confirm by VertOurs (`docs/internal/STATE.md`).
- Timeshift 25.12.2, the version of Mageia 10, may crash at its first start: its authors corrected it in 26.11.0. It did not in a container (2026-12-31): its assistant opened and closed.
- A new default tool needs its line in the spec file: `CONTRIBUTING.md`, "Add or replace a tool".
