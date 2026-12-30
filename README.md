<div align="center">

# Arcana

**An unofficial control center for Mageia 10: one native window that finds and opens the settings of the system.**

[![CI](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](LICENSE)

</div>

![The window of Arcana, in English: at the top, a search field, the title System, two buttons for the view and the general menu; on the left, six categories with System selected, and three playing cards above the name Arcana; on the right, seven cards, from date and time to login screen, each with its drawing on a dark disc in a ring of stars, its name and one sentence](docs/screenshots/arcana.png)

![The same window in dark mode, with the same drawings](docs/screenshots/arcana-dark.png)

| On GNOME, in dark mode | On Xfce |
|---|---|
| ![The same window on a dark GNOME: the cards of the category System on a dark background, under the title bar of GNOME](docs/screenshots/gnome.png) | ![The same window on Xfce, in light: under the title bar of Xfce with the icon of Arcana, with the categories in the icons of the elementary-xfce theme](docs/screenshots/xfce.png) |

Arcana gathers the system settings of Mageia 10 in one window: software, network, screen, keyboard and mouse, users, language, printers, disks, backups, logs and more. It does not replace the tools. It finds the ones that are installed and opens them: the tool of your desktop when there is one, a widely used tool elsewhere.

> **Arcana is unofficial.** It is not made, supported or endorsed by the Mageia project. Please report its problems [here](https://github.com/VertOurs/Arcana/issues), not to Mageia.

**Status: before version 1 (0.9.0).** Everything works, with a new window since 0.9.0. What is left before 1.0.0: a window to choose the tools (0.10.0), one more test in a virtual machine, and a review. Nothing is released yet: the package comes from the CI, as explained below.

## What it does

- Twenty-eight entries in six categories, each with an everyday name and one sentence. An entry that your desktop has no tool for is not shown.
- Search is the way in: the cursor is in the search field, and "wifi", "clean" or the old name "diskdrake" find the right entry.
- A tool that is not installed stays visible, with the name of its Mageia package and a button "Install".
- Two views, cards or a list. Arcana keeps the one you choose.
- When two installed tools can open an entry, a right click on it, or the Menu key, lets you prefer the other one, and go back.
- A general menu (F10): the keyboard shortcuts, a problem to report, About.
- The whole window works with the keyboard and with a screen reader, in light and in dark.
- English and French.

## Install it on Mageia 10

Every successful run of the [CI on the branch `main`](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml?query=branch%3Amain) has a file `arcana-rpm` to download (a GitHub account is needed). Take it from there only: the package of a pull request, `arcana-rpm-trial`, is not reviewed. The package is not signed, and dnf says so. Unzip it, then, as root, in the same folder:

```bash
dnf install ./arcana-*.noarch.rpm
```

Then start "Arcana" from the menu, or `arcana` in a terminal, as an ordinary user. Arcana refuses to run as root: the tools it opens ask for the administrator password themselves.

What comes with it: Qt 6 for Python (PySide6), Kirigami, and two recommended packages, dnfdragora for the button "Install" and breeze-common for the dark mode outside Plasma. On Plasma that is about 35 packages and 60 MB. On a system that only has GNOME or Xfce, about 150 to 165 packages and 350 MB, mostly Qt 6 ([figures](docs/DEPENDENCIES.md)).

What does not come with it: the tools. Arcana opens those that are there, and names the package of the others.

To remove it, as root:

```bash
dnf remove arcana
```

dnf removes with it the packages that only Arcana needed. Your choices stay in `~/.config/arcana`, and a cache of Qt in `~/.cache/arcana`: delete these two folders to leave nothing.

## Desktops

| Desktop | What was tried |
|---|---|
| Plasma | In a Mageia 10 virtual machine, version 0.8.1: started from the menu in light and in dark, with the colours measured, the password window, the keyboard, the screen reader, the button "Install", the choice of another tool, and 27 of the 28 entries opened and closed. The last one is the firewall (a defect of Mageia, below). The new window of 0.9.0: in containers, not run on a VM yet |
| GNOME, Xfce | In the same virtual machine, version 0.8.1, in a session of each: the window, each category, "Date and time", light and dark, in an account that has opened Plasma too. The new window of 0.9.0: not run on a VM yet. At each run of the CI, in a real GNOME Shell and a real Xfce without a screen: the window, the keyboard, light and dark, in an account that has opened Plasma too |
| MATE, LXQt, Cinnamon | In containers only: Arcana was opened once on each, and their tools one by one, outside their own session |

The details, tool by tool: [docs/INVENTORY.md](docs/INVENTORY.md).

## Known limits

- **The firewall of Mageia 10 does not open**, from Arcana or from anywhere else, for an ordinary user. It is a defect of Mageia, already reported to Mageia. Arcana does not work around it.
- **With a screen reader, "System services" ends with an error.** Its tool, SystemdGenie, crashes each time its window is closed, whoever starts it, and Arcana says so. It is a defect of Qt or of SystemdGenie, seen in a container.
- **Wayland sessions of Xfce and LXQt**: the tools of Mageia that run as root (the firewall, the startup, the hardware, the users and others) cannot open a window there. Arcana says so, and to use an X11 session. Seen in a container.
- **Emporium is not published yet.** Until it is, "Install and remove software" and "Software sources" open rpmdrake and its media manager, and the button "Install" opens dnfdragora.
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
