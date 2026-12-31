# Contributing

Thank you for your interest. Please open an issue before a large change. What Arcana is, and its known limits: [README.md](README.md). What may come next: [ROADMAP.md](ROADMAP.md).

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

The git hook runs it before each commit, and CI runs it again. The end of its output lists what was skipped and why. It takes one to three minutes without Kirigami, and more than twenty on Mageia 10, where the tests of the window run too.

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

The tools are listed in `src/arcana/data/catalog.toml`. The program does not change, only this file and what goes with it:

1. Check the command and the Mageia package that holds it in the official Mageia 10 repositories, never from memory. The command must be in `/usr/bin`: Arcana never opens a command of the home of the user. On Mageia 10, or in a container of it (`docker run --rm -it mageia:10`):

   ```bash
   dnf repoquery --whatprovides /usr/bin/qdirstat
   dnf repoquery --list qdirstat
   ```
2. Edit the catalog. The fields are explained in [ADR 0009](docs/adr/0009-catalog-schema-and-launch.md). A mistake gives an error with the entry and the field. Think of the ones that Arcana cannot guess:
   - `asks_password`, when the tool asks for a password as soon as it opens: read the rules of polkit in its package (`/usr/share/polkit-1/actions`), and write what you read in `docs/INVENTORY.md`, "Passwords";
   - `note`, a few words that help to choose between two tools, only when "Tool of your desktop", "Tool of Mageia" or "Works on every desktop" says too little;
   - `about_change` on the entry, for what a user must know before another tool is chosen, with `change_is_risky` when the other tool can do harm;
   - `cancel_status`, when the tool gives an error status to someone who only gave up;
   - `advice` and `advice_without` on the entry, when the tool needs something that Mageia leaves off: Arcana says the first one as long as the file of the second one is not there.
3. Write what each desktop opens in `tests/core/test_shipped_catalog.py`, table `OPENS`: one row for each entry, in the order of the catalog, `"*"` for the desktops that are not named, `None` for a desktop where the entry is not shown. In the same file, only when it applies:
   - the table `CHOICES`: on a desktop, the user can choose between two tools of the entry or more;
   - the set of `test_only_these_tools_are_offered_on_every_desktop`: the tool has `elsewhere`;
   - the set of `test_only_these_tools_go_through_emporium`: the tool has `appstream`. Check first that it is not on Flathub;
   - the tests that name the tools with `root_window`, `asks_password`, `cancel_status` or `note`, and the entries with `about_change`.
4. When it is the first tool of an entry on a desktop, look whether a new Mageia already has its package: it is in the list that `dnf install --assumeno task-<desktop>` gives in the container of step 1 (`task-lxqt`, for example).
   - It has it: add the package to the desktop in the table `OF_THE_DESKTOP` of `tests/core/test_new_system.py`.
   - It does not: add the package to the `Recommends` of `packaging/arcana.spec`, with the condition of the desktop, and to `docs/DEPENDENCIES.md`, "The tools". The first tool is the one that a new user of this desktop expects ([ADR 0012](docs/adr/0012-tools-that-come-with-arcana.md)).
5. For a page of System Settings: add the package of its module to `packaging/ci/mageia-packages.txt`, and the title of the page to `PAGES` in `tests/ui/test_real_tools.py`. That test opens the real page.
6. Write the check of step 1, with its date, in `docs/INVENTORY.md`.
7. For a new entry, draw it: `src/arcana/ui/images/entries/<id of the entry>.svg`, 64 x 64, with the SPDX header of the other drawings, readable at 24 pixels, on a dark disc. Your own drawing, never one from another project ([ADR 0011](docs/adr/0011-two-views-and-own-drawings.md)). Meanwhile, a copy of `src/arcana/ui/images/entry.svg` with the name of the entry.
8. For a new entry, change the number of entries in `README.md`.
9. Update the translations, as below. The keywords are translated too: write the words that people type, in each language. The name of a tool is translated by the title of its own window, and keeps the name of its desktop when it has one: "Disques (GNOME)".

`scripts/check.sh` finds what is missing in steps 2, 3, 4, 7 and 9 (for step 2, a mistake, not a field that you forgot; for step 7, a missing file, not a poor drawing), and the tests on Mageia 10 what is missing in step 5. Nothing checks steps 1, 6 and 8.

