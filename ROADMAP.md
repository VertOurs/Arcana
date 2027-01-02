# Roadmap

<!-- RESUME:START -->
**Resume** (updated 2026-12-31)

- Four versions wait for the merge, each one made from the branch of the one before: 0.9.0 (branch `feature/new-window`, pull request 13), 0.10.0 (branch `milestone/0.10.0-tools`, pull request 14), 0.10.1 (branch `milestone/0.10.1-acceptance`, pull request 15): Arcana tried from a new Mageia, the screenshots, and the documents read again; 0.10.2 (branch `milestone/0.10.2-fixes`, pull request 16): what three reviews of 0.10.1 found. 0.9.0 and 0.10.2 ran on the virtual machine, good.
- Only fixes from here to 1.0.0.
- Next action (VertOurs): merge pull request 13, then 16 alone, which holds 14 and 15 (VertOurs, 2026-12-31). The acceptance on a real computer, and "Decisions waiting for VertOurs" (`docs/internal/STATE.md`).
- Blockers: none.
<!-- RESUME:END -->

Each milestone: one branch, one pull request, merged by VertOurs.

## M0 Foundation (stop point at the end)

A project that does almost nothing, with every safeguard working.

1. Verified facts in `docs/DEPENDENCIES.md`: Python, PySide6 and Qt versions in Mageia 10, package names of the needed PySide6 modules (core, gui, qml, quick, quick controls), versions and binary package names of Kirigami and qqc2-desktop-style (ADR 0007), licence of each dependency, Mageia 10 container image tag.
2. `pyproject.toml` (metadata and dependencies only), `src/` layout: `src/arcana/core/` (no Qt import, enforced by a test), `src/arcana/ui/` (QML and the Python bridge), entry point `arcana`.
3. Tool settings in their own files: `ruff.toml`, `mypy.ini` (strict), `pytest.ini`, `.coveragerc` (branch coverage, 100 % on `src/arcana/core`). These tools exclude `.claude/`.
4. `scripts/check.sh`, the single source of truth, under 2 minutes: format check, lint, strict typing, tests with coverage (the window smoke test is skipped, with a clear message, when Kirigami is missing: ADR 0007, exact way to decide in M0), qmllint when available, translations up to date, `python3 -m pytest .claude/hooks -q`, and `python3 .claude/hooks/guard.py --ci-diff origin/main` when `origin/main` exists. Helpers it calls live in `scripts/checks/`.
5. `scripts/dev-setup.sh` (idempotent): virtual environment, development dependencies, `git config core.hooksPath .githooks`. `.githooks/pre-commit` runs `scripts/check.sh`.
6. `.github/workflows/ci.yml` on every pull request and on `main`, with `fetch-depth: 0`:
   - job `check`: Ubuntu, PyPI dependencies, `QT_QPA_PLATFORM=offscreen`, runs `scripts/check.sh`: the core without Qt, and whatever does not need Kirigami;
   - job `mageia`: Mageia 10 container, runtime dependencies from Mageia repositories, tests against the system PySide6 and Kirigami, including the window smoke test, RPM build uploaded as an artifact.
7. Translation pipeline for English, French and Esperanto (ADR 0006), compatible with the `.po` workflow Mageia translators use if possible; a check fails on untranslated or obsolete strings. (Esperanto left version 1 on 2026-12-28.)
8. A minimal window: Kirigami window titled "Control Center" (translated), with an offscreen smoke test that runs in the job `mageia` (ADR 0007). The app refuses to start as root (tested). (Since M3c the title is "Arcana", in every language.)
9. `packaging/` with the RPM spec, a desktop file and AppStream metainfo (validated in CI when the tools are available).
10. README (English), CHANGELOG (Keep a Changelog), CONTRIBUTING, SECURITY, `docs/ARCHITECTURE.md`, SPDX headers on every source file.

Done when: `scripts/check.sh` is green locally and in CI, the RPM artifact is built, the PR is ready. Then STOP: VertOurs reviews the controls, merges, and relaunches.

## M1 Thin launcher, end to end

The first usable version: a launcher in the style of the current control center (VertOurs, 2026-12-18). Ugly is fine, it must work from end to end.

1. Catalog schema, loader and validation with clear errors (core, 100 % branch coverage).
2. Several categories of the current Mageia Control Center; one entry per category is enough at first. Commands verified on official Mageia sources (for example software management, network, date and time, services, disks).
3. Detection of installed tools and choice of the alternative: the one of the current desktop (`XDG_CURRENT_DESKTOP`) if it is installed, otherwise the first installed one in catalog order (rule in `docs/SPEC.md`, "Scope of version 1"). Real values of `XDG_CURRENT_DESKTOP` on Mageia 10: to verify.
4. Kirigami window: categories on the left; entries on the right, each with its icon, everyday name and one-sentence description; search field with the cursor in it at opening; launch; readable error when a launch fails.
5. Manual test checklist for VertOurs on a Mageia 10 machine.

## M2 Full catalog

1. `docs/INVENTORY.md` already holds VertOurs's decisions. Complete it from the official sources of the current control center: every entry, the tool behind it, the verified command and Mageia package. For an entry VertOurs has not decided: keep, replace with a neutral widely supported tool, or one tool per desktop, with the reason, marked "proposed". No rewriting.
2. The full catalog, with a test that validates every entry.

## M3 Polish

Four parts, each with its branch and its pull request:

- M3a: point 1, and the text "Not installed", which is hard to read with the light theme.
- M3b: point 5.
- M3c: point 2, and the title "Arcana" (VertOurs, 2026-12-28).
- M3d: points 3 and 4.

M3c, M3d and M4 were a stack of pull requests (VertOurs, 2026-12-28): each one based on the branch of the one before, merged together by VertOurs on 2026-12-29, after one acceptance test on the last branch.

