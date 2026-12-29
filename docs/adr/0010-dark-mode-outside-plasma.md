# ADR 0010: Dark mode outside Plasma

Status: accepted (VertOurs, 2026-12-29; written by Claude on 2026-12-29)

## Context

Kirigami takes its colours from the files of KDE (`kdeglobals`, a colour scheme). Plasma writes them. On another desktop there are none, and Kirigami uses the light colours of Breeze: on a dark GNOME, Arcana stayed light. When the mode changed while it was open, only its title bar became dark (seen on GNOME Shell 49.7 in a container, 2026-12-29).

Qt has the answer, `QStyleHints.colorScheme()`, but on GNOME its GTK theme says "light" at the start, whatever the desktop.

## Decision

Outside Plasma (`src/arcana/ui/colors.py`):

1. Qt gets the argument `-platformtheme xdgdesktopportal`: it then asks the desktop portal, which every desktop has, for the mode. An argument and not the variable `QT_QPA_PLATFORMTHEME`: the tools that Arcana opens would inherit the variable. When the user or the desktop has set this variable, as LXQt does, Arcana adds nothing.
2. When Qt says "dark", the application property `KDE_COLOR_SCHEME_PATH` gives Kirigami the file `color-schemes/BreezeDark.colors`, and the palette of Qt is made from the same file, for the title bar and the border. When Qt says "light", both are taken away. The same at each change, while Arcana is open.
3. The spare icon theme of Qt is then `breeze-dark`. Kirigami takes some icons in Breeze even when the desktop has its own (seen with Adwaita), and three of the catalog are in one colour there: computer startup, users, system backups. With `breeze`, they were black on a dark window.
4. Nothing changes on Plasma, nor for a user who has colours in their own `kdeglobals`: they chose them in the settings of KDE. The file of the system (`/etc/xdg/kdeglobals`, from mageia-plasma-config) does not count: it is there as soon as Plasma is installed next to GNOME.

The file comes from the package breeze-common, recommended and not required: without it, Arcana stays light and works. It stays recommended by the package (VertOurs, 2026-12-29).

This is the only place where the code names a desktop, `KDE`. It is not about a tool: the question is who gives the colours to Kirigami.

## Alternatives

- Stay light everywhere outside Plasma: nothing to maintain, nothing to install. But a white window on a dark desktop, under a dark title bar, looks like a defect.
- Write dark colours in the code: against principle 9 of `docs/SPEC.md`, and one more palette to keep readable.
- Ship a copy of the dark scheme: the package would no longer need breeze-common (39 MB, mostly wallpapers), but it is a file to follow at each version of Breeze, and code from outside to declare.
- Start from the colours of GTK: they do not have all the roles that Kirigami needs, and matching GTK and Qt is out of scope (`docs/SPEC.md`).

## Consequences

- breeze-common takes 39 MB on a system without Plasma. A user can remove it.
- `KDE_COLOR_SCHEME_PATH` is what KDE's own colour chooser for one application uses. It is not in the public documentation of KDE Frameworks: a new version may change it. `tests/ui/test_other_desktops.py` would then fail, in light or in dark.
- Kirigami reads the spare icon theme once, at its start. When the mode changes while Arcana is open, these three icons keep their first colour until the next start, and can hardly be seen meanwhile. Everything else follows. Nothing in PySide6 tells KDE's icon loader to read again; its own way is a D-Bus signal, which would ask for one more package.
- Arcana has the blue of Breeze, not the accent colour that the user chose in GNOME.
