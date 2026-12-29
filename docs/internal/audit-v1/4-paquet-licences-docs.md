# Audit V1, review 4 of 4: RPM package, licences, documentation and name

## 1. Header

Status: done

- Axis: RPM package, licences, documentation and name.
- Commit examined: `30f01f7a028f29c21102b61cd3cc8426f63634fd` (`origin/main`).
- Date: 2026-12-29.
- Verdict for version 1: **ready with reservations**. The package itself is sound: it builds, installs, updates, goes back and is removed cleanly, its dependencies are complete, and every command, package and file of the catalog exists in Mageia 10. But the CI of `main` is red since an update of Mageia on 2026-12-29, so the release cannot follow its own plan today (one blocker, small), and the documents are behind the repository in several places.

How to read the evidence: "container" is a new container of the image of `packaging/ci/image.txt`, with the repositories of `packaging/ci/mageia.repo`, on a disposable copy of the repository at the commit examined. A second disposable copy had its version changed to 1.0.0 (`src/arcana/__init__.py`, `packaging/arcana.spec`, `CHANGELOG.md`) to build a second RPM. Nothing was changed in the clone, except this file.

## 2. Table

| ID | Severity | V1 | Area | File:line | Title | Certainty | Effort | Already known |
|---|---|---|---|---|---|---|---|---|
| ARC-PAQ-01 | Medium | blocker | CI, package | `tests/ui/test_window.py:55`, `scripts/checks/mageia-install.sh:51` | The CI of `main` is red: Mageia now installs kguiaddons with qqc2-breeze-style, and the tests refuse it | verified | S | no |
| ARC-PAQ-02 | Medium | before-tag | Package life | `scripts/rpm-lifecycle.sh:109`, `CONTRIBUTING.md:34` | `rpm-lifecycle.sh` fails its step `update` when both versions are the same, which is the case on `main` | verified | S | no |
| ARC-PAQ-03 | Medium | before-tag | Documentation | `ROADMAP.md:6`, `docs/internal/STATE.md:5`, `README.md:60` | The state documents are one merge and one run behind the repository | verified | S | yes |
| ARC-PAQ-04 | Medium | before-tag | Documentation | `docs/adr/0010-dark-mode-outside-plasma.md:18`, `README.md:71`, `CHANGELOG.md:24` | The documents promise a dark mode that the seventh run contradicts | read | S | yes |
| ARC-PAQ-05 | Medium | before-tag | Release plan | `docs/internal/PUBLICATION.md:38`, `:106` | The plan of the pull request of 1.0.0 misses files and pointers | read | M | no |
| ARC-PAQ-06 | Medium | before-tag | Name | `docs/SPEC.md:5` | The French and European trademark registers are still not checked | not verified | S | yes |
| ARC-PAQ-07 | Low | after | Name, package | `pyproject.toml:9` | PyPI already has a project named `arcana`, and the RPM provides `python3dist(arcana)` | verified | M | no |
| ARC-PAQ-08 | Low | before-tag | Licences | `README.md:95`, `tests/acceptance/test_vm_acceptance.py:2` | The reuse of Emporium is declared for two files and carried by four; its source cannot be opened | verified | S | no |
| ARC-PAQ-09 | Low | after | Licences | `scripts/checks/check_spdx.py:23` | The licence check reads only the first word of a header | verified | S | no |
| ARC-PAQ-10 | Low | after | Desktop | `src/arcana/__main__.py:16` | `arcana --version` and `arcana --help` open the window | verified | S | no |
| ARC-PAQ-11 | Low | after | Desktop | `packaging/io.github.vertours.Arcana.desktop.in:9` | On Plasma, Arcana has the icon of System Settings, in the same menu | verified | M | no |
| ARC-PAQ-12 | Low | after | Desktop | `packaging/io.github.vertours.Arcana.desktop.in:2` | On X11 the window class is `arcana`, the desktop file has another name and no `StartupWMClass` | verified (effect: hypothesis) | S | no |
| ARC-PAQ-13 | Low | before-tag | AppStream | `packaging/io.github.vertours.Arcana.metainfo.xml.in:4` | The AppStream file has no release and no picture | verified | S | yes |
| ARC-PAQ-14 | Low | before-tag | Documentation | `CONTRIBUTING.md:7`, `:91` | CONTRIBUTING followed to the letter: one missing package gives a wrong error, and one rule is not true | verified | S | no |
| ARC-PAQ-15 | Low | before-tag | Documentation | `docs/screenshots/arcana-dark.png` | A picture that nothing uses | verified | S | no |
| ARC-PAQ-16 | Low | before-tag | Documentation | `docs/DEPENDENCIES.md:31`, `:59`, `docs/adr/0009-catalog-schema-and-launch.md:74`, `docs/INVENTORY.md:75` | Sentences that are no longer true, and "Early work" on GitHub | verified | S | no |
| ARC-PAQ-17 | Low | after | Package life | `packaging/arcana.spec:11` | Every build of the CI has the same version and release | verified | S | yes |
| ARC-PAQ-18 | Low | after | Personal data | `docs/INVENTORY.md:87`, `docs/data/srpm-maintainers-2026-12-12.tsv` | The logins of Mageia's packagers are in public files | read | S | yes |
| ARC-PAQ-19 | Low | after | Name | `packaging/arcana.spec:12` | The word "Mageia", a trademark of Mageia.Org, is in the summary and the descriptions, and nothing was asked | read | S | no |
| ARC-PAQ-20 | Low | after | Package | `docs/ARCHITECTURE.md:92` | The ten warnings of rpmlint: counted again, their reasons hold | verified | S | yes |
| ARC-PAQ-21 | Low | after | Package life | `README.md:53` | `~/.cache/arcana` and `~/.config/arcana` stay after the removal, as the README says | verified | S | yes |
| ARC-PAQ-22 | Low | after | Catalog | `src/arcana/data/catalog.toml` | Seventeen alternatives name a package that does not hold their command; no effect on a normal installation | verified | S | no |

Twenty-two findings: no Critical, no High, six Medium, sixteen Low. One blocker.

## 3. Findings in detail

### ARC-PAQ-01: the CI of `main` is red since an update of Mageia

