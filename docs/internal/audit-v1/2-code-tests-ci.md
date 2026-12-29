# Audit V1, review 2/4: code, tests, CI and maintainability

Status: done

- Axis: code, tests, CI and maintainability
- Commit examined: `30f01f7a028f29c21102b61cd3cc8426f63634fd` (`origin/main`, version 0.8.0)
- Date: 2026-12-29
- Verdict for version 1: **ready with reservations**. The program itself (1 165 lines of Python, 685 of QML) is small, showed no serious defect on the edge cases tried, and its tests catch 41 of 45 deliberate breaks. But `main` is red in CI since a package update of Mageia on 2026-12-29, the dark mode outside Plasma is wrong for an account whose `kdeglobals` names colours (already known), and the acceptance tool gave one false KO and one false OK.

How to read the certainty: `verified` means run or reproduced in this session (cloud session, and two disposable `mageia:10` containers with the packages of `packaging/ci/mageia-packages.txt`); `read` means seen in the code; `hypothesis` means to confirm.

## 2. Findings

| ID | Severity | V1 | Area | File:line | Title | Certainty | Effort | Already known |
|---|---|---|---|---|---|---|---|---|
| ARC-COD-01 | High | blocker | CI | `tests/ui/test_window.py:55`, `scripts/checks/mageia-install.sh:51` | `main` is red: Mageia now installs kguiaddons with qqc2-breeze-style, and two guards refuse it | verified | S | no |
| ARC-COD-02 | High | blocker | ui | `src/arcana/ui/colors.py:82`, `src/arcana/core/colors.py:38` | Dark mode outside Plasma: the window stays light when `kdeglobals` names colours, and two tests freeze it | verified | S | yes |
| ARC-COD-03 | Medium | before-tag | acceptance | `scripts/acceptance/screen_reader.py:21`, `scripts/acceptance/scenarios.py:946`, `scripts/acceptance/vm-acceptance.sh:93` | The scenario `screen-reader` leaves the accessibility of the session on: this, not Arcana, made "System services" KO in the sixth run | verified | S | yes (symptom), no (cause) |
| ARC-COD-04 | Medium | before-tag | launch, upstream | `src/arcana/core/control_center.py:225`, `README.md:59` | With a screen reader on, SystemdGenie crashes each time its window closes, and Arcana shows a lasting error | verified | S (text), upstream for the cause | no |
| ARC-COD-05 | Medium | before-tag | acceptance | `scripts/acceptance/other_desktops.py:187`, `:144` | `gnome` and `xfce` say 7 checks of 7 without looking at the window; the measure exists in the tests and is not used | read | M | yes |
| ARC-COD-06 | Medium | before-tag | docs, tests | `CONTRIBUTING.md:40`, `tests/core/test_shipped_catalog.py:46`, `:422`, `tests/acceptance/test_windows_table.py:14` | Adding an entry "without code" breaks 10 tests in 3 places that the documentation does not name; nothing says how to add a desktop | verified | S | no |
| ARC-COD-07 | Medium | after | CI | `.github/workflows/ci.yml:8` | No scheduled run: a change in Mageia is found only at the next push, on an unrelated pull request | verified | S (locked file) | no |
| ARC-COD-08 | Medium | after | CI | `scripts/check.sh:49`, `.claude/locked-paths.txt` | A pull request that touches a locked file cannot be green: the required check `test` then says nothing, and the fix of ARC-COD-01 is such a pull request | verified | M (locked files) | no |
| ARC-COD-09 | Medium | after | tests, acceptance | `tests/ui/test_scenarios.py`, `tests/acceptance/`, `.githooks/pre-commit:12` | The acceptance tool and its tests weigh three times the program, and take more than half of the test time in CI and in the git hook | verified | M | no |
| ARC-COD-10 | Medium | before-tag | docs | `CLAUDE.md:8`, `.claude/hooks/stop_check.py:91`, `ROADMAP.md:68` | After the removal of `docs/internal/`, 14 references point to missing files, and what is only written in `STATE.md` is lost | verified | S | no |
| ARC-COD-11 | Low | before-tag | docs | `ROADMAP.md:5`, `docs/internal/STATE.md:5`, `README.md:59` | The resume block, `STATE.md` and the README still describe the state before pull request 10 and before the seventh run | read | S | yes |
| ARC-COD-12 | Low | before-tag | ui | `src/arcana/ui/application.py:72` | Ctrl-C does not stop `arcana` started from a terminal | verified | S | no |
| ARC-COD-13 | Low | after | cli | `src/arcana/__main__.py:36` | `arcana --version`, `--help` and any unknown option open the window | verified | S | no |
| ARC-COD-14 | Low | after | core | `src/arcana/core/settings.py:62`, `:31` | `settings.json`: a symbolic link is replaced by a plain file; a deeply nested file raises an error that nothing catches | verified | S | no |
| ARC-COD-15 | Low | after | core | `src/arcana/core/search.py:11` | The search does not find "cœur" with "coeur" | verified | S | no |
| ARC-COD-16 | Low | after | ui | `src/arcana/ui/application.py:48` | Starting Arcana twice opens two windows | read | S | no (ADR 0009 expects it) |
| ARC-COD-17 | Low | after | core | `src/arcana/core/control_center.py:225` | A tool killed by a signal is reported as "status -11" | read | S | no |
| ARC-COD-18 | Low | after | names, comments | `src/arcana/core/control_center.py:49`, `src/arcana/ui/qml/EntryDelegate.qml:17`, `src/arcana/ui/translator.py:15` | One name for two meanings (`has_choice`, `hasChoice`), a docstring about `ngettext` that does not exist, the same folder computed twice | read | S | no |
| ARC-COD-19 | Low | after | tests | `.coveragerc:4`, `tests/ui/test_window.py` | "100 %" is the core only; what the trial of deliberate breaks did not catch | verified | S | partly |
| ARC-COD-20 | Low | after | future | `src/arcana/ui/qml/Main.qml:265`, `:273`, `src/arcana/ui/colors.py:25` | What a newer Kirigami, Qt or KDE Frameworks can break without an error | read | S | partly |
| ARC-COD-21 | Low | after | tooling | `scripts/check.sh:78` | Without Kirigami, the summary of `check.sh` is 113 lines of skipped tests, printed twice | verified | S (locked file) | no |

