# SPDX-License-Identifier: GPL-2.0-or-later
"""What the user chose, kept in a small JSON file of their own (ADR 0009, "Another tool").

The file looks like this: ``{"tools": {"disks": "gparted"}}``, the id of an entry and the command of
the tool that the user prefers for it. JSON, because Python writes it without any dependency.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path

# The part of the file that holds the preferred tools.
TOOLS = "tools"


def settings_file(environment: Mapping[str, str]) -> Path:
    """Where the choices of the user are kept, by the XDG Base Directory Specification."""
    folder = environment.get("XDG_CONFIG_HOME", "")
    # The specification asks to ignore a relative path.
    base = Path(folder) if Path(folder).is_absolute() else Path.home() / ".config"
    return base / "arcana" / "settings.json"


def _read(path: Path) -> dict[str, object]:
    """The content of the file. Empty when the file is missing, unreadable or damaged: never an error."""
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return content if isinstance(content, dict) else {}


def _tools(content: Mapping[str, object]) -> dict[str, object]:
    tools = content.get(TOOLS)
    return dict(tools) if isinstance(tools, dict) else {}


def preferred_tools(path: Path) -> dict[str, str]:
    """The command of the tool that the user prefers, for each entry that has a choice."""
    return {entry: tool for entry, tool in _tools(_read(path)).items() if isinstance(tool, str)}


def prefer_tool(path: Path, entry_id: str, command: str | None) -> None:
    """Keep the tool that the user prefers for an entry, or forget it with None.

    Raises OSError when the system refuses to write the file.
    """
    # Read again just before: another Arcana may have written since. What is not known here is kept.
    content = _read(path)
    tools = _tools(content)
    if command is None:
        tools.pop(entry_id, None)
    else:
        tools[entry_id] = command
    content[TOOLS] = tools
    text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    # Written next to the file, then put in its place at once: a reader never sees half a file.
    draft = path.with_name(f".{path.name}.{os.getpid()}")
    try:
        draft.write_text(text, encoding="utf-8")
        draft.replace(path)
    finally:
        # Still there only after a failure.
        if draft.exists():
            draft.unlink()
