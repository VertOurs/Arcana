# Contributing

Thank you for your interest. The project is young: please open an issue before a large change.

## Set up

You need Python 3.13 and the `gettext` tools.

```bash
bash scripts/dev-setup.sh
```

This creates `.venv`, installs the development tools in it and turns on the git hook. It is safe to run again.

- On Mageia 10, install the packages listed in `packaging/ci/mageia-packages.txt` first: the script then uses the PySide6 and the Kirigami of the system, and `.venv/bin/arcana` opens the window.
- Elsewhere, PySide6 comes from PyPI, without Kirigami: everything works except the window. On Debian and Ubuntu, `packaging/ci/debian-packages.txt` lists the system libraries it needs.

## Check

```bash
bash scripts/check.sh
```

The git hook runs it before each commit, and CI runs it again. The end of its output lists what was skipped and why.

With Docker, you can also run the tests on Mageia 10, build the RPM and test it, as CI does:

```bash
bash scripts/checks/mageia.sh
```

The RPM is then in `build/mageia/rpms`.

## Change a visible text

1. Write it in English, inside `qsTr()` in QML or `gettext()` in Python.
2. Update the translation files:

   ```bash
   python3 scripts/translations.py update
   ```

3. Translate it in `po/fr.po` and `po/eo.po`: both must stay complete.
4. Run `bash scripts/dev-setup.sh` to see the result in the window.

To add a language, copy `po/arcana.pot` to `po/<code>.po`, fill in `Language:` in its header, and add the code to `po/LINGUAS`. A partial translation is welcome. Please no machine translation.

## Rules

- One commit does one thing, with a [Conventional Commits](https://www.conventionalcommits.org/) message in English.
- A new behaviour or a fixed bug comes with a test.
- `src/arcana/core/` never imports Qt.
- Tool settings stay in their own files, not in `pyproject.toml`, and the checks are never weakened.
- No code copied from another project, unless its licence is compatible with GPL-2.0-or-later (GPL-2.0-or-later, LGPL-2.1-or-later, MIT, BSD, CC0) and the pull request says where it comes from.
- No personal data, not even in a screenshot.
- Every source file starts with `SPDX-License-Identifier: GPL-2.0-or-later`.
