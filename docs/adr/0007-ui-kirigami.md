# ADR 0007: The interface uses Kirigami

Status: accepted (VertOurs, 2026-12-15)

## Context

ADR 0001 chose Python, PySide6 and QML, without choosing the QML components. VertOurs picked Kirigami, KDE's QML components, in August 2026 and confirmed it on 2026-12-15. The model for the two-column layout is Plasma's System Settings (see `docs/SPEC.md`). The control center must also look right outside Plasma.

Facts checked on 2026-12-15:

- Mageia 10 (core/release) has the source packages `kirigami` 6.22.0 and `qqc2-desktop-style` 6.22.0. The binary packages have the same names (`docs/DEPENDENCIES.md`).
- Licence of Kirigami: LGPL-2.0-or-later (https://develop.kde.org/frameworks/kirigami).
- Kirigami can be used from PySide6. Outside Plasma, the `org.kde.desktop` style gives the right look (https://develop.kde.org/docs/getting-started/kirigami/setup-python/).

Facts checked on 2026-12-23:

- The same KDE page says that Kirigami and PySide6 must be built with the same Qt version, and installs both from the distribution.
- No PyPI package of Kirigami was found. The PyPI package named "kirigami" is an unrelated tool.

## Decision

The interface uses Kirigami, with qqc2-desktop-style for the look outside Plasma. Both come from the Mageia 10 repositories.

## Consequences

- Kirigami and qqc2-desktop-style are runtime dependencies (`docs/DEPENDENCIES.md`).
- The CI job `check` (Ubuntu, PySide6 from PyPI) has no Kirigami built with the same Qt. It tests the core, which does not import Qt, and whatever does not need Kirigami.
- The window smoke test runs in the CI job `mageia`, with the system packages.
- `scripts/check.sh` skips the window smoke test when Kirigami is missing, and says so clearly in its output.
- How the checks do this (detection, skip message, qmllint without Kirigami): ADR 0008.
- The look on Plasma, GNOME and Xfce is checked at each full run of the acceptance test (`scripts/acceptance/README.md`).
