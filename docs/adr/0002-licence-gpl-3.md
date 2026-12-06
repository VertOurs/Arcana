# ADR 0002: Licence GPL-3.0-or-later

Status: accepted (chosen by Claude on Raf's delegation, December 2026; Raf may change it before the repository goes public)

## Context

The project is a free software tool for a community distribution, meant to be adoptable by Mageia. PySide6 is available under LGPL-3.0 (or GPL), which is compatible with GPL-3.0. No commercial use is planned.

## Decision

GPL-3.0-or-later for the whole project. Every source file carries an SPDX header: `SPDX-License-Identifier: GPL-3.0-or-later`.

## Consequences

- `LICENSE` holds the GPL-3.0 text; GitHub detects it.
- Any added dependency must be compatible with GPL-3.0 (check its licence on the official source and record it in `docs/DEPENDENCIES.md`).