- Problem: the job `mageia` of the CI fails on the commit of `main`, and fails again in a new container. Mageia published `qqc2-breeze-style-6.5.5-1.1.mga10` in core/updates; it now requires `kguiaddons`. The fixture `plasma` of `tests/ui/test_window.py:55` stops a test when `ARCANA_REQUIRE_KIRIGAMI` is set and kguiaddons is there: fourteen tests end in error. `scripts/checks/mageia-install.sh:51` (`if rpm -q kguiaddons; then exit 1; fi`) would stop the next step for the same reason.
- Why it matters: the plan of the release takes the RPM of 1.0.0 from a green run of the CI on `main` (`docs/internal/PUBLICATION.md:108` to `:110`). Today no run of `main` can be green, the badge of the README is red, and the commit of `main` has no file `arcana-rpm`. The rules of `main` on GitHub require the job `test`: no pull request can be merged, the fixes of this audit included, unless the owner passes the rule. The program is not at fault: Mageia corrected the missing dependency that `docs/DEPENDENCIES.md:59` describes, and Arcana opens with and without kguiaddons.
- Evidence:
  - GitHub: run 52579920553 (`30f01f7`, push on `main`, 2026-12-29 17:55 UTC): `check` success, `mageia` failure, `test` failure. Its log: `676 passed, 14 errors in 550.54s`, fourteen times `Failed: kguiaddons is installed: it hides the error that the Breeze style gives without it`, and `qqc2-breeze-style x86_64 0:6.5.5-1.1.mga10 mageia-updates`. The run of its pull request, one hour before (52567569880, 16:48 UTC), is green.
  - Container, `bash scripts/checks/mageia.sh` on the copy: `676 passed, 14 errors in 620.58s`, same message, exit status 1, no RPM in `build/mageia/rpms`.
  - `dnf repoquery --requires`: `qqc2-breeze-style-6.5.5-1.mga10` (core/release) asks for `libKF6GuiAddons.so.6()(64bit)` only; `qqc2-breeze-style-6.5.5-1.1.mga10` (core/updates, built on 2026-12-27) asks for `kguiaddons` too.
- Suggested fix: take the kguiaddons guard out of `tests/ui/test_window.py` and of `scripts/checks/mageia-install.sh` (locked: for VertOurs), keep the `QApplication` for the systems that are not updated yet, and bring the texts in line: `docs/DEPENDENCIES.md:59`, `packaging/ci/mageia-packages.txt:21`, `CHANGELOG.md:32`, `scripts/acceptance/README.md:13` and `:39`.

### ARC-PAQ-02: `rpm-lifecycle.sh` fails when the two versions are the same

- Problem: the step `update` installs the RPM of `OLD_REF` (default `origin/main`), then the new one, and requires that the package changed (`scripts/rpm-lifecycle.sh:109`). When both commits have the same version, dnf does nothing and the step fails. That is the case on `main` today, and on any branch that changes `packaging/arcana.spec` without changing the version, which is exactly when `CONTRIBUTING.md:34` to `:38` tells to run it.
- Why it matters: `docs/DEPENDENCIES.md:46` says that the script proves the update "at each run". The owner decided that a session runs it before the tag (`docs/internal/PUBLICATION.md:107`): it works on the pull request of 1.0.0 (0.8.0 to 1.0.0), and fails if it is run after the merge.
- Evidence: container, `bash scripts/rpm-lifecycle.sh update remove plasma gnome xfce` on the copy, with `OLD_REF` set to the commit examined (what `origin/main` is). Its output, shortened to the lines that count:

  ```
  From 0.8.0 (30f01f7a028f29c21102b61cd3cc8426f63634fd) to 0.8.0
  == update (details: build/lifecycle/update.log)
  == dnf install, with the new RPM
  Nothing to do.
  Package "arcana-0.8.0-1.mga10.noarch" is already installed.
  FAILED update
  RESULT remove: no file of the package is left, the choice of the user stays
  RESULT Plasma: installed beside task-plasma-minimal, rpm -V says nothing, the window opens
  RESULT GNOME: installed beside task-gnome-minimal, rpm -V says nothing, the window opens
  RESULT Xfce: installed beside task-xfce-minimal, rpm -V says nothing, the window opens
  ```

  On the copy with version 1.0.0, same command with `update`: `RESULT update: arcana-0.8.0-1.mga10 replaced by arcana-1.0.0-1.mga10, the choice of the user is kept`, `All steps passed.`
- Suggested fix: when the two versions are equal, say so and stop before the build, with the way out (`OLD_REF=<an older commit>`); write the same in `CONTRIBUTING.md` and in the plan of the release ("before the merge").

### ARC-PAQ-03: the state documents are behind the repository

- Problem: the resume block of `ROADMAP.md:6` and `:7`, and `docs/internal/STATE.md` ("Now"), say that the pull request of `chore/acceptance-other-desktops` is open and waits for a merge. It is merged: `origin/main` is that merge (`30f01f7`), and GitHub lists no open pull request. The seventh run (GNOME and Xfce in the virtual machine, section 3 of the audit brief) is written nowhere: `README.md:60` ("not run on a VM yet"), `docs/INVENTORY.md:262`, `scripts/acceptance/README.md:5` and `:189`, `docs/SPEC.md:90`, `ROADMAP.md:82`, `docs/internal/PUBLICATION.md:84` and `:102`.
- Why it matters: this is the trap "Stale resume block" of `CLAUDE.md`. The README tells a visitor less than what was tested, and the next session starts from a wrong state.
- Evidence: `gh api repos/VertOurs/Arcana/pulls?state=open` returns nothing; `git log -1 origin/main` is `fix(acceptance): keep the guest additions alive when the desktop changes (#10)`; the lines above, read on the commit examined.
- Suggested fix: one pull request of documents: the resume block, `STATE.md`, the seventh run in `scripts/acceptance/README.md`, then the table of the desktops of the README and the lines that quote it.

### ARC-PAQ-04: the documents promise a dark mode that the seventh run contradicts

- Problem: `follow_dark_mode()` gives up as soon as the file `kdeglobals` of the user holds colours (`src/arcana/ui/colors.py:82`, `src/arcana/core/colors.py`, `has_colors()`). ADR 0010, point 4 (`:18`), says that such a user "chose them in the settings of KDE". The brief of the audit says that Plasma writes them by itself, and that the dark mode was wrong on GNOME and Xfce in the seventh run. `README.md:71` and `CHANGELOG.md:24` ("the window follows the desktop") say nothing of it.
- Why it matters: a user who opened Plasma once, then GNOME or Xfce in dark, gets a light window, and the public texts say the opposite. Whatever the correction of the code, these three texts must say what the released version does.
- Evidence: the code read at the lines above; the seventh run is reported by the owner and was not reproduced here (it belongs to the code review).
- Suggested fix: after the correction is chosen, rewrite point 4 of ADR 0010, the line "Dark mode outside Plasma" of the README and the line of the changelog, in the same pull request as the correction.

