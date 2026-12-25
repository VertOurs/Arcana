# ADR 0001: Python, PySide6 and QML (Qt 6)

Status: accepted (VertOurs, December 2026)

## Context

The project must stay maintainable without a technical guru. VertOurs ruled out GTK for this project and ruled out C++ (too dependent on a specialist). He wanted a QML prototype first, then an engine in Python.

## Decision

- User interface in QML (Qt Quick), Qt 6.
- Application code in Python 3 with PySide6 (the official Qt for Python bindings).
- A core package with no Qt import, holding all the logic; a thin UI layer on top.

## Consequences

- Runtime dependencies: Python 3 and the PySide6 modules packaged by Mageia 10 (exact package names and versions to verify in milestone M0 and record in `docs/DEPENDENCIES.md`).
- Development and CI may install PySide6 from PyPI, pinned to the version Mageia 10 ships (or the closest one), so tests match the target.
- QML linting with the qmllint shipped with PySide6, when available.
