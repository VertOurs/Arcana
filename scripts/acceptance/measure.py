# SPDX-License-Identifier: GPL-2.0-or-later
"""What the window of Arcana really shows: its background and its texts, measured on its own picture.

Shared by scenarios.py (Plasma) and other_desktops.py (GNOME and Xfce). It looks at the same colours as
tests/ui/test_other_desktops.py, with the step "measure" of tests/ui/window_probe.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

# The least contrast of a small text with what is behind it (WCAG 2.2, 1.4.3).
READABLE = 4.5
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

        Returns the entries whose every text was seen: the others are further down in the list.
        """
        chosen = [line["selected"] for line in state["categories"]]
        if chosen != [place == number for place in range(len(chosen))]:
            self.problems.append(f"{category} n'est pas la seule catégorie choisie")
        self.background = background_of(state)
        if is_dark(state) is not self.dark:
            self.problems.append(f"{category} : le fond est {self.background}")
        for line in state["categories"] + state["tools"]:
            for text, colors in zip(line["texts"], line["drawn"], strict=True):
                if colors:
                    self.texts.add((line["texts"][0], text))
                    self.lowest = min(self.lowest, contrast(*colors))
                    if contrast(*colors) < READABLE:
                        self.problems.append(f"« {text} » : {colors[0]} sur {colors[1]}")
        return {line["texts"][0] for line in state["tools"] if all(line["drawn"])}

    def __str__(self) -> str:
        return f"fond {self.background}, {len(self.texts)} textes, contraste le plus faible {self.lowest:.1f}"


def measure_window(press: Callable[[str], dict[str, Any]], dark: bool) -> Measure:
    """Go through every category with the keyboard. ``press`` plays a step of window_probe.py."""
    measure = Measure(dark)
    # From the search field, emptied, to the first category: "Up" on it goes to the search field.
    press("Escape")
    for _ in press("Tab")["categories"]:
        press("Up")
    names = [line["texts"][0] for line in press("Tab")["categories"]]
    for number, name in enumerate(names):
        if number:
            press("Down")
        state = press("measure")
        seen = measure.add(name, number, state)
        others = state["entries"][1:]
        if len(seen) <= len(others):
            # A long list: its end, with the keyboard on its last line.
            press("Right")
            for _ in others:
                press("Down")
            seen |= measure.add(name, number, press("measure"))
            press("Left")
        if len(seen) <= len(others):
            measure.problems.append(f"{name} : {len(seen)} entrées vues sur {len(others) + 1}")
    return measure
