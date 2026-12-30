# Specification: Arcana, a new control center for Mageia

Name: Arcana, as the English word (VertOurs, 2026-12-15). Former name: CCA, for "Centre de Contrôle Alternatif". The name avoids the word "Mageia" because the project is unofficial. Python package, command and RPM: `arcana`. The repository is `VertOurs/Arcana` (`ccm` until December 2026).

Name checked on 2026-12-15: no package named arcana in Mageia (Cauldron core), Arch or Flathub; the US trademark application ARCANA 99609111 covers unrelated data-ingestion software; French and EU trademark registers: to verify.

## Goal

Replace the current Mageia Control Center (drakconf: Perl and GTK 3, without a native Wayland mode) with a modern, good-looking control center built with Qt 6, that gathers the system settings of Mageia 10 in one native window.

It does not reinvent anything: it finds and launches existing tools, preferring widely supported ones, so that maintenance stays light.

Why Wayland matters here:

- drakconf shows its tools inside its own window with GtkSocket and GtkPlug, which only work on X11 ([GTK 3 documentation](https://docs.gtk.org/gtk3/class.Socket.html)).
- So it forces X11 (`GDK_BACKEND=x11` when `WAYLAND_DISPLAY` exists) and runs through XWayland. Checked on 2026-12-23 in the source package `drakconf-13.45-1.mga10` (core/updates), file `control-center`.
- Plasma on Wayland is the default session on a clean installation of Mageia 10 ([release notes](https://mirrors.kernel.org/mageia/distrib/10/x86_64/release-notes.html), read on 2026-12-23).

History: drakconf also had display problems with WebKit2 (Mageia bugs 30332 and 32185). VertOurs did not reproduce them on Mageia 10 in December 2026, so they are not an argument any more.

## Audience

- Mageia 10 users, whatever their desktop (Plasma, GNOME, Xfce, MATE, LXQt, Cinnamon and others).
- Mageia packagers who may one day adopt it.

The project is unofficial. If Mageia adopts it, good; otherwise it is a portfolio project. Either way it must be of publishable quality.

## Principles

1. Maintainable without a guru: every choice must be understandable and fixable by an ordinary Python developer.
2. No rewriting of tools. Mageia-specific tools without an equivalent are kept as they are.
3. The first tool of an entry is the one that a new user of this desktop expects (Claude, 2026-12-30, to confirm by VertOurs; ADR 0012): the tool of the desktop when it does the job, otherwise the one of Mageia, otherwise a neutral one. The other tools stay a choice of the user. Until 0.9.0, the neutral tools came first. The disks were decided one by one: KDE Partition Manager on Plasma, GNOME Disks on GNOME, GParted elsewhere (VertOurs, 2026-12-25).
4. No duplication of the desktop's own settings.
5. Native windows only, no web interface.
6. Data-driven: adding or replacing a tool means editing the catalog, not the code.
7. A retired tool keeps its entry: the entry opens the matching setting of the current desktop, or the replacement tool. Tools that do not work are removed clearly, and so is an entry that asks for the knowledge of an expert: "Old kernels", which opened a terminal, is gone (VertOurs, 2026-12-29).
8. Native Wayland: the interface runs on Wayland without forcing X11.
9. Colours of the theme only in the window. The drawings of the entries, of the foot of the column and the icon of the program come with Arcana: they were made for it, under GPL-2.0-or-later, and hold their own colours (VertOurs, 2026-12-29; ADR 0011). Every other icon comes from the theme of the system, by its name.
10. A familiar layout: categories on the left, entries on the right, as in the current control center (VertOurs, 2026-12-18). Never its code, nor an image of another project, nor the logo of Mageia. The interface follows the KDE Human Interface Guidelines.

## Scope of version 1 (the launcher)

- A catalog of entries (tool, category, name, command, desktop-specific alternatives, Mageia package) stored in a TOML data file (ADR 0004), read with `tomllib` (Mageia 10 ships Python 3.13).
- The catalog follows VertOurs's tool decisions in `docs/INVENTORY.md`.
- A window with categories on the left and entries on the right. The model for the two columns is Plasma's System Settings.
- Each entry has its drawing, a name in everyday language and a one-sentence description ("Disks and partitions", not "diskdrake").
- Two views of the entries, cards (the first one that a new user sees) or a list, and the choice is kept (VertOurs, 2026-12-29; ADR 0011).
- A general menu: the tools to choose, the keyboard shortcuts, a problem to report, About (VertOurs, 2026-12-29).
- Installing and removing applications, and installing the updates of the system, are two entries (VertOurs, 2026-12-29).
- Search is the way in: the cursor is in the search field when the window opens.
- A missing tool is never hidden: its entry offers to install the Mageia package that provides it, as the current control center does (its `progs.conf` mechanism; check it on the official sources). The installation goes through graphical tools that ask for privileges themselves (VertOurs, 2026-12-25): Emporium when it is installed and knows the application, otherwise dnfdragora, Mageia's graphical tool for dnf. Never urpmi (ADR 0009, "Missing tool"). Once installed, the tool opens by itself (VertOurs, 2026-12-29).
- The basic tools are not missing on a new Mageia: the package of Arcana recommends the ones of each desktop (VertOurs, 2026-12-29; ADR 0012). Emporium is recommended and never required, and Arcana works as well without it (VertOurs, 2026-12-30).
- Every desktop is supported from version 1 (VertOurs, 2026-12-18):
  - In the TOML catalog, each entry lists its alternatives: one per desktop when needed (Plasma, GNOME) and a generic tool.
  - Arcana takes the alternative of the current desktop, read from `XDG_CURRENT_DESKTOP`, if it is installed. Otherwise it takes the first installed alternative, in catalog order.
  - An entry that has nothing to open on the current desktop, installed or not, is not shown there (VertOurs, 2026-12-25; ADR 0009).
  - The code knows no desktop: it compares strings that come from the catalog.
  - `XDG_CURRENT_DESKTOP` is a colon-separated list, read in order ([Desktop Entry Specification](https://specifications.freedesktop.org/desktop-entry/latest-single/), checked on 2026-12-23). The registered names are `KDE` (not "Plasma"), `GNOME` and `XFCE` ([registry](https://specifications.freedesktop.org/menu/1.0/onlyshowin-registry.html)). Values of each desktop on Mageia 10: `docs/INVENTORY.md`, "Desktop names".
  - The exact TOML schema is in ADR 0009.
  - The window is dark when the desktop is dark, on every desktop that tells it, and follows a change (ADR 0010).
- Another tool: the window "Choose the tools" has every entry that several tools can open, GParted instead of KDE Partition Manager for example (VertOurs, 2026-12-29; it takes the place of the small button of each line, then of its menu). It opens from the general menu, and on an entry with the right button of the mouse, the Menu key or Shift+F10. It names the default tool, installs a missing one, and says what to know before a change when it matters. The choice is kept in a file of the user (`~/.config/arcana/settings.json`); the shared catalog does not change (VertOurs, 2026-12-25 and 2026-12-28; ADR 0009, "Another tool").
- A padlock shows on what asks for a password when it opens (Claude, 2026-12-30, to confirm by VertOurs; ADR 0012).
- Launching a tool starts it as a separate process; launch errors are shown clearly.
- Full keyboard navigation, screen reader labels, light and dark themes, HiDPI.
- Translations:
  - English and French are complete. Esperanto left version 1 (VertOurs, 2026-12-28): `git log -- po/eo.po` finds its translation.
  - After version 1, the 81 `.po` files of drakconf can be reused for the strings kept word for word (same msgid; GPL-2.0-or-later, compatible), as ADR 0006 says. Version 1 takes nothing from them: its names and sentences were written again in everyday words.
  - Never AI-generated translations for the other languages: too much review work for Mageia's volunteers.
- An RPM package for Mageia 10, built in CI.

## Out of scope for version 1

- Rewriting any tool, including the drak* tools (planned rewrites after version 1 are listed in `docs/INVENTORY.md`).
- The installer.
- Matching GTK and Qt themes (important, but a separate project).
- Installing and removing software: Emporium, a separate project (VertOurs/Emporium), does it, or rpmdrake without it. Arcana only launches them.
- Any web interface (Cockpit was ruled out).
- A desktop layout switcher (idea, not decided).
- The text mode: drakxconf, the console version of the current control center, stays as it is.
- An "Administrator" checkbox (wheel group) in user management.
- A Conky configuration tool.
- A Secure Boot tool that automates sbctl.
- The ideas listed in `ROADMAP.md`, section "After version 1 (ideas, not scheduled)".

## Definition of done for version 1

- The RPM installs on a fresh Mageia 10 and the control center opens on Plasma, GNOME and Xfce.
- Every catalog entry that is installed launches correctly (manual checklist run by VertOurs).
- English and French are complete.
- `scripts/check.sh` is green locally and in CI.
- README with a screenshot, CHANGELOG with a version number. VertOurs creates the tag and the release.

## Open questions

- Do the drak* tools launch correctly from Arcana on Wayland? Those that opened in the acceptance test on Plasma do: drakrpm, drakrpm-editmedia, drakboot and drakhardware (2026-12-25), draknetcenter and drakinvictus (2026-12-26), drakclock (2026-12-29). Whether the session of that virtual machine was Wayland or X11 is written in the report of each run (line "session", `Type=`), not in this repository: to verify. drakfirewall does not open, whatever starts it: a defect of Mageia (`docs/INVENTORY.md`, "Facts to keep in mind"). drakuser, drakproxy and draklocale were not run on a VM yet: on Plasma, their entries open the settings of Plasma. The run of 2026-12-26 opened 27 entries of 28, with the tools of Plasma only (`scripts/acceptance/README.md`, "After the second run"). Not in every Wayland session: with the compositor labwc (Xfce and LXQt on Wayland, both optional), the tools that run as root cannot open a window, and Arcana says so (ADR 0009, "Launch"; seen in a container, 2026-12-29).

Answered by VertOurs on 2026-12-28:

- The choices of `docs/INVENTORY.md`, "Chosen in M2": accepted.
- msecgui has no entry in version 1. After it, ask Mageia to let an ordinary user open it (a small script and a polkit rule in the package msec-gui, as drakxtools does for its tools).
- Nothing replaces the contextual help of the current control center in version 1.
- Arcana and an installed drakconf keep their two menu entries.
