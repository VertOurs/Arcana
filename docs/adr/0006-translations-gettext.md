# ADR 0006: Translations with gettext, `qsTr()` in QML

Status: accepted (VertOurs, 2026-12-28; written by Claude on 2026-12-24). The same day, VertOurs took Esperanto out of version 1: it was the third complete language.

## Context

Arcana is complete in English and French, and reuses later the 81 `.po` files of drakconf for the texts kept word for word (`docs/SPEC.md`). Mageia's translators work with `.po` files. Qt has its own system (`.ts` and `.qm` files, `lupdate`, `lrelease`), which would need conversions both ways. The core has no Qt and must translate too (error messages, and the catalog in M1).

## Decision

- One gettext domain, `arcana`, with the usual files in `po/`: `arcana.pot`, one `.po` file per language, `LINGUAS`.
- Python code uses the `gettext` module of the standard library.
- QML files use the standard `qsTr("text")`, or `qsTr("text", "context")` when one English text needs two translations. A small Qt translator (`src/arcana/ui/translator.py`, about 20 lines of code) looks the texts up in gettext. It was tested with PySide6 6.10.0 and Kirigami 6.22.0, and qmllint accepts the files.
- `scripts/translations.py` runs the gettext tools: `update` after any change of a text, `compile` and `merge` for the package. It also handles the desktop file and the AppStream file.
- `scripts/checks/check_translations.py` fails when the template is out of date, when a file holds an obsolete text, or when French misses a translation. The other languages may be partial: they belong to volunteers.

## Alternatives

- Qt Linguist files: natural for QML, but a second system next to the `.po` files, and nothing for the core.
- KDE's `KLocalizedContext` (`i18n()` in QML): the same `.po` files, but it needs Python bindings of KI18n, one more dependency.

## Consequences

- Plural forms are built in the core with `ngettext`, never with `qsTr("%n ...")`: Qt and gettext write plurals differently.
- In M1, `scripts/translations.py` must also extract the texts of the TOML catalog. xgettext does not read TOML (to verify), so this will be a few lines of Python. This script is not locked.
- The `gettext` command line tools are needed to develop and to build the package, not to run Arcana.
