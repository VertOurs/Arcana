# Dependencies

Checked on 2026-12-24, and again on 2026-12-31 with the same versions, in the official container image `mageia:10`, with `dnf repoquery` on the official Mageia 10 repositories (core/release and core/updates, x86_64). Package names and versions change only with Mageia updates: check again before relying on them.

## Runtime (Mageia 10 packages)

Everything the application needs at run time. The spec file `packaging/arcana.spec` asks for each of them by name.

| Package | Version | Repository | Why |
|---|---|---|---|
| python3 | 3.13.17-1 | core/updates | The language |
| python3-pyside6-core | 6.10.0-2 | core/release | Qt for Python: base module |
| python3-pyside6-gui | 6.10.0-2 | core/release | The graphical application |
| python3-pyside6-network | 6.10.0-2 | core/release | Imported by QtQml |
| python3-pyside6-opengl | 6.10.0-2 | core/release | Imported by QtQuick |
| python3-pyside6-qml | 6.10.0-2 | core/release | The QML engine |
| python3-pyside6-quick | 6.10.0-2 | core/release | Qt Quick |
| python3-pyside6-quickcontrols2 | 6.10.0-2 | core/release | Choice of the controls style |
| python3-pyside6-widgets | 6.10.0-2 | core/release | `QApplication`, for the style on Plasma (see "Traps"). 7.7 MB installed. Checked on 2026-12-25 |
| qtdeclarative6 | 6.10.0-2 | core/release | QML modules, including QtQuick.Controls |
| qtsvg6 | 6.10.0-2 | core/release | Lets Qt read the drawings of Arcana, which are SVG files (ADR 0011). Already there with the packages above (kiconthemes asks for it), but Arcana now needs it itself. Checked on 2026-12-29 |
| kirigami | 6.22.0-1 | core/release | Interface components (ADR 0007) |
| qqc2-desktop-style | 6.22.0-1 | core/release | The `org.kde.desktop` style outside Plasma |

Recommended (`Recommends`), so that dnf installs it when it can, and Arcana works without it:

| Package | Version | Repository | Why |
|---|---|---|---|
| dnfdragora-qt | 2.99.7-1 | core/updates | The button "Install" (ADR 0009, "Missing tool"). An empty package that brings dnfdragora and its Qt interface. GPL-3.0-or-later (RPM tag): a separate program that Arcana starts, not linked. Checked on 2026-12-25 |
| breeze-common | 6.5.5-1 | core/release | The file `BreezeDark.colors`, for the dark mode outside Plasma (ADR 0010). Without it, Arcana stays light. 39 MB installed, mostly wallpapers. The file is LGPL-2.0-or-later (its SPDX header): read, not copied. Checked on 2026-12-29 |

dnfdragora needs an interface, dnfdragora-qt or dnfdragora-gtk. The spec file names the first one, since Arcana already brings Qt 6. Until 0.10.1 it named dnfdragora: dnf chose Qt by itself, but gurpmi, which a double-click on the RPM opens, asked the user to choose, with GTK ticked. Tried on 2026-12-31 in containers with Plasma, GNOME and Xfce, before and after: the question is gone on the three, and gurpmi adds 30 packages instead of 32 on Plasma, 158 instead of 167 on Xfce, 158 as before on GNOME. On GNOME and Xfce alone, it still asks for a dictionary of aspell, with the one of the language ticked: this comes from the packages of KDE.

### The tools

Since 0.10.0, the package also recommends the tools that Arcana opens first and that a new Mageia does not have (ADR 0012). They are separate programs, which Arcana starts: neither linked nor copied. `tests/core/test_new_system.py` compares this list, in `packaging/arcana.spec`, with the catalog. Versions read on 2026-12-30.