### ARC-PAQ-05: the plan of the pull request of 1.0.0 is incomplete

- Problem: step 7 of `docs/internal/PUBLICATION.md:106` lists the version, the changelog, the README, `SECURITY.md`, `CONTRIBUTING.md` and the internal files. It misses the AppStream file (release and picture), several sentences of the public documents, and what points to `docs/internal/` outside `ROADMAP.md` (resume block) and `CLAUDE.md`, although `:38` says "Nothing else". It says that `scripts/checks/check_versions.py` "tells when one of them disagrees": that script compares three files only (`scripts/checks/check_versions.py:17` to `:21`: the spec file, the AppStream file, the changelog).
- Why it matters: the pull request of 1.0.0 is the last one before a tag, which cannot be taken back. A file forgotten there is published with it.
- Evidence: the lines above; `git grep -n "docs/internal"` outside `docs/internal/` finds `ROADMAP.md:7`, `:68`, `:72`, `CLAUDE.md:8`, `:10`, `:19`, `:58`, `:61`, `:64`, `:84`, `.claude/hooks/guard.py:77`, `.claude/hooks/session_start.py:43`, `.claude/hooks/stop_check.py:9`, `:91`, `:100`.
- Suggested fix: replace the list of step 7 by the one of Annex A of this report, and write "before the merge" in step 8.

### ARC-PAQ-06: the trademark registers are still not checked

- Problem: `docs/SPEC.md:5` says "French and EU trademark registers: to verify" since 2026-12-15. From this session, data.inpi.fr answers 403 (a filter against automated reading), and the EUIPO and TMview give no answer: nothing can be concluded here.
- Why it matters: "Arcana" is a common word, and a name is costly to change after a release: the command, the package, the application id `io.github.vertours.Arcana`, the folder `~/.config/arcana`. Five minutes before the tag cost less than a new name after it. This is not a legal opinion.
- Evidence: `curl https://data.inpi.fr/` gives HTTP 403 ("Attention Required"); `https://www.tmdn.org/tmview/` and `https://euipo.europa.eu/eSearch/` give an empty reply.
- Suggested fix: the owner does the two searches of "Questions for the owner", point 1, and writes their date and result in `docs/SPEC.md`.

### ARC-PAQ-07: PyPI already has a project named `arcana`

- Problem: the name check of `docs/SPEC.md:5` did not look at PyPI. PyPI has `arcana` 0.10.19 ("Abstraction of Repository-Centric ANAlysis", 70 releases, repository `ArcanaFramework/arcana`). The Python distribution of Arcana has the same name (`pyproject.toml:9`), so the RPM provides `python3dist(arcana) = 0.8` and `python3.13dist(arcana) = 0.8`, and installs a module `arcana` in `site-packages`.
- Why it matters: nothing breaks on Mageia 10 today, where no package has that name. But Arcana can never be published on PyPI under its name, `pip install arcana` gives another program, and a package of Mageia that would one day need the PyPI project would be satisfied by this RPM, wrongly.
- Evidence: `https://pypi.org/pypi/arcana/json` (read on 2026-12-29); `rpm -qp --provides arcana-0.8.0-1.mga10.noarch.rpm`. Elsewhere the name is free: no package `arcana` in Mageia 10 core (release and updates), Fedora (`src.fedoraproject.org`, pattern `*arcana*`: 0), Debian (source packages: none), Arch (official: none; AUR: only `infra-arcana`, a game), Flathub (no application named Arcana; `land.arcana.TarotCanvas` has it in its domain).
- Suggested fix: write the fact in `docs/SPEC.md`; for an entry in Mageia, give the distribution another name (for example `arcana-control-center` in `pyproject.toml`, the command and the RPM unchanged).

### ARC-PAQ-08: the reuse of Emporium, as declared and as carried

- Problem: four files carry `GPL-2.0-or-later AND BSD-3-Clause`: `scripts/acceptance/vm-acceptance.sh`, `scripts/acceptance/vm-acceptance-guest.sh`, `tests/acceptance/fake-vboxmanage.sh` and `tests/acceptance/test_vm_acceptance.py`. The documents say two: `README.md:95` ("Two scripts"), `docs/internal/PUBLICATION.md:42` to `:44`, `scripts/acceptance/README.md:234`, and `docs/ARCHITECTURE.md:70` names `scripts/acceptance/` only. The headers give a commit of `https://github.com/VertOurs/Emporium`, which the README calls "not published yet": a reader cannot check the licence at the source, and this session could not either.
- Why it matters: the rule of `CLAUDE.md` asks to check the licence in the source repository and to declare every reuse. The risk is small, because the author is the same, but the declaration must be exact on the day of the release.
- Evidence: the first three lines of the four files; `git ls-files` with the headers compared (104 files with a header, 5 that are not `GPL-2.0-or-later` alone: these four and the AppStream file, `CC0-1.0`).
- Suggested fix: write "four files" where the documents say two, and say in `scripts/acceptance/README.md` that the source will be readable when Emporium is published.

### ARC-PAQ-09: the licence check reads only the first word

- Problem: `scripts/checks/check_spdx.py:23` captures the first word after `SPDX-License-Identifier:`. A header `GPL-2.0-or-later AND GPL-3.0-only` passes like `GPL-2.0-or-later`.
- Why it matters: the safeguard of the licences rests on this check "before every commit", and it would let an incompatible licence in, as long as the line starts well.
- Evidence: the pattern, tried on three lines: it returns `GPL-2.0-or-later` for `... AND BSD-3-Clause`, `... AND GPL-3.0-only` and `... WITH nonsense`.
- Suggested fix: compare the whole expression with a short list of accepted ones (the file is locked: for VertOurs).

### ARC-PAQ-10: `arcana --version` and `arcana --help` open the window

- Problem: `main()` reads no option (`src/arcana/__main__.py:16` to `:36`) and gives every argument to Qt.
- Why it matters: a user, a packager or a bug report template that asks "which version?" gets a window and no answer; a script waits for ever. As root, the same command prints the refusal and ends with status 1.
- Evidence: container, RPM 0.8.0 installed, `QT_QPA_PLATFORM=offscreen timeout 8 arcana --version` as an ordinary user: status 124 (still running at the timeout), nothing printed. The same for `--help`, `-h` and `-v`.
- Suggested fix: answer `--version` and `--help` before anything else, in the core, with a test; the rpmlint line "no option to describe" of `docs/ARCHITECTURE.md:100` then changes.