Counts: High 2, Medium 8, Low 11. Blockers: 2.

## 3. Details

### ARC-COD-01 (High, blocker): `main` is red in CI

- Problem: the CI run 75 on `main` at the examined commit failed (job `mageia`, 676 passed, 14 errors). Mageia 10 updates now have `qqc2-breeze-style-6.5.5-1.1.mga10`, whose changelog says "add missing runtime dependency on kguiaddons (mga#37024)". The fixture `plasma` fails on purpose when kguiaddons is installed (`tests/ui/test_window.py:55-56`), and `scripts/checks/mageia-install.sh:51` would stop the job for the same reason one step later.
- Why it matters: the required check `test` cannot pass on any pull request, so the correction cycle cannot merge without bypassing it; a failed run uploads no `arcana-rpm`, and the README sends users to "every successful run of the CI"; the definition of done says "green locally and in CI", and 1.0.0 must be built by this CI. Not lost today: the RPM of the runs 73 and 74 is still there, with the same program files. Nothing is wrong in Arcana: the trap that the tests guard (the Breeze style needs a module that nothing installs) was repaired by Mageia.
- Evidence: `gh api repos/VertOurs/Arcana/actions/runs/52579920553/jobs` (job `mageia`: failure; the run 74 of the same day, 16:48 UTC, was green). Reproduced in a `mageia:10` container on 2026-12-29: `python3 -m pytest -q` gives "676 passed, 14 errors in 581.10s"; `rpm -q --whatrequires kguiaddons` answers `qqc2-breeze-style-6.5.5-1.1.mga10`; after `rpm -e --nodeps kguiaddons` the 14 tests pass (67 s).
- Suggested fix: decide what "without kguiaddons" still has to prove (question 1), then either remove kguiaddons by hand in the two places before the tests of the Plasma theme, or drop the two guards. Update `docs/DEPENDENCIES.md:59`, `packaging/ci/mageia-packages.txt:21`, `scripts/acceptance/README.md:39` and the checks of `scripts/acceptance/` that call kguiaddons "unexpected". `scripts/checks/**` is locked: only VertOurs changes it.

### ARC-COD-02 (High, blocker): dark mode outside Plasma (already known, verified again)

