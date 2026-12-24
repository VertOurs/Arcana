# ADR 0008: How the checks and the CI work

Status: proposed (Claude, 2026-12-24)

## Context

ADR 0003 asks for two CI jobs, and ADR 0007 leaves open how to test without Kirigami. The control files become read-only for the agent after M0 (ADR 0005), so they must not hold what changes often. The agent and any contributor should be able to run the same thing as the CI.

## Decision

Two jobs, both in containers, so that both can be repeated on a computer with Docker:

- `check` runs `scripts/check.sh` in the official `python:3.13-trixie` image (Debian, on an Ubuntu runner), with PySide6 from PyPI. Python 3.13 is the version of Mageia 10. Packages install directly because the container runs as root.
- `mageia` runs `scripts/checks/mageia.sh`, in two containers of the official Mageia 10 image:
  1. tests with the packages of Mageia (window included), full qmllint, RPM build, rpmlint;
  2. a new container where only the RPM is installed, without optional packages. Arcana must refuse root, then keep its window open for 15 seconds as an ordinary user. This proves that the spec file asks for everything.

Without Kirigami, the window test is skipped and qmllint checks only the syntax. `scripts/check.sh` lists every skipped check at its end. In the job `mageia`, `ARCANA_REQUIRE_KIRIGAMI=1` turns these skips into errors.

What changes often is not locked: `packaging/ci/` holds the package lists, the image digest, the mirrors and the rpmlint settings; `requirements-*.txt` hold the versions of the development tools.

CI runs on pushes to `main` and `milestone/**`, on pull requests, and by hand. A pull request from a `milestone/**` branch of this repository does not run it a second time: the results of the push show on the pull request.

## Consequences

- The PySide6 of PyPI and the one of Mageia have the same version (6.10.0). When Mageia updates it, change `requirements-qt.txt`.
- The pull request of a milestone is tested as it is on its branch, not merged with `main`. If `main` moved since, merge it into the branch first.
- The actions are pinned by commit. Updating them means changing a locked file.
- The job `mageia` depends on two mirrors. If both are down, it fails without any fault in the code.
