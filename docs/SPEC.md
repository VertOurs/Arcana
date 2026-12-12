# Specification: CCA, a new control center for Mageia

Name: CCA, for "Centre de Contrôle Alternatif" (Raf, December 2026). The name avoids the word "Mageia" because the project is unofficial. Python package and command: `cca`. The repository keeps the name `ccm`.

## Goal

Replace the current Mageia Control Center (drakconf: Perl and GTK, with a recurring WebKit2 problem) with a modern, good-looking control center built with Qt 6, that gathers the system settings of Mageia 10 in one native window.

It does not reinvent anything: it finds and launches existing tools, preferring widely supported ones, so that maintenance stays light.

## Audience

- Mageia 10 users, whatever their desktop (Plasma, GNOME, Xfce, MATE, LXQt, Cinnamon and others).
- Mageia packagers who may one day adopt it.

The project is unofficial. If Mageia adopts it, good; otherwise it is a portfolio project. Either way it must be of publishable quality.

## Principles

1. Maintainable without a guru: every choice must be understandable and fixable by an ordinary Python developer.
2. No rewriting of tools. Mageia-specific tools without an equivalent are kept as they are.
3. Desktop-neutral tools first (for example GParted rather than a desktop-specific disk tool). One tool per desktop only when no neutral one exists.
4. No duplication of the desktop's own settings.
5. Native windows only, no web interface.
6. Data-driven: adding or replacing a tool means editing the catalog, not the code.
7. A retired tool keeps its entry: the entry opens the matching setting of the current desktop, or the replacement tool. Tools that do not work are removed clearly.

## Scope of version 1 (the launcher)

- A catalog of entries (tool, category, name, icon, command, desktop-specific alternatives, Mageia package) stored in a data file.
- The catalog follows Raf's tool decisions in `docs/INVENTORY.md`.
- A window showing entries by category, with a search field.
- A missing tool is never hidden: its entry offers to install the Mageia package that provides it, as the current control center does (its `progs.conf` mechanism; check it on the official sources). The installation goes through Mageia's own tools, which ask for privileges themselves.
- The right alternative is picked for the current desktop.
- Launching a tool starts it as a separate process; launch errors are shown clearly.
- Full keyboard navigation, screen reader labels, light and dark themes, HiDPI.
- Translations: English, French, Esperanto.
- An RPM package for Mageia 10, built in CI.

## Out of scope for version 1

- Rewriting any tool, including the drak* tools (planned rewrites after version 1 are listed in `docs/INVENTORY.md`).
- The installer.
- Matching GTK and Qt themes (important, but a separate project).
- A software store replacing rpmdrake (separate project, not decided).
- Any web interface (Cockpit was ruled out).
- A desktop layout switcher (idea, not decided).

## Definition of done for version 1

- The RPM installs on a fresh Mageia 10 and the control center opens on Plasma, GNOME and Xfce.
- Every catalog entry that is installed launches correctly (manual checklist run by Raf).
- English, French and Esperanto are complete.
- `scripts/check.sh` is green locally and in CI.
- README with a screenshot, CHANGELOG with a version number. Raf creates the tag and the release.

## Open questions

- Commands and Mageia package names of every entry in `docs/INVENTORY.md` (verified in milestone M2).
- Entries of the current control center that `docs/INVENTORY.md` does not decide yet (milestone M2 proposes a conservative choice, marked "proposed").
