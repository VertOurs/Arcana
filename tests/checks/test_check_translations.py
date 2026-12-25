# SPDX-License-Identifier: GPL-2.0-or-later
"""The check runs on a copy of the project, damaged in one way at a time."""

from __future__ import annotations

import shutil
from pathlib import Path

import check_translations
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name in ("po", "src", "packaging", "scripts"):
        shutil.copytree(ROOT / name, tmp_path / name)
    return tmp_path


def replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_accepts_the_repository(project: Path) -> None:
    assert check_translations.find_problems(project) == []


def test_reports_a_text_added_to_the_sources(project: Path) -> None:
    qml = project / "src/arcana/ui/qml/Main.qml"
    replace(qml, "id: root", 'id: root\n    property string extra: qsTr("Brand new", "context")')
    problems = check_translations.find_problems(project)
    assert len(problems) == 1
    assert "out of date: [context] Brand new" in problems[0]


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ('msgstr "Centre de contrôle"', 'msgstr ""', "untranslated: Control Center"),
        ('msgid "Control Center"', '#, fuzzy\nmsgid "Control Center"', "uncertain (fuzzy): Control Center"),
        ('msgid "Nothing found"', 'msgid "Old text"', "differs from arcana.pot: Old text"),
        ('msgstr "Centre de contrôle"', "msgstr Centre", "fr.po"),
    ],
)
def test_reports_a_bad_translation(project: Path, old: str, new: str, expected: str) -> None:
    replace(project / "po/fr.po", old, new)
    problems = check_translations.find_problems(project)
    assert problems
    assert expected in "\n".join(problems)


def test_reports_an_obsolete_text(project: Path) -> None:
    with (project / "po/fr.po").open("a", encoding="utf-8") as file:
        file.write('\n#~ msgid "Old text"\n#~ msgstr "Ancien texte"\n')
    problems = check_translations.find_problems(project)
    assert len(problems) == 1
    assert "obsolete: Old text" in problems[0]


def test_accepts_a_partial_translation_from_volunteers(project: Path) -> None:
    text = (project / "po/arcana.pot").read_text(encoding="utf-8")
    (project / "po/de.po").write_text(text.replace("Language: ", "Language: de"), encoding="utf-8")
    assert check_translations.find_problems(project) == ["de.po: not listed in po/LINGUAS"]
    replace(project / "po/LINGUAS", "eo\n", "de\neo\n")
    assert check_translations.find_problems(project) == []


def test_reports_a_missing_language(project: Path) -> None:
    (project / "po/eo.po").unlink()
    assert check_translations.find_problems(project) == ["po/eo.po: missing file"]
    replace(project / "po/LINGUAS", "eo\n", "")
    assert check_translations.find_problems(project) == ["po/LINGUAS: eo is missing"]
