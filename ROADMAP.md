# Roadmap

<!-- RESUME:START -->
**Resume** (updated 2026-12-31)

- Version 1.0.0 is the first published version (`CHANGELOG.md`).
- Next action (VertOurs): choose what the next version holds, in "After version 1" below. Until then, only fixes go in.
- Blockers: none.
<!-- RESUME:END -->

What Arcana is and what is out of scope: `docs/SPEC.md`. Why it is made this way: `docs/adr/`.

## Waiting for VertOurs

Proposals for the protected or locked files: in `scripts/checks/check_versions.py`, the first lines say that the changelog and the AppStream file may have no version yet, "nothing released". Not true any more. Only a comment: nothing depends on it.

To confirm: what follows was chosen by Claude and applied. Each choice is easy to take back, and is explained in the document named beside it.

- The first tool of an entry is the one of the desktop, then the one of Mageia, then a neutral one (ADR 0012; `docs/SPEC.md`, principle 3).
- The tools that the package recommends: Timeshift on every desktop, print-manager on Plasma (it brings Avahi, which announces the computer on the local network), and no tool for the scanner (ADR 0012).
- Arcana does not switch the print service on by itself (ADR 0012, "Consequences").
- Arcana waits thirty minutes for an installation, then no longer opens the tool by itself (ADR 0009, "Missing tool").
- The right button of the mouse, the Menu key and Shift+F10 open "Choose the tools" on the entry (ADR 0012).
- The padlock and its texts (ADR 0012), and the fields of the catalog that came with the window of the tools: `asks_password`, `note`, `about_change`, `change_is_risky`, `cancel_status` (ADR 0009). The last one says that the status 255 of Mageia Update is not an error.
- The French texts written since 0.8.1 (`po/fr.po`), except the four of 0.10.2 that VertOurs accepted on 2026-12-31.

## Done

None of the versions before 1.0.0 was published. The documents name them to say when something changed.

| Version | Date | What it brought |
|---|---|---|
| 0.1.0 (M0) | 2026-12-24 | The foundation: the checks, the CI, the translations, the RPM, an empty window |
| 0.2.0 (M1) | 2026-12-25 | The launcher from end to end, with the first entries, and the acceptance test in a virtual machine |
| 0.3.0 (M2) | 2026-12-26 | The full catalog, and the button "Install" |
| 0.4.0, 0.5.0 (M3a, M3b) | 2026-12-28 and 29 | A clearer look, and the choice of another tool |
| 0.8.0 (M3c, M3d, M4) | 2026-12-29 | The keyboard, the screen reader, GNOME and Xfce, and the release candidate |
| 0.8.1 | 2026-12-30 | What an audit and a run on GNOME and Xfce found |
| 0.9.0 | 2026-12-30 | The new window: cards, a list, drawings, a general menu (ADR 0011) |
| 0.10.0 | 2026-12-30 | The usual tools come with the package, and a window chooses them (ADR 0012) |
| 0.10.1, 0.10.2 | 2026-12-31 | Arcana tried from a new Mageia, and what three reviews found |
| 1.0.0 | `CHANGELOG.md` | The first published version: the number and the documents |

## Before a version

1. One full run of the acceptance test, on the last commit (`scripts/acceptance/README.md`).
2. The number in `src/arcana/__init__.py` and `packaging/arcana.spec`; the section of `CHANGELOG.md` and the release of the AppStream file, with the date of the tag. `scripts/checks/check_versions.py` compares them.
3. `bash scripts/rpm-lifecycle.sh update remove plasma gnome xfce`, before the merge: after it, `main` has the new version, and there is no update left to try.
4. VertOurs merges. The job `test` of the CI must be green on `main`.
5. VertOurs sets the tag on that commit, and makes the page of the release, with the package that this run of the CI built (`arcana-rpm`) and its sum. A tag starts no CI.

## After version 1

Nothing here is scheduled.

### Ideas

VertOurs's ideas of 2026-12-18, unless a line gives another date.