### ARC-PAQ-11: on Plasma, Arcana has the icon of System Settings

- Problem: the desktop file, the window and the AppStream file use the icon name `preferences-system`. In Breeze, that file is a link to the icon of System Settings, whose desktop file also says `Icon=preferences-system`, with `Categories=Qt;KDE;Settings;`: the same icon, in the same menu as Arcana (`Categories=Qt;Settings;`).
- Why it matters: on the desktop of the first users, two entries side by side look the same, in the menu and in the task bar, and a software center shows a generic icon. The current control center has its own (`Icon=drakconf`, category `System`).
- Evidence: container, `ls -l /usr/share/icons/breeze/apps/48/preferences-system.svg` gives `-> systemsettings.svg`; `systemsettings.desktop` of `systemsettings-6.5.5-3.mga10`; `mageia-drakconf.desktop` of `drakconf-13.45-1.mga10`.
- Suggested fix: a decision of the owner ("Questions for the owner", point 3): an icon of its own installed by the package, or another name of the theme.

### ARC-PAQ-12: on X11, the window class is not the name of the desktop file

- Problem: on X11 the window has `WM_CLASS = "arcana", "arcana"`, and the desktop file is `io.github.vertours.Arcana.desktop`, without `StartupWMClass`. Qt also sets `_KDE_NET_WM_DESKTOP_FILE` and `_GTK_APPLICATION_ID`, the properties made for Plasma and for the GTK desktops.
- Why it matters: the panels that only compare the class with the desktop file (Xfce, MATE, Cinnamon, LXQt, on X11) may not tie the window to its launcher: a second icon beside a pinned one. The effect was not seen on a real panel: hypothesis.
- Evidence: container, Xvfb, `xprop -id <window> WM_CLASS _KDE_NET_WM_DESKTOP_FILE _GTK_APPLICATION_ID`: `"arcana", "arcana"`, `"io.github.vertours.Arcana"`, `"io.github.vertours.Arcana"`.
- Suggested fix: add `StartupWMClass=arcana` to the desktop file, and look at a pinned launcher on Xfce in the virtual machine.

### ARC-PAQ-13: the AppStream file has no release and no picture

- Problem: already written in `docs/internal/STATE.md` ("Notes for later"), and absent from the plan of the release (ARC-PAQ-05).
- Why it matters: a software center shows Arcana without a version and without a picture.
- Evidence: container, `appstreamcli validate --pedantic` on the installed file, with and without the network: "Validation was successful", two remarks, `releases-info-missing` and `cid-contains-uppercase-letter`. `desktop-file-validate` says nothing.
- Suggested fix: in the pull request of 1.0.0, a `<releases>` with version and date (the check of the versions then reads it) and a `<screenshots>` whose address exists (a picture of `docs/screenshots/` at a commit, not at a tag that does not exist yet); run `python3 scripts/translations.py update` if a caption is added.

### ARC-PAQ-14: CONTRIBUTING followed to the letter

- Problem, in four points:
  1. `CONTRIBUTING.md:7` asks for "Python 3.13, git and the `gettext` tools". Without the package `appstream`, `scripts/check.sh` fails at "Translations" with `po/arcana.pot: out of date: Arcana`: the rules that tell gettext how to read an AppStream file come with `appstream` (`/usr/share/gettext/its/metainfo.its`), and the spare rules of gettext do not know `translate="no"`. The line about Debian and Ubuntu (`:16`) presents `packaging/ci/debian-packages.txt` as "the system libraries": it also holds `appstream`, which the check needs.
  2. `CONTRIBUTING.md:91`: "Every source file starts with `SPDX-License-Identifier: GPL-2.0-or-later`". Five files do not (ARC-PAQ-08).
  3. `CONTRIBUTING.md:29` and `:37`: today `scripts/checks/mageia.sh` fails (ARC-PAQ-01) and `scripts/rpm-lifecycle.sh update remove` fails (ARC-PAQ-02).
  4. `CONTRIBUTING.md:54`, "Change a visible text": on Mageia 10 (gettext 0.26), `python3 scripts/translations.py update` rewrites one line of `po/arcana.pot` although no text changed: the committed file was wrapped by another version of gettext. The check of the translations accepts both forms, so nothing fails, but a first change of a text carries a line that has nothing to do with it.
- Why it matters: a first contributor meets an error that names the wrong cause.
- Evidence: Ubuntu 24.04, Python 3.13.18, gettext 0.21: `bash scripts/dev-setup.sh` then `bash scripts/check.sh`: `FAILED Tests (pytest)` (`libEGL.so.1` missing) and `FAILED Translations`; after the packages of `packaging/ci/debian-packages.txt`: `578 passed, 112 skipped`, "All checks passed", in a little more than two minutes, as `CONTRIBUTING.md:24` says. "Add a language" (`:63`), tried with a new `po/eo.po`: the checks pass, the compiled file and the merged desktop file are made. Mageia 10, container: `python3 scripts/translations.py update` on the untouched copy, then `git diff --stat`: `po/arcana.pot | 4 +---` (the keywords of "network-connections", on one line instead of three); `scripts/checks/check_translations.py` passes before and after.
- Suggested fix: name `appstream` and `desktop-file-utils` in "Set up", say "except the files that carry another licence in their header", correct the two commands with ARC-PAQ-01 and ARC-PAQ-02, and write `po/arcana.pot` again with the gettext of Mageia 10.

### ARC-PAQ-15: a picture that nothing uses

- Problem: `docs/screenshots/arcana-dark.png` is in the repository and no file shows it (the README shows `arcana.png`, `gnome.png` and `xfce.png`).
- Why it matters: the trap "Leftovers before publication" of `CLAUDE.md`: a dead file.
- Evidence: `git grep -n "arcana-dark"` outside `docs/internal/` finds nothing.
- Suggested fix: show it in the README, use it as the second picture of the AppStream file, or remove it.

### ARC-PAQ-16: sentences that are no longer true

