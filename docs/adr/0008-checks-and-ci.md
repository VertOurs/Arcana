# ADR 0008: How the checks and the CI work

Status: accepted (VertOurs, 2026-12-28; written by Claude on 2026-12-24; Plasma and real tools: 2026-12-25)

## Context

ADR 0003 asks for two CI jobs, and ADR 0007 leaves open how to test without Kirigami. The control files become read-only for the agent after M0 (ADR 0005), so they must not hold what changes often. The agent and any contributor should be able to run the same thing as the CI.

## Decision

Two jobs, both in containers, so that both can be repeated on a computer with Docker:

- `check` runs `scripts/check.sh` in the official `python:3.13-trixie` image (Debian, on an Ubuntu runner), with PySide6 from PyPI. Python 3.13 is the version of Mageia 10. Packages install directly because the container runs as root.
- `mageia` runs `scripts/checks/mageia.sh`, in two containers of the official Mageia 10 image:
  1. tests with the packages of Mageia (window included, also with the theme of Plasma), tests with real tools, full qmllint, RPM build, rpmlint;
  2. a new container where only the RPM is installed, without optional packages. Arcana must refuse root, then keep its window open for 15 seconds as an ordinary user, a second time with the theme of Plasma installed (2026-12-29). This proves that the spec file asks for everything.

Without Kirigami, the window test is skipped and qmllint checks only the syntax. `scripts/check.sh` lists every skipped check at its end. In the job `mageia`, `ARCANA_REQUIRE_KIRIGAMI=1` turns these skips into errors.

The tests with real tools (`tests/ui/test_real_tools.py`) start KWin without a screen (`kwin_wayland --virtual`), with a session bus, a home and settings of their own. Arcana runs there on Wayland, opens the date and network settings of Plasma and BleachBit through the search and Enter, and must take over without a message when each one closes. A tool must also stay open when Arcana closes. These tools need no password. The tools behind a password window, and SystemdGenie, which crashes without systemd (signal 11 in the container), are left to the acceptance test in a virtual machine (`scripts/acceptance/`). These tests wait for a state, never for a fixed time: one that fails at random must be removed, not repeated.

The acceptance test (`scripts/acceptance/`, 2026-12-25) is started by hand on the computer that hosts the virtual machine, never by the CI: the CI has no virtual machine with Plasma. Its engine comes from Emporium. The CI checks the test itself: the host script against a fake VBoxManage (`tests/acceptance/`), and each scenario in a KWin without a screen, with a fake host and a fake password window (`tests/ui/test_scenarios.py`). It ran on the VM for the first time on 2026-12-25 (`scripts/acceptance/README.md`).

What changes often is not locked: `packaging/ci/` holds the package lists and the rpmlint settings; `requirements-*.txt` hold the versions of the development tools. The image digest and the mirrors, in the same folder, are locked since 2026-12-29: the RPM is built with them.

A third job, `test`, succeeds only when both succeed. The rules of the branch `main` on GitHub require this one, so jobs can be added or renamed without changing the rules.

A fourth job, `attest` (2026-12-29), runs on `main` only, after `test`: GitHub signs the RPM, so that anyone can check that it comes from this repository, and from which commit. The rules of `main` do not require it. Only `main` gives the file `arcana-rpm`; elsewhere its name is `arcana-rpm-trial`.

CI runs on pushes to `main` and `milestone/**`, on pull requests, by hand, and once a week on `main` (2026-12-29): Mageia had changed a package, and only the next push showed it. A pull request from a `milestone/**` branch runs it twice: once for the branch, once for the branch merged with `main`. Until December 2026 the second run was skipped, but GitHub counts a skipped job as a success, so it could not protect `main`.

## Consequences

- The PySide6 of PyPI and the one of Mageia have the same version (6.10.0). When Mageia updates it, change `requirements-qt.txt`.
- The actions are pinned by commit. Dependabot proposes their updates each month. They change a locked file, so the guard refuses them: VertOurs reads them, then merges past the rules.
- The job `mageia` depends on two mirrors. If both are down, it fails without any fault in the code.
