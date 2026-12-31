# ADR 0004: A launcher driven by a declarative catalog

Status: accepted (VertOurs chose "launcher first"; catalog format chosen by Claude, December 2026); format confirmed by VertOurs on 2026-12-15; choice between alternatives detailed in docs/SPEC.md (VertOurs, 2026-12-18)

## Context

VertOurs wants to start with the simplest useful thing: a launcher. No tool is rewritten. Tools will change over time (a neutral tool replacing a desktop-specific one, for instance), and that must not require code changes.

## Decision

- The catalog is a TOML file shipped with the application (read with `tomllib` from the Python standard library, no extra dependency).
- Each entry has: a stable id, a category, an English name and description (translatable), an icon name from the system icon theme (an own drawing instead since ADR 0011), a command as an argument list (never a shell string), the Mageia package that provides it, and optional per-desktop alternatives.
- The core (pure Python, no Qt) loads and validates the catalog with clear error messages, detects which tools are installed, picks the alternative for the current desktop (`XDG_CURRENT_DESKTOP`), groups by category and searches. Branch coverage of the core: 100 %.
- The UI (QML) only displays what the core provides and asks it to launch an entry.
- Launching starts a detached process without a shell. The control center never runs as root and refuses to start as root; tools that need privileges ask for them themselves.

## Consequences

- Adding or replacing a tool is a data change with a test, not a code change.
- Catalog strings go through the same translation pipeline as the interface (pipeline chosen in milestone M0, ADR 0006).
