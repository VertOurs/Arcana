# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

from pathlib import Path

import pytest

from arcana.core.catalog import Alternative, Catalog, CatalogError, Category, Entry, Installer, load_catalog

VALID = """
[[category]]
id = "disks"
name = "Disks"
icon = "drive-harddisk"

[[entry]]
id = "partitions"
category = "disks"
name = "Partitions"
description = "Create and resize partitions."
keywords = "hard drive;format"
about_change = "Make a backup first."
change_is_risky = true
advice = "Plug it in."
advice_without = "/dev/disk"

[[entry.alternative]]
tool = "Any Tool"
command = ["any-tool", "--option", "with space"]
package = "any-package"
appstream = "org.any.Tool"

[[entry.alternative]]
tool = "Desk Tool"
command = ["desk-tool"]
needs = ["/usr/lib*/page.so", "/run/service"]
desktops = ["DESK", "OTHER"]
elsewhere = true
asks_password = true
cancel_status = 255
note = "For experts"

[[installer]]
tool = "Store"
command = ["store", "--open", "id:{appstream}"]

[[installer]]
tool = "Package Tool"
command = ["package-tool", "{package}"]
steps = "click Yes"
"""


def load(tmp_path: Path, text: str) -> Catalog:
    path = tmp_path / "test.toml"
    path.write_text(text, encoding="utf-8")
    return load_catalog(path)


def test_reads_every_field(tmp_path: Path) -> None:
    alternatives = (
        Alternative(
            "Any Tool", ("any-tool", "--option", "with space"), "any-package", (), (), "org.any.Tool"
        ),
        Alternative(
            "Desk Tool",
            ("desk-tool",),
            None,
            ("DESK", "OTHER"),
            ("/usr/lib*/page.so", "/run/service"),
            elsewhere=True,
            asks_password=True,
            cancel_status=255,
            note="For experts",
        ),
    )
    entry = Entry(
        "partitions",
        "disks",
        "Partitions",
        "Create and resize partitions.",
        alternatives,
        "hard drive;format",
        about_change="Make a backup first.",
        change_is_risky=True,
        advice="Plug it in.",
        advice_without="/dev/disk",
    )
    installers = (
        Installer("Store", ("store", "--open", "id:{appstream}"), "appstream"),
        Installer("Package Tool", ("package-tool", "{package}"), "package", "click Yes"),
    )
    categories = (Category("disks", "Disks", "drive-harddisk"),)
    assert load(tmp_path, VALID) == Catalog(categories, (entry,), installers)


def test_a_tool_stays_on_its_desktop_unless_the_catalog_says_so(tmp_path: Path) -> None:
    (entry,) = load(tmp_path, VALID.replace("elsewhere = true\n", "")).entries
    assert [tool.elsewhere for tool in entry.alternatives] == [False, False]


def test_a_window_of_root_is_declared(tmp_path: Path) -> None:
    (entry,) = load(tmp_path, VALID.replace("elsewhere = true\n", "root_window = true\n")).entries
    assert [tool.root_window for tool in entry.alternatives] == [False, True]


def test_what_is_left_out_is_not_said(tmp_path: Path) -> None:
    text = VALID
    for line in (
        'about_change = "Make a backup first."',
        "change_is_risky = true",
        'advice = "Plug it in."',
        'advice_without = "/dev/disk"',
        "asks_password = true",
        "cancel_status = 255",
        'note = "For experts"',
    ):
        assert f"{line}\n" in text
        text = text.replace(f"{line}\n", "")
    (entry,) = load(tmp_path, text).entries
    assert (entry.about_change, entry.change_is_risky, entry.advice) == ("", False, "")
    said = [(tool.asks_password, tool.cancel_status, tool.note) for tool in entry.alternatives]
    assert said == [(False, None, "")] * 2


