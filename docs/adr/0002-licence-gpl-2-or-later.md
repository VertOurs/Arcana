# ADR 0002: Licence GPL-2.0-or-later

Status: accepted (VertOurs, December 2026: stay compatible with the current Mageia Control Center and work within Mageia's framework)

## Context

The project is a free software tool for a community distribution, meant to be adoptable by Mageia. VertOurs wants it to fit Mageia's own framework rather than start something apart. The current control center (drakconf) is GPLv2+ according to the Mageia application database (madb.mageia.org). PySide6 is available under LGPL-3.0: the FSF licence list states that LGPLv3 is not compatible with GPLv2 alone, but is with GPLv2-or-later, because the "or later" clause allows the combination under GPLv3.

## Decision

GPL-2.0-or-later for the whole project. Every source file carries an SPDX header: `SPDX-License-Identifier: GPL-2.0-or-later`.

## Consequences

- `LICENSE` holds the GPL-2.0 text; GitHub detects it.
- Never drop the "or later" clause: without it, the combination with PySide6 (LGPL-3.0) would not be allowed.
- Any added dependency must be compatible with GPL-2.0-or-later (check its licence on the official source and record it in `docs/DEPENDENCIES.md`).
