# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

from pathlib import Path

import check_versions
import pytest

FILES = {
    "src/arcana/__init__.py": '__version__ = "1.2.3"\n',
    "pyproject.toml": 'dynamic = ["version"]\n',
    "packaging/arcana.spec": "Name: arcana\nVersion:        1.2.3\n",
    "packaging/io.github.vertours.Arcana.metainfo.xml.in": "<component/>\n",
    "CHANGELOG.md": "## [Unreleased]\n",
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name, content in FILES.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(content, encoding="utf-8")
    return tmp_path


def test_accepts_one_version_everywhere(project: Path) -> None:
    assert check_versions.find_problems(project) == []


def test_accepts_a_release(project: Path) -> None:
    (project / "CHANGELOG.md").write_text("## [Unreleased]\n\n## [1.2.3] - 2027-01-01\n\n## [1.2.2]\n")
    metainfo = '<release date="2027-01-01" version="1.2.3"/>\n<release version="1.2.2"/>'
    (project / "packaging/io.github.vertours.Arcana.metainfo.xml.in").write_text(metainfo)
    assert check_versions.find_problems(project) == []


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("packaging/arcana.spec", "Version: 1.2.4\n"),
        ("packaging/arcana.spec", "Name: arcana\n"),
        ("packaging/io.github.vertours.Arcana.metainfo.xml.in", '<release version="1.2.4"/>'),
        ("CHANGELOG.md", "## [Unreleased]\n## [1.2.2]\n"),
        ("pyproject.toml", 'version = "1.2.3"\n'),
        ("src/arcana/__init__.py", "\n"),
    ],
)
def test_reports_a_disagreement(project: Path, name: str, content: str) -> None:
    (project / name).write_text(content, encoding="utf-8")
    problems = check_versions.find_problems(project)
    assert len(problems) == 1
    assert problems[0].startswith(name)


def test_reports_a_missing_file(project: Path) -> None:
    (project / "packaging/arcana.spec").unlink()
    assert check_versions.find_problems(project) == ["packaging/arcana.spec: missing file"]
