# ADR 0003: Mageia 10 only, distributed as an RPM

Status: accepted (VertOurs, December 2026)

## Context

The control center targets Mageia exclusively. It needs direct access to the host's tools and desktop files, which rules out sandboxed formats.

## Decision

- Supported platform: Mageia 10 (x86_64 first).
- Distribution: an RPM built from a spec file in `packaging/`, following Mageia packaging conventions.
- The RPM is built in CI inside a Mageia 10 container and uploaded as a build artifact.
- No Flatpak, no Snap, no AppImage.
- Developers can run it from source.

## Consequences

- CI has two jobs: `check` (fast, PyPI dependencies, headless Qt) and `mageia` (Mageia 10 container, system packages, tests and RPM build).
- The exact Mageia 10 container image tag must be verified in milestone M0 (official image on Docker Hub).
