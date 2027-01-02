# SPDX-License-Identifier: GPL-2.0-or-later
"""What the user chose, kept in a small JSON file of their own (ADR 0009, "Another tool").

The file looks like this: ``{"tools": {"disks": "gparted"}, "view": "list"}``: the id of an entry and
the command of the tool that the user prefers for it, then how the window shows the entries. JSON,
because Python writes it without any dependency.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path

# The part of the file that holds the preferred tools.
TOOLS = "tools"
# The part that holds the view of the window, and its values. The first one is the default.
VIEW = "view"
VIEWS = ("icons", "list")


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
    _write(path, content | {TOOLS: tools})


def forget_tools(path: Path) -> None:
    """Forget the preferred tool of every entry. Raises OSError as prefer_tool()."""
    _write(path, _read(path) | {TOOLS: {}})


def chosen_view(path: Path) -> str:
    """The view that the user chose. The default one when the file does not name a known one."""
    view = _read(path).get(VIEW)
    return view if isinstance(view, str) and view in VIEWS else VIEWS[0]


def choose_view(path: Path, view: str) -> None:
    """Keep the view that the user chose. Raises OSError when the system refuses to write the file."""
    _write(path, _read(path) | {VIEW: view})


def _write(path: Path, content: Mapping[str, object]) -> None:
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
