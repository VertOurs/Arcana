# SPDX-License-Identifier: GPL-2.0-or-later
"""What a blind user hears: the real screen reader of Mageia, Orca, in a KWin without a screen.

Orca notes each sentence that it says. The voice itself is not tested. Arcana is in French and Orca
in English: no text of one can be mistaken for a text of the other.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from arcana import __version__
from arcana.ui.application import APPLICATION_ID

if TYPE_CHECKING:
    from scripts.acceptance.screen_reader import ScreenReader, turn_on
    from tests.ui.conftest import Arcana, Desktop
else:
    # pytest.ini has the folder "scripts" in its path.
    from acceptance.screen_reader import ScreenReader, turn_on

# Another program, whose window can be in front of the one of Arcana.
OTHER = "org.example.other"
OTHER_WINDOW = f"""
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([])
app.setDesktopFileName("{OTHER}")
label = QLabel("Autre")
label.show()
app.exec()
"""
SOURCES = "Sources de logiciels."
MENU_KEY = "Choisir d’où viennent les logiciels et les mises à jour. Touche Menu\u00a0: autres outils."
BACK = "Revenir au choix par défaut."
SOFTWARE = "Installer et supprimer des logiciels."
SENTENCE = "Trouver, ajouter, mettre à jour et supprimer des applications."
# What the line of a missing tool says, in each view. The message names the package in both.
NOTICE = {"icons": "Pas installé.", "list": "Pas installé (paquet Mageia\u00a0: rpmdrake)"}


class Orca(ScreenReader):
    """The screen reader, and what a test waits for."""

    def __init__(self, desktop: Desktop) -> None:
        self.desktop = desktop
        # How many sentences the test has already dealt with.
        self.known = 0
        turn_on(desktop.environment)
        super().__init__(desktop.environment, desktop.folder / "orca.log")

    def hears(self, *sentences: str) -> list[str]:
        """Wait until each sentence was said, and return everything that was said until then."""

        def all_said() -> list[str] | None:
            said = self.said()[self.known :]
            return said if set(sentences) <= set(said) else None

        try:
            said = self.desktop.wait_until("the screen reader", all_said)
        except AssertionError:
            pytest.fail(f"Orca never said all of {sentences}, but: {self.said()[self.known :]}")
        self.known += len(said)
        return said


def times(said: list[str], text: str) -> int:
    """How many times the screen reader said a text. It makes its own spaces of some of ours."""
    return " ".join(said).replace("\u00a0", " ").count(text.replace("\u00a0", " "))


@pytest.fixture(params=["icons", "list"])
def view(request: pytest.FixtureRequest, desktop: Desktop) -> str:
    """The view of the entries: the test is played in both. To ask for before "arcana"."""
    desktop.environment["ARCANA_TEST_VIEW"] = request.param
    return str(request.param)


@pytest.fixture
def orca(desktop: Desktop, require: Callable[[bool, str], None]) -> Iterator[Orca]:
    require(shutil.which("orca") is not None, "test of the screen reader: orca is not installed")
    orca = Orca(desktop)
    try:
        orca.hears("Screen reader on.")
        yield orca
    finally:
        orca.stop()


@pytest.fixture
def arcana(desktop: Desktop, orca: Orca, start_arcana: Callable[[str], Arcana]) -> Arcana:
    """Arcana in French, once the screen reader is in the search field."""
    arcana = start_arcana("fr")
    said = orca.hears("Rechercher text.")
    # The page that fills the window is not a tab.
    assert "page tab" not in " ".join(said)
    return arcana


def add_sources(desktop: Desktop) -> None:
    """Two tools for "Software sources": the line then has a menu."""
    desktop.add_command("emporium")
    desktop.add_command("drakrpm-editmedia")


def test_says_that_a_tool_is_missing(view: str, arcana: Arcana, orca: Orca) -> None:
    arcana.press("Down")
    # The entry, its description and its notice, each one once.
    said = orca.hears(SOFTWARE, SENTENCE, NOTICE[view])
    assert [times(said, text) for text in (SOFTWARE, SENTENCE, "Pas installé")] == [1, 1, 1]
    arcana.press("Return")
    message = "rpmdrake n’est pas installé. Le paquet Mageia à installer est\u00a0: rpmdrake"
    assert times(orca.hears(message), message) == 1


def test_says_that_a_missing_tool_can_be_installed(
    desktop: Desktop, view: str, arcana: Arcana, orca: Orca
) -> None:
    desktop.add_command("dnfdragora")
    arcana.press("Down")
    orca.hears(SOFTWARE, NOTICE[view])
    arcana.press("Return")
    # The message once, then its button, which has the keyboard.
    said = orca.hears("Installer button.")
    message = "rpmdrake n’est pas installé. Le paquet Mageia à installer est\u00a0: rpmdrake"
    assert times(said, message) == 1
    arcana.press("Escape")
    orca.hears(SOFTWARE)


def test_says_which_view_is_chosen(arcana: Arcana, orca: Orca) -> None:
    arcana.press("Tab")
    orca.hears("Vue en icônes check box checked.")
    arcana.press("Tab")
    orca.hears("Vue en liste check box not checked.")
    arcana.press("Return")
    orca.hears("checked")
    arcana.press("Shift+Tab")
    orca.hears("Vue en icônes check box not checked.")


def test_reads_the_general_menu_and_its_windows(arcana: Arcana, orca: Orca) -> None:
    arcana.press("F10")
    orca.hears("Menu général push button menu.", "Raccourcis clavier.")
    arcana.press("Down")
    orca.hears("Signaler un problème…")
    arcana.press("Down")
    orca.hears("À propos d’Arcana.")
    arcana.press("Return")
    about = (
        f"Arcana {__version__}. Centre de contrôle alternatif pour Mageia. Arcana est un projet non "
        "officiel, qui n’est pas réalisé par Mageia. Auteur\u00a0: VertOurs. Licence\u00a0: GPL-2.0-or-later."
    )
    said = orca.hears("À propos d’Arcana dialog", about)
    # Once, although every text of the window is there too.
    assert times(said, "projet non officiel") == 1
    arcana.press("Tab")
    orca.hears("https://github.com/VertOurs/Arcana button.", "Ouvrir cette page dans le navigateur.")
    arcana.press("Escape")
    orca.hears("Menu général push button menu.")
    arcana.press("F10")
    orca.hears("Raccourcis clavier.")
    arcana.press("Return")
    keys = "Ctrl+F: Rechercher. Entrée, Espace: Ouvrir l’outil."
    before = orca.known
    orca.desktop.wait_until("the keys", lambda: times(orca.said()[before:], keys))
    assert times(orca.said()[before:], keys) == 1


@pytest.mark.parametrize(
    ("status", "sentence"),
    [
        (
            3,
            "drakboot s’est arrêté sur une erreur (code 3). "
            "Pour voir les détails, lancez cette commande dans un terminal\u00a0: drakboot",
        ),
        (126, "drakboot n’a pas été ouvert."),
    ],
)
def test_says_that_a_tool_opens_and_how_it_ends(
    desktop: Desktop, arcana: Arcana, orca: Orca, status: int, sentence: str
) -> None:
    desktop.add_command("drakboot", f"exit {status}")
    arcana.press("type:amorçage")
    arcana.press("Return")
    orca.hears("Ouverture\u00a0: drakboot…", sentence)


def test_says_the_message_that_came_behind_another_window(
    desktop: Desktop, arcana: Arcana, orca: Orca, tmp_path: Path
) -> None:
    over = tmp_path / "over"
    desktop.add_command("drakboot", f"while [ ! -e '{over}' ]; do sleep 0.1; done; exit 3")
    arcana.press("type:amorçage")
    arcana.press("Return")
    orca.hears("Ouverture\u00a0: drakboot…")
    with subprocess.Popen([sys.executable, "-c", OTHER_WINDOW], env=desktop.environment) as other:
        try:
            desktop.wait_until("the other window", lambda: desktop.active() == OTHER)
            over.touch()
            desktop.wait_until("the end of the tool", lambda: arcana.press("look")["message"])
            desktop.focus(APPLICATION_ID)
            said = orca.hears(
                "drakboot s’est arrêté sur une erreur (code 3). "
                "Pour voir les détails, lancez cette commande dans un terminal\u00a0: drakboot"
            )
            # Once, and not before the user came back.
            assert len([text for text in said if text.startswith("drakboot s’est arrêté")]) == 1
        finally:
            other.kill()


def test_says_how_many_results_once(arcana: Arcana, orca: Orca) -> None:
    for letter in "réseau":
        arcana.press(f"type:{letter}")
    count = len(arcana.press("look")["entries"])
    said = orca.hears(f"Résultats\u00a0: {count}")
    # Not one message for each letter.
    assert len([text for text in said if text.startswith("Résultats")]) == 1
    arcana.press("type:xyz")
    said = orca.hears(
        "Aucun résultat", "Le son, l’apparence et l’accessibilité sont dans les réglages de votre bureau."
    )
    assert "Résultats\u00a0: 0" not in said


def test_reads_the_menu_each_time_it_opens(desktop: Desktop, view: str, arcana: Arcana, orca: Orca) -> None:
    add_sources(desktop)
    arcana.press("Escape")
    # The list is read again when it changes: the tools were just installed.
    arcana.press("type:dépôt")
    arcana.press("Down")
    # The line names the key, once.
    assert times(orca.hears(SOURCES, MENU_KEY), "Touche Menu") == 1
    for _ in range(2):
        arcana.press("Shift+F10")
        orca.hears("Emporium checked.")
        arcana.press("Down")
        orca.hears("drakrpm-editmedia not checked.")
        arcana.press("Escape")
        orca.hears(SOURCES)
    # Choose the second tool: the menu then has its last line. No line is a separator.
    arcana.press("Shift+F10")
    orca.hears("Emporium checked.")
    arcana.press("Down")
    arcana.press("Return")
    orca.hears(SOURCES)
    arcana.press("Menu")
    orca.hears("Emporium not checked.")
    arcana.press("Down")
    arcana.press("Down")
    said = orca.hears("drakrpm-editmedia checked.", BACK)
    assert "separator" not in " ".join(said)
