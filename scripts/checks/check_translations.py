#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that the translations are up to date (ADR 0006).

* po/arcana.pot holds exactly the texts of the sources.
* Every language of po/LINGUAS is valid and holds exactly the texts of po/arcana.pot, with no
  obsolete text.
* The languages of COMPLETE have no missing and no uncertain ("fuzzy") translation. The others are
  the work of volunteers: they may be partial.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

COMPLETE = ("eo", "fr")
EXTRACTOR = Path("scripts/translations.py")
UPDATE = f"run: python3 {EXTRACTOR} update"


def gettext_tool(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, encoding="utf-8", check=False)


def texts(output: str) -> list[str]:
    """Texts to translate in the output of a gettext tool, each with its context if it has one."""
    found: list[str] = []
    context = ""
    reading = False
    for raw in output.splitlines():
        line = raw.removeprefix("#~ ")
        if line.startswith("msgctxt "):
            context = f"[{line.removeprefix('msgctxt ')[1:-1]}] "
            reading = False
        elif line.startswith("msgid "):
            found.append(context + line.removeprefix("msgid ")[1:-1])
            context = ""
            reading = True
        elif reading and line.startswith('"'):
            found[-1] += line[1:-1]
        else:
            reading = False
    # The header is the entry whose text is empty.
    return [text for text in found if text]


def different_texts(first: Path, second: Path) -> list[str]:
    """Texts that are in only one of two files, obsolete ones aside."""
    results = [gettext_tool("msgattrib", "--no-obsolete", str(path)) for path in (first, second)]
    errors = [result.stderr.strip() for result in results if result.returncode != 0]
    return errors or sorted(set(texts(results[0].stdout)) ^ set(texts(results[1].stdout)))


def check_language(po: Path, pot: Path, complete: bool) -> list[str]:
    """Describe the problems of one language, one line each."""
    valid = gettext_tool("msgfmt", "--check", "--output-file=/dev/null", str(po))
    if valid.returncode != 0:
        return [valid.stderr.strip()]
    problems = [f"{po}: differs from {pot.name}: {text} ({UPDATE})" for text in different_texts(po, pot)]
    filters = {"obsolete": "--only-obsolete"}
    if complete:
        filters |= {"untranslated": "--untranslated", "uncertain (fuzzy)": "--only-fuzzy"}
    for label, option in filters.items():
        selected = gettext_tool("msgattrib", option, str(po))
        if selected.returncode != 0:
            problems.append(selected.stderr.strip())
        problems.extend(f"{po}: {label}: {text}" for text in texts(selected.stdout))
    return problems


def find_problems(root: Path) -> list[str]:
    """Describe every problem, one line each."""
    po = root / "po"
    pot = po / "arcana.pot"
    lines = (po / "LINGUAS").read_text(encoding="utf-8").splitlines()
    languages = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    problems = [f"po/LINGUAS: {language} is missing" for language in COMPLETE if language not in languages]
    problems.extend(
        f"{path.name}: not listed in po/LINGUAS" for path in po.glob("*.po") if path.stem not in languages
    )
    with tempfile.TemporaryDirectory() as directory:
        fresh = Path(directory) / "arcana.pot"
        extraction = gettext_tool(sys.executable, str(root / EXTRACTOR), "pot", str(fresh))
        if extraction.returncode != 0:
            return [*problems, extraction.stderr.strip()]
        problems.extend(
            f"po/arcana.pot: out of date: {text} ({UPDATE})" for text in different_texts(fresh, pot)
        )
    for language in languages:
        if (po / f"{language}.po").is_file():
            problems.extend(check_language(po / f"{language}.po", pot, language in COMPLETE))
        else:
            problems.append(f"po/{language}.po: missing file")
    return problems


def main() -> int:
    try:
        problems = find_problems(Path.cwd())
    except FileNotFoundError as error:
        problems = [f"{error.filename} not found (gettext tools are needed)"]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
