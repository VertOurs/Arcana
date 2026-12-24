# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import gettext
from pathlib import Path

from PySide6.QtCore import QCoreApplication

from arcana.core.i18n import load_translations
from arcana.ui.translator import GettextTranslator


class WithContext(gettext.NullTranslations):
    """Translations where the text depends on the context."""

    def pgettext(self, context: str, message: str) -> str:
        return f"{message} ({context})"


def test_translates_known_texts(locale_dir: Path) -> None:
    translator = GettextTranslator(load_translations(locale_dir, ["fr"]))
    assert translator.translate("Main", "Control Center") == "Centre de contrôle"


def test_leaves_unknown_texts_to_qt(locale_dir: Path) -> None:
    translator = GettextTranslator(load_translations(locale_dir, ["fr"]))
    assert translator.translate("Main", "Not a text of Arcana") is None


def test_uses_the_disambiguation_as_context() -> None:
    translator = GettextTranslator(WithContext())
    assert translator.translate("Main", "Open", "menu") == "Open (menu)"


def test_qt_accepts_the_translator(locale_dir: Path) -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    translator = GettextTranslator(load_translations(locale_dir, ["fr"]))
    assert app.installTranslator(translator)
    try:
        assert QCoreApplication.translate("Main", "Control Center") == "Centre de contrôle"
        assert QCoreApplication.translate("Main", "Not a text of Arcana") == "Not a text of Arcana"
    finally:
        app.removeTranslator(translator)