- An "Advanced options / developers" module, off by default, that enables Nix for command-line tools (not studied).
- "Why this tool?" bubbles in English and French, in a small separate package, loaded only if it is installed, never in the normal package.
- A manager for NVIDIA drivers, modelled on the driver manager of Linux Mint (VertOurs, 2026-12-24; not studied).
- An antivirus entry, of the ClamTk kind (VertOurs, 2026-12-24). Tool not chosen: the README of ClamTk says that it is no longer maintained; ClamUI (Flathub) is a candidate, not tested on Mageia. Its page says that it is built with Tauri, so its interface is a web view (read on 2026-12-24): to weigh against "native windows only".
- Esperanto, complete until pull request 5, then left out of version 1 (VertOurs, 2026-12-28). `git log -- po/eo.po` finds the file; the new texts will need a translation.
- Ask Mageia to let an ordinary user open msecgui, which would then have its entry (VertOurs, 2026-12-28; `docs/SPEC.md`, "Open questions").
- A home page with the state of the system (VertOurs, 2026-12-28; not decided, not studied).
- A Timeshift snapshot before an update or a change of driver (VertOurs, 2026-12-28; not decided, not studied).
- A page of the kernels, above remove-old-kernels, whose entry left Arcana in 0.10.0 (VertOurs, 2026-12-28; not decided, not studied).
- A failure report, with the logs and the hardware (VertOurs, 2026-12-28; not decided, not studied).
- A repair of the startup in the recovery image of GRUB (VertOurs, 2026-12-28; not decided, not studied).
- One password for all the tools: a small program of Arcana that runs as root, with a security review of its own (VertOurs, 2026-12-29; not studied).
- A tool for the hardware that is easier to read than HardDrake (VertOurs, 2026-12-29; not studied).
- A simple cleaner, between the disk usage tools and BleachBit (VertOurs, 2026-12-29; not studied).
- How often the system looks for updates, once Emporium has this setting (VertOurs, 2026-12-29; not studied).
- dnfdragora should close by itself after an installation started by Arcana (VertOurs, 2026-12-31; not studied). It has no option for it (read in 2.99.7; ADR 0009, "Missing tool").
- The own tools of LXQt for the clock and the users (`lxqt-admin-time`, `lxqt-admin-user`), and of Cinnamon for the users (`cinnamon-settings-users`): Arcana opens those of Mageia there. After version 1 (VertOurs, 2026-12-31).
- "System logs" on Plasma shows an ordinary user their own session only, without a word of KSystemLog: a line in the window, or another tool.

The rewrites of the tools of Mageia are in `docs/INVENTORY.md`, "Later (after version 1)".

### Small defects, seen and left for later

- The message "You can close dnfdragora" stays when the user opens another category.
- The bubble of the button "View as icons" covers the button "Install" as long as the mouse stays there.
- "son" and "fond d'écran" find other entries by one of their words, so the sentence about the settings of the desktop never shows.
- A right click on an entry that has a single tool does nothing, without a word.
- Two installations one after the other: only the second tool opens by itself.
- A mistake typed by hand in `settings.json` makes Arcana forget the choices, and the next choice writes the file again without them.
- The thirty minutes that Arcana waits for an installation do not count the time when the computer sleeps.
- The message inside "Choose the tools" keeps a button "Close" that Enter does not press. Escape closes the window.
- Without a graphics driver, small icons of the main window are drawn over "Choose the tools": Qt does not colour them in that mode.
- With the large letters of GNOME, a message with the button "Install" that is open while the user makes the window narrow: the button then covers the end of the text and the cross. Kirigami 6.22 does not compute the height of its `InlineMessage` again (seen on 2026-12-30 in a container; not in a window that is narrow from the start, nor on Xfce). Closed and opened again, the message is right.
- LXQt: its theme tells Qt neither "light" nor "dark", so Arcana stays light. Comparing the colours of its palette would solve it.
- Cinnamon with Mint-Y: three categories are plain shapes, because Mint-Y has only a version in colour of these icons and Arcana gives them one colour.

### For the contributors

- KDE Partition Manager, GNOME Disks, Skanpage, KSystemLog and Filelight are offered on the other desktops too. That they work well there is the word of VertOurs (2026-12-28): the tests use fake commands, and the real tools were seen on Plasma only.
- `CONTRIBUTING.md` does not say which colours and which part of the disc a drawing uses, nor how to see the window outside Mageia 10.
- The acceptance test asks for somebody who knows it: no short guide to change a scenario.
- Between two versions, the CI gives the same version and release to the package of every commit. On a system that has one, `dnf install` of a newer build does nothing: `dnf reinstall` is needed.