- Problem and evidence, each line read and compared:
  - `docs/DEPENDENCIES.md:31`: dnf "chooses dnfdragora-qt". In the four installations of this session (bare image, Plasma, GNOME, Xfce), dnf installs `dnfdragora-gtk` and `dnfdragora-qt` together.
  - `docs/DEPENDENCIES.md:59`: the package of qqc2-breeze-style "does not ask for" kguiaddons. It does since `6.5.5-1.1.mga10` (ARC-PAQ-01).
  - `docs/adr/0009-catalog-schema-and-launch.md:74`: the page of Emporium "not run yet", and `docs/INVENTORY.md:75` ("not tried") and `:80` ("to verify in the virtual machine"), while `scripts/acceptance/README.md:18` and `:20` describe these scenarios as played in the virtual machine.
  - GitHub, description of the repository: "... Early work.", beside a README that says "release candidate".
- Why it matters: each one is small; together they tell a reader that the documents are not kept.
- Suggested fix: correct them in the pull request of the documents of ARC-PAQ-03; the description of the repository is for the owner (repository settings).

### ARC-PAQ-17: every build of the CI has the same version and release

- Problem: already known. `Release: %mkrel 1` gives `0.8.0-1.mga10` to the RPM of every commit.
- Why it matters: `dnf install` of a newer build does nothing, without an error. For 1.0.0 there is one build, so it does not block.
- Evidence: container, with 0.8.0 installed: `dnf install ./arcana-0.8.0-1.mga10.noarch.rpm` answers `Package "arcana-0.8.0-1.mga10.noarch" is already installed. Nothing to do.`; `dnf reinstall` of the same file works, and `rpm -V arcana` says nothing after it.
- Suggested fix: nothing before the tag; later, a release number that the CI raises for the builds between two versions.

### ARC-PAQ-18: the logins of Mageia's packagers are in public files

- Problem: the tables of `docs/INVENTORY.md` (lines 87 to 96, 113 to 125, 129 to 143, 147 to 167) and the 46 lines of `docs/data/srpm-maintainers-2026-12-12.tsv` give, for each package, the login of its maintainer at Mageia, or "none". They are not copied here.
- Why it matters: they are public pseudonyms of Mageia's own database, and the owner decided to keep them (`docs/internal/PUBLICATION.md:35`). But the rule of `CLAUDE.md` is "no personal data", the product does not use them, and a table that tells who maintains what, or nothing, in an unofficial project can be read as a judgement.
- Evidence: the files above.
- Suggested fix: a question for the owner (point 5): keep, or leave only the columns of the packages.

### ARC-PAQ-19: the word "Mageia" is used, and nothing was asked

- Problem: `docs/SPEC.md:3` says that the name avoids the word "Mageia". The word is in the summary of the RPM (`packaging/arcana.spec:12`), in `GenericName` and `Comment` of the desktop file, in the summary and the description of the AppStream file, and in the description of `pyproject.toml`. The page of the Mageia licence says: '"Mageia" and associated logos are trademarks of Mageia.Org' (section 4), and gives no rule for the use of the word by others.
- Why it matters: describing what a program is for is the usual use of a name, and every text says "unofficial". But Mageia.Org is an association governed by French law, the project hopes to be adopted by it, and asking costs one message. This is not a legal opinion.
- Evidence: `https://www.mageia.org/en/about/license/`, read on 2026-12-29.
- Suggested fix: nothing in the code. What to ask, and to whom: "Questions for the owner", point 2. Contacting Mageia is a stop point of `CLAUDE.md`.

### ARC-PAQ-20: the ten warnings of rpmlint

- Problem: already known, and still true: no error, ten warnings.
- Why it matters: none blocks. `invalid-url Source0` can go with 1.0.0, when a published archive exists; `no-manual-page-for-binary` is tied to ARC-PAQ-10.
- Evidence: container, `rpmlint --file packaging/ci/rpmlint.conf` on the RPM and the spec file: `python-naming-policy-not-applied`, `no-signature`, `no-packager-tag`, `no-manual-page-for-binary`, `no-cleaning-of-buildroot` (twice), `no-changelogname-tag`, `no-buildroot-tag`, `no-%clean-section`, `invalid-url Source0`. The same list as `docs/ARCHITECTURE.md:92` to `:100`.
- Suggested fix: none before the tag.

### ARC-PAQ-21: two folders of the user stay after the removal

- Problem: already known, and written in `README.md:53`.
- Why it matters: it is the normal behaviour of a package, which never removes the files of a user.
- Evidence: container, step `remove`: "No file of the package is left.", then `/home/tester/.cache/arcana` and `/home/tester/.config/arcana`, and "Packages that came with Arcana and that dnf left: 0" (442 packages removed with it on the bare image).
- Suggested fix: none. The text of the release (`docs/internal/PUBLICATION.md:77`) names only `~/.config/arcana`: add the cache there.

### ARC-PAQ-22: alternatives whose package does not hold the command

- Problem: for seventeen alternatives of 83, the field `package` names a package that does not contain the command: the fourteen pages of System Settings (`/usr/bin/systemsettings` is in `systemsettings`; `package` is the one of the module, as ADR 0009 decides), HardDrake (`drakhardware` is in `drakxtools`, which `harddrake-ui` requires: correct), and the two alternatives of "Old kernels" (`gio` is in `glib2.0-common`, `qterminal` in `qterminal`).
- Why it matters: only if the command itself is missing: the button "Install" would then bring a package that does not help. `task-plasma-minimal` requires `systemsettings`, `task-lxqt` requires `qterminal`, and GTK brings `glib2.0-common`: not on a normal installation.
- Evidence: `dnf repoquery --whatprovides /usr/bin/<command>` for the 51 commands, and `dnf repoquery -l` of the 47 packages, compared with the catalog by a script (table in "Coverage").
- Suggested fix: none for version 1. If it is ever seen: a second package in the field, or `needs` on the command.

## 4. Upstream

What comes from Mageia, KDE or Qt, and not from Arcana:

- Mageia, `qqc2-breeze-style-6.5.5-1.1.mga10`: now requires kguiaddons. It is the right correction of the defect that `docs/DEPENDENCIES.md:59` describes; it only breaks a test that proved its absence (ARC-PAQ-01).
- Mageia, PySide6 packages (`python3-pyside6-*` 6.10.0-2): they do not require what they import (`-network`, `-opengl`, `qtdeclarative6`) and provide no `python3dist(...)` name. The spec file works around both (`packaging/arcana.spec:7` and `:36` to `:41`). Worth a report to Mageia by the owner; their licence tag `LGPLv2+` does not match the sources either (`docs/DEPENDENCIES.md:81`).
- Mageia, dnfdragora 2.99.7: a default installation brings both interfaces, `dnfdragora-gtk` and `dnfdragora-qt`, with GTK 4 on Plasma.
- Mageia, drakfirewall: the polkit defect of `docs/INVENTORY.md:203`, reported by the owner.
- Mageia, wiki: its packaging policy is behind a browser check, so it cannot be read by a script.
- KDE: `KDE_COLOR_SCHEME_PATH` is not a public interface (ADR 0010); Plasma writes colours in `kdeglobals` (ARC-PAQ-04); Breeze gives one picture to `preferences-system` and `systemsettings` (ARC-PAQ-11); SystemdGenie crashed once when its window was closed (sixth run).
- PyPI: the name `arcana` belongs to another project (ARC-PAQ-07).

