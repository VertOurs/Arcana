# Publication checklist (internal, remove before publication)

For VertOurs, to tick. Written by Claude on 2026-12-29, at the end of milestone M4 (version 0.8.0). Every fact below was looked at that day, on the branch `milestone/m4-release-candidate`. Nothing here was removed or changed by Claude: each line is a decision of the owner. Updated the same day, after the merge of the stack, with the sixth run of the acceptance test and the decisions of the owner on points 2 and 5; and on 2026-12-30: the seventh run in point 4 (version 0.8.1), then the eighth run, the drawings and the new steps (version 0.9.0); and on 2026-12-31: the pictures, the text of the release and the steps (version 0.10.1).

One fact first: **the repository is already public** (GitHub answers `visibility: public`, 2026-12-29). So the internal files below can be read by anyone today, and "publication" means the release 1.0.0, not the visibility.

## 1. Personal data

- [ ] **Authors of the commits.** `scripts/checks/check_identities.py` passes. Read by Claude too, on every branch of the repository and on the heads of the pull requests 2 to 5: three identities only, `Claude <noreply@anthropic.com>`, `VertOurs <...+VertOurs@users.noreply.github.com>` and `GitHub <noreply@github.com>`.
- [ ] **History.** In every version of every file, and in every commit message: no address other than noreply ones and examples of tests (`jane@example.org`), no home folder other than `/home/tester` (containers) and `/home/vertours` (the fake VM of the tests).
- [ ] **Commit messages.** The commits of the branches end with a link to the Claude session that wrote them and the name of the assistant (`Claude-Session:`, `Co-Authored-By:`); 34 such lines are in the messages of `main`. The link opens for nobody else. To keep or not in the squashed commits of the next merges: the owner writes the message of each merge.
- [ ] **Files.** No name of a person, no address, no name of a real computer. "VertOurs" and the user `vertours` of the VM are the pseudonym. The only other project of the owner that the public files name is Emporium; `CLAUDE.md` and `.claude/hooks/` also name the private repository of the state (point 2).
- [ ] **Pictures.** `docs/screenshots/`: six pictures, taken again for 0.10.1, in containers with fake commands. No account, no computer name, no wallpaper, no logo of Mageia. No text in their metadata.
- [ ] **The reports of the acceptance test** are not in the repository. Before sharing one: its first lines ask to check that no picture shows an account.

## 2. Internal files: keep or remove

**Decision (VertOurs, 2026-12-29): the recommendations below are accepted.** In the pull request of 1.0.0: `docs/internal/` goes, and the section "Central state" of `CLAUDE.md`. Everything else stays, `.claude/hooks/` included, with the name that they hold. Nothing is removed before that pull request.

Recommendation of Claude and its reason. Removing a file from `main` does not remove it from the history: these files hold no personal data and no secret, so the history can stay.

