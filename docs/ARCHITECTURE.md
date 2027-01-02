# Architecture

Arcana is small on purpose. The reasons behind each choice are in `docs/adr/`.

## Two layers

| Layer | Place | Role |
|---|---|---|
| Core | `src/arcana/core/` | All the logic, in plain Python. Never imports Qt (`tests/test_architecture.py` checks it). 100 % branch coverage. |
| Interface | `src/arcana/ui/` | QML files, and the thin Python layer that connects them to the core. No logic. |

## From the command to the window

1. `arcana` calls `main()` in `src/arcana/__main__.py`.
2. The translations of the user's language are loaded (`core/i18n.py`).
3. `--help`, `-h` and `--version` print their text and stop there, without Qt. Every other option goes to Qt.
4. As root, Arcana prints a message and stops, before any Qt code is loaded (`core/privileges.py`).
5. The catalog is read and checked (`core/catalog.py`). A mistake in it stops Arcana with a message that names the entry and the field.
6. `ui/application.py` chooses the `org.kde.desktop` style unless another one is set, creates the application (a `QApplication`, so that Plasma keeps this style: `docs/DEPENDENCIES.md`, "Traps"), installs the translator and loads `ui/qml/Main.qml`.
7. `ui/colors.py` makes the window light or dark as the desktop is, outside Plasma, and follows a change (ADR 0010). It uses `core/colors.py`, which reads the colour schemes of KDE.
8. If the window cannot be created, Arcana prints a message with the cause given by Qt, and stops with status 1.

## From a click to a tool

1. The window asks `ui/backend.py`, which only passes the questions and the answers between QML and `core/control_center.py`.
2. `core/selection.py` chooses the tool: the one that the user prefers when it is offered (next section), otherwise the one of the current desktop if it is installed, otherwise the first installed one of the entry. Installed means: the command is in the `PATH`, outside the home of the user (`core/commands.py`), and the files that the tool needs exist (field `needs`, for example the module of a page of System Settings). The catalog, `src/arcana/data/catalog.toml`, is the only place that names desktops and tools, with one exception: `ui/colors.py` knows Plasma, which gives its colours to Kirigami itself (ADR 0010). An entry that has no tool for the current desktop is not shown (ADR 0009).
3. Before a tool of Mageia that runs as root, Arcana looks whether the session lets its window open (`core/privileges.py`, field `root_window`, ADR 0009, "Launch").
4. `core/launcher.py` starts it in a session of its own, without a shell. The tool asks for the password itself when it needs one, and goes on when Arcana closes.
5. While a tool is open, a timer looks once per second whether it has ended. An error becomes a message in the window, a closed password window a short notification, and so does a tool that the user left at its first question (field `cancel_status`); the rules are in ADR 0009.

When no tool of the entry is installed, the message has a button "Install" if one of the installers of the catalog can bring it. The installer starts like any other tool. `core/awaited.py` remembers what the user asked for, and the timer looks once per second whether it is there: Arcana then opens it, once, and says so (ADR 0009, "Missing tool"). The window reads its list again when a tool ends and when it becomes active again.

A tool with `asks_password` has a padlock (`ui/qml/Padlock.qml`), on its entry and in the window of the tools. Arcana asks for no password itself (ADR 0012).

## From the window of the tools to another tool

1. `core/selection.py`, `listed()`: the tools of an entry on this desktop. The installed ones can be chosen (`offered()`), the ones that a package of Mageia brings can be installed. The rule is in ADR 0009, "Another tool". `core/control_center.py`, `tasks()`, gives the window every entry that has two or more.
2. `ui/qml/ToolsDialog.qml` is that window: a `TaskDelegate.qml` for each entry, one open at a time, with a `ToolDelegate.qml` for each of its tools. It opens from the general menu, or on an entry with the right button of the mouse, the Menu key and Shift+F10.
3. A round button calls `prefer()` of `ui/backend.py`, then of `core/control_center.py`. `core/settings.py` writes the choice in `settings.json`, in the folder of the settings of the user (`$XDG_CONFIG_HOME/arcana`, or `~/.config/arcana`), and the two windows read their lists again. `forget_choices()` empties them all.
4. The file is read once for each list displayed, and once when an entry opens. Missing or damaged, it means no choice. When it cannot be written, `prefer()` gives the window a message with the reason of the system. The view of the entries, cards or list, is in the same file and follows the same rules (`choose_view()`).
5. The button "Install" of a missing tool is the one of the messages, with one difference: once installed, the tool is chosen and does not open.

