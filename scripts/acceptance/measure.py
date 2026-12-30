# SPDX-License-Identifier: GPL-2.0-or-later
"""What the window of Arcana really shows: its background and its texts, measured on its own picture.

Shared by scenarios.py (Plasma) and other_desktops.py (GNOME and Xfce). It looks at the same colours as
tests/ui/test_other_desktops.py, with the step "measure" of tests/ui/window_probe.py. The tests of the
window use the first functions of this file too.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

# The least contrast of a small text with what is behind it (WCAG 2.2, 1.4.3).
READABLE = 4.5
# Under this contrast, no part of an icon stands out.
HIDDEN = 2
# A background with less light than this is dark.
DARK = 0.2


def luminance(color: str) -> float:
    """How bright a colour like "#eff0f1" is, from 0 to 1, by the formula of WCAG 2.2."""
    parts = [int(color[place : place + 2], 16) / 255 for place in (1, 3, 5)]
    red, green, blue = (
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(color: str, behind: str) -> float:
    """The contrast of two colours, from 1 to 21, by the formula of WCAG 2.2."""
    dark, light = sorted((luminance(color), luminance(behind)))
    return (light + 0.05) / (dark + 0.05)


def background_of(state: dict[str, Any]) -> str:
    """The colour behind a category that is not chosen."""
    return next(str(line["drawn"][0][1]) for line in state["categories"] if not line["selected"])


def is_dark(state: dict[str, Any]) -> bool:
    return luminance(background_of(state)) < DARK


def parts_of(state: dict[str, Any]) -> list[dict[str, Any]]:
    """The parts of the window that the user sees, each one with its texts and their colours."""
    if state["dialog"]:
        # The rest of the window is behind a veil.
        zones = [state["dialog"]]
        parts = zones
    else:
        # The icon of Kirigami in a message only says its kind again. Breeze draws it in a pale blue.
        message = state["message_zone"] | {"icon_drawn": []}
        zones = [state["band"], state["brand"], message, state["placeholder_zone"]]
        parts = [*state["categories"], *state["tools"], *(zone for zone in zones if zone.get("texts"))]
    if state["menu"]:
        parts = [*parts, {"texts": [line[0] for line in state["menu"]], "drawn": state["menu_drawn"]}]
    buttons = [button for zone in zones for button in zone.get("buttons_drawn", []) if button]
    return parts + [
        {"texts": [button["name"]], "drawn": [button["text"]], "icon_drawn": [button["icon"]]}
        for button in buttons
    ]


def texts_drawn(state: dict[str, Any]) -> list[tuple[str, tuple[str, str]]]:
    """Every text of a measured window, with its colour and the one behind it."""
    return [
        (text, (colors[0], colors[1]))
        for part in parts_of(state)
        for text, colors in zip(part["texts"], part["drawn"], strict=True)
        # Nothing for what is not whole in the window.
        if colors
    ]


def hidden_icons(state: dict[str, Any]) -> list[tuple[str, str, str]]:
    """The icons that cannot be seen: the first text next to each one, its colour and the one behind it."""
    icons = [
        (part["texts"][0], *icon) for part in parts_of(state) for icon in part.get("icon_drawn", []) if icon
    ]
    return [(name, color, behind) for name, color, behind in icons if contrast(color, behind) < HIDDEN]


@dataclass
class Measure:
    """What was measured in every category of the window."""

    dark: bool
    background: str = ""
    # The text with the least contrast.
    lowest: float = 21
    texts: set[tuple[str, str]] = field(default_factory=set)
    # In French, for the report.
    problems: list[str] = field(default_factory=list)

    def add(self, category: str, number: int, state: dict[str, Any]) -> set[str]:
        """Note what is wrong in the state of the window, once a category is chosen.

        Returns the entries whose every text was seen: the others are further down.
        """
        chosen = [line["selected"] for line in state["categories"]]
        if chosen != [place == number for place in range(len(chosen))]:
            self.problems.append(f"{category} n'est pas la seule catégorie choisie")
        self.background = background_of(state)
        if is_dark(state) is not self.dark:
            self.problems.append(f"{category} : le fond est {self.background}")
        self.look(state)
        return {line["texts"][0] for line in state["tools"] if all(line["drawn"])}

    def look(self, state: dict[str, Any]) -> None:
        """Note the texts and the icons that cannot be seen in what the window shows now."""
        for part in parts_of(state):
            for text, colors in zip(part["texts"], part["drawn"], strict=True):
                if colors:
                    self.texts.add((part["texts"][0], text))
                    self.lowest = min(self.lowest, contrast(*colors))
                    if contrast(*colors) < READABLE:
                        self.problems.append(f"« {text} » : {colors[0]} sur {colors[1]}")
        for name, color, behind in hidden_icons(state):
            self.problems.append(f"icône de « {name} » invisible : {color} sur {behind}")

    def __str__(self) -> str:
        return f"fond {self.background}, {len(self.texts)} textes, contraste le plus faible {self.lowest:.1f}"


def measure_window(press: Callable[[str], dict[str, Any]], dark: bool) -> Measure:
    """Go through every category with the keyboard. ``press`` plays a step of window_probe.py.

    The keys work in both views of the entries, the cards and the list.
    """

    def go_to_categories() -> dict[str, Any]:
        """From the search field, by the first entry."""
        for key in ("Down", "Home"):
            press(key)
        return press("Left")

    measure = Measure(dark)
    # From the search field, emptied, to the first category: "Up" on it goes to the search field.
    press("Escape")
    for _ in go_to_categories()["categories"]:
        press("Up")
    names = [line["texts"][0] for line in go_to_categories()["categories"]]
    for number, name in enumerate(names):
        if number:
            press("Down")
        state = press("measure")
        seen = measure.add(name, number, state)
        others = state["entries"][1:]
        if len(seen) <= len(others):
            # Its end, with the keyboard on the last entry.
            press("Right")
            press("End")
            seen |= measure.add(name, number, press("measure"))
            press("Home")
            press("Left")
        if len(seen) <= len(others):
            measure.problems.append(f"{name} : {len(seen)} entrées vues sur {len(others) + 1}")
    return measure