## 5. Seen outside my scope

- `remove-old-kernels-1.0.6-1.mga10` requires `urpmi`: nothing for Arcana, a fact for the catalog review.
- Outside Plasma, the window of the RPM printed `Call to org.freedesktop.portal.Settings.ReadAll failed` in a container without a session bus: expected there, to look at once in a real session.
- The French file is installed with `%lang(fr)`; whether a system installed without French shows English is written in the README, and belongs to the review of the interface.
- 34 commit messages of `main` end with `Claude-Session:` and `Co-Authored-By:` lines (`docs/internal/PUBLICATION.md:11`): a decision of the owner for the next merges.

## 6. Root causes

1. A fact about the outside world is written once and not looked at again: the missing dependency of qqc2-breeze-style became a test, a script and five sentences, and Mageia changed it (ARC-PAQ-01, ARC-PAQ-16). Rule that would avoid it: "A check that depends on the state of a Mageia package says so in its message, and the CI runs once a week on `main`, so that a change of Mageia is seen within days and not on the day of the release."
2. The documents of the state are written before the event, not after it: the resume block names a pull request as open, the README a run as not made (ARC-PAQ-03, ARC-PAQ-04). Rule: "After each merge and each run in the virtual machine, the first commit of the next session updates the resume block and the table of the README, before any other work." (`CLAUDE.md` asks for it at the end of a task, not after an event that the owner makes.)
3. Numbers written in sentences: "two scripts", "chooses dnfdragora-qt", "Every source file" (ARC-PAQ-08, ARC-PAQ-14, ARC-PAQ-16). Rule: "A sentence that counts files or names what a tool chooses gives the command that proves it, or is checked by a test."
4. A plan written as prose, without a command to check it (ARC-PAQ-05). Rule: "Before a release, `git grep` for the old version, for 'yet', for 'release candidate' and for `docs/internal` must return only lines that the plan names."
5. A name checked where it was easy (ARC-PAQ-06, ARC-PAQ-07). Rule: "A name is checked in the registers and the package indexes listed in `docs/SPEC.md`, each with its date; a register that cannot be reached is a task for the owner, not a 'to verify' that stays."

## 7. Questions for the owner

1. The name in the trademark registers (ARC-PAQ-06), five minutes each, not a legal opinion:
   - INPI: open `https://data.inpi.fr/`, tab "Marques", search `arcana`, then filter the classes 9 and 42, and the marks in force. Note those that cover software.
   - European Union and the other offices: open `https://www.tmdn.org/tmview/`, search `arcana`, territories "France" and "EUIPO", Nice classes 9 and 42, status "Filed" and "Registered". The same search exists at `https://euipo.europa.eu/eSearch/`.
   - What would matter: an identical or very close name, in force, for software of class 9 or 42. Many marks hold the word; only those for software count. If one does, a lawyer decides, not this report.
2. The word "Mageia" (ARC-PAQ-19): do you want to ask Mageia.Org before the tag? What to ask, in one message to the board or the council of the association (contact page of mageia.org), without sending anything from this project: whether an unofficial program may say "for Mageia" in its summary and its menu entry ("Unofficial control center for Mageia", "Alternative control center for Mageia"), with the sentence "not made, supported or endorsed by the Mageia project"; whether they prefer another wording; and that no logo of Mageia is used.
3. The icon (ARC-PAQ-11): an icon of its own, installed by the package in the icon folder of the system, would be the first image of the project. Principle 9 of `docs/SPEC.md` forbids images in the interface; does it also forbid the icon of the application?
4. `--version` and `--help` (ARC-PAQ-10): before the tag, as a correction, or after?
5. The logins of the packagers (ARC-PAQ-18): keep the decision of 2026-12-29, or leave only the packages?
6. The section 0.8.0 of the changelog describes "the whole of Arcana" and was never released. In 1.0.0: keep it under a new section 1.0.0 that lists the corrections, or rename it 1.0.0?
7. After 1.0.0, the hooks and `CLAUDE.md` still send the agent to `docs/internal/STATE.md` and `docs/internal/PROPOSALS.md`, which the pull request of 1.0.0 removes. Where does the state live then: files created again by the next session, or another place?
8. The PyPI name (ARC-PAQ-07): leave it as it is for version 1?

## 8. Coverage

Examined, with what was run:

- The spec file: read line by line; built twice in containers (0.8.0 and 1.0.0) by `scripts/rpm-lifecycle.sh`; `rpm -qpi`, `--requires`, `--recommends`, `--provides`, `--scripts`, `-lv` on the RPM. Requires compared with the imports: Python imports `QtCore`, `QtGui`, `QtQml`, `QtQuickControls2`, `QtWidgets`; QML imports `QtQuick`, `QtQuick.Controls`, `QtQuick.Layouts`, `org.kde.kirigami`. On the bare image, without optional packages, the RPM brings the Wayland and X11 plugins of Qt (`qtbase6-common`), the SVG plugins (`qtsvg6`), the Breeze icons and the portal theme of Qt; the window opens. No scriptlet, no trigger, the French file marked `fr`, `LICENSE` marked as a licence. Nothing missing was found.
- The life of the package, in containers: first installation; the same RPM again ("Nothing to do"); `dnf reinstall`; 0.8.0 to 1.0.0 with `dnf install` ("Upgrading", `rpm -V` silent, the choice of the user read by 1.0.0); back to 0.8.0 with `dnf install` of the older file (dnf answers "Downgrading", `rpm -V` silent, the choice still read, the window opens); removal (no file left). Beside Plasma, GNOME and Xfce alone: the figures of `docs/DEPENDENCIES.md:39` to `:42` are the same today (36, 150 and 163 packages; 57, 342 and 351 MiB).
- Python or PySide6 updated by Mageia: not played, reasoned from the RPM. It requires `python(abi) = 3.13` exactly, `python3-pyside6-core >= 6.10` and `kirigami >= 6.22` without an upper limit (`pyproject.toml:17` says `<7`). An update inside 3.13 or 6.10 changes nothing for dnf. A Python 3.14 or a Mageia 11 would refuse the package or remove it: expected for an RPM "Mageia 10 only", and written nowhere for the user.
- The catalog against Mageia 10 core (release and updates, x86_64), by `dnf repoquery`, for the 83 alternatives, 51 commands and 47 packages:

  | Question | Result |
  |---|---|
  | The command exists in `/usr/bin` | 50 of 51. The exception is `emporium`, expected (not in Mageia, no `package` field) |
  | The package exists | 47 of 47 |
  | Each file of `needs` (outside `/sys`) is in the package | all: the 14 modules of System Settings, the desktop file and the script of remove-old-kernels |
  | The package holds the command | all but 17 alternatives (ARC-PAQ-22) |
  | The versions of `docs/INVENTORY.md` | the same today, for every package looked at |
  | The AppStream names for Emporium | the five exist in the packages of Mageia (`gparted.desktop`, `org.kde.partitionmanager.desktop`, `org.gnome.DiskUtility.desktop`, `system-config-printer.desktop`, `com.linuxmint.timeshift`) |
  | `dnfdragora --install` | exists in dnfdragora 2.99.7 |

  No gap breaks an entry on any desktop.
