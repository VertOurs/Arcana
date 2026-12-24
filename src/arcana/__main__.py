# SPDX-License-Identifier: GPL-2.0-or-later
"""Entry point of the ``arcana`` command."""

from __future__ import annotations

import sys

from arcana.core import i18n, privileges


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
    # Imported here so that no Qt code ever runs as root.
    from arcana.ui import application

    return application.run(sys.argv, translations)


if __name__ == "__main__":
    sys.exit(main())