1. Visual design pass: layout, system icon theme, light and dark, HiDPI.
2. Accessibility: full keyboard navigation, screen reader labels, contrast.
3. Check the Kirigami look on Plasma, GNOME and Xfce (with qqc2-desktop-style).
4. Screenshots for the README, with no personal data.
5. The setting "choose another tool" (decided for version 1 by VertOurs, 2026-12-25): replace the default tool of an entry with another installed alternative. The choice is written in a configuration file of the user; the shared catalog does not change. A "Back to the default choice" button undoes it.

## M4 Release candidate (stop point at the end)

Version 0.8.0. No new function: what the audit and the acceptance of VertOurs look at must be finished, documented, and installable on a new Mageia 10.

1. The definition of done of version 1, line by line, with its proof (`docs/internal/STATE.md`).
2. The RPM on a new system, in containers: update from the version of `main`, removal, installation beside Plasma, GNOME or Xfce alone (`scripts/rpm-lifecycle.sh`, `docs/DEPENDENCIES.md`).
3. The acceptance test made ready for one full run (`scripts/acceptance/README.md`, "A full run").
4. README and public texts: what Arcana is, how to install and remove it, what was tried on each desktop, the known limits.
5. Publication checklist for VertOurs (`docs/internal/PUBLICATION.md`): personal data, internal files, licences, the text of the release 1.0.0, the order of the steps.
6. The French texts read again, and the cleaning.
7. STOP: VertOurs decides.

## From the release candidate to 1.0.0

In this order. Each step belongs to VertOurs, except the fixes.

1. Done on 2026-12-29: the acceptance test in the virtual machine, one full run on the branch of M4 (`scripts/acceptance/README.md`, "After the sixth run"). The scenarios of Plasma were played. `gnome` and `xfce` were not: the virtual machine gave no answer after the change of session, a defect of the acceptance test.
2. Done on 2026-12-29: the merge of the stack, the pull requests of M3c, M3d and M4.
3. Done on 2026-12-29: `gnome` and `xfce` in the virtual machine, good except the dark mode (`scripts/acceptance/README.md`, "After the seventh run").
4. The freeze: only fixes from here. Opened by VertOurs on 2026-12-29 for two versions, 0.9.0 and 0.10.0 (steps 7 and 8). It began again after them.
5. Done on 2026-12-29: the audit. The acceptance of VertOurs stays to do.
6. Done on 2026-12-30: the fixes, version 0.8.1, and one full run of the acceptance test on them, thirteen scenarios of thirteen (`scripts/acceptance/README.md`, "After the eighth run").
7. Version 0.9.0, the new window (branch `feature/new-window`, ADR 0011). One full run of the acceptance test, done on 2026-12-30, thirteen scenarios of thirteen (`scripts/acceptance/README.md`, "After the ninth run"). The merge stays to do.
8. Version 0.10.0, the tools (branch `milestone/0.10.0-tools`, ADR 0012): a window to choose them, the usual ones brought by the package, an entry for the updates. Then version 0.10.1 (branch `milestone/0.10.1-acceptance`): the acceptance test also from a new Mageia that has nothing but the RPM of Arcana, played in a container, the screenshots and the documents. Then version 0.10.2 (branch `milestone/0.10.2-fixes`): what three reviews of 0.10.1 found, on the code and the security, on the window, and on the documents. One full run of the acceptance test on 0.10.2, for the three, done on 2026-12-31, fifteen scenarios of fifteen (`scripts/acceptance/README.md`, "After the tenth run"). The merges stay to do.
9. The freeze again, and the acceptance of VertOurs.
10. Version 1.0.0, in a pull request of its own; a session runs `scripts/rpm-lifecycle.sh` before the tag; then the tag `v1.0.0` and the page of the release, with the RPM that the CI built for the tagged commit.

## After version 1 (ideas, not scheduled)

VertOurs's ideas of 2026-12-18, unless a line gives another date.

- An "Advanced options / developers" module, off by default, that enables Nix for command-line tools (not studied).
- "Why this tool?" bubbles in English and French, in a small separate package, loaded only if it is installed, never in the normal package.
- A manager for NVIDIA drivers, modelled on the driver manager of Linux Mint (VertOurs, 2026-12-24; version not fixed; not studied).
- An antivirus entry, of the ClamTk kind (VertOurs, 2026-12-24; version not fixed). Tool not chosen: the README of ClamTk says that it is no longer maintained; ClamUI (Flathub) is a candidate, not tested on Mageia.
- Esperanto, complete until pull request 5, then left out of version 1 (VertOurs, 2026-12-28). `git log -- po/eo.po` finds the file; the new texts will need a translation.
- A home page with the state of the system (VertOurs, 2026-12-28; not decided, not studied).
- A Timeshift snapshot before an update or a change of driver (VertOurs, 2026-12-28; not decided, not studied).
- A page of the kernels, above remove-old-kernels, whose entry left Arcana in 0.10.0 (VertOurs, 2026-12-28; not decided, not studied).
- A failure report, with the logs and the hardware (VertOurs, 2026-12-28; not decided, not studied).
- A repair of the startup in the recovery image of GRUB (VertOurs, 2026-12-28; not decided, not studied).
- One password for all the tools: a small program of Arcana that runs as root, with a security review of its own (VertOurs, 2026-12-29; not studied).
- A tool for the hardware that is easier to read than HardDrake (VertOurs, 2026-12-29; not studied).
- A simple cleaner, between the disk usage tools and BleachBit (VertOurs, 2026-12-29; not studied).
- How often the system looks for updates, once Emporium has this setting (VertOurs, 2026-12-29; not studied).
