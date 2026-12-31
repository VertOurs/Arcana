<div align="center">

# Arcana

**An unofficial control center for Mageia 10: one native window that finds and opens the settings of the system.**

[![CI](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](LICENSE)

</div>

![The window of Arcana, in English: at the top, a search field, the title System, two buttons for the view and the general menu; on the left, six categories with System selected, and three playing cards above the name Arcana; on the right, seven cards, from date and time to login screen, each with its drawing on a dark disc in a ring of stars, its name and one sentence. System services and Computer startup have a padlock](docs/screenshots/arcana.png)

| In a list | The window "Choose the tools" |
|---|---|
| ![The category Hardware and disks as a list of five rows. Two have a padlock, and the scanner has the label Not installed, with the name of its Mageia package](docs/screenshots/arcana-list.png) | ![A window above the first one: a row for each task, with the tool that opens. System services is open, with two tools, drakxservices by default and SystemdGenie, and a warning to read before a change](docs/screenshots/arcana-tools.png) |

| In dark mode | On GNOME, in dark mode | On Xfce |
|---|---|---|
| ![The same window in dark mode, with the same drawings](docs/screenshots/arcana-dark.png) | ![The same window on a dark GNOME: the cards of the category System on a dark background, under the title bar of GNOME](docs/screenshots/gnome.png) | ![The same window on Xfce, in light: under the title bar of Xfce with the icon of Arcana, with the categories in the icons of the elementary-xfce theme](docs/screenshots/xfce.png) |

Arcana gathers the system settings of Mageia 10 in one window: software, network, screen, keyboard and mouse, users, language, printers, disks, backups, logs and more. It does not replace the tools. It finds them and opens them: the tool of your desktop when there is one, otherwise the one of Mageia or a widely used one.

> **Arcana is unofficial.** It is not made, supported or endorsed by the Mageia project. Please report its problems [here](https://github.com/VertOurs/Arcana/issues), not to Mageia.

**Status: before version 1 (0.10.2).** What is left before 1.0.0: one more test in a virtual machine and on a real computer, and a review. Nothing is released yet: the package comes from the CI, as explained below.

## What it does

- Twenty-eight entries in six categories, each with an everyday name and one sentence. An entry that your desktop has no tool for is not shown.
- Search is the way in: the cursor is in the search field, and "wifi", "clean" or the old name "diskdrake" find the right entry.
- The usual tools come with Arcana. One that is not installed stays visible, with a button "Install", and opens by itself once it is there.
- A padlock shows what asks for a password.
- Two views, cards or a list. Arcana keeps the one you choose.
- A window to choose the tools: for each task, Arcana opens the tool that fits your desktop, and you can prefer another one, and go back. When it matters, it says what to know before.
- A general menu (F10): the tools to choose, the keyboard shortcuts, a problem to report, About.
- The whole window works with the keyboard and with a screen reader, in light and in dark.
- English and French.

## Install it on Mageia 10

Every successful run of the [CI on the branch `main`](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml?query=branch%3Amain) has a file `arcana-rpm` to download (a GitHub account is needed). Take it from there only: the package of a pull request, `arcana-rpm-trial`, is not reviewed. The package is not signed, and dnf says so. Unzip it, then, as root, in the same folder:

```bash
dnf install ./arcana-*.noarch.rpm
```

Then start "Arcana" from the menu, or `arcana` in a terminal, as an ordinary user. Arcana refuses to run as root: the tools it opens ask for the administrator password themselves.

A double-click on the file works too, with the graphical tool of Mageia. It leaves out the tools of your desktop, without saying so: the button "Install" of Arcana brings them one by one.

What comes with it:

- Qt 6 for Python (PySide6) and Kirigami, which the window needs;
- dnfdragora, for the button "Install", and breeze-common, for the dark mode outside Plasma;
- the usual tools that a new Mageia does not have: the system backups (Timeshift) everywhere, and for each desktop its tools for the disks, the disk space, the logs, the fonts or the printers ([the list](docs/DEPENDENCIES.md#the-tools)).

On a new Mageia with Plasma, that is about 70 packages: 37 MiB to download, 138 MiB on the disk. On a small system that only has GNOME or Xfce, which have no Qt: 170 to 190 packages, 115 to 125 MiB to download, 375 to 400 MiB on the disk ([figures](docs/DEPENDENCIES.md#what-dnf-adds-and-what-it-leaves)). On Plasma, a service that announces the computer on the local network, Avahi, comes with the printers: [SECURITY.md](SECURITY.md#what-its-package-brings).

To install Arcana without the last two, which it can do without:

```bash
dnf install --setopt=install_weak_deps=False ./arcana-*.noarch.rpm
```

To remove it, as root:

```bash
dnf remove arcana
```

dnf removes with it what came with it, the tools too, except those that you asked for yourself since. It shows the list and waits for your agreement. To keep one of them, before: `dnf mark user <package>`, for example `dnf mark user timeshift`. Your choices stay in `~/.config/arcana`, and a cache of Qt in `~/.cache/arcana`: delete these two folders to leave nothing.

## Desktops

| Desktop | What was tried |
|---|---|
| Plasma | In a Mageia 10 virtual machine, version 0.9.0: started from the menu in light and in dark, in cards and in a list, with the colours measured, the password window, the keyboard, the screen reader, the choice of another tool, and 27 of the 28 entries opened and closed. In a whole Plasma session in a container, version 0.10.1, with the real tools: the same, and a new Mageia that has nothing but the package of Arcana, with each entry opened for the first time, the updates, the button "Install" and the package opened with a double-click. In both, the entry that does not open is the firewall (a defect of Mageia, below) |
| GNOME, Xfce | In the same virtual machine, version 0.9.0, in a session of each: the window, each category, "Date and time", light and dark, in an account that has opened Plasma too. At each run of the CI, in a real GNOME Shell and a real Xfce without a screen: the window, the keyboard, light and dark, in an account that has opened Plasma too |
| MATE, LXQt, Cinnamon | In containers only: Arcana was opened once on each, and their tools one by one, outside their own session |

The details, tool by tool: [docs/INVENTORY.md](docs/INVENTORY.md).

## Known limits

- **The firewall of Mageia 10 does not open**, from Arcana or from anywhere else, for an ordinary user. It is a defect of Mageia, already reported to Mageia. Arcana does not work around it.
- **With a screen reader, SystemdGenie ends with an error.** It is the second tool of "System services": you have it only if you choose it. It crashes each time its window is closed, whoever starts it, and Arcana says so. It is a defect of Qt or of SystemdGenie, seen in a container.
- **Wayland sessions of Xfce and LXQt**: the tools of Mageia that run as root (the firewall, the startup, the hardware, the users and others) cannot open a window there. Arcana says so, and to use an X11 session. Seen in a container.
- **"Printers" on Plasma first says that the print services are not available.** Mageia installs the print service (CUPS) switched off. To print, switch `cups` on in "System services": Arcana says it when it opens "Printers".
- **"System logs" shows an ordinary user the messages of their own session**, without saying so, on Plasma (KSystemLog). The messages of the system are for the members of the group `systemd-journal`.
- **Emporium is not published yet.** Arcana works without it: "Install and remove software", "Updates" and "Software sources" then open the tools of Mageia, and the button "Install" opens dnfdragora.
- **Mageia has two lists of software sources.** "Software sources" sets the one of rpmdrake and Mageia Update. dnfdragora, which the button "Install" opens, has its own: its menu "Repository Management" switches them on and off.
- **Mageia Update and system-config-printer have one answer for "no" and for a crash.** When you say no to their first question, Arcana says that they closed before the end. It says the same if they really crashed.
- **English and French only.** On a system installed without French, rpm leaves the French texts out.
- **Outside Plasma**, the window follows the light or dark mode of the desktop with the package breeze-common, installed with Arcana by default. The colours chosen in the settings of KDE only count on Plasma. On LXQt the window stays light.

## Develop

You need Python 3.13, git and the gettext tools. Details in [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
bash scripts/dev-setup.sh
bash scripts/check.sh
```

## Documents

- [What we build](docs/SPEC.md)
- [Architecture](docs/ARCHITECTURE.md)
- [The tools, one by one](docs/INVENTORY.md)
- [Decisions](docs/adr/)
- [Dependencies and their licences](docs/DEPENDENCIES.md)
- [The test in a virtual machine](scripts/acceptance/README.md)
- [Changelog](CHANGELOG.md)
- [Roadmap](ROADMAP.md)

## Licence

GPL-2.0-or-later, see [LICENSE](LICENSE). The AppStream file is CC0-1.0, as AppStream asks for a permissive licence. Two scripts of the test in a virtual machine also carry BSD-3-Clause ([LICENSES/](LICENSES/)).