## The two views and the drawings

The reasons are in ADR 0011.

1. One `GridView` (`entryList` in `ui/qml/Main.qml`) shows both views: the list is a grid with one column. `EntryDelegate.qml` is a card or a row. What an entry says and does is written once.
2. `ui/images.py` finds the drawing of an entry by its `id` in `ui/images/entries`, and gives `entry.svg` when there is none. `Medallion.qml` puts it on its dark disc, with the ring of stars on a card.
3. `ui/motion.py` tells whether the ring may turn: outside Plasma, Kirigami does not know the setting of the animations.

## From the search field to the list

The window gives the text to `core/control_center.py`, which gives `core/search.py` the translated name, keywords and description of each entry, in this order of importance. The search cuts the text into words and leaves the small ones out ("the", "un", "pas"). A word counts when a word of the entry starts with it. The entries that have the most words are shown, and the ones that have them exactly as typed come first (ADR 0009, "Keywords and search").

## Rules for QML files

- Colours and spacing come from the theme: `Kirigami.Theme`, `Kirigami.Units`. No fixed colour, no fixed size. The fixed colours are in the drawings of Arcana (`ui/images`), and only there.
- A category has a symbolic icon of the theme, named in the catalog. An entry has its own drawing, found by its `id`. The screen reader ignores the drawings.
- An image has a `sourceSize` equal to the size that it is displayed at: sharp at every scale.
- A small text takes the size of `Kirigami.Theme.smallFont`, never the font itself: after a change of mode outside Plasma, that font is "monospace" (ADR 0010).
- Every visible text goes through `qsTr()` (ADR 0006).
- Python objects are given to QML as `required property var`, not as context properties: qmllint can then check the files.
- The categories, the cards and the rows draw their background with `LineBackground.qml`: the normal colour of the text on half of the highlight colour (contrast 4.5 at least, tested). Its border shows what the Enter key opens, and only that.
- A symbolic icon that must follow the colour of the text is a mask (`isMask`, `CategoryDelegate.qml`). Kirigami colours a mask with OpenGL: the software backend of Qt Quick shows the colour of the file. The icons that Kirigami makes itself (search field, "Nothing found") become masks with `maskIcons()` of `Main.qml`.
- A small button with an icon only is a `SymbolicButton.qml`: the style leaves the icons of Adwaita dark on a dark window.
- A screen reader says nothing by itself of what appears in the window. What appears goes through `say()` of `Main.qml`, which waits when another window is in front. It speaks through the search field: Orca drops the second of two announcements in a row that come from a list.
- After each action, the keyboard is on something that shows (`focusEntries()` of `Main.qml`).
- What opens above the window (`GeneralMenu.qml`, and the windows made with `BaseDialog.qml`) gives the keyboard back to where it came from when it closes: the button of the menu, or the entry. `BaseDialog.qml` holds what they share: the size, never larger than the window, the title, the buttons at the foot. `SmallWindow.qml` is a `BaseDialog` that a screen reader reads as one text. `ToolsDialog.qml` is one that it reads line by line.
- `objectName` marks the parts that the window tests look at. `tests/ui/window_probe.py` runs the window, uses it with the keyboard and the mouse, and prints what each entry shows, what is selected and what a screen reader gets, for the band, the message, the general menu and the windows above it too. Its steps `smallest` and `measure` look for what is cut or overlaps, and give the colours really drawn, for the contrast.

## Files