- Problem: `follow_dark_mode()` returns at once when the `kdeglobals` of the user has `ColorScheme` or a `[Colors:...]` group (`src/arcana/ui/colors.py:82`, `has_colors()` in `src/arcana/core/colors.py:38`). On GNOME and Xfce the title bar follows the desktop and the window does not.
- Why it matters: the README promises light and dark on every desktop; the seventh run shows the defect on a real system. Two tests assert the wrong behaviour: `tests/ui/test_colors.py:107` (`test_the_colours_of_the_user_stay`) and the third case of `tests/core/test_colors.py:67`. No test starts from an account where Plasma has run: every desktop test uses a new, empty home.
- Evidence: on the disposable copy, three lines added to the session of `tests/ui/test_other_desktops.py` write `[General]\nColorScheme=BreezeLight` in the `kdeglobals` of the test home. `test_arcana_on_another_desktop` then fails for GNOME and Xfce, in both directions: "assert (0.87 < 0.2) is True", background `#eff0f1` on a dark desktop, and "after 60 seconds, still waiting for: dark: True". Not verified here: that `startplasma` writes the file by itself (taken from the owner's note).
- Suggested fix: the one already tried by the owner (outside Plasma, always follow the desktop, BreezeLight in light and BreezeDark in dark). With it: delete or invert the two tests above, and keep the three lines in the session of `test_other_desktops.py` as a second case, so that the CI plays both kinds of account. Upstream does the same: `KColorSchemeManager` follows the system outside Plasma (`kcolorschememanager.cpp`, `automaticColorSchemeId()`).

### ARC-COD-03 (Medium, before-tag): the acceptance tool caused the KO of "System services"

- Problem: `screen-reader` sets `org.a11y.Status.ScreenReaderEnabled` to true, then back (`scripts/acceptance/scenarios.py:933`, `:946`). at-spi then keeps `IsEnabled` true for the rest of the session. `tools` is played right after it (`scripts/acceptance/vm-acceptance.sh:93`), so every Qt tool of the following scenarios starts with its accessibility layer on. SystemdGenie crashes in that state when its window closes (ARC-COD-04). The sixth run was the first one with `screen-reader`.
- Why it matters: the README (`README.md:59`), `STATE.md` and `scripts/acceptance/README.md` tell the public that "System services" crashed for an unknown cause. The cause is known now, and Arcana has no part in it. The scenarios after `screen-reader` also test something else than what a user without a screen reader has.
- Evidence: in a container with systemd 258.7 as first process, KWin without a screen (the class `Desktop` of `tests/ui/conftest.py`), SystemdGenie 0.100.0-1.mga10 started with nothing but `subprocess.Popen` (no Arcana), window closed by the same KWin script as the scenario. Without the change of setting: exit status 0, six times of six, `IsEnabled` false. After `ScreenReaderEnabled` true then false: `IsEnabled` stays true, exit status -11 six times of six. Arcana itself, in the same state, ends with 0 (four times of four, and once more after its menu was used).
- Suggested fix: save and put back `IsEnabled` as well as `ScreenReaderEnabled` (the test `tests/ui/test_scenarios.py:281` should read both), and play `screen-reader` as the last scenario of Plasma. Play `tools` again, then correct the three documents.

### ARC-COD-04 (Medium, before-tag): SystemdGenie with a screen reader

- Problem: for a user whose session has accessibility on (Orca, for example), SystemdGenie ends on SIGSEGV each time its window is closed, whoever starts it. Arcana then shows its lasting error, "SystemdGenie stopped with an error (status -11)", after every use of "System services".
- Why it matters: Arcana 0.6.0 was made usable with a screen reader; these users get an error for an entry that worked. The message is true, but it reads as a failure of Arcana.
- Evidence: call stack from `gdb -batch -ex run -ex bt --args systemdgenie` in the same container (qtdeclarative6 6.10.0-2.mga10, at-spi2-core 2.58.3-1.mga10): `QQmlApplicationEngine::~QQmlApplicationEngine()` ... `QQuickButtonGroup::~QQuickButtonGroup()` → `QQuickButtonGroup::removeButton()` → `QQuickAbstractButton::setChecked(bool)` → `QQuickAccessibleAttached::set_checked(bool)` → `QAccessible::updateAccessibility()` → `QAccessibleCache::idForObject()` → SIGSEGV. The package of Mageia is built from a development snapshot ("from commit: cdbddbf9 as of: 20250621", `Source0` under `download.kde.org/unstable/`, read in `systemdgenie-0.100.0-1.mga10.src.rpm`).
- Suggested fix: a line in the "Known limits" of the README; the report to Mageia or KDE is for VertOurs (stop point 4 of `CLAUDE.md`). Whether Arcana should say less after an end by a signal: question 2.

### ARC-COD-05 (Medium, before-tag): `gnome` and `xfce` measure nothing that is displayed

- Problem: the seven checks are: no QML message, the tool runs, the tool closes, Arcana still runs, the command that asks for the dark mode returned 0 (`scripts/acceptance/other_desktops.py:187-188`), Alt+F4 closes Arcana, exit status 0. That Arcana is in front, readable, dark, and that each category is chosen is one sentence for a person (`:144`). The report says OK for a window that stayed light. The Plasma scenarios leave seven more sentences of this kind (`scripts/acceptance/scenarios.py:708`, `:767`, `:789`, `:925`, `:1081`, `:1129`, `:1209`).
- Why it matters: a line "OK" is read as "measured". The seventh run said 7 of 7 with a wrong dark mode.
- Evidence: reading of `other_desktops.py`; the test of the scenario only compares the names of the pictures (`tests/ui/test_other_desktops.py:454`).
- Suggested fix: what can be measured with what the repository already has, in this order:
  1. The colour of the window: play the steps in the session through `tests/ui/window_probe.py` with the step `measure`, as the Plasma scenarios do, and check the luminance of the background and the contrast of each text (`tests/ui/test_other_desktops.py:344-353` does exactly this in the CI).
  2. Each category chosen in its turn: `state["categories"][n]["selected"]` of the same probe.
  3. The title bar icon on Xfce: `xprop _NET_WM_ICON`, as `test_other_desktops.py` does.
  4. `start-light` and `start-dark` on Plasma: the same `measure`, instead of "a person can read every category".
  5. In the report, show what is left to a person as "to judge", never inside the count of checks that passed.

### ARC-COD-06 (Medium, before-tag): adding an entry is not "no code to change"

- Problem: `CONTRIBUTING.md:40-49` gives four steps and says "No code to change"; `docs/SPEC.md:35` says "editing the catalog, not the code". An entry added by these four steps breaks ten tests.
- Why it matters: this is the main promise of maintainability, and the first change a new contributor will make.
- Evidence: on the disposable copy, an entry `sound` (pavucontrol 6.2-1.mga10, `/usr/bin/pavucontrol`, checked with `dnf repoquery`) appended to the catalog, `python3 scripts/translations.py update`, French filled in, `check_translations.py` green. Then `pytest tests/core tests/acceptance/test_windows_table.py`: "10 failed, 513 passed". The places: the table `OPENS` (`tests/core/test_shipped_catalog.py:46`, seven tests); the result of the search "choose" and "choisir", fixed in `:422` (two tests, because the new description starts with "Choose"); `scripts/acceptance/windows.toml` through `tests/acceptance/test_windows_table.py:14` (one test; the class of the window is only known once the tool has run in a session). The translation update itself works well, with a comment for the translator on each text.
- Suggested fix: add these three places, the count in the README, and the packages of `packaging/ci/` to `CONTRIBUTING.md`; add a short section "Add a desktop" (the value in the catalog, `DESKTOPS` in `tests/core/test_shipped_catalog.py:20`, the rows of `OPENS`, `docs/INVENTORY.md`). Make the test of `:422` search for a word that no description is likely to gain.

### ARC-COD-07 (Medium, after): no scheduled CI run

- Problem: the workflow runs on pushes and pull requests only (`.github/workflows/ci.yml:8-11`). The image is pinned by digest, but each run installs the packages of the day from the mirrors.
- Why it matters: ARC-COD-01 appeared on the merge of pull request 10, which changes nothing in the program. With no push, it would have stayed unseen until the tag.
- Evidence: history of 80 runs (`gh api repos/VertOurs/Arcana/actions/runs`): run 74 green at 16:48 UTC, run 75 red at 17:55 UTC, same tests.
- Suggested fix: a weekly `schedule` trigger on `main`. The workflow is locked: for VertOurs.

### ARC-COD-08 (Medium, after): a pull request that touches a locked file is red by design

- Problem: the guard of the locked files is a step of `check.sh` (`scripts/check.sh:49`), so of the job `check`, so of the required check `test`. Such a pull request is merged red.
- Why it matters: for these pull requests, "red" no longer tells a real failure from the guard: the log must be read each time. The fix of ARC-COD-01 touches `scripts/checks/mageia-install.sh`, and every Dependabot update of an action touches `.github/workflows/ci.yml`.
- Evidence: run 46 (pull request "chore/drop-esperanto"): `check` failed with "FAILED Safeguards (changed files)" only, `mageia` green, merged as `5c6bb04`. Ruleset of `main` (`gh api repos/VertOurs/Arcana/rules/branches/main`): required check `test`, strict, squash only, signed commits.
- Suggested fix: run the guard as a job of its own that `test` does not need, or let `test` print which jobs failed in one line that tells "only the guard".

### ARC-COD-09 (Medium, after): the weight of the acceptance tool

- Problem: 3 700 lines of code in `scripts/acceptance/` and 1 916 lines of tests for it, against 1 850 lines of program (Python and QML). Its tests take at least 320 s of the 580 s of the suite on Mageia 10, counted in the 40 slowest tests (`tests/ui/test_scenarios.py` 252 s, of which `test_tools` 102 s; `tests/acceptance/` 52 s; the two scenario tests of `test_other_desktops.py` 21 s). The git hook runs the whole `check.sh` before each commit.
- Why it matters: on Mageia 10 a commit waits about ten minutes (`CONTRIBUTING.md` says twelve). The job `mageia` went from 2.5 to 17.5 minutes in four days; its limit is 30. The tool is run by one person, on one machine, and is tested more heavily than the product.
- Evidence: `pytest --durations=40` in the container; job durations from the API: `check` 49 s to 3 min 4 s (median 2 min 15 s), `mageia` 2 min 27 s to 17 min 29 s (median 12 min 18 s; 14 to 17.5 min for the last twenty runs), `test` 2 to 5 s. No job was ever run again (every run is attempt 1), and no intermittent failure shows in the history.
- Suggested fix: after 1.0.0, mark the tests of the acceptance tool and run them in a job of their own, outside the git hook; keep the hook to the fast checks (format, lint, types, core tests: 5 s).

### ARC-COD-10 (Medium, before-tag): what stays when `docs/internal/` goes

- Problem: no script, test or check reads `docs/internal/` (searched in the whole tree), so nothing breaks. But 14 references stay: `CLAUDE.md:8`, `:10`, `:19`, `:58`, `:61`, `:64` (outside the section "Central state", which is the only part planned to go; `:84` is inside it), `.claude/hooks/stop_check.py:9`, `:91`, `:100`, `.claude/hooks/session_start.py:43`, `.claude/hooks/guard.py:77`, `ROADMAP.md:7`, `:68`, `:72`.
- Why it matters: the workflow of `CLAUDE.md` tells an agent to write its plan in a file that will not exist, and the hooks send it there after a red check. Some knowledge is only in `STATE.md`: "Notes for later" (icons that keep one colour, LXQt that stays light, the crash of the page "Date and time" without QtLocation), the proofs of the definition of done, the table of the French texts.
- Evidence: `grep -rn "docs/internal\|STATE\.md\|PROPOSALS\.md\|PUBLICATION\.md"` outside `docs/internal/`.
- Suggested fix: in the pull request of 1.0.0, move the "Notes for later" that still hold to `docs/INVENTORY.md` or to issues, and reword the six lines of `CLAUDE.md`, the five messages of the hooks and the three lines of `ROADMAP.md` (the first two are protected: for VertOurs).

### ARC-COD-11 (Low, before-tag): documents one step behind

- Problem: the resume block of `ROADMAP.md:5-8` and `docs/internal/STATE.md:5-18` say that the pull request of `chore/acceptance-other-desktops` is open and to merge; it is merged (`30f01f7`). The README (`README.md:59-60`) and `scripts/acceptance/README.md` say "not run on a VM yet" for GNOME and Xfce and "cause not known yet" for SystemdGenie.
- Why it matters: "stale resume block" is one of the traps that `CLAUDE.md` names; the README is the public face.
- Evidence: `git log --oneline -1 origin/main`; the hook of the session start printed the stale block.
- Suggested fix: one documentation commit after the seventh run is written down, with the cause of ARC-COD-03.

### ARC-COD-12 (Low, before-tag): Ctrl-C

- Problem: Python only handles SIGINT between two Python instructions, and none runs while Qt waits.
- Why it matters: a developer or a user who starts `arcana` in a terminal must close the window or use `kill`.
- Evidence: `python3 -m arcana` (offscreen), `kill -INT` after 4 s: "still running after 3 s". SIGTERM and SIGHUP end it (status 143 and 129).
- Suggested fix: restore the default action of SIGINT before `app.exec()` (one line with the module `signal`), and a test.

### ARC-COD-13 (Low, after): command line

- Problem: no option is read. `--version`, `--help`, `-h` and `--nonsense` all open the window.
- Why it matters: a bug report asks for the version; a packager expects `--version` and `--help`.
- Evidence: `timeout 6 python3 -m arcana --version`: status 124 (the window stayed open), for the four options.
- Suggested fix: `argparse` with `--version` and `--help` before the catalog is read; the other arguments still go to Qt.

### ARC-COD-14 (Low, after): the settings file

- Problem: (a) `draft.replace(path)` (`src/arcana/core/settings.py:65`) replaces a symbolic link by a plain file; (b) `_read()` catches `OSError` and `ValueError` only, and `json.loads("[" * 200000)` raises `RecursionError`; (c) the folder is created with mode 0755 where the XDG specification asks for 0700.
- Why it matters: (a) breaks the setup of users who keep their settings in a repository of dotfiles; (b) contradicts "a damaged file means no choice, never an error"; (c) is a detail.
- Evidence: trial in the cloud session: after `prefer_tool()` on a link, `is_symlink()` is False and the target is unchanged; "RecursionError escapes preferred_tools()"; modes 0o755 and 0o644 with umask 022.
- Suggested fix: write through the resolved path of the file; catch `RecursionError` with the two others.

### ARC-COD-15 (Low, after): ligatures in the search

- Problem: `simplify()` removes accents (NFKD) but "œ" and "æ" have no decomposition.
- Why it matters: French keyboards have no "œ" key: people type "coeur". The French description of "Old kernels" has "cœur".
- Evidence: with the French translations, `search("coeur")` gives `[]`, `search("cœur")` gives `['old-kernels']`.
- Suggested fix: replace "œ" by "oe" and "æ" by "ae" in `simplify()`, with a test.

### ARC-COD-16 (Low, after): two windows

- Problem: nothing looks for a running Arcana. A second start from the menu opens a second window instead of showing the first.
- Why it matters: System Settings of Plasma and GNOME Settings show their window again. Two windows are harmless here: `settings.json` is read again before each write (tested), and each window reads its list again when it becomes active.
- Evidence: reading of `application.py`; ADR 0009 mentions "two windows of Arcana may be open".
- Suggested fix: none needed for version 1; question 3.

### ARC-COD-17 (Low, after): a tool killed by a signal

- Problem: `Popen.poll()` gives a negative number for a signal, and the message prints it as a status: "stopped with an error (status -11)".
- Why it matters: "-11" means nothing to a user; "it crashed" would.
- Evidence: reading of `_ending()`; the report of the sixth run has this message.
- Suggested fix: a second sentence for a negative status, with a test and its French text.

### ARC-COD-18 (Low, after): names and comments

- Problem and evidence (read in the code):
  - `has_choice` in Python means "the user chose a tool" (`control_center.py:49`), `hasChoice` in QML means "two tools or more can open the entry" (`EntryDelegate.qml:17`); `Main.qml:211` uses the first one next to the second.
  - The docstring of `GettextTranslator` says that "the core builds those sentences with `ngettext`" (`translator.py:15`): no code calls `ngettext`.
  - The folder of the settings of the user is computed twice, with two fallbacks: `Path.home()` in `core/settings.py:23`, `HOME` or `/` in `core/colors.py:17`.
  - A test is still named after Esperanto (`tests/core/test_search.py:35`).
  - `docs/ARCHITECTURE.md` says of the interface layer "No logic": `ui/colors.py` builds a palette and `Main.qml` holds the rules of the refresh, of the announcements and of the place of the menu.
  - No dead code was found in `src/arcana/`.
- Why it matters: each one costs a reader a few minutes, and the first one invites a mistake in the menu.
- Suggested fix: rename the QML property (`hasSeveralTools`, for example), correct the docstring, keep one function for the folder of the settings.

### ARC-COD-19 (Low, after): what "100 %" covers, and what the tests do not see

- Problem and evidence:
  - "100 % branch coverage" is `src/arcana/core` only (`.coveragerc:4`): 446 statements, 78 branches. `ui/*.py` (290 lines), `__main__.py` and the 685 lines of QML are not measured. Without Kirigami (a cloud session, the CI job `check`), 112 of 690 tests are skipped: all those of the window. "`check.sh` is green" then says nothing of the QML.
  - Trial of deliberate breaks (tables in section 8): 45 breaks, 41 caught. Not caught: `settings.json` written straight into the file instead of next to it (the atomic write has no test); the message of a missing tool that must go away once the tool is installed (`Main.qml:53-55`); a repeated group in a KDE file (harmless); and one line of `SymbolicButton.qml` that changes nothing (`Accessible.name: text`: the button already gives its text as its name). Four more are caught only by the tests that the job `mageia` runs after those of the window (the real tools, Orca, Xfce): a session without Kirigami sees none of the 17 QML breaks.
  - Tests that mostly repeat the code: `tests/core/test_privileges.py:10` (replaces `os.geteuid`, then checks `== 0`), the first line of `tests/core/test_i18n.py:26` (replaces `sys.prefix`, then checks the path), `tests/core/test_control_center.py:338` (counts the reads of the file). `tests/core/test_settings.py:104` ("a full disk leaves the old file") does not prove the atomic write: its stand-in for a full disk never writes half a file.
  - Tests that freeze a defect: the two of ARC-COD-02.
  - Tests that fix the content of the catalog: `tests/core/test_shipped_catalog.py:46` and `:422` (ARC-COD-06).
- Why it matters: the figure is true and can be read as more than it is; the two real gaps are small.
- Suggested fix: say "of the core" wherever the figure is quoted; add a test for the message that goes away after an installation, and one that reads the file while it is being written.

### ARC-COD-20 (Low, after): newer Qt, Kirigami, KDE Frameworks, Python

- Problem and evidence:
  - `Main.qml:265` walks the children of `Kirigami.SearchField` to find its icon and make it a mask, and `:273` empties `rightActions`. Both lean on how Kirigami 6.22 builds the field. If the icon moves, nothing fails: the icon is only dark on dark. `test_every_symbolic_icon_has_the_colour_of_the_text` would see it in the CI.
  - `KDE_COLOR_SCHEME_PATH` (`ui/colors.py:25`): read in the sources of KDE on 2026-12-29. It is set by `KColorSchemeManager::activateScheme()` with the comment "hint for plasma-integration" and "needs to be set before the palette change", in v6.22.0 and in `master` (three occurrences in `src/kcolorschememanager.cpp` in both). In Mageia 10 the name is in `libKF6ColorScheme.so.6` and in the platform theme of Plasma. So the order used by Arcana is the one of KDE, the property is internal, and it is still there today. The public way is the class `KColorSchemeManager`, which has no Python binding in Mageia 10. `tests/ui/test_other_desktops.py` would fail if it changed (already known, ADR 0010).
  - `Accessible.announce()` needs Qt 6.8. `type` statements and `TypeIs` need Python 3.13. `pyproject.toml` allows PySide6 below 7 only.
  - `tests/ui/window_probe.py` finds items by class names of Kirigami and Qt ("Icon", "PassiveNotificationsManager", "QQuickToolButton") and keeps every item alive to avoid a defect of PySide6 6.10 (`SEEN`): a newer version will more likely break the probe than the program.
  - The Mageia package of qqc2-breeze-style now requires kguiaddons: the reason for `QApplication` instead of `QGuiApplication` is gone on an updated system. The choice stays harmless (one more package, python3-pyside6-widgets).
- Why it matters: Mageia 11 will bring all of them at once, and two of these would fail without a message.
- Suggested fix: nothing before the tag. For Mageia 11: run the job `mageia` on its image as soon as there is one, and read this list first.

### ARC-COD-21 (Low, after): the summary of `check.sh`

- Problem: the summary greps "SKIPPED" in the log, which holds the 112 lines of pytest. Each is printed twice, about 250 lines for one commit.
- Why it matters: the summary exists to show what was skipped; the one line that matters ("SKIPPED qmllint, everything but the syntax") is the last of 113.
- Evidence: output of `bash scripts/check.sh` in the cloud session (1 min 50 s, "All checks passed").
- Suggested fix: count the skipped tests by reason in the summary. Locked file: for VertOurs.

## 4. Upstream

- Mageia: `qqc2-breeze-style-6.5.5-1.1.mga10` requires kguiaddons since 2026-12-27 (mga#37024). This repairs the trap of `docs/DEPENDENCIES.md:59` and causes ARC-COD-01.
- Qt 6.10 with SystemdGenie 0.100.0: crash in `QQuickButtonGroup::~QQuickButtonGroup()` when accessibility is on (stack in ARC-COD-04).
- Mageia, package systemdgenie: a development snapshot; its `Requires` name no QML module (Kirigami, kirigami-addons), only shared libraries (`rpm -q --requires`). Whether it starts on a system without kirigami-addons: hypothesis, not tried.
- at-spi2-core: `IsEnabled` stays true after `ScreenReaderEnabled` goes back to false (verified in the container).
- PySide6 adds `PYSIDE6_OPTION_PYTHON_ENUM=True` to the environment of the process, so the tools that Arcana starts inherit it. It is the only difference between the variables of Arcana and those of a tool (verified with a fake tool); harmless for the tools of the catalog.
- KDE Frameworks: `KDE_COLOR_SCHEME_PATH` is an internal hint (ARC-COD-20).
- Already known and unchanged: the firewall of Mageia; the type stubs of the PySide6 packages of Mageia without `py.typed` (not verified again: the CI job `check` uses PySide6 from PyPI).

## 5. Seen outside my scope

- The message of a missing tool is drawn as an error (red, `Kirigami.MessageType.Error`), also when it only offers "Install".
- With `XDG_CURRENT_DESKTOP` empty or unknown (IceWM, LXDE, sway, "kde" in small letters), 8 of 28 entries and the whole category "Screen, keyboard and mouse" are not shown, without a word (20 entries, 5 categories; verified with the core).
- The safeguards for the agent (`.claude/hooks/`, 1 061 lines, 111 tests) stay in the public repository and in every run of `check.sh`.
- The CI job `check` uses the tag `python:3.13-trixie`, not a digest, while the Mageia image is pinned.
- `packaging/arcana.spec` and `scripts/rpm-lifecycle.sh` were not read.

## 6. Root causes

1. The tests and the acceptance tool start from a state that few real users have: an empty home (ARC-COD-02), a session whose accessibility was switched on by the test itself (ARC-COD-03). Rule that would avoid it: "A test of a desktop also runs from an account that has opened another desktop; a scenario leaves the session exactly as it found it, and a test proves it."
2. "OK" without a measure (ARC-COD-05, and the sentences "a person looks at the picture"). Rule: "A check counts as passed only if a program measured it; what a person must judge is listed apart and never counted."
3. An assumption about the packages of Mageia written as a hard failure, in a CI that only runs on a push (ARC-COD-01, ARC-COD-07). Rule: "A fact about a package of Mageia is checked by a scheduled run, and its failure message says what changed and which document to update."
4. Documents written as a diary of the milestones (ARC-COD-10, ARC-COD-11), and tests that copy the data they check (ARC-COD-06). Rule: "A test must not need a change when only the catalog changes, or the contribution guide lists it; a fact is written in one document, the others point to it."

## 7. Questions for the owner

1. kguiaddons: Mageia repaired its package. Should the CI still prove that the window opens without kguiaddons (a system that is not updated), which now means removing the package by force in the test, or is that guarantee dropped?
2. SystemdGenie with a screen reader (ARC-COD-04): report it to Mageia or KDE, add a known limit, or change what Arcana says when a tool ends on a signal after its window was shown?
3. One window or several (ARC-COD-16)?
4. Unknown desktops: is it wanted that eight entries disappear without a word when `XDG_CURRENT_DESKTOP` is empty or not one of the six names?
5. After 1.0.0, do the tests of the acceptance tool stay in the required check and in the git hook (ARC-COD-09)?
6. The guard of the locked files inside the required check (ARC-COD-08): keep "red on purpose", or separate it?
7. `arcana --version` (ARC-COD-13): wanted for bug reports?
8. Where do the "Notes for later" of `STATE.md` go when `docs/internal/` is removed (ARC-COD-10)?

## 8. Coverage

Examined:

- `src/arcana/`: every Python file, every QML file and the catalog, line by line.
- Edge cases run: empty and unknown desktops, missing locale (`LANG=C`, `xx_YY`, empty), command line options, SIGINT, SIGTERM, SIGHUP, the environment and the open files of a started tool, the list read again while the menu of a line is open (the menu closes, no error), damaged and linked settings files, cost of one list (3.4 ms for a search on a system with Plasma installed: no problem).
- Tests: `tests/core/` (names and the files of the launcher, the colours and the catalog tables), `tests/ui/conftest.py`, `window_probe.py`, `test_backend.py`, `test_application.py`, `test_translator.py`, `test_colors.py` in full; `test_window.py`, `test_scenarios.py` and `test_other_desktops.py` in part.
- The trial of deliberate breaks: tables at the end of this section.
- `scripts/check.sh` in the cloud session (green, 578 passed, 112 skipped) and the whole suite in a Mageia 10 container.
- Acceptance tool: `other_desktops.py` and `screen_reader.py` in full, about half of `scenarios.py` (opening and closing of the tools, the order, the screen reader, the start), its README.
- CI: the workflow, the 80 runs of the history, the durations of every job, the two failed runs, the ruleset of `main`, Dependabot.
- SystemdGenie: the source package of Mageia, its code at startup and at exit, a reproduction with the call stack.

Dependabot on the first of the month: the four pinned tools of `requirements-dev.txt` are the latest on PyPI today (ruff 0.17.8, mypy 2.5.0, pytest 9.2.0, pytest-cov 7.1.0, read on pypi.org), so no pull request for them unless a version comes out before. The two actions: not verified (this session cannot read other repositories). Any pull request it opens will be red: the job `mageia` (ARC-COD-01), and the guard for an action (ARC-COD-08).

What never runs in the CI: mypy and ruff with the PySide6 of Mageia; `scripts/rpm-lifecycle.sh` (decision of the owner); the acceptance test; a real session of GNOME or Xfce opened by a login screen; anything at all between two pushes (ARC-COD-07).

Not examined, and why:

- `scripts/acceptance/vm-acceptance.sh` and `vm-acceptance-guest.sh` (2 117 lines of bash): structure only. They need the virtual machine, and reading them line by line did not fit in the session.
- `packaging/`, `scripts/rpm-lifecycle.sh`, `scripts/translations.py`, `.claude/hooks/`: outside the axis or not reached.
- Whether each command and package of the catalog is right for Mageia 10: not checked, except pavucontrol for the trial.
- A real virtual machine, a real graphics card, the real Orca voice.
- That `startplasma` writes `kdeglobals` by itself (ARC-COD-02), and the state of the type stubs of Mageia.

### Trial of deliberate breaks

Each break is one change in one file of the disposable copy, followed by the tests. "Caught by" is the first test that failed. In all: 45 breaks, 41 caught.

Python (cloud session, `tests/core`, `tests/test_main.py`, and the tests of `tests/ui/` that need no window):

| File | Break | Caught by |
|---|---|---|
| `core/catalog.py` | two tools of an entry may start with the same command | `test_catalog.py::test_names_the_place_of_a_mistake` |
| `core/catalog.py` | an installer may have `{package}` twice | the same test |
| `core/colors.py` | green and blue swapped | `test_colors.py::test_reads_the_parts_of_a_file` |
| `core/colors.py` | a repeated group forgets its first part | not caught |
| `core/control_center.py` | `open()` forgets the choice of the user | `test_the_user_prefers_another_tool_and_goes_back` |
| `core/control_center.py` | status 127 becomes an error | `test_says_how_a_tool_ended[127]` |
| `core/control_center.py` | the check of the windows of root removed | `test_does_not_open_a_window_of_root_that_the_session_refuses` |
| `core/i18n.py` | no fallback to English | `test_i18n.py::test_reads_the_requested_language[xx]` |
| `core/launcher.py` | the tool stays in the session of Arcana | `test_a_tool_goes_on_when_arcana_ends` |
| `core/launcher.py` | the tool keeps the output of Arcana | the same test |
| `core/privileges.py` | `XDG_SESSION_TYPE` no longer read | `test_the_session_that_refuses_the_windows_of_root` |
| `core/search.py` | any word instead of every word | `test_control_center.py::test_searches_the_translated_texts` |
| `core/selection.py` | the rule of the running service removed | `test_offers_only_the_tools_of_a_service_that_runs` |
| `core/selection.py` | a stopped service counts as installable | `test_offers_nothing_that_a_package_cannot_bring` |
| `core/settings.py` | the draft file stays after a failure | `test_a_full_disk_leaves_the_old_file` |
| `core/settings.py` | what Arcana does not know in the file is dropped | `test_keeps_what_it_does_not_know` |
| `core/settings.py` | written straight into the file, not next to it | not caught |
| `__main__.py` | Qt loaded before root is refused | `test_main.py::test_refuses_to_start_as_root` |
| `ui/backend.py` | the timer never starts | `test_backend.py::test_the_timer_runs_only_while_a_tool_is_open` |
| `ui/backend.py` | `toolEnded` never sent | `test_looks_at_the_installer_until_it_ends` |
| `ui/application.py` | no name of the desktop file | `test_application.py::test_the_application` |
| `ui/colors.py` | the arguments of the user dropped | `test_colors.py::test_asks_the_desktop_for_its_mode` |
| `ui/colors.py` | palette set before the property | `test_follows_the_mode_of_the_desktop` |
| `ui/colors.py` | no palette at all | the same test |
| `ui/colors.py` | another platform theme asked | `test_asks_the_desktop_for_its_mode` |
| `ui/translator.py` | gives the English text back instead of None | `test_leaves_unknown_texts_to_qt` |

Window and QML (Mageia 10 container; the window tests first, then the real desktops, the screen reader and the real tools, then the scenarios):

| File | Break | Caught by |
|---|---|---|
| `Main.qml` | the list is not read again after a change (`revision`) | `test_window.py::test_installs_a_missing_tool_with_the_keyboard` |
| `Main.qml` | Enter opens a tool without a search | `test_window.py::test_searches_opens_and_clears_with_the_keyboard` |
| `Main.qml` | no new reading when the window becomes active | only `test_real_tools.py::test_shows_what_was_installed_in_another_window` |
| `Main.qml` | the keyboard does not come back when the menu closes | `test_window.py::test_prefers_another_tool_with_the_mouse` |
| `Main.qml` | what was to be said behind another window is dropped | only `test_screen_reader.py::test_says_the_message_that_came_behind_another_window` |
| `Main.qml` | no button "Install" | `test_window.py::test_installs_a_missing_tool_with_the_keyboard` |
| `Main.qml` | Escape does nothing | `test_window.py::test_searches_opens_and_clears_with_the_keyboard` |
| `Main.qml` | the message stays after the missing tool was installed | not caught (560, 31 and 15 tests passed) |
| `Main.qml` | a click on a category keeps the search | `test_window.py::test_choosing_a_category_ends_the_search` |
| `Main.qml` | the number of results is never said | only `test_screen_reader.py::test_says_how_many_results_once` |
| `Main.qml` | the menu is always under its line | `test_window.py::test_no_button_and_no_menu_is_cut_in_the_smallest_window` |
| `EntryDelegate.qml` | the button only with more than five tools | `test_window.py::test_the_border_shows_what_enter_opens` |
| `EntryDelegate.qml` | the right button of the mouse does nothing | `test_window.py::test_the_right_button_of_the_mouse_opens_the_menu` |
| `EntryDelegate.qml` | the notice "Not installed" hidden | `test_window.py::test_shows_what_an_entry_is` |
| `LineBackground.qml` | the chosen line in the full highlight colour | `test_window.py::test_every_text_can_be_read[Dark]` |
| `CategoryDelegate.qml` | the icon is not a mask | `test_window.py::test_every_symbolic_icon_has_the_colour_of_the_text[Adwaita-Light]` |
| `SymbolicButton.qml` | `Accessible.name` removed | not caught: the line changes nothing |
| `ui/application.py` | `QGuiApplication` instead of `QApplication` | `test_window.py::test_opens_with_the_style_of_arcana_on_plasma` |
| `ui/application.py` | no icon for the window | only `test_other_desktops.py::test_the_title_bar_of_xfce_has_the_icon` |

The break of `core/settings.py` that the Python tests did not catch (written straight into the file) passed these three groups too.

### Counter-review

The two High findings were taken again with the aim of refuting them. ARC-COD-01: the new package is in `mageia-updates` (`dnf repoquery`), so a new run cannot pass; the red run and the local run fail on the same 14 tests, and removing the package makes them pass. ARC-COD-02: reproduced in a real GNOME Shell and a real Xfce with the existing test and one more file in the home. None was withdrawn (0 of 2).

Leads dropped before they became findings, because the trial contradicted them: the cost of reading the list at each key (3.4 ms); a path `/` in the field `needs` of the catalog (no error); the list read again while the menu of a line is open (the menu closes, no QML error); Arcana crashing like SystemdGenie with accessibility on (exit status 0, five times). One result of the trial was thrown away and played again alone: a test of GNOME failed while another GNOME Shell ran in the same container.

## 9. Keep

- The core: plain Python without Qt, 100 % of its branches covered, and 15 of 17 deliberate breaks caught in five seconds.
- The launcher: no shell, a session of its own, no shared output, and an environment that Arcana does not change (verified with a fake tool).
- The catalog loader: every mistake names the file, the entry and the field; an unknown field is refused.
- `tests/ui/window_probe.py`: the real QML driven with keys and clicks, with the contrast of each text measured.
- The CI: actions pinned by commit, read-only permissions, and the RPM installed alone in a bare container at each run.

## 10. Start here

1. ARC-COD-01: make the CI of `main` green again (the two guards about kguiaddons). Everything else waits for it.
2. ARC-COD-02: the dark mode outside Plasma, with the two tests replaced and the test from an account that has opened Plasma.
3. ARC-COD-03: put back `IsEnabled` after `screen-reader`, play it last, play `tools` again, and correct what the README says of SystemdGenie (with the line of ARC-COD-04 in "Known limits").
4. ARC-COD-05: measure the colour of the window in `gnome` and `xfce` with the probe that the tests already have.
5. ARC-COD-06 and ARC-COD-10: `CONTRIBUTING.md` for a new entry and a new desktop, then the references to `docs/internal/` in the pull request of 1.0.0.
