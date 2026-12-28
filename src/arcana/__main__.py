# SPDX-License-Identifier: GPL-2.0-or-later
"""Entry point of the ``arcana`` command."""

from __future__ import annotations

import os
import sys

from arcana.core import i18n, privileges
from arcana.core.catalog import CatalogError, load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.selection import current_desktops
from arcana.core.settings import settings_file


def main() -> int:
    """Start the control center and return the exit status."""
    translations = i18n.load_translations()
    if privileges.is_root():
        message = translations.gettext(
            "Arcana does not run as root. Start it as an ordinary user: "
            "the tools it opens ask for the administrator password themselves."
        )
        print(message, file=sys.stderr)
        return 1
    try:
        catalog = load_catalog()
    except CatalogError as error:
        print(translations.gettext("Arcana could not read its list of tools:"), error, file=sys.stderr)
        return 1
    desktops = current_desktops(os.environ)
    control_center = ControlCenter(catalog, translations, desktops, settings_file(os.environ))
    # Imported here so that no Qt code ever runs as root.
    from arcana.ui import application

    return application.run(sys.argv, translations, control_center)


if __name__ == "__main__":
    sys.exit(main())
