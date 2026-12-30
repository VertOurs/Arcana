# Proposals for protected or locked files (internal, remove before publication)

The agent writes here what it cannot change itself. VertOurs decides.

## 1. Let the agent open pull requests from a cloud session (2026-12-23)

- File: `.claude/hooks/guard.py` (protected).
- Problem: in Claude Code cloud sessions, `gh pr create` fails (GitHub GraphQL is not available there, HTTP 403). The only other command, `gh api repos/VertOurs/Arcana/pulls` with fields, is refused by the guard, which keeps `gh api` read-only. So the agent can push a branch but cannot open its pull request, while `CLAUDE.md` asks for one draft pull request per milestone.
- Proposal: allow one write only, the creation of a pull request on this repository (`POST repos/VertOurs/Arcana/pulls`), with tests in `.claude/hooks/test_hooks.py`. Every other `gh api` write stays refused. Marking a pull request ready and editing its description would need the same decision.
- Decision (VertOurs, 2026-12-24): accepted, for the creation only. Marking a pull request ready, editing it, merging it and every other write stay refused. So open the pull request when the work is finished, not as a draft: only VertOurs can mark a draft ready.
- Command: `gh api repos/VertOurs/Arcana/pulls -f title='...' -f head=<your branch> -f base=main -F body=@<file> --jq .html_url`.

## 2. Start the RPM alone with the theme of Plasma too (2026-12-25)

- File: `scripts/checks/mageia-install.sh` (locked).
- Problem: this script proves that the RPM asks for everything on a bare system. On a bare system the platform theme of Plasma is absent, so CI stayed green while the window did not open on a real Plasma (`docs/DEPENDENCIES.md`, "Traps"). The tests of `mageia-build.sh` now cover this case, but with the packages of the tests, not with the RPM alone.
- Proposal: at the end of the script, install the two packages that Plasma brings, and start Arcana again. Move the lines from `status=0` to the last `echo` into a function `opens_window`, which hands its arguments over to `env`, then:

  ```bash
  opens_window
  title "The same, with the theme of Plasma"
  mageia_dnf install plasma-integration qqc2-breeze-style
  # kguiaddons would hide the error that the Breeze style gives without it.
  if rpm -q kguiaddons; then exit 1; fi
  opens_window QT_QPA_PLATFORMTHEME=kde XDG_CURRENT_DESKTOP=KDE
  ```

- Decision (VertOurs, 2026-12-28): accepted.
- Tried on 2026-12-28 in a Mageia 10 container with the RPM 0.4.0: the window stays open with the theme. With a `QGuiApplication` put back for a moment, it still opens on the bare system, and fails with the theme (`module "org.kde.guiaddons" is not installed`): only the new step sees it.

## 3. Take Esperanto out of version 1 (2026-12-28)

- Files: `scripts/checks/check_translations.py` (locked, `COMPLETE`), `CLAUDE.md` (protected, "Product rules").
- Reason: VertOurs keeps English and French for version 1.
- Decision (VertOurs, 2026-12-28): accepted.

## 4. Run the update and the removal of the RPM in the CI (2026-12-29)

- File: `scripts/checks/mageia.sh` (locked), or `.github/workflows/ci.yml` (locked).
- Problem: `scripts/rpm-lifecycle.sh` proves the update from the version of `main` and the removal of the package, in containers. It was run by hand on 2026-12-29 (all its steps passed, `docs/DEPENDENCIES.md`). Nothing runs it again: a later change of the spec file could break the update without a red check.
- Proposal: one more step in the job `mageia`, after the existing one: `bash scripts/rpm-lifecycle.sh update remove`. It needs the whole history (`fetch-depth: 0` in that job) for `origin/main`. Cost seen in this session: about four minutes, for a job that takes sixteen to eighteen of its thirty. The steps `gnome`, `xfce` and `plasma` only measure, and download up to 1 GB: by hand, before a release.
- Decision (VertOurs, 2026-12-29): refused, not in the CI. A session runs `scripts/rpm-lifecycle.sh` before the tag (`docs/internal/PUBLICATION.md`, point 5).

## 5. Take the section "Central state" out of `CLAUDE.md` with version 1.0.0 (2026-12-29)

- File: `CLAUDE.md` (protected).
- Reason: that section names a private repository of the owner and its file (`docs/internal/PUBLICATION.md`, point 2).
- Decision (VertOurs, 2026-12-29): accepted, in the pull request of 1.0.0, not before. Everything else stays, `.claude/hooks/` included.
- Left to settle in that pull request: the agent cannot change a protected file, so this change needs VertOurs. And `CLAUDE.md` points to `docs/internal/STATE.md` and `docs/internal/PROPOSALS.md` in other sections, which go with `docs/internal/` in the same pull request.

## 6. Repair the CI, and what the audit asks in the locked files (2026-12-29)

- Files: `scripts/checks/mageia-install.sh`, `scripts/checks/check_spdx.py`, `.github/workflows/ci.yml` (locked), `.claude/hooks/guard.py`, `test_hooks.py`, `.claude/locked-paths.txt`, `CLAUDE.md` (protected).
- Problem: Mageia now installs kguiaddons with the Breeze style, and two checks refused it: no pull request could be green. The other changes are in the same kind of files, so they come together, for one merge by the administrator.
- Decision (VertOurs, 2026-12-29): accepted.
  - The checks no longer ask for a system without kguiaddons (`docs/DEPENDENCIES.md`, "Traps").
  - The CI also runs once a week on `main`: a change of Mageia is seen without waiting for a pull request.
  - Only a run of `main` gives the file `arcana-rpm`. The one of a pull request is named `arcana-rpm-trial`.
  - On `main`, the job `attest` signs the RPM (an attestation of GitHub: this file comes from this repository, and from this commit). It cannot be tried before the merge: it only runs on `main`. If it does not work, the sum of the file alone, as planned before.
  - The licence check reads the whole SPDX expression, not only its first word.
  - `.github/**` is protected, new files included. `packaging/ci/image.txt` and `mageia.repo` are locked.

## 7. More time for the job `mageia` (2026-12-30)

- File: `.github/workflows/ci.yml` (protected).
- Problem: the job stops after 30 minutes (`timeout-minutes: 30`). It took 18.5 minutes for 0.8.1. The window of 0.9.0 is tested in two views: 26 minutes of tests in the session of Claude, about 23 expected in the CI, to which the packages and the RPM add four to five. The tests of 0.10.0 will add more, and a slow day of the runners would be red for nothing.
- Proposal: `timeout-minutes: 45` for that job. It changes nothing in what is tested.
- Decision (VertOurs): waiting.
