# Changelog

All notable changes to this project are written in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2027-01-03

The first published version: the ones before it were only steps on the way ([ROADMAP.md](ROADMAP.md)). Its known limits are in the [README](README.md#known-limits).

### Added

- One window, opened by "Arcana" in the menu of the desktop or by the command `arcana`. `arcana --version` and `arcana --help` answer in the terminal. Arcana refuses to start as root: the tools ask for the password themselves.
- Twenty-eight entries in six categories, each with an everyday name, one sentence and a drawing made for Arcana. Each one opens an existing tool: the one of the desktop (Plasma, GNOME, Xfce, MATE, LXQt or Cinnamon), otherwise the one of Mageia or a widely used one. An entry that a desktop has no tool for is not shown there.
- A search that takes everyday words, whole sentences and the old names of the tools: "wifi", "add a user", "diskdrake". Capital letters and accents do not count.
- Two views, cards or a list, and a general menu (F10): the tools to choose, the keyboard shortcuts, "Report a problem..." and "About Arcana".
- A window, "Choose the tools": for each task, the tools that can do it, what each one is good for, and what to know before a change. A right click on an entry, the Menu key or Shift+F10 opens it too. The choices are kept in `~/.config/arcana/settings.json`.
- The usual tools come with the package, for each desktop: backups, disks, disk space, logs, fonts, printers. They are recommended, not required: `--setopt=install_weak_deps=False` leaves them out.
- A tool that is not installed stays visible, with a button "Install" that opens Emporium or dnfdragora. The tool opens by itself once it is there.
- A padlock on what asks for a password.
- A message, with its reason, when a tool cannot start, stops with an error, or lacks a component; when a tool of Mageia cannot open its window in a Wayland session of Xfce or LXQt; and when printing is off, with the way to switch it on.
- The whole window works with the keyboard alone and with a screen reader.
- Light and dark, as the desktop is, and a change while Arcana is open. Outside Plasma, this needs the package `breeze-common`, installed with Arcana by default.
- English and French.
- An RPM package for Mageia 10, with pictures for the software centers. [SECURITY.md](SECURITY.md) says how to check it, what Arcana writes on the disk, and which services its package brings.
