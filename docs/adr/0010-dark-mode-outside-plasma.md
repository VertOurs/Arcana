# ADR 0010: Dark mode outside Plasma

Status: accepted (VertOurs, 2026-12-29; written by Claude on 2026-12-29; point 4 changed, the font: VertOurs, 2026-12-30)

## Context

Kirigami takes its colours from the files of KDE (`kdeglobals`, a colour scheme). Plasma writes them. On another desktop there are none, and Kirigami uses the light colours of Breeze: on a dark GNOME, Arcana stayed light. When the mode changed while it was open, only its title bar became dark (seen on GNOME Shell 49.7 in a container, 2026-12-29).

Qt has the answer, `QStyleHints.colorScheme()`, but on GNOME its GTK theme says "light" at the start, whatever the desktop.

## Decision

Outside Plasma (`src/arcana/ui/colors.py`):

1. Qt gets the argument `-platformtheme xdgdesktopportal`: it then asks the desktop portal, which every desktop has, for the mode. An argument and not the variable `QT_QPA_PLATFORMTHEME`: the tools that Arcana opens would inherit the variable. When the user or the desktop has set this variable, as LXQt does, Arcana adds nothing.
2. The application property `KDE_COLOR_SCHEME_PATH` gives Kirigami the file `color-schemes/BreezeDark.colors` when Qt says "dark", `color-schemes/BreezeLight.colors` when Qt says "light", and the palette of Qt is made from the same file, for the title bar and the border. The same at each change, while Arcana is open.
3. The spare icon theme of Qt is then `breeze-dark` or `breeze`. Kirigami takes some icons in Breeze even when the desktop has its own (seen with Adwaita). With `breeze`, those that Breeze draws in one colour are black on a dark window. Until 0.8.1, three icons of the entries were in that case. The entries have their own drawings since 0.9.0 (ADR 0011), but icons of the theme are left: the ones of the categories, of the buttons, of "Nothing found" and of "Install".
4. The colours of `kdeglobals` do not count outside Plasma, neither those of the system (`/etc/xdg/kdeglobals`, from mageia-plasma-config) nor those of the user (`~/.config/kdeglobals`): Plasma writes the second file by itself, at its first start. Until version 0.8.0, Arcana took the second one for a choice of the user, and stayed light on a dark GNOME or Xfce as soon as the account had opened Plasma once (seen by VertOurs in a virtual machine, 2026-12-29).
5. Arcana imposes nothing in three cases: on Plasma; when `QT_QPA_PLATFORMTHEME` is set, by the user or by the desktop; when Qt does not know the mode, because the desktop does not tell it.
6. The font of the start is given back after each change of mode. Without that, on GNOME and on Xfce, the font of the application becomes "monospace" just after the change, and the lines made later have it. The cause is not found: Qt Quick, Kirigami or qqc2-desktop-style (a bare `QApplication` keeps its font).

The files come from the package breeze-common, recommended and not required: without it, Arcana imposes no colour and works. It stays recommended by the package (VertOurs, 2026-12-29).

This is the only place where the code names a desktop, `KDE`. It is not about a tool: the question is who gives the colours to Kirigami.

## Alternatives

- Stay light everywhere outside Plasma: nothing to maintain, nothing to install. But a white window on a dark desktop, under a dark title bar, looks like a defect.
- Write dark colours in the code: against principle 9 of `docs/SPEC.md`, and one more palette to keep readable.
- Ship a copy of the dark scheme: the package would no longer need breeze-common (39 MB, mostly wallpapers), but it is a file to follow at each version of Breeze, and code from outside to declare.
- Start from the colours of GTK: they do not have all the roles that Kirigami needs, and matching GTK and Qt is out of scope (`docs/SPEC.md`).

## Consequences

- breeze-common takes 39 MB on a system without Plasma. A user can remove it.
- `KDE_COLOR_SCHEME_PATH` is what KDE's own colour chooser for one application uses. It is not in the public documentation of KDE Frameworks: a new version may change it. `tests/ui/test_other_desktops.py` would then fail, in light or in dark.
- Kirigami reads the spare icon theme once, at its start, and nothing in PySide6 tells KDE's icon loader to read again (its own way is a D-Bus signal, which would ask for one more package). So an icon in one colour that keeps the colour of its file stays the one of the start after a change of mode. Until 0.8.1, the icons of "Computer startup", "Users" and "System backups" could then hardly be seen (seen in the virtual machine too, 2026-12-30). Since 0.9.0 nothing in the window depends on it: the drawings have a dark disc of their own, and an icon in one colour is a mask, which takes the colour of the text.
- What the tests showed on GNOME and on Xfce, with the mode changed in both directions while Arcana is open (`tests/ui/test_other_desktops.py`, 0.9.0): the icon of "Nothing found" stayed white on a light window, and so did the magnifying glass of the search field. Kirigami makes these two itself: Arcana now turns them into masks too (`maskIcons()` of `Main.qml`). The icon of "Install" can be seen in both modes.
- After a change of mode, `Kirigami.Theme.smallFont` is "monospace" as well, and giving the font of the application back does not repair it. The small texts of Arcana only take its size.
- After a change of mode, a new font chosen in the settings of the desktop shows at the next start of Arcana only.
- Someone who chose other colours in the settings of KDE, and uses GNOME, has the ones of Breeze in Arcana. With `QT_QPA_PLATFORMTHEME`, Arcana leaves everything to Qt.
- Arcana has the blue of Breeze, not the accent colour that the user chose in GNOME.
