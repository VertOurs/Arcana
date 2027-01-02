# ADR 0011: Two views, and drawings made for Arcana

Status: accepted (the two views, the drawings, the general menu: VertOurs, 2026-12-29; written by Claude on 2026-12-30)

## Context

Until 0.8.1, the entries were lines, with icons of the theme of the system. The look then depended on that theme: three entries had an icon in one colour that disappeared after a change of mode (ADR 0010), some names were missing in some themes, and Arcana itself had the same icon as the settings of Plasma. VertOurs accepted mockups of a new window on 2026-12-29.

## Decision

### Two views

- Cards, the view that a new user sees, or a list. Two buttons in the top band choose. The choice counts at once, and is kept in `settings.json`, field `view` (ADR 0009, "Another tool").
- Only one of the two views exists at a time: the other one would be read by a screen reader, and found by the Tab key.
- Both are one `GridView`: the list is a grid with one column. So the keys, the chosen entry, what opens the window of the tools and what a screen reader says are written once. `EntryDelegate.qml` is a card or a row: only the places of its parts change.
- All the cards of a view have the same height, the one of the tallest: `cacheBuffer` makes every card exist, and the height is computed again when a card or the list changes. Keeping the tallest height ever seen was tried first: it stays too high after the window becomes wider.
- The width of the scroll bar is always kept free beside the cards. Otherwise the same window could have two heights of cards: with the bar the cards are narrower, so higher, so the bar is needed.
- A card only says "Not installed": it is narrow, and the message names the package when the entry is opened. A row names it.

### The drawings

- One file for each entry, `src/arcana/ui/images/entries/<id>.svg`, found by the `id` of the entry. Python chooses the file (`ui/images.py`): an entry without a drawing shows `entry.svg`. `tests/core/test_shipped_catalog.py` asks for a drawing for each entry of the catalog.
- They were drawn for Arcana, under GPL-2.0-or-later. Nothing in them comes from another project, nor from the logo of Mageia. They hold their own colours. In the QML files, the colours still come from the theme.
- Qt reads SVG files with `qtsvg6`, which the package of Arcana asks for. Each file is drawn at the size that it is displayed at: sharp at every scale.
- The categories and the buttons keep the icons of the theme, as masks.
- **The disc is dark in both modes.** One set of drawings to maintain instead of two, and the same contrast everywhere: what is drawn on the disc never depends on the theme. Only the ring of stars around it has two files, because it is on the card itself: `orbit-light.svg` and `orbit-dark.svg`.
- A card has the colours of a button (`Kirigami.Theme.Button`): lighter than the window in Breeze light and in Breeze dark. The colours of a view (`Kirigami.Theme.View`) are darker than the window in Breeze dark.

### What moves

The ring of a card makes one slow turn when the mouse comes on it, or when the keyboard does. Nothing moves by itself, and nothing moves when the animations of the desktop are off:

- on Plasma, Kirigami follows that setting by itself: its durations become almost nothing;
- elsewhere, neither Kirigami 6.22 nor Qt 6.10 reads it. Arcana asks `gsettings` for `org.gnome.desktop.interface enable-animations` once, when it starts (`ui/motion.py`). Without `gsettings`, the ring turns.

### The top band and the column

- The search field stays in the header of the page, above the two columns, with the width of the column. It was tried inside the column during M3a: the Tab key no longer reached the button "Install" of a message.
- The title of the band is the open category, or "Search results". Without enough room it goes away as a whole: it is never cut.
- The name at the foot of the column goes away before it takes the place of a category.
- The general menu has four lines. The first one opens the window that chooses the tools, since 0.10.0 (ADR 0012); 0.9.0 had the three others.

## Alternatives

- Keep the icons of the theme on the cards: no file to maintain, but a different window on each desktop, and the defects above.
- A disc in the colour of the theme: two series of drawings to maintain, and a contrast to check again for each theme.
- Two separate components, a `GridView` and a `ListView`: closer to what each one is for, but the keys, the menu and the texts of the screen reader twice.
- A page of settings for the view: one more page, for a choice that two buttons show where it applies.

## Consequences

- A new entry needs a drawing. `CONTRIBUTING.md` says how to start without one: a copy of `entry.svg`.
- The chosen view is not in the shared catalog: the same Arcana shows cards to one user and a list to another.
- The RPM is larger by the drawings, 35 files and 40 KB.
- In the list, the Left and Right keys do what they do in the grid: Left goes to the categories, Right does nothing.