| File | Recommendation | Reason |
|---|---|---|
| `docs/internal/STATE.md` | Remove with the pull request of 1.0.0 | A work log: plans, review lists, decisions that wait. Its first line asks for it. What a user needs is in the README, and what a contributor needs in `docs/` |
| `docs/internal/PROPOSALS.md` | Remove | The same. The decisions it led to are in the code and in the ADRs |
| `docs/internal/LAUNCH_PROMPT.md` | Remove | The prompts of the first sessions, in French. Nothing a reader of the project uses |
| `docs/internal/PUBLICATION.md` | Remove, last | This file, once ticked. The text of the release (point 4) goes to the page of the release |
| `CLAUDE.md` | Keep, without its section "Central state" | ADR 0005 presents the autonomous agent and its safeguards as a part of the project, and `scripts/check.sh` tests them. But "Central state" names a private repository of the owner, and its file. Protected: only VertOurs can change it (`docs/internal/PROPOSALS.md`, 5). It also points to `docs/internal/STATE.md` and `docs/internal/PROPOSALS.md`: to rewrite when they go |
| `.claude/settings.json`, `.claude/locked-paths.txt` | Keep | The rules that ADR 0005 and `CONTRIBUTING.md` describe. The CI reads the list of the locked files |
| `.claude/hooks/guard.py`, `test_hooks.py` | Keep as they are | `scripts/check.sh` runs them at each commit. They name the private repository of the state (the only push to a `main` that the agent may do): the name tells that the repository exists, nothing of its content. Decided on 2026-12-29: the name stays |
| `.claude/hooks/session_start.py`, `stop_check.py` | Keep | Same folder, same reason |
| `docs/adr/0005-autonomous-agent-with-safeguards.md` | Keep | A decision of the project, public like the others |
| `ROADMAP.md` | Keep, with a new resume block | Its block "Resume" speaks to the agent ("Next action (Claude)"). After 1.0.0: the state of the release, and the ideas for later |
| `scripts/acceptance/` (names `Mageia-arcana`, `arcana-base-1`, user `vertours`, folders `~/arcana-vm-acceptance` and `~/.config/arcana-vm-acceptance`) | Keep as they are | Default values that an option changes (`--vm`, `--snapshot`, `--user`, `--out`, `--password-file`). They name no real computer: the VM is named after the project, the user after the pseudonym. The password is in no file of the repository, and a test checks that it reaches no log |
| `docs/data/*.tsv` | Keep | Raw lists of commands, packages and maintainers of Mageia (their public pseudonyms, from Mageia's own database), which `docs/INVENTORY.md` quotes |
| `.github/dependabot.yml`, the templates | Keep | Public by nature |

Public files that point to an internal one, to change in the same pull request if the internal ones go: `ROADMAP.md` (resume block), `CLAUDE.md`. Nothing else: `docs/INVENTORY.md` no longer does.

## 3. Licences

- [ ] **SPDX headers.** `scripts/checks/check_spdx.py` passes: every source file has one. Markdown files, pictures and data files have none, by the rule of that script. Three kinds of headers exist: `GPL-2.0-or-later` everywhere, `CC0-1.0` for the AppStream file, `GPL-2.0-or-later AND BSD-3-Clause` for the two shell scripts of the acceptance test.
- [ ] **Licence texts.** `LICENSE` is the GPL, version 2. `LICENSES/BSD-3-Clause.txt` is there for the two scripts that come from Emporium, by the same author. The text of CC0-1.0 is not in the repository: one file uses it, and names it. To add as `LICENSES/CC0-1.0.txt` if the owner wants every licence in the tree (the REUSE convention): a decision of the owner, nothing asks for it today.
- [ ] **Code from outside.** One reuse, declared in its pull request and in the headers of the files: `scripts/acceptance/vm-acceptance.sh` and `vm-acceptance-guest.sh`, from Emporium, commit cb6c3e1, BSD-3-Clause. Nothing else: no translation was taken from drakconf (`docs/SPEC.md`).
- [ ] **Drawings.** `src/arcana/ui/images/` and `packaging/io.github.vertours.Arcana.svg`: made for Arcana, GPL-2.0-or-later, with their SPDX header (`scripts/checks/check_spdx.py`). Nothing comes from another project.
- [ ] **Dependencies.** `docs/DEPENDENCIES.md`, "Licences": read in the sources on 2026-12-24, all compatible. PySide6 and Qt are LGPL-3.0 or GPL-2.0: Arcana uses them, it does not copy them. dnfdragora (GPL-3.0-or-later) and breeze-common are separate packages that the RPM only recommends, and so are the tools of each desktop ("The tools", in the same file).
- [ ] **Screenshots.** They show icons and fonts of Mageia 10 packages, as any picture of a desktop does: Breeze (RPM tag: LGPLv3), Adwaita (GPLv2+), elementary-xfce (GPLv2 and LGPLv2+), the fonts Noto Sans and Adwaita Sans (OFL). These are the tags of the packages, read on 2026-12-29, not the sources: to verify if the owner wants more than that. No file of these themes is in the repository.
- [ ] **GitHub** shows "GPL-2.0" for the repository: it reads the text of `LICENSE`, which cannot say "or later". The README, the spec file and the SPDX headers say GPL-2.0-or-later.

## 4. The text of the release 1.0.0

For the page of the releases of GitHub. To adjust after the acceptance test and the audit: the table of the desktops, above all. It says what ran on 2026-12-31, and nothing more, the same as in `README.md`: to write again after the run of the last version on the virtual machine. The name of the file follows the version.

```markdown
Arcana is an unofficial control center for Mageia 10: one native window that finds and opens the settings of the system. It is not made, supported or endorsed by the Mageia project: please report its problems here, not to Mageia.

## What it does

- Twenty-eight entries in six categories: software, network, screen, keyboard and mouse, users, language, printers, disks, backups, logs and more.
- It rewrites no tool. Each entry opens the tool of your desktop when there is one (Plasma, GNOME, Xfce, MATE, LXQt, Cinnamon), otherwise the one of Mageia or a widely used one.
- Search by everyday words: "wifi", "clean", or the old name "diskdrake".
- The usual tools come with it. One that is not installed stays visible, with a button "Install", and opens by itself once it is there. A padlock shows what asks for a password.
- Two views, cards or a list, with drawings made for Arcana.
- A window to choose the tools, when several can do the same task.
- Keyboard, screen reader, light and dark. English and French.

## Install it

Download `arcana-1.0.0-1.mga10.noarch.rpm` below. Then, as root, in the folder of the download:

    dnf install ./arcana-1.0.0-1.mga10.noarch.rpm

dnf warns that it skipped the OpenPGP checks: the package is not signed, and does not come from the repositories of Mageia. Two other ways to check the file: its SHA-256 sum is `<sum of the file>` (`sha256sum`), and `gh attestation verify arcana-1.0.0-1.mga10.noarch.rpm --repo VertOurs/Arcana` says that the CI of this repository built it, and from which commit.

Start "Arcana" from the menu, or `arcana` in a terminal, as an ordinary user. Arcana refuses to run as root: the tools it opens ask for the administrator password themselves.

With it come Qt 6 for Python, Kirigami, dnfdragora and breeze-common, and the usual tools that a new Mageia does not have, for your desktop. On a new Mageia with Plasma: about 70 packages, 37 MiB to download, 138 MiB on the disk. On a small system without Qt, GNOME or Xfce alone: up to 190 packages and 400 MiB. To leave out what Arcana can do without: `--setopt=install_weak_deps=False`. A double-click on the file works too, but leaves out most of the tools of your desktop: the button "Install" of Arcana brings them.

On Plasma, a service that announces the computer on the local network, Avahi, comes with the tool for the printers: `SECURITY.md`.

To remove it: `dnf remove arcana`, as root. The tools that came with it go too, dnf shows the list first; `dnf mark user <package>` keeps one. Your choices stay in `~/.config/arcana`.

## What was tried

| Desktop | How |
|---|---|
| Plasma | In a Mageia 10 virtual machine (version 0.9.0): started from the menu in light and in dark, the password window, the keyboard, the screen reader, the choice of another tool, and 27 of the 28 entries opened and closed. In a container with a whole Plasma session (version 0.10.1): the same, from a new Mageia that has nothing but this package, with the updates and the button "Install". The entry that does not open is the firewall (a defect of Mageia, below) |
| GNOME, Xfce | In the same virtual machine (version 0.9.0), in a session of each: the window, each category, "Date and time", light and dark. In the tests of each version, without a screen: the same window, the keyboard, light and dark |
| MATE, LXQt, Cinnamon | In containers only: Arcana opened once on each, their tools one by one |

## Known limits

- The firewall of Mageia 10 does not open, from Arcana or from anywhere else, for an ordinary user: a defect of Mageia, already reported to Mageia.
- With a screen reader, SystemdGenie, the second tool of "System services", crashes when its window is closed, and Arcana says so: a defect of Qt or of SystemdGenie.
- In the Wayland sessions of Xfce and LXQt, the tools of Mageia that run as root cannot open a window. Arcana says so, and to use an X11 session.
- "Printers" on Plasma first says that the print services are not available: Mageia leaves them off. Switch `cups` on in "System services".
- "System logs" on Plasma shows an ordinary user the messages of their own session only.
- Emporium is not published yet. Arcana works without it: the entries of the software open the tools of Mageia, and the button "Install" opens dnfdragora.
- "Software sources" then sets the sources of rpmdrake and Mageia Update. dnfdragora has its own list, in its menu "Repository Management".
- English and French only.
- Outside Plasma, the dark mode needs the package breeze-common, installed with Arcana by default. On LXQt the window stays light.

Licence: GPL-2.0-or-later. The changes: `CHANGELOG.md`.
```

## 5. The steps of the owner, in order

1. [x] **The acceptance test in the virtual machine**, on the branch of M4 (`scripts/acceptance/README.md`, "After the sixth run"): done on 2026-12-29 for the scenarios of Plasma. `gnome` and `xfce` were not played: step 3.
2. [x] **Merge the stack**: the pull requests of M3c, M3d and M4. Done on 2026-12-29.
3. [x] **`gnome` and `xfce` in the virtual machine**: the seventh run (2026-12-29, 0.8.0), then the eighth and the ninth (2026-12-30, 0.8.1 and 0.9.0), full runs, thirteen scenarios of thirteen.
4. [x] **Freeze**: opened by the owner on 2026-12-29 for 0.9.0 (the window) and 0.10.0 (the tools), each to be played on the virtual machine before its merge. Since 0.10.1, only fixes.
5. [ ] **The acceptance of the owner** ("Review" in `docs/internal/STATE.md`) **and the audit.**
6. [ ] **The fixes**, each in its pull request.
7. [ ] **The pull request of 1.0.0**: the version in `src/arcana/__init__.py` and `packaging/arcana.spec`; a section `[1.0.0]` with its date in `CHANGELOG.md`; in `README.md`, the status, the table of the desktops and the address of the download (the page of the releases); "Supported versions" in `SECURITY.md` and "Versions" in `CONTRIBUTING.md`; the internal files of point 2 (`docs/internal/` goes, and the section "Central state" of `CLAUDE.md`, a protected file: `docs/internal/PROPOSALS.md`, 5). `scripts/checks/check_versions.py` tells when one of them disagrees.
8. [ ] **Before the tag**: a Claude session runs `bash scripts/rpm-lifecycle.sh`, with Docker, on the commit of that pull request (the update from the last version, the removal, the three desktops), and gives its result. It is not in the CI (VertOurs, 2026-12-29; `docs/internal/PROPOSALS.md`, 4).
9. [ ] **Merge it**, and wait for the CI of that commit on `main`: the job `test` green.
10. [ ] **The tag** `v1.0.0`, signed, on that commit. A tag starts no CI: the RPM is the one of the commit.
11. [ ] **The RPM**: download the file `arcana-rpm` of that run of the CI, unzip it, check `rpm -qp` (`arcana-1.0.0-1.mga10`), and compute `sha256sum`. Check its proof of origin too, once the job `attest` has worked on `main`: `gh attestation verify arcana-1.0.0-1.mga10.noarch.rpm --repo VertOurs/Arcana`. The CI keeps its files for a limited time: the release keeps them for good.
12. [ ] **The page of the release**, from the tag: title "Arcana 1.0.0", the text of point 4 with the sum, the two files of `arcana-rpm` attached (the package and its source package). Not a pre-release.
13. [ ] **After**: nothing is sent to Mageia by this project without a decision of the owner (forum, mailing list, bug tracker).