| Package | Version | Repository | For | Entry |
|---|---|---|---|---|
| emporium | none | in no repository of Mageia | every desktop | Software, updates, sources. dnf passes over the name without an error |
| timeshift | 25.12.2-1 | core/release | every desktop | System backups |
| filelight | 25.12.1-1 | core/release | Plasma | Free up space |
| ksystemlog | 25.12.1-1 | core/release | Plasma | System logs |
| partitionmanager | 25.12.1-1 | core/release | Plasma | Disks and partitions |
| print-manager | 6.5.5-1 | core/release | Plasma | Printers. It brings Avahi, which Mageia switches on, and CUPS, which it leaves off (ADR 0012, "Consequences"; `SECURITY.md`) |
| qtlocation6 | 6.10.0-1 | core/release | Plasma | Date and time: its tab of the time zone is empty without it |
| gnome-disk-utility | 46.1-2 | core/release | GNOME | Disks and partitions |
| baobab | 49.1-1 | core/release | GNOME, Xfce, LXQt, Cinnamon | Free up space. MATE has its own tool |
| gnome-font-viewer | 49.0-1 | core/release | every desktop except Plasma | Fonts |
| gnome-logs | 49.0-1 | core/release | every desktop except Plasma | System logs |
| gparted | 1.7.0-2 | core/release | Xfce, MATE, LXQt, Cinnamon | Disks and partitions |

What it adds on the disk, beside the whole desktop, measured on 2026-12-30 in containers with a test package that has the same lines (dnfdragora and breeze-common not counted):

| Plasma | GNOME | Xfce | MATE | LXQt | Cinnamon |
|---|---|---|---|---|---|
| 88 MB, mostly CUPS | 12 MB | 45 MB | 41 MB | 45 MB | 44 MB |

Left to the button "Install": skanpage on Plasma (28 MB), simple-scan outside GNOME (149 MB).

How it behaves, tried with dnf 5 in Mageia 10 containers on 2026-12-30:

- the conditions (`(filelight if plasma-workspace)`) work, at the installation and at an update of Arcana, which installs what a new version recommends;
- `--setopt=install_weak_deps=False` installs Arcana alone;
- `dnf remove arcana` also removes the tools that came with it and that nobody asked for since; `dnf mark user <package>` keeps one (Filelight, marked, stayed; KSystemLog left);
- urpmi and gurpmi, which a double-click on the RPM opens, install the plain names (timeshift, dnfdragora-qt) and ignore the conditions without a word: the tools of the desktop do not come.

### What dnf adds, and what it leaves

Measured on 2026-12-31 with `bash scripts/rpm-lifecycle.sh`, in Mageia 10 containers, with the command of the README (`dnf install ./arcana-*.noarch.rpm`) and the RPM 0.10.1, then 0.10.2 and 1.0.0: the same figures. Each desktop is its smallest task package without the optional ones: a real installation has more packages, so dnf adds fewer there. The figures are the ones that dnf prints before it asks for an agreement.

| System before | Its packages | Added by default, with the recommended packages | Added without them (`--setopt=install_weak_deps=False`) |
|---|---|---|---|
| A new Mageia with Plasma, up to date (the container of the acceptance test) | not counted | 68 packages, 37 MiB to download, 138 MiB on the disk | not measured |
| Plasma alone (`task-plasma-minimal`) | 1291 | 99 packages, 47 MiB, 179 MiB | 10 packages, 6 MiB, 32 MiB |
| GNOME alone (`task-gnome-minimal`) | 958 | 167 packages, 115 MiB, 374 MiB | 135 packages, 64 MiB, 278 MiB |
| Xfce alone (`task-xfce-minimal`) | 712 | 189 packages, 123 MiB, 398 MiB | 138 packages, 61 MiB, 257 MiB |

Outside Plasma, most of it is Qt 6, PySide6, Kirigami and the Breeze icons, which qqc2-desktop-style requires (27 MiB). Arcana itself counts for one package and 404 KiB.

What stays missing then, on these three small systems, is what the whole Mageia has (rpmdrake, the drak* tools, and on Xfce the power manager and the tool for the printers), and the scanner, left to the button "Install".

The same script proves, at each run:

- the update: with an older Arcana installed (built from `main`, or from the commit that `OLD_REF` gives; 0.8.1 on 2026-12-31) and another tool preferred for an entry, `dnf install` of the new RPM replaces the old package, `rpm -V` finds no difference, the new version reads the choice, and the window opens;
- the removal: after `dnf remove arcana`, none of the files and folders of the package is left, and dnf removes with it the packages that only Arcana needed. Two folders of the user stay: `~/.config/arcana`, with the choices, and `~/.cache/arcana`, where Qt keeps a compiled copy of the window.