- The desktop: `desktop-file-validate` and `appstreamcli validate` on the installed files; the desktop files of drakconf and System Settings; the window class on X11; `arcana --version` and `--help`.
- Licences: the header of each of the 143 tracked files; `LICENSE` and `LICENSES/`; the four pictures (viewed: no account, no logo; no text in their metadata, as `docs/internal/PUBLICATION.md:13` says); the headers of `po/arcana.pot` and `po/fr.po` ("The Arcana authors", GPL-2.0-or-later, translator "VertOurs"); the licence tags of the dependencies in the repositories and the licences of the development tools on PyPI: the same as `docs/DEPENDENCIES.md:74` to `:102`. The code of `src/` was read for passages of another style: none; no address, no name of a person, no "copied from" was found by `git grep`.
- The documents: README, CONTRIBUTING, SECURITY, CHANGELOG, ROADMAP, SPEC, ARCHITECTURE, INVENTORY, DEPENDENCIES, the ten ADRs, `scripts/acceptance/README.md`, the internal files. Checked against the code or a command: the counts of the catalog (28, 6), the search words of the changelog, the rules of `main` on GitHub (pull request, squash, signatures, job `test`), the private report of vulnerabilities (enabled), the CI workflow, Dependabot, the image digest, the pinned versions.
- CONTRIBUTING to the letter: on Ubuntu 24.04 (ARC-PAQ-14); "add a language"; and on Mageia 10, in a new container, as an ordinary user, with git and the packages of `packaging/ci/mageia-packages.txt` (without their optional packages): `bash scripts/dev-setup.sh` says "PySide6 and Kirigami: from the system" in 11 seconds; `bash scripts/check.sh` ends with "All checks passed." in 704 seconds, 690 tests passed, shellcheck skipped (it is not in that list); `.venv/bin/arcana` keeps its window open. "About twelve" minutes (`CONTRIBUTING.md:24`) is right. The fourteen tests of ARC-PAQ-01 pass there: the guard only acts in the CI, with `ARCANA_REQUIRE_KIRIGAMI`.

Not examined, and why:

- The packaging policy of Mageia on its wiki: not verified. The page answers with a browser check, and reading it with an automated browser was refused by the safeguards of the session. In its place: the rpmlint of Mageia, its macros, and the tags of comparable packages in the repositories (group `System/Configuration` for drakconf, licence written `GPLv2+`). rpmlint accepts `GPLv2+`, `GPL-2.0-or-later` and `GPLv2+ and CC0` alike.
- INPI, EUIPO, TMview: no answer from this session (ARC-PAQ-06). The US application that `docs/SPEC.md:5` quotes was not looked at again.
- The licence of Emporium at its commit: the repository cannot be opened from here (ARC-PAQ-08).
- An online search of strings of the code: the code search of this session only reaches this repository.
- The menus of the real desktops: no session in a container. Only the files were compared.
- nonfree, tainted and Cauldron: the name `arcana` was looked for in Mageia 10 core only.
- The seventh run and its report: not in the repository.
- Security: nothing to report on this axis.

Counter-review. This axis has no Critical and no High finding to try to refute, so the blocker and the five other Medium findings were taken again one by one, against the logs and the code:

- ARC-PAQ-01 holds: the log of the CI run and the new container give the same fourteen errors, and the requirement is in the package of core/updates, not in a mirror that would be late.
- ARC-PAQ-02 holds: the failure was played, and the same script passes from 0.8.0 to 1.0.0.
- ARC-PAQ-03 holds: GitHub lists no open pull request.
- ARC-PAQ-04 holds as a finding about the documents only; its cause was read, not reproduced.
- ARC-PAQ-05 lost one claim: the first draft said that nobody installs the published RPM before the release. The CI installs that same build alone in a new container (`scripts/checks/mageia.sh`, second step), so the claim and its extra step were removed. The rest holds.
- ARC-PAQ-06 holds as an open question, not as a proven conflict.

One claim removed, no finding removed. Two counts of the first draft were also corrected after a second count (47 packages, 17 alternatives in ARC-PAQ-22).

## 9. Keep

- The package proves itself: `mageia-install.sh` installs the RPM alone on a bare system, and `rpm-lifecycle.sh` measures what dnf adds beside each desktop. Every figure of `docs/DEPENDENCIES.md` was found again today.
- `docs/DEPENDENCIES.md`, "Traps": each trap has its date, its version and its reason, which is why the change of Mageia was understood in minutes.
- The catalog names only things that exist: 83 alternatives, no dead command, no dead package.
- One source for the version, and a check that compares the copies.
- The licence choices are written with their reasons (ADR 0002), the reuse carries its source and its commit, and the AppStream file has the permissive licence that AppStream asks for.

## 10. Start here

The five corrections to do first for version 1, in order:

1. ARC-PAQ-01: make the CI of `main` green again (the kguiaddons guard). Nothing can be released before it.
2. ARC-PAQ-06: the two searches in the trademark registers, by the owner, before any tag.
3. ARC-PAQ-03 and ARC-PAQ-04: the state documents, the seventh run and the dark mode in the README, ADR 0010 and the changelog.
4. ARC-PAQ-05: the list of the pull request of 1.0.0 (Annex A) in the place of the one of the plan, with the AppStream release and picture (ARC-PAQ-13).
5. ARC-PAQ-02: `rpm-lifecycle.sh` and `CONTRIBUTING.md`, so that the run before the tag cannot fail for a wrong reason.

