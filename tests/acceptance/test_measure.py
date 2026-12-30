# SPDX-License-Identifier: GPL-2.0-or-later
"""The measure of the window by the acceptance test, on a small window made of data."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from scripts.acceptance.measure import contrast, luminance, measure_window
else:
    # pytest.ini has the folder "scripts" in its path.
    from acceptance.measure import contrast, luminance, measure_window

LIGHT, DARK, GREY = "#eff0f1", "#202326", "#888888"
Press = Callable[[str], dict[str, Any]]


class FakeWindow:
    """Two categories and their entries, of which only some show at once. It plays the same steps."""

    def __init__(self, background: str = LIGHT, text: str = DARK, room: int = 2) -> None:
        self.background, self.text, self.room = background, text, room
        self.entries = {"Software": ["Install", "Sources"], "Network": ["Wi-Fi", "Firewall", "Proxy"]}
        self.category, self.entry, self.focus = 1, 0, "search"
        self.stuck = False

    def press(self, step: str) -> dict[str, Any]:
        moves = {
            ("search", "Tab"): "categories",
            ("categories", "Right"): "entries",
            ("entries", "Left"): "categories",
        }
        if step == "Escape":
            self.focus = "search"
        elif (self.focus, step) in moves:
            self.focus = moves[self.focus, step]
            self.entry = 0
        elif step in ("Up", "Down") and self.focus == "entries":
            self.entry += 1 if step == "Down" else -1
        elif step == "Down" and not self.stuck:
            self.category += 1
        elif step == "Up" and self.focus == "categories":
            self.focus = "categories" if self.category else "search"
            self.category = max(self.category - 1, 0)
        return self.state()

    def line(self, name: str, selected: bool, shown: bool = True) -> dict[str, Any]:
        texts = [name, f"About {name}"]
        return {
            "texts": texts,
            "selected": selected,
            "drawn": [[self.text, self.background] if shown else [] for _ in texts],
        }

    def state(self) -> dict[str, Any]:
        names = list(self.entries)
        entries = self.entries[names[self.category]]
        first = max(0, self.entry - self.room + 1)
        return {
            "categories": [self.line(name, name == names[self.category]) for name in names],
            "entries": entries,
            "tools": [
                self.line(name, number == self.entry, first <= number < first + self.room)
                for number, name in enumerate(entries)
            ],
        }


def test_the_formulas() -> None:
    assert luminance("#000000") == 0
    assert luminance("#ffffff") == pytest.approx(1)
    assert contrast("#000000", "#ffffff") == contrast("#ffffff", "#000000") == pytest.approx(21)
    # The lightest grey that WCAG accepts on white for a small text.
    assert contrast("#767676", "#ffffff") == pytest.approx(4.54, abs=0.01)


@pytest.mark.parametrize(("background", "text", "dark"), [(LIGHT, DARK, False), (DARK, LIGHT, True)])
def test_a_window_that_can_be_read(background: str, text: str, dark: bool) -> None:
    measure = measure_window(FakeWindow(background, text).press, dark)
    assert measure.problems == []
    # The end of the long list was looked at too.
    assert len(measure.texts) == 2 * (2 + 5)
    assert str(measure).startswith(f"fond {background}, 14 textes, contraste le plus faible 1")


def test_a_window_that_stays_light() -> None:
    measure = measure_window(FakeWindow().press, dark=True)
    assert measure.problems[0] == f"Software : le fond est {LIGHT}"


def test_a_text_that_cannot_be_read() -> None:
    measure = measure_window(FakeWindow(text=GREY).press, dark=False)
    assert f"« About Proxy » : {GREY} sur {LIGHT}" in measure.problems


def test_a_category_that_is_not_chosen() -> None:
    window = FakeWindow()
    window.stuck = True
    assert "Network n'est pas la seule catégorie choisie" in measure_window(window.press, False).problems


def test_an_entry_that_never_shows() -> None:
    assert "Network : 2 entrées vues sur 3" in measure_window(FakeWindow(room=1).press, False).problems
