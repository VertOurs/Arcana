# SPDX-License-Identifier: GPL-2.0-or-later
"""Bridge between ``qsTr()`` in QML and the gettext translations."""

from __future__ import annotations

import gettext

from PySide6.QtCore import QObject, QTranslator


class GettextTranslator(QTranslator):
    """A Qt translator that reads its texts from gettext.

    QML files use the standard ``qsTr("text")``, or ``qsTr("text", "context")`` when the same
    English text needs two translations. Plural forms do not go through here: the core builds
    those sentences with ``ngettext``.
    """

    def __init__(self, translations: gettext.NullTranslations, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._translations = translations

    def isEmpty(self) -> bool:
        """Tell Qt that this translator has something to say (an empty one is not installed)."""
        return False

    # Qt needs None, not "", to understand "no translation here": the stubs of PySide6 miss it.
    def translate(  # type: ignore[override]
        self, context: str, sourceText: str, disambiguation: str | None = None, n: int = -1
    ) -> str | None:
        """Return the translation of a text, or None to let Qt look elsewhere."""
        if disambiguation:
            translated = self._translations.pgettext(disambiguation, sourceText)
        else:
            translated = self._translations.gettext(sourceText)
        return translated if translated != sourceText else None
