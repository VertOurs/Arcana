# Contributing

Thank you for your interest. Arcana is a release candidate: before version 1.0.0, only fixes go in. Please open an issue before a large change. What Arcana is, and its known limits: [README.md](README.md).

## Set up

You need Python 3.13, git and the `gettext` tools.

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

The git hook runs it before each commit, and CI runs it again. The end of its output lists what was skipped and why. It takes about two minutes without Kirigami, and about twelve on Mageia 10, where the tests of the window run too.

With Docker, you can also run the tests on Mageia 10, build the RPM and test it, as CI does:

```bash
bash scripts/checks/mageia.sh
```

The RPM is then in `build/mageia/rpms`.

After a change of `packaging/arcana.spec`, also with Docker, try the update from the version of `main` and the removal of the package:

```bash
bash scripts/rpm-lifecycle.sh update remove
```

## Add or replace a tool

The tools are listed in `src/arcana/data/catalog.toml`. No code to change:

1. Check the command and the Mageia package that holds it in the official Mageia 10 repositories, never from memory. The command must be in `/usr/bin`: Arcana never opens a command of the home of the user.
2. Edit the catalog. The fields are explained in [ADR 0009](docs/adr/0009-catalog-schema-and-launch.md). A mistake gives an error with the entry and the field.
3. Write the check, with its date, in `docs/INVENTORY.md`.
4. Update the translations, as below.

The tests never start a real tool: they use fake commands in a temporary folder.

## Change a visible text

1. Write it in English, inside `qsTr()` in QML, inside `gettext()` in Python, or in the catalog.
2. Update the translation files:

   ```bash
   python3 scripts/translations.py update
   ```

3. Translate it in `po/fr.po`, which must stay complete.
4. Run `bash scripts/dev-setup.sh` to see the result in the window.

To add a language, copy `po/arcana.pot` to `po/<code>.po`, fill in `Language:` in its header, and add the code to `po/LINGUAS`. A partial translation is welcome. Please no machine translation.

## Branches, commits and pull requests

- Every change reaches `main` through a pull request. Name the branch after its type: `feat/`, `fix/`, `docs/`, `ci/`, `chore/`, or `milestone/` for a milestone of `ROADMAP.md`.
- One commit does one thing, with a [Conventional Commits](https://www.conventionalcommits.org/) message in English.
- A pull request becomes one commit on `main` (squash). Its title follows Conventional Commits too, because it becomes the title of that commit.
- Commits are signed: GitHub refuses the others on `main` ([how to sign](https://docs.github.com/en/authentication/managing-commit-signature-verification/signing-commits)).
- Commits use the noreply address that GitHub shows in Settings, Emails. A check refuses any other address, because the history stays public:

  ```bash
  git config user.email "<your noreply address>"
  ```

- The CI job `test` must succeed. It sums up the others.
- Only VertOurs changes the safeguards (`.claude/`, `CLAUDE.md`, `.github/`) and the control files listed in `.claude/locked-paths.txt`: a pull request that touches them stays red on purpose, and VertOurs decides.

## Versions

Version numbers follow [Semantic Versioning](https://semver.org/). `scripts/checks/check_versions.py` checks that every file agrees with `src/arcana/__init__.py`. Nothing is released yet: 0.8.0 is the release candidate. A release will be a tag `vX.Y.Z` set by VertOurs on `main`, with the section of `CHANGELOG.md` that goes with it.

## Rules

- A new behaviour or a fixed bug comes with a test.
- `src/arcana/core/` never imports Qt.
- Tool settings stay in their own files, not in `pyproject.toml`, and the checks are never weakened.
- No code copied from another project, unless its licence is compatible with GPL-2.0-or-later (GPL-2.0-or-later, LGPL-2.1-or-later, MIT, BSD, CC0) and the pull request says where it comes from.
- No personal data, not even in a screenshot.
- Every source file starts with `SPDX-License-Identifier: GPL-2.0-or-later`.