After each of these installations, `rpm -V arcana` prints nothing. What rpmlint says of the package: `docs/ARCHITECTURE.md`, "Package".

The CI does not run this script: it is run by hand before a release (VertOurs, 2026-12-29).

### Traps

- The Mageia packages of PySide6 do not ask for what they import: `python3-pyside6-qml` works only with `-network`, `python3-pyside6-quick` only with `-opengl`, and nothing pulls `qtdeclarative6`. Without them Arcana does not start, so our spec file asks for them.
- `python3-pyside6-core` does not provide `python3dist(pyside6)`. The automatic dependency generator of RPM would ask for it because of `pyproject.toml`, and the package could not be installed. The spec file filters it out and names the packages instead.
- On Plasma, the platform theme (plasma-integration 6.5.5, `KdePlatformTheme::setQtQuickControlsTheme()`) replaces the style of a program that only has a `QGuiApplication` by `org.kde.breeze`, when qqc2-breeze-style is installed. That style needs the QML module of kguiaddons, which the Mageia package of qqc2-breeze-style did not ask for: the window did not open (found by VertOurs on 2026-12-25). Mageia corrected its package on 2026-12-27 (`qqc2-breeze-style-6.5.5-1.1.mga10`). For a `QApplication`, Plasma keeps the style that the program chose. So Arcana creates a `QApplication`, although it uses no widget: it keeps its own style, and opens on a system that does not have the corrected package yet. The tests run with plasma-integration and qqc2-breeze-style. Until 2026-12-29 they refused kguiaddons, to prove that Arcana opens without it: no longer, since Mageia now installs it with the style (VertOurs).
- Outside Plasma, nothing gives its colours to Kirigami: without `kdeglobals`, it is Breeze in light, whatever the desktop. And the GTK theme of Qt says "light" at the start on GNOME, even in dark mode. Arcana asks the portal and names the scheme itself (ADR 0010, `src/arcana/ui/colors.py`). Checked on 2026-12-29 with GNOME Shell 49.7, xfwm4 4.20.0, Kirigami 6.22, PySide6 6.10.
- `/etc/xdg/kdeglobals` of mageia-plasma-config names a colour scheme: it is there on a GNOME where Plasma is installed too. And Plasma writes `ColorScheme` and the groups `[Colors:...]` in `~/.config/kdeglobals` by itself: neither file is a choice of the user on another desktop (ADR 0010).
- The icons that the style of a button draws keep the colour of their file with Adwaita, whatever `icon.color` says. Arcana draws its own (`SymbolicButton.qml`). For the icons that Adwaita does not have, KDE's icon loader takes Breeze, and only reads the name of that spare theme once (ADR 0010). No name of a "list" icon is in both themes: `view-list-symbolic` is missing in Breeze, `view-list-details-symbolic` in Adwaita (2026-12-30).
- Neither Kirigami 6.22 nor Qt 6.10 reads the setting of the animations outside Plasma: Arcana asks `gsettings` (glib2.0-common, there with every GTK desktop), and does without it (ADR 0011).
- Qt gives the name of the desktop file to the portal when the application starts, and only once: `setDesktopFileName()` comes before `QApplication`. After it, Qt prints "Could not register app ID".
- The translations are marked with their language (`%lang(fr)`, by `%find_lang`), as in every package of Mageia. rpm installs only the languages of `%_install_langs`, which the installer of Mageia writes in `/etc/rpm/macros`: on a system installed without French, Arcana has no French, and nothing says so (seen on 2026-12-25 with Esperanto, which Arcana had then). To have them all: `rpm --define '_install_langs all' -U --replacepkgs` with the package.
- Orca 49.5 does not start without `lib64louis20`, which its package does not ask for (2026-12-29). Only the tests need it. Orca writes its record (`--debug-file`) by blocks of 8 KB: `scripts/acceptance/screen_reader.py` gives it a terminal, where each line comes at once.
- The Mageia packages of PySide6 have their type stubs (`.pyi`) without the file `py.typed`, so mypy does not read them and `scripts/check.sh` failed on Mageia 10, at the step of the types (seen on 2026-12-29 in a container, PySide6 6.10.0-2; shiboken6 has the file). `scripts/dev-setup.sh` links these stubs in `.venv` as a stub-only package (PEP 561). The CI did not see it: its job `check` takes PySide6 from PyPI, and its job `mageia` does not run mypy.
- In the container, QML errors are printed only with `QT_FORCE_STDERR_LOGGING=1`.
- The container image has the `locales` package without its files. The CI scripts reinstall it.

