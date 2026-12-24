# SPDX-License-Identifier: GPL-2.0-or-later
"""Translations, read with the gettext module of the standard library (ADR 0006)."""

from __future__ import annotations

import gettext
import sys
from collections.abc import Sequence
from pathlib import Path

DOMAIN = "arcana"


def locale_directory() -> Path:
    """Directory of the compiled translations.

    ``/usr/share/locale`` for the RPM, ``.venv/share/locale`` in a development environment.
    """
    return Path(sys.prefix) / "share" / "locale"


def load_translations(
    directory: Path | None = None, languages: Sequence[str] | None = None
) -> gettext.NullTranslations:
    """Load the translations of the user's language, or the English texts when there are none.

    Without ``languages``, gettext reads LANGUAGE, LC_ALL, LC_MESSAGES and LANG.
    """
    return gettext.translation(DOMAIN, directory or locale_directory(), languages, fallback=True)