The class of the window of the tool on Plasma goes in `scripts/acceptance/windows.toml` later, after a run of the acceptance test: its report gives it.

The tests of the catalog never start a real tool: they use fake commands in a temporary folder.

## Add a desktop

Arcana knows a desktop by the value of `XDG_CURRENT_DESKTOP` in its session: no code names it, except Plasma for its colours (`src/arcana/ui/colors.py`).

1. Read this value on the real desktop, and write it with its date in `docs/INVENTORY.md`, "Desktop names". It can be a list, `GNOME-Classic:GNOME` for GNOME Classic: one name that Arcana knows is enough, and there is nothing to add.
2. Add it to `DESKTOPS` in `tests/core/test_shipped_catalog.py`. The tests then name each entry without a tool for this desktop.
3. In the catalog, add the tools of the desktop with `desktops = ["<value>"]`, as in the section above. An entry that it has no tool for is not shown there.
4. In the same test file, add the desktop to the rows of `OPENS` and `CHOICES` where it differs from `"*"`.
5. Add its line to the table of the desktops in `README.md`, with what was really tried.

## Change an icon

| Icon | Where it is |
|---|---|
| The drawing of an entry | `src/arcana/ui/images/entries/<id of the entry>.svg`. The rules are in step 7 above |
| The icon of a category | No file: the field `icon` of the category, in the catalog, names an icon of the theme. Take a name that ends with `-symbolic` and that both Breeze and Adwaita have (`/usr/share/icons`) |
| The icon of Arcana | `packaging/io.github.vertours.Arcana.svg`, and the same file again in `src/arcana/ui/images/arcana.svg`. A test compares them |

Look at the result in light and in dark, as a card and in the list: `.venv/bin/arcana` on Mageia 10. Elsewhere, a browser opens the file, but not the window. The pictures of the README (`docs/screenshots/`) show the old icon until somebody takes them again.

## Fix a small defect

1. Say what is wrong in one sentence, and find its place. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) follows a click from the window to the tool, and names the file of each step. Every decision is in `src/arcana/core/`, one subject in each file.
2. Write the test first, in the file of the same name: `tests/core/test_search.py` for `src/arcana/core/search.py`. For a tool, a word that the search does not find or a password, `tests/core/test_shipped_catalog.py`. For what only the window shows, `tests/ui/test_window.py`, which needs Mageia 10 (`bash scripts/checks/mageia.sh`, with Docker).
3. See it fail, correct, see it pass. One file of tests takes a few seconds:

   ```bash
   .venv/bin/python -m pytest -q tests/core/test_search.py
   ```

4. Say it to the users in `CHANGELOG.md`, section "Unreleased" at the top, under "Fixed".
5. Run `bash scripts/check.sh`, then open the pull request.

A word that the search does not find is the easiest one: add it to the `keywords` of its entry, in the catalog for English and in `po/fr.po` for French, with a line in `test_finds_with_a_sentence`.

## Change a visible text

1. Write it in English, inside `qsTr()` in QML, inside `gettext()` in Python, or in the catalog.
2. Update the translation files:

   ```bash
   python3 scripts/translations.py update
   ```

3. Translate it in `po/fr.po`, which must stay complete. Above a text that looks like an old one, the script writes `#, fuzzy` and proposes the old translation: correct it, then remove `#, fuzzy`.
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

Version numbers follow [Semantic Versioning](https://semver.org/). `scripts/checks/check_versions.py` checks that every file agrees with `src/arcana/__init__.py`. A release is a tag `vX.Y.Z` set by VertOurs on `main`, with the section of `CHANGELOG.md` that goes with it, and a page with the package that the CI built from that commit. Only the last release gets fixes ([SECURITY.md](SECURITY.md#supported-versions)).

## Rules

- A new behaviour or a fixed bug comes with a test.
- What a user can see comes with a line in `CHANGELOG.md`, section "Unreleased": a tool, an icon or a text, not only a defect.
- `src/arcana/core/` never imports Qt.
- Tool settings stay in their own files, not in `pyproject.toml`, and the checks are never weakened.
- No code copied from another project, unless its licence is compatible with GPL-2.0-or-later (GPL-2.0-or-later, LGPL-2.1-or-later, MIT, BSD, CC0) and the pull request says where it comes from.
- No personal data, not even in a screenshot.
- A new source file starts with `SPDX-License-Identifier: GPL-2.0-or-later`.
