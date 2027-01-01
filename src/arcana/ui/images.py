# SPDX-License-Identifier: GPL-2.0-or-later
"""The drawings of Arcana: SVG files that come with it, made for it (ADR 0011)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl

IMAGES = Path(__file__).parent / "images"
# A link to the file of packaging/, which the desktop shows once Arcana is installed. The Python package
# holds a real copy of it.
PROGRAM = IMAGES / "arcana.svg"


def entry_image(entry_id: str) -> str:
    """The address of the drawing of an entry, by its id: a plain one when it has none yet.

    Chosen here, before QML opens the file: a missing one would leave an empty place and a warning.
    """
    drawing = IMAGES / "entries" / f"{entry_id}.svg"
    return QUrl.fromLocalFile(str(drawing if drawing.is_file() else IMAGES / "entry.svg")).toString()
