# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from arcana.core.settings import (
    choose_view,
    chosen_view,
    forget_tools,
    prefer_tool,
    preferred_tools,
    settings_file,
)


def test_the_file_is_in_the_folder_of_the_settings(tmp_path: Path) -> None:
    folder = tmp_path / "settings"
    assert settings_file({"XDG_CONFIG_HOME": str(folder)}) == folder / "arcana" / "settings.json"


@pytest.mark.parametrize("environment", [{}, {"XDG_CONFIG_HOME": ""}, {"XDG_CONFIG_HOME": "relative/folder"}])
def test_without_a_usable_folder_the_file_is_in_the_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, environment: dict[str, str]
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    assert settings_file(environment) == tmp_path / ".config" / "arcana" / "settings.json"


def test_the_tests_never_use_the_real_settings(settings: Path) -> None:
    """tests/conftest.py gives every test a folder of its own."""
    assert settings_file(os.environ) == settings
    assert Path.home() not in settings.parents


def test_keeps_and_forgets_a_choice(settings: Path) -> None:
    assert preferred_tools(settings) == {}
    prefer_tool(settings, "disks", "gparted")
    prefer_tool(settings, "logs", "ksystemlog")
    assert json.loads(settings.read_text(encoding="utf-8")) == {
        "tools": {"disks": "gparted", "logs": "ksystemlog"}
    }
    assert preferred_tools(settings) == {"disks": "gparted", "logs": "ksystemlog"}
    prefer_tool(settings, "disks", "partitionmanager")
    assert preferred_tools(settings) == {"disks": "partitionmanager", "logs": "ksystemlog"}
    prefer_tool(settings, "disks", None)
    # Forgetting twice is not an error.
    prefer_tool(settings, "disks", None)
    assert preferred_tools(settings) == {"logs": "ksystemlog"}
    # Nothing is left next to the file.
    assert [file.name for file in settings.parent.iterdir()] == ["settings.json"]


def test_keeps_what_it_does_not_know(settings: Path) -> None:
    settings.parent.mkdir(parents=True)
    known = {"window": {"width": 900}, "tools": {"logs": "ksystemlog", "later": ["a", "list"]}}
    settings.write_text(json.dumps(known), encoding="utf-8")
    # What is not the name of a command is not a choice.
    assert preferred_tools(settings) == {"logs": "ksystemlog"}
    prefer_tool(settings, "disks", "gparted")
    assert json.loads(settings.read_text(encoding="utf-8")) == {
        "window": {"width": 900},
        "tools": {"logs": "ksystemlog", "later": ["a", "list"], "disks": "gparted"},
    }


def test_forgets_every_tool_and_nothing_else(settings: Path) -> None:
    prefer_tool(settings, "disks", "gparted")
    prefer_tool(settings, "logs", "ksystemlog")
    choose_view(settings, "list")
    forget_tools(settings)
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}, "view": "list"}


def test_reads_the_file_again_before_writing(settings: Path) -> None:
    """Two windows of Arcana can be open: the second one must not forget what the first one wrote."""
    prefer_tool(settings, "disks", "gparted")
    assert preferred_tools(settings) == {"disks": "gparted"}
    # Another Arcana writes.
    settings.write_text('{"tools": {"scanner": "skanpage"}}', encoding="utf-8")
    prefer_tool(settings, "logs", "ksystemlog")
    assert preferred_tools(settings) == {"scanner": "skanpage", "logs": "ksystemlog"}


@pytest.mark.parametrize(
    "content",
    [b"", b"{", b"\xff\xfe", b"[]", b'"tools"', b'{"tools": ["disks"]}', b'{"tools": "gparted"}', b"null"],
)
def test_a_damaged_file_means_no_choice(settings: Path, content: bytes) -> None:
    settings.parent.mkdir(parents=True)
    settings.write_bytes(content)
    assert preferred_tools(settings) == {}
    # The next choice repairs it.
    prefer_tool(settings, "disks", "gparted")
    assert preferred_tools(settings) == {"disks": "gparted"}


def test_keeps_the_view(settings: Path) -> None:
    assert chosen_view(settings) == "icons"
    prefer_tool(settings, "disks", "gparted")
    assert chosen_view(settings) == "icons"
    choose_view(settings, "list")
    assert chosen_view(settings) == "list"
    # The two choices share the file, and neither forgets the other.
    prefer_tool(settings, "logs", "ksystemlog")
    assert json.loads(settings.read_text(encoding="utf-8")) == {
        "tools": {"disks": "gparted", "logs": "ksystemlog"},
        "view": "list",
    }
    choose_view(settings, "icons")
    assert chosen_view(settings) == "icons"
    assert preferred_tools(settings) == {"disks": "gparted", "logs": "ksystemlog"}


@pytest.mark.parametrize(
    "content", [b"", b"{", b"[]", b'{"view": "tree"}', b'{"view": ["list"]}', b'{"view": 1}']
)
def test_an_unknown_view_means_the_default_one(settings: Path, content: bytes) -> None:
    settings.parent.mkdir(parents=True)
    settings.write_bytes(content)
    assert chosen_view(settings) == "icons"
    choose_view(settings, "list")
    assert chosen_view(settings) == "list"


def test_a_file_that_cannot_be_read_means_no_choice(settings: Path) -> None:
    # A folder in the place of the file: reading fails, whoever runs the tests.
    settings.mkdir(parents=True)
    assert preferred_tools(settings) == {}
    with pytest.raises(OSError, match=r"settings\.json"):
        prefer_tool(settings, "disks", "gparted")
    assert [file.name for file in settings.parent.iterdir()] == ["settings.json"]


def test_says_when_the_folder_cannot_be_made(settings: Path) -> None:
    # A file in the place of the folder: nothing can be written below it.
    settings.parent.parent.mkdir()
    settings.parent.write_text("not a folder", encoding="utf-8")
    with pytest.raises(OSError) as caught:
        prefer_tool(settings, "disks", "gparted")
    assert caught.value.strerror in ("File exists", "Not a directory")


def test_a_full_disk_leaves_the_old_file(settings: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    prefer_tool(settings, "disks", "gparted")

    def full(self: Path, text: str, encoding: str) -> int:
        self.touch()
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_text", full)
    with pytest.raises(OSError, match="No space left on device"):
        prefer_tool(settings, "disks", "partitionmanager")
    monkeypatch.undo()
    assert preferred_tools(settings) == {"disks": "gparted"}
    assert [file.name for file in settings.parent.iterdir()] == ["settings.json"]