| Path | Content |
|---|---|
| `src/arcana/data/catalog.toml` | The tools: names, commands, packages, desktops (ADR 0009) |
| `src/arcana/ui/images/` | The drawings of Arcana, one for each entry (ADR 0011) |
| `~/.config/arcana/settings.json` | Not in the repository: the tools and the view that the user prefers (ADR 0009, "Another tool") |
| `po/` | Translations |
| `packaging/` | RPM spec file, desktop file, AppStream file, icon of the program |
| `packaging/ci/` | Package lists, container image and mirrors used by CI. A new page of System Settings in the catalog needs its package there |
| `scripts/check.sh` | Every check, in one command |
| `scripts/checks/` | Helpers of `check.sh` and scripts of the CI job `mageia` |
| `scripts/acceptance/` | Acceptance test in a Mageia 10 virtual machine, with a report (its `README.md`) |
| `scripts/dev-setup.sh` | Development environment |
| `scripts/rpm-lifecycle.sh` | With Docker: the update of the RPM from an older version, its removal, and what dnf adds beside one desktop (`docs/DEPENDENCIES.md`) |
| `docs/screenshots/` | The pictures of the README and of the software centers (AppStream file), taken in containers with fake commands |
| `scripts/translations.py` | Update, compile and merge the translations |
| `tests/` | Same layout as `src/arcana/`, plus `tests/checks/` for the helpers and `tests/acceptance/` for the acceptance test, with a fake VBoxManage |
| `LICENSES/` | Licence of the code taken from another project (BSD-3-Clause, Emporium: `scripts/acceptance/` and `tests/acceptance/`) |

## Five levels of tests

| Level | What is real | Where |
|---|---|---|
| Core | Plain Python | `tests/core/`, everywhere |
| Window | The window and its QML, without a screen; the tools are fake commands | `tests/ui/`, with Kirigami |
| Real tools | KWin without a screen, the settings of Plasma, BleachBit, the screen reader Orca | `tests/ui/test_real_tools.py`, `tests/ui/test_screen_reader.py`, CI job `mageia` |
| Other desktops | GNOME Shell and Xfce without a screen, real keys, the settings of GNOME, the light and dark modes | `tests/ui/test_other_desktops.py`, CI job `mageia` |
| Acceptance | A whole Mageia 10 in VirtualBox: every tool, the password window, the keyboard | `scripts/acceptance/`, by hand |

The acceptance test is itself tested, without a virtual machine: `tests/acceptance/` and `tests/ui/test_scenarios.py`.

## Version number

The only source is `__version__` in `src/arcana/__init__.py`. `scripts/checks/check_versions.py` compares the spec file, the AppStream file and the changelog with it.

## Package

The package requires none of the tools of the catalog. It recommends (`Recommends`) the ones that Arcana opens first and that a new Mageia does not have, with a condition for each desktop: ADR 0012, and the list in `docs/DEPENDENCIES.md`, "The tools". `tests/core/test_new_system.py` compares the spec file with the catalog. dnfdragora, which installs the others, and breeze-common, for the dark mode outside Plasma, are recommended too. So is Emporium, which is in no repository of Mageia: dnf passes over its name.

`packaging/arcana.spec` follows the habits of Mageia's Python packages (`%pyproject_*` macros). rpmlint 1.11 gives no error and ten warnings (read again on 2026-12-31 with the RPM 1.0.0; `no-cleaning-of-buildroot` comes twice). The warnings, and why they stay:

| Warning | Reason |
|---|---|
| `no-signature`, `no-packager-tag`, `no-changelogname-tag` | Mageia's build system signs the package and writes the packager and the changelog |
| `no-cleaning-of-buildroot`, `no-%clean-section`, `no-buildroot-tag` | Old rules: current RPM does this itself, as rpmlint says |
| `python-naming-policy-not-applied` | Arcana is an application, not a Python library |
| `invalid-url Source0` | It is the name of a file, not an address: the CI makes this archive from the repository |
| `no-manual-page-for-binary` | `arcana --help` says it all: two options, and the ones of Qt |
