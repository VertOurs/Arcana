# Architecture

Arcana is small on purpose. The reasons behind each choice are in `docs/adr/`.

## Two layers

| Layer | Place | Role |
|---|---|---|
| Core | `src/arcana/core/` | All the logic, in plain Python. Never imports Qt (`tests/test_architecture.py` checks it). 100 % branch coverage. |
| Interface | `src/arcana/ui/` | QML files, and the thin Python layer that connects them to the core. No logic. |

## From the command to the window

1. `arcana` calls `main()` in `src/arcana/__main__.py`.
2. The translations of the user's language are loaded (`core/i18n.py`).
3. As root, Arcana prints a message and stops, before any Qt code is loaded (`core/privileges.py`).
4. `ui/application.py` chooses the `org.kde.desktop` style unless another one is set, creates the application, installs the translator and loads `ui/qml/Main.qml`.
5. If the window cannot be created, Arcana prints a message and stops with status 1.

## Rules for QML files

- Colours, spacing and icons come from the theme: `Kirigami.Theme`, `Kirigami.Units`, icon names. No fixed colour, no image.
- Every visible text goes through `qsTr()` (ADR 0006).
- Python objects are given to QML as `required property var`, not as context properties: qmllint can then check the files.

## Files

| Path | Content |
|---|---|
| `po/` | Translations |
| `packaging/` | RPM spec file, desktop file, AppStream file |
| `packaging/ci/` | Package lists, container image and mirrors used by CI |
| `scripts/check.sh` | Every check, in one command |
| `scripts/checks/` | Helpers of `check.sh` and scripts of the CI job `mageia` |
| `scripts/dev-setup.sh` | Development environment |
| `scripts/translations.py` | Update, compile and merge the translations |
| `tests/` | Same layout as `src/arcana/`, plus `tests/checks/` for the helpers |

## Version number

The only source is `__version__` in `src/arcana/__init__.py`. `scripts/checks/check_versions.py` compares the spec file, the AppStream file and the changelog with it.

## Package

`packaging/arcana.spec` follows the habits of Mageia's Python packages (`%pyproject_*` macros). rpmlint gives no error. Its warnings, and why they stay:

| Warning | Reason |
|---|---|
| `no-signature`, `no-packager-tag`, `no-changelogname-tag` | Mageia's build system signs the package and writes the packager and the changelog |
| `no-cleaning-of-buildroot`, `no-%clean-section`, `no-buildroot-tag` | Old rules: current RPM does this itself, as rpmlint says |
| `python-naming-policy-not-applied` | Arcana is an application, not a Python library |
| `invalid-url Source0` | No published archive yet: CI makes it from the repository |
| `no-manual-page-for-binary` | The command has no option to describe |
