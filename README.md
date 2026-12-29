<div align="center">

# Arcana

**An unofficial, native control center for Mageia 10, built with Qt 6, Kirigami and Python.**

[![CI](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](LICENSE)

</div>

![The window of Arcana, in English: a search field, six categories on the left with System selected, and seven entries on the right, from date and time to login screen, each with its icon and one sentence; four of them end with a small button to choose another tool](docs/screenshots/arcana.png)

| On GNOME, in dark mode | On Xfce |
|---|---|
| ![The same window on a dark GNOME: white text on a dark background, under the title bar of GNOME, with the category System selected](docs/screenshots/gnome.png) | ![The same window on Xfce, in light: under the title bar of Xfce with the icon of Arcana, with the icons of the elementary-xfce theme](docs/screenshots/xfce.png) |

Arcana gathers the system settings of Mageia in one window. It does not replace the tools: it finds them and opens them, and prefers widely used ones. It does not come from the Mageia project.

**Status: early work.** A first launcher works, with twenty-eight entries: software, network, screen, keyboard and mouse, users, language, printers, disks, backups, logs and more. The next milestones are in [ROADMAP.md](ROADMAP.md).

## Try it on Mageia 10

Every successful run of the [CI](https://github.com/VertOurs/Arcana/actions/workflows/ci.yml) has an `arcana-rpm` file to download (a GitHub account is needed). Unzip it, then, as root, in the same folder:

```bash
dnf install ./arcana-*.noarch.rpm
```

The tools that Arcana opens are not installed with it: a missing one says which package to install.

Start `arcana` as an ordinary user, or "Arcana" in the menu. To remove it: `dnf remove arcana`, as root.

## Develop

You need Python 3.13 and the gettext tools. Details in [CONTRIBUTING.md](CONTRIBUTING.md).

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
- [Changelog](CHANGELOG.md)

## Licence

GPL-2.0-or-later, see [LICENSE](LICENSE). The AppStream file is CC0-1.0, as AppStream asks for a permissive licence.
