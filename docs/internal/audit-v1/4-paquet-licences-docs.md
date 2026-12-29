# Audit V1, review 4 of 4: RPM package, licences, documentation and name

Status: in progress

- Axis: RPM package, licences, documentation and name.
- Commit examined: `30f01f7a028f29c21102b61cd3cc8426f63634fd` (`origin/main`).
- Date: 2026-12-29.
- Verdict: not written yet.

## Progress (for a resumed session)

Done: step 0; every document of step 0.3 read; `scripts/dev-setup.sh` (needed the gettext tools first); `scripts/checks/mageia.sh` run in a new container; the catalog compared with the repositories (83 alternatives); `rpmlint`; the RPM read with `rpm -qp`; the name in PyPI, Flathub, Fedora, Debian, Arch and Mageia 10 core; the page of the Mageia licence.

Running or still to do: `scripts/rpm-lifecycle.sh` (steps remove, plasma, gnome, xfce), a second RPM 1.0.0 (update, downgrade, reinstall), the desktop and AppStream files in a container, CONTRIBUTING to the letter, the list of the pull request of 1.0.0, the report itself.

## Findings confirmed so far (short notes, the final format comes at the end)

1. The CI of `main` is red since 2026-12-29 17:55 UTC (run 52579920553, job `mageia`). Cause, reproduced in a new container: Mageia published `qqc2-breeze-style-6.5.5-1.1.mga10` in core/updates, which now requires `kguiaddons`; 14 tests of `tests/ui/` stop in their fixture ("kguiaddons is installed"), and `scripts/checks/mageia-install.sh` would stop too (`if rpm -q kguiaddons; then exit 1; fi`). No `arcana-rpm` file exists for the commit of `main`.
2. `bash scripts/rpm-lifecycle.sh` with its default `OLD_REF` fails at the step `update` on `main`: old and new are both `arcana-0.8.0-1.mga10`, dnf says "Nothing to do".
3. `ROADMAP.md` (resume block) and `docs/internal/STATE.md` still say that the pull request of `chore/acceptance-other-desktops` is open: it is merged (`30f01f7`), and no pull request is open.
4. Four files carry `GPL-2.0-or-later AND BSD-3-Clause`, the documents say two.
5. PyPI has a project named `arcana` (not looked at on 2026-12-15); the RPM provides `python3dist(arcana)`.
6. The catalog: every command, package and file of `needs` exists in Mageia 10 core (release and updates). No gap that breaks an entry.
7. rpmlint 1.11: no error, ten warnings, as `docs/ARCHITECTURE.md` says.
8. Not verified: the packaging policy on the wiki of Mageia (a browser check stops automated reading); INPI, EUIPO and TMview (no answer from here).