## Annex A. The pull request of 1.0.0, file by file

For the owner, in the place of the list of `docs/internal/PUBLICATION.md:106`. "P" marks a protected or locked file: only VertOurs changes it.

Before it, in their own pull requests: ARC-PAQ-01 (the CI green again), ARC-PAQ-03 and ARC-PAQ-16 (the documents), the corrections chosen from the audit.

| File | What changes |
|---|---|
| `src/arcana/__init__.py:5` | `__version__ = "1.0.0"` |
| `packaging/arcana.spec:10` | `Version: 1.0.0`. Optional: `Source0` as the address of the archive of the tag; GitHub then names the folder `Arcana-1.0.0`, so `%autosetup -n Arcana-%{version}`, and the CI must build the same way |
| `CHANGELOG.md` | A section `[1.0.0]` with the date of the tag; line 11 ("The release candidate of version 1. Nothing was released before it") by question 6 |
| `packaging/io.github.vertours.Arcana.metainfo.xml.in` | `<releases>` with 1.0.0 and the same date; `<screenshots>` (ARC-PAQ-13); then `po/arcana.pot` and `po/fr.po` if a text is added |
| `README.md:22` | The status |
| `README.md:33` to `:41` | "Install it": the page of the releases, without "a GitHub account is needed" |
| `README.md:59` to `:61` | The table of the desktops, with the seventh run |
| `README.md:69`, `:71` | Emporium "not published yet" if it changed; the dark mode (ARC-PAQ-04) |
| `README.md:95` | "Two scripts" (ARC-PAQ-08) |
| `SECURITY.md:11` | "Nothing is released yet": the supported version |
| `CONTRIBUTING.md:3`, `:82` | "release candidate", "Nothing is released yet: 0.8.0 is the release candidate" |
| `ROADMAP.md:3` to `:9` | The resume block; it points to `docs/internal/STATE.md` |
| `ROADMAP.md:64` to `:86` | M4 and "From the release candidate to 1.0.0": done; lines 68 and 72 point to `docs/internal/` |
| `docs/SPEC.md:5`, `:90` | The name check with its dates (ARC-PAQ-06, ARC-PAQ-07); the "to verify" of the open question |
| `docs/ARCHITECTURE.md:70`, `:92`, `:99` | `LICENSES/` (four files); "with the RPM 0.8.0"; "No published archive yet" |
| `docs/DEPENDENCIES.md:31`, `:35`, `:48`, `:59` | dnfdragora; the measures, run again before the tag; "0.5.0"; kguiaddons |
| `docs/INVENTORY.md:75`, `:80`, `:262` | "not tried", "to verify", "never ... in a VM yet" |
| `docs/adr/0009-catalog-schema-and-launch.md:74`, `docs/adr/0010-dark-mode-outside-plasma.md:18` | "not run yet"; point 4 |
| `scripts/acceptance/README.md:5`, `:13`, `:39`, `:189`, `:234` | The seventh run; kguiaddons; "not run on a VM yet"; "two shell scripts" |
| `docs/internal/` (whole folder, the four audit reports included) | Removed (decision of 2026-12-29) |
| `CLAUDE.md` (P) | The section "Central state" (`:72` to `:87`) goes; lines 8, 10, 19, 58, 61 and 64 point to `docs/internal/`; the stop points name M0 and M4 |
| `.claude/hooks/guard.py:77`, `session_start.py:43`, `stop_check.py:9`, `:91`, `:100` (P) | Their messages send to `docs/internal/STATE.md` and `PROPOSALS.md`: question 7. `guard.py:38` names the section "Central state" |
| GitHub, repository settings (owner) | The description, which ends with "Early work." |

Not in the pull request, but in the plan (`docs/internal/PUBLICATION.md`, point 5):

- Step 8, `rpm-lifecycle.sh`: before the merge. After it, `origin/main` is 1.0.0 too and the step `update` fails (ARC-PAQ-02).
- Step 9 needs a green CI: ARC-PAQ-01 first.
- Step 11: the name of the file is right: the trial build of this session is `arcana-1.0.0-1.mga10.noarch.rpm`. The CI installs that same build alone in a new container before it uploads it (`scripts/checks/mageia-install.sh`), so the sum and `rpm -qp` are enough.
- The text of the release (`:53` to `:96`): its table of the desktops and its line about the dark mode follow the README; "Your choices stay in `~/.config/arcana`" forgets `~/.cache/arcana`; the warning of dnf is the real one ("skipped OpenPGP checks for 1 package from repository: @commandline").
- The order of the steps is right otherwise: acceptance and audit, fixes, the pull request, the merge, the tag on the commit whose CI is green, the RPM of that run, the page.

## Annex B. For later: what an entry in the repositories of Mageia would ask

Without blocking version 1, and with the policy of Mageia not verified (its wiki could not be read):

- A released archive as `Source0`, and a build from it in a clean build root, without the network (the `%check` of the spec file already runs without Qt).
- A packager of Mageia as maintainer, or the owner as an apprentice with a mentor. A new package goes into Cauldron first: Arcana would have to build and run on the Python, the PySide6 and the Plasma of Cauldron, not only on Mageia 10 (ADR 0003).
- The summary and the descriptions without "unofficial" once it is official, and the answer of Mageia.Org about the name (question 2).
- The licence tag: the binary package also holds the AppStream file under CC0-1.0. Whether Mageia wants `GPLv2+ and CC0` is to ask; rpmlint accepts both.
- The Python name: `python3dist(arcana)` (ARC-PAQ-07).
- An icon of its own (ARC-PAQ-11), `--version` and `--help` (ARC-PAQ-10), a complete AppStream file (ARC-PAQ-13).
- The dependencies that the spec file adds for PySide6 (`-network`, `-opengl`, `qtdeclarative6`) belong to the PySide6 packages: a report to Mageia, then fewer lines here.
- `%doc README.md`: the installed README points to pictures and documents that are not in the package; and `LICENSE` is installed twice (`/usr/share/licenses/arcana` and the `dist-info` folder). Small things that a reviewer of Mageia would name.
- The translations: Mageia's translators work in their own tools; the `.po` files are ready for them (ADR 0006).