### Icons and drawings

The program has its own icon, `packaging/io.github.vertours.Arcana.svg`, which the package puts in `/usr/share/icons/hicolor/scalable/apps`: every icon theme falls back to `hicolor`. The desktop file and the AppStream file name it. On X11, nothing reads the desktop file for the title bar: the window gets the icon from Arcana (`setWindowIcon`), and from the file inside the Python package when Arcana is not installed. `src/arcana/ui/images/arcana.svg` is a copy of the file of `packaging/`, and a test compares them. Not a link: the archive that the RPM is built from (`scripts/checks/mageia.sh`) changes the targets of the links, and the icon was missing in the package.

The drawings of the entries are in `src/arcana/ui/images` (ADR 0011). They were drawn for Arcana, and nothing in them comes from elsewhere. The icons of the categories and of the buttons come from the theme.

## Licences

Read in the sources, not only in the RPM tags. Arcana is GPL-2.0-or-later (ADR 0002).

| Dependency | RPM tag | Licence in the sources | Compatible |
|---|---|---|---|
| Python | Modified CNRI Open Source License | PSF-2.0 | yes |
| PySide6 | LGPLv2+ (wrong) | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (metadata of the PyPI package 6.10.0) | yes, thanks to "or later" (ADR 0002) |
| Qt 6 (qtdeclarative6) | LGPLv2 or GPLv3, with exceptions | LGPL-3.0, or GPL-2.0 (Qt documentation, Qt Qml) | yes |
| Kirigami | LGPLv2 | LGPL-2.0-or-later for most files; LGPL-2.1-or-later; LGPL-2.1-only OR LGPL-3.0-only; a few permissive files | yes |
| qqc2-desktop-style | GPLv2 (imprecise) | No file is GPL-2.0-only alone. Most files: LGPL-3.0-only OR GPL-2.0-or-later; the others: LGPL-2.0-or-later, LGPL-2.1-or-later, or a choice that includes LGPL-3.0-only or GPL-3.0-only | yes |

For Kirigami and qqc2-desktop-style, the SPDX headers of the source packages `kirigami-6.22.0-1.mga10` and `qqc2-desktop-style-6.22.0-1.mga10` were read on 2026-12-24.

## Build and checks (Mageia 10 packages, not needed at run time)

The lists used by CI are in `packaging/ci/`. Main ones: rpm-build 4.20.1, rpm-mageia-setup-build 2.84, python3-setuptools 80.9.0, gettext 0.26, desktop-file-utils 0.28, appstream 1.1.1, rpmlint 1.11, python3-pytest 9.0.3.

## Development (PyPI)

Pinned in `requirements-dev.txt` and `requirements-qt.txt`. Versions read on PyPI on 2026-12-24.

| Package | Version | Licence |
|---|---|---|
| ruff | 0.17.8 | MIT |
| mypy | 2.5.0 | MIT |
| pytest | 9.2.0 | MIT |
| pytest-cov | 7.1.0 | MIT |
| PySide6-Essentials | 6.10.0 | see PySide6 above |

PySide6-Essentials is the part of PySide6 that holds the modules we use. It is pinned to the version of Mageia 10. Version 6.10.0 asks for Python older than 3.14: develop with Python 3.13, the version of Mageia 10.

These tools are run, not copied or linked: their licences do not affect the licence of Arcana. The same goes for the gettext command line tools (GPL-3.0-or-later).

## Container image

- `docker.io/library/mageia:10`, digest `sha256:384eb924d1eea66f835e87aaed1463316da5e8c4b58fdf96831060e783b3db0c` (official image, pulled on 2026-12-24). The digest used by CI is in `packaging/ci/image.txt`.
- Mirrors reachable from the CI and from cloud sessions: `mirrors.kernel.org/mageia`, `ftp.fau.de/mirrors/Mageia`.