def test_the_installers_are_optional(tmp_path: Path) -> None:
    without = VALID[: VALID.index("[[installer]]")]
    assert load(tmp_path, without).installers == ()


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        # Installers
        ('tool = "Store"\n', "", 'test.toml, installer number 1, field "tool": missing'),
        ('"store", "--open"', '"/usr/bin/store", "--open"', "the first item must be a command name"),
        ('"{package}"', '"--all"', 'installer number 2, field "command": its arguments must hold'),
        ('"{package}"', '"{tool}"', 'its arguments must hold "{package}" or "{appstream}", once'),
        ('"{package}"', '"{package}", "{package}"', "its arguments must hold"),
        # Categories
        ('id = "disks"\n', "", 'test.toml, category number 1, field "id": missing'),
        ('id = "disks"', 'id = "My disks"', 'category "My disks", field "id": only small letters'),
        ('name = "Disks"', "name = 3", 'test.toml, category "disks", field "name": must be a text'),
        (
            'name = "Disks"',
            'name = "Disks"\ncolour = "red"',
            'category "disks", field "colour": unknown field',
        ),
        ("[[category]]", "[category]", 'test.toml, field "category": must be written as [[category]] tables'),
        ("[[category]]", 'title = "x"\n[[category]]', 'test.toml, field "title": unknown field'),
        # Entries
        ('id = "partitions"\n', "", 'test.toml, entry number 1, field "id": missing'),
        ('category = "disks"', 'category = "disk"', 'field "category": there is no category "disk"'),
        ('name = "Partitions"\n', "", 'test.toml, entry "partitions", field "name": missing'),
        ('name = "Partitions"', 'name = ""', 'entry "partitions", field "name": must be a text'),
        ('name = "Partitions"', 'name = " Partitions"', "without spaces around it"),
        ('name = "Partitions"', 'nane = "Partitions"', 'entry "partitions", field "nane": unknown field'),
        ('"hard drive;format"', '["hard drive"]', 'entry "partitions", field "keywords": must be a text'),
        ('"Make a backup first."', '""', 'entry "partitions", field "about_change": must be a text'),
        ('"Make a backup first."', "true", 'entry "partitions", field "about_change": must be a text'),
        (
            "change_is_risky = true",
            "change_is_risky = 1",
            'field "change_is_risky": must be true, or left out',
        ),
        (
            'about_change = "Make a backup first."\n',
            "",
            'entry "partitions", field "change_is_risky": only with the field "about_change"',
        ),
        ('advice = "Plug it in."\n', "", 'field "advice": only with the field "advice_without"'),
        ('advice_without = "/dev/disk"\n', "", 'field "advice": only with the field "advice_without"'),
        ('"/dev/disk"', '"dev/disk"', "a full path, which starts with"),
        # Alternatives
        ('tool = "Desk Tool"\n', "", 'entry "partitions", alternative 2, field "tool": missing'),
        ('["desk-tool"]', '"desk-tool --option"', 'field "command": must be a list of texts, not empty'),
        ('["desk-tool"]', "[]", 'field "command": must be a list of texts, not empty'),
        ('["desk-tool"]', '["desk-tool", 3]', 'field "command": every item must be a text'),
        ('["desk-tool"]', '["desk-tool --option"]', "the first item must be a command name"),
        ('["desk-tool"]', '["/usr/bin/desk-tool"]', "the first item must be a command name"),
        (
            '["/usr/lib*/page.so",',
            '["page.so",',
            'alternative 2, field "needs": every item must be a full path',
        ),
        ('"any-package"', "false", 'alternative 1, field "package": must be a text'),
        ('["DESK", "OTHER"]', '"DESK"', 'alternative 2, field "desktops": must be a list of texts'),
        (
            "elsewhere = true",
            "elsewhere = false",
            'alternative 2, field "elsewhere": must be true, or left out',
        ),
        (
            "elsewhere = true",
            'elsewhere = "yes"',
            'alternative 2, field "elsewhere": must be true, or left out',
        ),
        (
            'appstream = "org.any.Tool"',
            "elsewhere = true",
            'alternative 1, field "elsewhere": only for a tool that has the field "desktops"',
        ),
        (
            "asks_password = true",
            'asks_password = "yes"',
            'alternative 2, field "asks_password": must be true, or left out',
        ),
        # 0 is a normal end, and no program can end with 256. In Python, true is the number 1.
        *(
            (
                "cancel_status = 255",
                f"cancel_status = {value}",
                'alternative 2, field "cancel_status": must be a number from 1 to 255',
            )
            for value in ("0", "256", "true", '"255"')
        ),
        ('"For experts"', '" For experts"', 'alternative 2, field "note": must be a text'),
        ("[[entry.alternative]]", "[[entry.alternatives]]", 'field "alternatives": unknown field'),
        # The settings of the user name a tool by the first word of its command.
        (
            '["desk-tool"]',
            '["any-tool", "--desk"]',
            'entry "partitions", field "alternative": two tools start with the command "any-tool"',
        ),
        # The window shows a tool by its name.
        (
            'tool = "Desk Tool"',
            'tool = "Any Tool"',
            'entry "partitions", field "alternative": two tools have the name "Any Tool"',
        ),
        # File
        ("[[category]]", "[[category]", "test.toml: not a valid TOML file: "),
    ],
)
def test_names_the_place_of_a_mistake(tmp_path: Path, old: str, new: str, expected: str) -> None:
    assert old in VALID
    with pytest.raises(CatalogError) as caught:
        load(tmp_path, VALID.replace(old, new))
    assert expected in str(caught.value)


def test_refuses_two_entries_with_the_same_id(tmp_path: Path) -> None:
    entry = VALID[VALID.index("[[entry]]") :]
    with pytest.raises(CatalogError, match=r'entry "partitions", field "id": already used'):
        load(tmp_path, VALID + entry)


def test_refuses_a_category_without_entry(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match=r'category "empty": no entry uses it'):
        load(tmp_path, VALID + '[[category]]\nid = "empty"\nname = "Empty"\nicon = "folder"\n')


def test_refuses_an_empty_file(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match=r'test.toml, field "category": missing'):
        load(tmp_path, "")


def test_explains_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match=r"absent.toml: cannot be read: "):
        load_catalog(tmp_path / "absent.toml")


def test_explains_a_file_that_is_not_utf_8(tmp_path: Path) -> None:
    path = tmp_path / "test.toml"
    path.write_bytes(b"\xff")
    with pytest.raises(CatalogError, match=r"test.toml: not a valid TOML file: "):
        load_catalog(path)
