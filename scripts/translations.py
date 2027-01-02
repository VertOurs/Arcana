#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Work on the translations with the gettext tools (ADR 0006).

* ``update``: read the texts again, then update po/arcana.pot and every po/*.po file.
* ``pot FILE``: only write the template to FILE.
* ``compile DIR``: write the compiled translations to DIR/<language>/LC_MESSAGES/arcana.mo.
* ``merge DIR``: write the translated desktop file and AppStream file to DIR.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PO = ROOT / "po"
POT = PO / "arcana.pot"
APP_ID = "io.github.vertours.Arcana"
DESKTOP = f"packaging/{APP_ID}.desktop.in"
DESKTOP_KEYS = ("GenericName", "Comment", "Keywords")
METAINFO = f"packaging/{APP_ID}.metainfo.xml.in"
CATALOG = "src/arcana/data/catalog.toml"
# What a translator must know about a field of the catalog.
CATALOG_NOTES = {
    "keywords": ": words that people type to find it, with ; between them.\n"
    "#. Write the usual words of your language, as many as you like. Keep the names of programs.",
    "about_change": ": what to know before another tool is chosen.",
    "advice": ": what to say when its tool opens. Name the buttons as drakxservices does in your language.",
}
STEPS_NOTE = (
    "What to do in the window of {tool} to install a tool. It takes the place of {{steps}} in another text,\n"
    "#. after a colon. Name the button as {tool} does in your language."
)
NOTE_NOTE = "A few words under the name of the tool {tool}, to help to choose it. Keep it short."

TOOL_NOTE = (
    "The name of a tool. Write the name that its own desktop file has in your language, and the\n"
    "#. desktop after it when the English name tells it. The same as in English when there is none."
)

HEADER = r"""# Translations of Arcana.
# SPDX-FileCopyrightText: The Arcana authors
# SPDX-License-Identifier: GPL-2.0-or-later
#
msgid ""
msgstr ""
"Project-Id-Version: arcana\n"
"Report-Msgid-Bugs-To: https://github.com/VertOurs/Arcana/issues\n"
"Language: \n"
"MIME-Version: 1.0\n"
"Content-Type: text/plain; charset=UTF-8\n"
"Content-Transfer-Encoding: 8bit\n"

"""


def languages() -> list[str]:
    """Languages listed in po/LINGUAS."""
    lines = (PO / "LINGUAS").read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def run(*command: str) -> str:
    """Run a gettext tool from the root of the repository and return its output."""
    try:
        result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, encoding="utf-8", check=True)
    except FileNotFoundError:
        sys.exit(f"{command[0]} not found: install the gettext package of your distribution.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"{command[0]} failed (status {error.returncode}).")
    return result.stdout


def sources(directory: str, pattern: str) -> list[str]:
    return sorted(str(path.relative_to(ROOT)) for path in (ROOT / directory).rglob(pattern))


def extract(language: str | None, files: list[str], *options: str) -> str:
    """Extract the texts of files of one kind, without header."""
    selected = [f"--language={language}"] if language else []
    return run(
        "xgettext",
        *selected,
        *options,
        "--from-code=UTF-8",
        "--add-location=file",
        "--add-comments=TRANSLATORS:",
        "--omit-header",
        "--output=-",
        *files,
    )


def extract_catalog() -> str:
    """Extract the texts of the catalog: xgettext does not read TOML."""
    content = tomllib.loads((ROOT / CATALOG).read_text(encoding="utf-8"))
    texts = [
        # In a PO file, texts are written between quotes with the same escapes as in JSON.
        f'#. The {field} of the {kind} "{table["id"]}"{CATALOG_NOTES.get(field, "")}\n'
        f'#: {CATALOG}\nmsgid {json.dumps(table[field], ensure_ascii=False)}\nmsgstr ""\n'
        for kind in ("category", "entry")
        for table in content[kind]
        for field in ("name", "description", "keywords", "about_change", "advice")
        if field in table
    ]
    tools = [*content["installer"], *(tool for entry in content["entry"] for tool in entry["alternative"])]
    # The same tool opens several entries: once is enough.
    texts += [
        f'#. {TOOL_NOTE}\n#: {CATALOG}\nmsgid {json.dumps(name, ensure_ascii=False)}\nmsgstr ""\n'
        for name in dict.fromkeys(tool["tool"] for tool in tools)
    ]
    texts += [
        f"#. {STEPS_NOTE.format(tool=installer['tool'])}\n#: {CATALOG}\n"
        f'msgid {json.dumps(installer["steps"], ensure_ascii=False)}\nmsgstr ""\n'
        for installer in content["installer"]
        if "steps" in installer
    ]
    # msguniq keeps one text when two tools have the same note.
    texts += [
        f"#. {NOTE_NOTE.format(tool=tool['tool'])}\n#: {CATALOG}\n"
        f'msgid {json.dumps(tool["note"], ensure_ascii=False)}\nmsgstr ""\n'
        for tool in tools
        if "note" in tool
    ]
    return "\n".join(texts)


def write_pot(target: Path) -> None:
    """Extract every text to translate."""
    parts = [
        extract("Python", sources("src", "*.py"), "--keyword=pgettext:1c,2"),
        # The syntax of the calls in QML is the one of JavaScript.
        extract("JavaScript", sources("src", "*.qml"), "--keyword=qsTr:1,1t", "--keyword=qsTr:1,2c,2t"),
        extract_catalog(),
        extract("Desktop", [DESKTOP], *(f"--keyword={key}" for key in ("", *DESKTOP_KEYS))),
        extract(None, [METAINFO]),
    ]
    target.write_text(HEADER + "\n".join(parts), encoding="utf-8")
    run("msguniq", "--use-first", "--add-location=file", f"--output-file={target}", str(target))


def update() -> None:
    """Update the template and the translations."""
    write_pot(POT)
    for language in languages():
        po = str(PO / f"{language}.po")
        run("msgmerge", "--quiet", "--update", "--backup=none", "--add-location=file", po, str(POT))


def compile_all(target: Path) -> None:
    """Compile every translation."""
    for language in languages():
        directory = target / language / "LC_MESSAGES"
        directory.mkdir(parents=True, exist_ok=True)
        run("msgfmt", "--check", f"--output-file={directory / 'arcana.mo'}", str(PO / f"{language}.po"))


def merge(target: Path) -> None:
    """Write the desktop file and the AppStream file with their translations."""
    target.mkdir(parents=True, exist_ok=True)
    for kind, template in (("--desktop", DESKTOP), ("--xml", METAINFO)):
        output = target.resolve() / Path(template).name.removesuffix(".in")
        run("msgfmt", kind, f"--template={template}", "-d", str(PO), f"--output-file={output}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("update")
    for name in ("pot", "compile", "merge"):
        commands.add_parser(name).add_argument("target", type=Path)
    options = parser.parse_args()
    match options.command:
        case "update":
            update()
        case "pot":
            write_pot(options.target.resolve())
        case "compile":
            compile_all(options.target.resolve())
        case "merge":
            merge(options.target.resolve())


if __name__ == "__main__":
    main()
