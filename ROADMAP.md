# Roadmap

<!-- RESUME:START -->
**Resume** (updated 2026-12-06)

- Current milestone: M0 Foundation, not started.
- Next action: verify on official Mageia sources the versions and package names of Python 3, PySide6 and Qt 6 in Mageia 10, and the Mageia 10 container tag; record them in `docs/DEPENDENCIES.md`.
- Blockers: none.
<!-- RESUME:END -->

Each milestone: one branch, one pull request, merged by Raf.

## M0 Foundation (stop point at the end)

A project that does almost nothing, with every safeguard working.

1. Verified facts in `docs/DEPENDENCIES.md`: Python, PySide6 and Qt versions in Mageia 10, package names of the needed PySide6 modules (core, gui, qml, quick, quick controls), licence of each dependency, Mageia 10 container image tag.
2. `pyproject.toml` (metadata and dependencies only), `src/` layout: `src/cca/core/` (no Qt import, enforced by a test), `src/cca/ui/` (QML and the Python bridge), entry point `cca`.
3. Tool settings in their own files: `ruff.toml`, `mypy.ini` (strict), `pytest.ini`, `.coveragerc` (branch coverage, 100 % on `src/cca/core`). These tools exclude `.claude/`.
4. `scripts/check.sh`, the single source of truth, under 2 minutes: format check, lint, strict typing, tests with coverage, qmllint when available, translations up to date, `python3 -m pytest .claude/hooks -q`, and `python3 .claude/hooks/guard.py --ci-diff origin/main` when `origin/main` exists. Helpers it calls live in `scripts/checks/`.
5. `scripts/dev-setup.sh` (idempotent): virtual environment, development dependencies, `git config core.hooksPath .githooks`. `.githooks/pre-commit` runs `scripts/check.sh`.
6. `.github/workflows/ci.yml` on every pull request and on `main`, with `fetch-depth: 0`:
   - job `check`: Ubuntu, PyPI dependencies, `QT_QPA_PLATFORM=offscreen`, runs `scripts/check.sh`;
   - job `mageia`: Mageia 10 container, runtime dependencies from Mageia repositories, tests against the system PySide6, RPM build uploaded as an artifact.
7. Translation pipeline for English, French and Esperanto (ADR 0006), compatible with the `.po` workflow Mageia translators use if possible; a check fails on untranslated or obsolete strings.
8. A minimal window: QML window titled "Control Center" (translated), with an offscreen smoke test. The app refuses to start as root (tested).
9. `packaging/` with the RPM spec, a desktop file and AppStream metainfo (validated in CI when the tools are available).
10. README (English), CHANGELOG (Keep a Changelog), CONTRIBUTING, SECURITY, `docs/ARCHITECTURE.md`, SPDX headers on every source file.

Done when: `scripts/check.sh` is green locally and in CI, the RPM artifact is built, the PR is ready. Then STOP: Raf reviews the controls, merges, and relaunches.

## M1 Thin launcher, end to end

Ugly is fine, it must work from end to end.

1. Catalog schema, loader and validation with clear errors (core, 100 % branch coverage).
2. Five real entries from the current Mageia Control Center, with commands verified on official Mageia sources (for example software management, network, date and time, services, disks).
3. Detection of installed tools and choice of the per-desktop alternative.
4. QML window: categories, grid of entries, search field, launch, readable error when a launch fails.
5. Manual test checklist for Raf on his Mageia 10 machine.

## M2 Full catalog

1. `docs/INVENTORY.md` already holds Raf's decisions. Complete it from the official sources of the current control center: every entry, the tool behind it, the verified command and Mageia package. For an entry Raf has not decided: keep, replace with a neutral widely supported tool, or one tool per desktop, with the reason, marked "proposed". No rewriting.
2. The full catalog, with a test that validates every entry.

## M3 Polish

1. Visual design pass: layout, system icon theme, light and dark, HiDPI.
2. Accessibility: full keyboard navigation, screen reader labels, contrast.
3. Choice between plain Qt Quick Controls and a component library (ADR), with desktop neutrality as the main criterion.
4. Screenshots for the README, with no personal data.

## M4 Release candidate (stop point at the end)

1. RPM install test checklist on a fresh Mageia 10 (Plasma, GNOME, Xfce).
2. Publication checklist ready: no personal data in files or history, internal files listed for removal, README with screenshot, CHANGELOG with a version number.
3. STOP: Raf decides on tag, release and visibility.
