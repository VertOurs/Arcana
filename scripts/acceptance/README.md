# Acceptance test in the virtual machine

One command on the computer that hosts the Mageia 10 virtual machine (VirtualBox), and one report to read in about ten minutes, in French: `rapport.html`.

First run on 2026-12-25, commit 34b89ee: the nine scenarios, ten minutes, the VM powered off at the end. What it taught: "After the first run" below. Second run on 2026-12-26, commit dd20f79: ten scenarios, twenty-four minutes, the VM powered off at the end ("After the second run"). The same day, `install-button` alone, commit 4861c42 ("After the third run"). On 2026-12-28, the six scenarios of M3a ("After the fourth run"). On 2026-12-29, the four scenarios of M3b ("After the fifth run"), then a full run on version 0.8.0: the eleven scenarios of Plasma were played, `gnome` and `xfce` were not ("After the sixth run"). The same day, `gnome` and `xfce` alone ("After the seventh run"). On 2026-12-30, a full run on version 0.8.1, the thirteen scenarios ("After the eighth run"). The same day, a full run on version 0.9.0, with its new window ("After the ninth run"). On 2026-12-31, a full run on version 0.10.2, the fifteen scenarios, for 0.10.0 and 0.10.1 too ("After the tenth run"). What is proved without a VM: "What the tests prove".

## What it does

It restores a snapshot, starts the VM, checks out the commit in the VM, builds the RPM with `packaging/arcana.spec`, removes the packages that only the build needed, installs the RPM with dnf, runs `rpm -V arcana`, plays the scenarios, powers the VM off, and writes the report.

| Point of the report | Scenarios | What it proves |
|---|---|---|
| 1. Start from the menu, each category, light then dark | `start-light`, `start-dark` | The menu entry starts the installed RPM, and the window opens. In each category, the background is light or dark as asked, and every text can be read: measured on the picture of the window, in the cards and in the list. The general menu, the window "Choose the tools" and "About Arcana" open. A person looks at the drawings and the icons |
| 2. Each tool: open, recognise its window, compare the padlock and the password, close, no message | `fresh`, `tools` | Each entry of the catalog opens its real tool on Plasma: the expected window comes, closes with the status 0, and Arcana says nothing. The padlock says the truth in both directions: a password without a padlock is KO, and so is a padlock without a password. The firewall is the known exception. `fresh` opens the tools of a new system, `tools` only what `fresh` could not |
| 3. Password window closed: HardDrake, then KDE Partition Manager | `cancelled` | Closing the real password window of Plasma leaves a short reminder, never an error message |
| 4. Real keyboard: search, Enter, close, arrows | `keyboard` | The keys of a real keyboard, not those of a test: the cursor is in the search field, Enter opens the first result, the arrows go from one list to the other, Alt+F4 closes |
| 5. Arcana closed while HardDrake is open | `left-open` | Arcana closes at once, and the tool that it opened stays |
| 6. Updates and software sources with Emporium, closed then open | `software` | "Software sources" shows the page of the sources of Emporium, and "Updates" its page of the updates, closed or already open. A person looks at the pictures |
| 7. Missing tools | `missing-tools` | Without any tool, each entry says "Not installed", and opening one names the package to install |
| 8. Button "Install": dnfdragora cancelled and accepted, then Emporium; the tool opens by itself | `fresh`, `install-button` | Cancelled: nothing is installed, nothing opens, and Arcana says nothing. Accepted: the package comes, the tool opens by itself, and its window comes in front of the one of the installer. `fresh` does it with dnfdragora, also while rpmdrake is open; `install-button` with the page of KDE Partition Manager in the real Emporium |
| 9. Another tool: drakclock for the date, then back to the default choice | `other-tool` | The window "Choose the tools" changes the tool that opens, the choice is still there after Arcana is closed, and choosing the default tool undoes it. The right button of the mouse, Shift+F10 and the Menu key open the window on the entry |
| 10. Screen reader: what Orca says of a search, the tools of an entry and a missing tool | `screen-reader` | The real Orca says, in French, the number of results, the entry and the key of its tools, the tools in the window "Choose the tools", and the message of a missing tool |
| 11. GNOME and Xfce: each category, the tool for the date, the dark mode | `gnome`, `xfce` | The same RPM in a real session of GNOME (Wayland) and of Xfce (X11), opened by sddm: the window, each category, the tool for the date. The colours are measured, in light and in dark, in an account that never opened Plasma and in one where Plasma left its colours |
| 12. A new Mageia without Emporium: missing tools, services, first openings, updates, sources | `fresh` | What a user gets who has nothing but the RPM: "The scenarios `fresh` and `double-click`" below |
| 13. The RPM of Arcana installed with a double-click (gurpmi) | `double-click` | The graphical installer of Mageia installs the RPM, `rpm -V` finds no difference, the window opens, and the report lists the tools that are missing |

Before the scenarios, the step `install` proves that the RPM builds from the commit, that dnf installs it on a real system with its optional packages, that `rpm -V` finds no difference, and that the French translation is there.

What it never does: touch a running VM; take, delete or edit a snapshot; change the settings of the VM; show or write the password; open a browser; remove Emporium.

What it changes in the VM, and that the next restore of the snapshot forgets:

- `fresh` accepts the sources that Mageia Update offers, and installs the tool for the scanner (Skanpage) with dnfdragora; it never starts an update;
- `double-click` removes Arcana, installs it again with gurpmi, and the next scenario puts it back as dnf installs it;
- `install-button` removes KDE Partition Manager and installs it again with Emporium;
- `tools` and the others install the tools that the snapshot does not have; `screen-reader` installs Orca, turns on the setting "a screen reader is on" of the session, and puts it back at the end, with the one that it turns on ("the programs describe their windows"), even after a failure;
- `gnome` and `xfce` install a desktop and open its session in the place of Plasma.

`snapshot restore` drops the current state of the VM: keep nothing in it.

## Before the first run

In the VM, once, then take the snapshot `arcana-base-1` with the screen unlocked:

- [ ] the guest additions of VirtualBox run;
- [ ] the user `vertours` logs in automatically into Plasma, or the snapshot is taken with the session open;
- [ ] the password of that user is made only of these letters, which are at the same place on every keyboard: b c d e f g h i j k l n o p r s t u v x y;
- [ ] that user may use sudo without a password (a VM for tests only): `visudo -f /etc/sudoers.d/zz-recette`, with the line `vertours ALL=(ALL) NOPASSWD: ALL`. The name matters: the last file in alphabetical order wins, and a name with a dot is ignored;
- [ ] git is installed, and the repository is cloned in `~/Arcana`;
- [ ] Emporium is installed (points 6 and 8). `fresh` and `double-click` hide its command while they run: no other snapshot is needed. The other missing tools are installed by the test itself;

On the computer that hosts the VM:

```bash
mkdir -p ~/.config/arcana-vm-acceptance
```

```bash
(umask 077; read -rs -p 'Password of the VM: ' p; printf '%s\n' "$p" > ~/.config/arcana-vm-acceptance/password)
```

## Run it

The VM is powered off. Do not use its keyboard nor its mouse during the run.

```bash
bash scripts/acceptance/vm-acceptance.sh --branch main
```

One scenario only: add its name. Everything else: `--help`. The report and its archive are in `~/arcana-vm-acceptance`.

Without a clone on that computer, an archive of the script is enough. To make it, in a clone:

```bash
git archive --format=tar.gz --prefix=arcana-acceptance/ -o arcana-acceptance.tar.gz HEAD scripts/acceptance LICENSES
```

Unpacked there, it needs `--branch` or `--commit`.

## A full run

Without the name of a scenario, the fifteen scenarios are played, in this order:

`fresh`, `double-click`, `start-light`, `start-dark`, `cancelled`, `keyboard`, `other-tool`, `tools`, `left-open`, `missing-tools`, `install-button`, `software`, `screen-reader`, `gnome`, `xfce`.

- `fresh` comes first: after another scenario, the VM has more tools than a new Mageia.
- `double-click` comes right after it: gurpmi needs sources, and `fresh` has just accepted those that Mageia Update offers. Played alone, it says that nothing is verified.
- `tools` does not open again the entries that `fresh` found good with the same tool: it opens the others, those of Emporium included.
- `install-button` removes the tool for the disks: it comes after `cancelled` and `tools`, which open it.
- `screen-reader` is the last scenario of Plasma: it changes how the programs of the session start ("After the seventh run").
- `gnome` and `xfce` end the session of Plasma: they always come last.
- What only a person can see on a picture is "à juger" in the report, and is not counted among the checks.
- A scenario that fails is KO in the report, and the next one is played. Only what makes the rest useless stops the run: the screen of the VM is locked, the VM does not answer, Ctrl-C. The VM is then powered off, and the report is written with what was played. After a change of session, a VM that gives no answer any more stops the run too: the report gives the last error of VBoxManage, and says which scenarios were not played for that reason.

Time: the tenth run, with the fifteen scenarios since 0.10.1, took twenty-four minutes. The sixth run took twenty-one minutes, with the eleven scenarios of Plasma played and `gnome` and `xfce` not played. The installation of `task-gnome-minimal`, in less than one minute, and the 300 s that the tool waited for an answer of the VM are in these twenty-one minutes. `gnome` and `xfce` alone took five minutes (seventh run). The eighth run, with the thirteen scenarios played and the colours measured, took twenty-one minutes. The ninth run, with the two views of 0.9.0, took twenty-three minutes. With a slow network it is longer: the installation of a desktop may take thirty minutes, and a scenario one hour, before the test gives up on it and goes on (`ARCANA_VM_SCENARIO_TIMEOUT`).

## After the first run

Confirmed in the VM on 2026-12-25 (Plasma, service `network`, NetworkManager not installed):

- `ExitType=cgroup` keeps the tools open when Arcana closes;
- KWin sends its list of windows to `busctl --user monitor` in a full session too;
- the password window of Plasma is recognised and gets the keyboard (8 validated, 2 cancelled);
- the exit status is 0 for each tool closed normally, and 127 for HardDrake when its password window is closed: the rule of ADR 0009 holds;
- KDE Partition Manager, when its password is refused, opens empty, with a banner that asks for the privileges, then ends with status 0;
- the window is readable in light and in dark.

Found by this run, and changed since:

- System Settings has the class `systemsettings` in a full session and `kdesystemsettings` in the KWin of the CI: `windows.toml` accepts both, and has the class of every window that was seen.
- The scenario `esperanto` showed Arcana in English and did not see it. Mageia writes in `/etc/rpm/macros` the languages chosen at the installation (`%_install_langs`), and rpm then skips the translations in the other languages, without an error and without a word of `rpm -V`. The package is right. The test now installs Arcana in every language, writes the value of `%_install_langs` in the report, and the scenario fails when the expected title is the English one.
- "Network connections" opened the first page of System Settings, because NetworkManager is not in this VM. Arcana now opens `draknetcenter` there (seen in the second run), and the scenario `tools` checks that Arcana and `systemctl is-active NetworkManager` agree.
- The firewall opened no window after the password: a defect of Mageia (`docs/INVENTORY.md`, "Facts to keep in mind"). Arcana does not work around it. The entry stays KO, and the report names the cause as long as the defect is there.

Added since the first run:

- The scenario `tools` tries every entry of the catalog.
- "Old kernels" opens a terminal, where the tool asks for the password. The scenario closes that password window: with the password, the tool would wait for an answer about the kernels.
- The scenario `install-button` removes the tools for the disks and for the cleaning, then uses the button "Install". Disks: Emporium must show the page of KDE Partition Manager (a person looks at the picture, taken after thirty seconds, because packagekit may be slow at its first start). Cleaning: dnfdragora asks its question, Escape cancels it, and Arcana must say nothing; then the button again, `Tab Tab Space` presses "Ok", the password is typed, and `rpm -q bleachbit` must agree.
- The keys of dnfdragora were tried with real keys on the real dnfdragora 2.99.7 with Qt, in a container (Xvfb, as root, in English and in French, 2026-12-25). Not seen there: the password window of an ordinary user, and Emporium.

## After the second run

Confirmed in the VM on 2026-12-26 (commit dd20f79, Plasma, NetworkManager not installed):

- 27 of the 28 entries open and close with the exit status 0, without a message in Arcana. For "Old kernels", the password is refused on purpose. The last one is the firewall: the known defect of Mageia, named in the report;
- the tools behind these 27 entries were those of Plasma: thirteen pages of System Settings, Emporium for the two entries of the software, Dolphin, SystemdGenie, KDE Partition Manager, Skanpage, Timeshift, BleachBit, KSystemLog, and five tools of Mageia (draknetcenter, drakinvictus, drakboot, HardDrake, remove-old-kernels). rpmdrake and drakrpm-editmedia opened in the scenario `software`, once Emporium was removed. Read on 2026-12-29 in the catalog and the scenarios of the commit dd20f79, not in the report. What Plasma replaces was not opened: drakuser, drakproxy, draklocale, nm-connection-editor, GParted, Simple Scan, system-config-printer, GNOME Fonts and GNOME Logs, nor any tool of another desktop;
- without NetworkManager, "Network connections" opens `draknetcenter`;
- Arcana is in Esperanto, although `%_install_langs` of the VM only has English and French;
- the button "Install" shows the page of KDE Partition Manager in Emporium, with "Installer à partir de Mageia" (install from Mageia). Flathub is off in this VM: nothing is proved with Flathub on;
- dnfdragora shows its question to an ordinary user without a password, and closing it leaves no message in Arcana.

Found by this run, and changed since (the keys were seen again in the third run, all good):

- `install-button` was KO, a defect of the scenario. While dnfdragora asks its question, its two windows have the title "Transaction result": the main one, behind, and the question. The scenario gave the keyboard to the first one, and the keys did nothing. It now takes the last one, the front one (`Desktop.windows()`). Tried on the real dnfdragora 2.99.7 with Qt, as root, in a KWin without a screen, in a container: with the last window, Escape closes the question, and `Tab Tab Space` presses "Ok" and installs the package.
- When the question stays open, the scenario takes the picture and goes on. It waited nine minutes for a package that could not come.

Trap: without systemd (no `/run/systemd/system`, as in a container), dnfdragora has no box "Offline", and `Tab Tab` stops on "Cancel" instead of "Ok".

## After the third run

The scenario `install-button` alone, in the VM, on 2026-12-26 (commit 4861c42): sixteen checks, all good. dnfdragora installed BleachBit, with its button "Ok" and the password window.

## After the fourth run

The six scenarios `start-light`, `start-dark`, `missing-tools`, `esperanto`, `keyboard` and `install-button`, in the VM, on 2026-12-28 (branch `milestone/m3a-look`, Plasma): all good, no crash. VertOurs read the 38 pictures of the report, then merged pull request 4.

## After the fifth run

The four scenarios `start-light`, `start-dark`, `keyboard` and `other-tool`, in the VM, on 2026-12-29 (branch `milestone/m3b-other-tool`, commit a980785, Plasma): all good, no crash, twenty-one checks for `other-tool`.

- Shift+F10 and the Menu key, sent as scancodes, open the menu of the chosen line.
- The window of drakclock has the class `Drakclock`: `windows.toml` has it.
- In French, the menu says "Plasma System Settings", and the window that opens has the title "Configuration du système": the names of the tools are not translated. Since 0.6.0, they are.

The scenario `esperanto` was then removed: Esperanto left version 1 (VertOurs, 2026-12-28). The runs above still name it. The step `install` checks that the French translation is installed, for the reason found in the first run.

## After the sixth run

A full run, in the VM, on 2026-12-29 at 15:05 (commit ebfc7c8, the last one of the branch of M4 before its merge, version 0.8.0, Plasma on Wayland): twenty-one minutes. The 89 pictures of the report were read again.

- The eleven scenarios of Plasma were played, all good, except two entries of `tools`: the firewall (the known defect of Mageia) and "System services".
- "System services": the window of SystemdGenie opened, then its process stopped on SIGSEGV when the window was closed (exit status -11). Arcana showed the right message. The same entry was good on 2026-12-26. In a container, SystemdGenie opened and closed 24 times in a row did not crash. The cause was found since: "After the seventh run".
- `screen-reader` ran in a VM for the first time: 17 checks, all good.
- `gnome`: `task-gnome-minimal` was installed in less than one minute, and the session of GNOME opened (the picture shows it). Then the tool did not get one answer from the VM in 300 s: "The guest execution service is not ready (yet)". `xfce`, and the reading of the crashes at the end, failed for the same reason. So this run proves nothing about GNOME and Xfce in a VM, neither good nor bad.

The cause, reproduced on 2026-12-29 in a container with systemd 258.7 and logind, with a stand-in for VBoxService that makes the same PAM calls (not with the real VBoxService: it needs the VM):

- for each command of guestcontrol, VBoxService opens a PAM session (service `login`) in its own process. pam_systemd then moves that process out of its own unit, into `user-1000.slice/session-cN.scope`;
- `loginctl terminate-user`, in the change of session, stops it with the session;
- the unit `vboxguest.service` of Mageia 10 has `Restart=on-failure` (read in the package virtualbox-guest-additions 7.2.24 of the repositories): the service ended without an error, so nothing started it again.

Found by this run, and changed since:

- The change of session now ends with `systemctl restart vboxguest.service`, once sddm is started again. When the restart fails, the journal of the unit `arcana-vm-acceptance-session` says so, and the checks after `gnome` and `xfce` show that journal in the report.
- The wait for the end of `user@UID.service`, before sddm starts again, did not wait: `systemctl is-active --quiet` fails for a unit that is still "deactivating", and the loop stopped at once. It now waits until the unit is over, 30 seconds at most. Found in the container; the sixth run opened the session of GNOME all the same.
- When the session of another desktop does not come, the report said "no answer" only. It now tells two failures apart. The VM is silent: the scenario is KO with the last error of VBoxManage, the run stops, and the report says which scenarios were not played for that reason. Or the VM answers and the session is not there: the scenario is KO with the last answers of logind, and the next one is played.

## After the seventh run

The scenarios `gnome` and `xfce` alone, in the VM, on 2026-12-29 (version 0.8.0): five minutes, both sessions opened, and the window, each category and the tool for the date were good. This run is the first one on GNOME and Xfce in a VM.

Found by this run:

- The dark mode was wrong: the window stayed light under a dark title bar. The account had opened Plasma, which writes its colours in `~/.config/kdeglobals`, and Arcana took them for a choice of the user. Corrected in 0.8.1 (ADR 0010).
- The two scenarios said "7 of 7" all the same: they measured nothing of the window. They now measure the background of each category and the contrast of each text, in light and in dark, with the mode changed while Arcana is open, in three accounts: one that never opened Plasma, one where it left BreezeLight, one where it left BreezeDark. The account of the VM does not change: Arcana gets a copy of its settings. `start-light` and `start-dark` measure the same on Plasma. Played in the VM since: "After the eighth run".

The cause of the crash of SystemdGenie in the sixth run, found in a container on 2026-12-29: the scenario `screen-reader`, played just before `tools`, and not Arcana.

- It turned on the setting `ScreenReaderEnabled` of the session (`org.a11y.Status`), then off again. That setting turns on another one, `IsEnabled`, which stayed on: every program of Qt that started later described its window as for a screen reader.
- In that state, SystemdGenie 0.100.0 crashes (SIGSEGV) each time its window is closed, whoever starts it: six times of six, and never without it. It is a defect of Qt or of SystemdGenie. With a real screen reader, the user has it too (README, "Known limits").
- The scenario now puts both settings back, and is played after the other ones of Plasma. Played in the VM since: "After the eighth run".

## After the eighth run

A full run, in the VM, on 2026-12-30 (version 0.8.1, commit `2e16d98` of the branch `fix/before-version-1`): twenty-one minutes, thirteen scenarios played out of thirteen.

- 27 entries of 28 open and close. The last one is the firewall: the known defect of Mageia (bug 37034).
- "System services" is good again: SystemdGenie closes without an error (status 0). And the two settings of the accessibility are back at the end of `screen-reader`.
- The colours of Plasma, GNOME and Xfce are measured good in light and in dark, also in an account where Plasma left its colours. The lowest contrasts: 9.0 and 5.9.

Found by this run, and changed since (0.9.0):

- `gnome` and `xfce` were KO, only for the names of two pictures: `other_desktops.py` asked for `measured-BreezeLight` and `measured-BreezeDark`, and the host only takes small letters, digits and hyphens. The names are in small letters now. The tests read the rule in `vm-acceptance.sh`, and fail as soon as a scenario asks for a picture that the host would refuse.
- Seen on the pictures: after a change to dark, the icon of "System backups" stays black on black. The entries have their own drawings since 0.9.0, on a disc that is the same in both modes (ADR 0011).

Not proved by this run: the search with sentences, `--version`, `--help`, Ctrl-C, and the voice on the button "Install".

Changed for 0.9.0, played in the VM since ("After the ninth run"):

- `start-light` and `start-dark` measure the colours in both views, take a picture of the list, of the general menu and of "About Arcana", and check the lines of the menu and the version. They read the real settings of the account: at the end, even after a failure, the file of the settings is as before.
- `other-tool` opened the menu of the tools with the right button of the mouse: the small button of the line was gone.
- The measure goes to the categories with Down, Home and Left, which work in both views, and to the end of a long view with End.

## After the ninth run

A full run, in the VM, on 2026-12-30 (version 0.9.0, commit `13dd123` of the branch `feature/new-window`): twenty-three minutes, thirteen scenarios played out of thirteen. The report, its records and its 118 pictures were read.

- The new window is good on Plasma, in cards and in a list, in light and in dark: nothing cut, every drawing and every icon to be seen. 77 texts measured, the lowest contrast 6.7 in light and 5.9 in dark. The general menu and "About Arcana" too.
- GNOME and Xfce are good, in the three accounts, in light and in dark: 67 texts, 6.7 and 5.9. The names of the pictures no longer make them KO.
- The icon of "System backups", black after a change to dark in 0.8.1, is good: it is a drawing of Arcana now.
- 27 entries of 28 open and close with the status 0. The last one is the firewall: the known defect of Mageia (bug 37034).
- A missing tool gives a blue message, not an error. The button "Install" is good, with Emporium, then with dnfdragora cancelled and accepted. Without Emporium, rpmdrake and drakrpm-editmedia open and close with the status 0.
- Orca says everything in French. No crash in the journal.

Found by this run, and changed since (0.10.0):

- In the list, "Not installed (Mageia package: bleachbit)" took two lines with room left beside it. It stays on one line now.
- "Printers" said that the print services were not available: CUPS was missing. The RPM of Arcana now brings its package on Plasma, with print-manager (ADR 0012); Mageia leaves the service off (seen in a container for 0.10.1), so the page still says it.
- A fact, not a defect: this VM was installed from an ISO, and the only sources of rpmdrake are the two "CD-ROM" of that ISO, without any source for the updates. Mageia Update then begins with questions about a mirror. Played in a container on 2026-12-30, by hand: refused or closed at each question, it gives 255, and Arcana says "was not opened" (ADR 0009, "Launch").

Not proved by this run: the ring that turns, on a real screen; "Report a problem..." in a real browser; the voice of Orca on the button "Install".

Changed for 0.10.0, played in the VM since ("After the tenth run"):

- `start-light` and `start-dark` check the four lines of the general menu, and measure the window "Choose the tools" with one line open, in light and in dark, with a picture.
- `other-tool` and `screen-reader` go through that window: the menu of an entry is gone.
- `tools` writes for each tool whether it asked for a password, beside the padlock of its entry (column "Mot de passe"). A password asked for without a padlock is KO.
- `install-button` takes "Free up space", whose tool on Plasma is Filelight now. Once installed, the tool must open by itself; it is then closed. Cancelled, nothing must open. The button of "Disks and partitions" still opens the page of KDE Partition Manager in Emporium.
- `software` also opens "Updates", with Emporium (its page of the updates: a person looks at the picture), then without it.

Changed for 0.10.1, played in the VM since:

- Two new scenarios, `fresh` and `double-click`, and two new points of the report, 12 and 13.
- The step `install` removes the packages that only the build needed: one of them could hide a package that the RPM of Arcana should ask for. It writes the services and the open ports before and after the installation of Arcana.
- A padlock without a password is KO too. The reason given for 0.10.0 (polkit keeps a password for a few minutes) does not hold: the answer is kept for one process, and each tool of Mageia is a new one. Read in a container for the twenty-eight entries: those with a padlock ask at each opening, the others never.
- The tools that come with the RPM have their line in `windows.toml`: their windows were seen in the container.
- What `software` and `install-button` did without Emporium is in `fresh` now, on a system that never had it. Nothing removes Emporium any more.
- The firewall takes thirty seconds instead of three minutes: its defect is known, and nothing comes after that.

Changed for 0.10.2, played in the VM since: the messages that the scenarios read have the new sentences (a missing component, what to do in dnfdragora, "closed before the end"), and `fresh` checks that "Printers" says how to switch printing on. Played in the same container as 0.10.1, on 2026-12-31: `double-click` is good, and `fresh` has 55 checks good of 56. The firewall is the last one, the known defect of Mageia.

## After the tenth run

A full run, in the VM, on 2026-12-31 (version 0.10.2, commit `6c43ccc` of the branch `milestone/0.10.2-fixes`): twenty-four minutes, fifteen scenarios played out of fifteen. The report, its records and its 142 pictures were read. No defect of Arcana was found.

- `fresh`, a new Mageia without Emporium: 55 checks good of 56. 27 entries of 28 open and close with the status 0. The last one is the firewall: the known defect of Mageia (bug 37034).
- Each padlock says the truth: every password that was expected came, and no other.
- The button "Install" is good with dnfdragora, cancelled then accepted, and with Emporium: the tool opens by itself.
- `double-click` is good. Missing after it: the tools for the disks, the disk space and the logs, as the README says.
- "No" to Mageia Update: Arcana says that it closed before the end, without an error. "Printers" shows its advice.
- The window is good in cards and in a list: 71 texts measured, the lowest contrast 6.7 in light and 5.9 in dark. GNOME and Xfce too, in the three accounts: 67 texts, 6.7 and 5.9.
- Orca says everything in French. No crash in the journal.

Two facts, not defects of Arcana:

- The first mirror that Mageia Update offered had stopped on 2026-12-23. Its list of updates was empty, while Emporium found thirty of them eleven minutes later.
- On a screen of 1280 by 800, the window of the tool hides most of the advice of "Printers". It can be read once that window is moved or closed.

Not proved by this run: the second screen of Timeshift, a real print, a real scanner.

## The scenarios `fresh` and `double-click`

Added on 2026-12-31 for 0.10.1. The first real users have a new Mageia, no Emporium and no source of updates. The other scenarios did not see it: they install the tools themselves.

`fresh`, with the command of Emporium hidden (renamed, then put back at the end, after a failure and before the next scenario):

1. The report gives the six units of Avahi and of CUPS (`systemctl is-enabled`, `is-active`) and the open ports (`ss -tulpn`), before and after the installation of Arcana.
2. The entries that say "Not installed" must be the scanner only.
3. "Updates": "No" to the question about the network. Mageia Update ends with 255, and Arcana must only remind that it closed before the end.
4. Each entry is opened for the first time, with a picture. Four of them are looked at further: rpmdrake must find a package, "Updates" accepts the nearest mirror and goes to the list of the updates, "Date and time" shows its second page (the map), and the report says how many lines of the journal the user can read. A mirror that does not answer is "PAS VÉRIFIÉ", never a defect of Arcana.
5. The button "Install" of the scanner, with dnfdragora: cancelled first; then accepted while rpmdrake is open.

`double-click`: Arcana is removed with dnf, then its RPM is given to gurpmi, the program that a double-click starts on Mageia. "Return" answers each of its questions, and the password is typed. gurpmi must end with 0. The report lists the tools that are missing: gurpmi ignores the packages that the RPM recommends for one desktop only (`docs/adr/0012-tools-that-come-with-arcana.md`).

What was tried, on 2026-12-31, in a container: a new Mageia 10 with Plasma, up to date, without the build packages, with systemd, logind, the real Plasma session on Wayland, its real password window, real keys, the real tools, and a stand-in for VBoxManage that does what the host asks. The graphics card, the real VirtualBox and sddm were not there: the tenth run had them.

- `fresh`: 55 checks, 54 good, in eight minutes. The firewall is the last one (the known defect of Mageia). Only the scanner was missing. "No" to Mageia Update gave 255 and the reminder; "Yes" went to the list of the updates. Timeshift opened its assistant and closed without a crash. Skanpage, installed with dnfdragora while rpmdrake was open, opened by itself in front of both.
- `double-click`: good, in 46 seconds. Missing after it: the tools for the disks, the printers, the disk space and the logs. "Date and time" then opens drakclock, because `qtlocation6` is missing too.
- The services and the ports: `SECURITY.md`, "What its package brings".

The thirteen scenarios of Plasma were then played in one run, in the same container (twenty-one minutes; `gnome` and `xfce` ask for another desktop). Their pictures were read. What was not good:

- The firewall, in `fresh` and in `tools`: the known defect.
- Emporium ended with a crash (-11) once in `tools` and once in `software`. It does it without Arcana too, when it is closed in its first seconds: `docs/INVENTORY.md`, "Facts to keep in mind". The tenth run, in the VM, did not have this KO. Another one may.
- `screen-reader`: Orca did not say "Search" at the second opening, on a computer that ran many other tests at that moment. Played again alone, the scenario was good.
- On two pictures of `start-light` and `start-dark`, a line of "Choose the tools" covers the two buttons at the bottom. It is the drawing without a graphics card (`QT_QUICK_BACKEND=software`), which the container uses: opened again in the same session with OpenGL, as on a computer, the window is right.

## The scenario `other-tool`

Added on 2026-12-28 for M3b, seen in the VM on 2026-12-29. It installs nothing: on Plasma, "Date and time" opens System Settings, and drakclock is installed by default in Mageia and asks for no password.

1. In the window "Choose the tools", opened on the entry with the right button of the mouse, it chooses drakclock, closes the window, then opens the entry: the window must not be the one of System Settings, and Arcana must have started `drakclock`.
2. It closes Arcana and opens it again: the mark is still on drakclock.
3. It chooses the tool marked "Default": System Settings opens again.
4. With real keys: "date", Down, Shift+F10, a picture of the window, Escape; then the Menu key, a picture, Escape. A person looks at the two pictures.

At the end, even after a failure, the entry is back to its default tool.

## The scenario `screen-reader`

Added on 2026-12-29 for M3c, seen in the VM the same day (sixth run): 17 checks, all good. Played before that in a KWin without a screen, with the real Orca 49.5.

`dnf` installs `orca` and `lib64louis20` (Orca does not start without it, and its package does not ask for it): the next restore of the snapshot forgets them. Orca is loud: the sound of the VM can stay off, the scenario reads the record of Orca and not the sound.

1. Orca starts, then the installed Arcana, used with real keys. "date": the number of results. Down: the entry, and the key of its tools.
2. Shift+F10, the tools of the entry, Escape, twice: the window must speak the second time as the first one.
3. Arcana again, without any tool in its `PATH`: Enter on the same entry, and the message of the missing tool.

The report shows every sentence of Orca, in the order ("Orca, sur l'entrée : ..."). The role names, "button" for example, are in the language of Orca. At the end, even after a failure, Orca is stopped and the two settings of the session are as before.

## The scenarios `gnome` and `xfce`

Added on 2026-12-29 for M3d, seen in the VM the same day ("After the seventh run"). They come last, whatever the order asked for, because they end the session of Plasma.

1. `dnf` installs `task-gnome-minimal` (about 650 MB) or `task-xfce-minimal` (about 240 MB), without the optional packages. With less than 3 GB free, without the network or without sddm, the scenario is KO with the reason, and Plasma stays.
2. As root, outside the session: `/etc/sddm.conf.d/zz-arcana-vm-acceptance.conf` asks sddm for an automatic login into the new session, the lines `User` and `Session` of `/etc/sddm.conf` are set aside (this file wins), sddm stops, the session of the user ends with its `systemd --user`, sddm starts, and the guest additions start again (`vboxguest.service`: they stop with the session, "After the sixth run"). The session is `gnome-wayland.desktop`: `gnome.desktop` exists for X11 too.
3. The host waits for the new session (`loginctl`, property `Desktop`). When it does not come and the VM still answers, the scenario is KO with a picture, and the next one is played. When the VM gives no answer any more, the run stops there.
4. `other_desktops.py` takes the variables of a program of the session, starts Arcana, then asks the host for keys and pictures: the six categories, "Date and time", Alt+F4, the dark mode, Alt+F4. There is no KWin to list the windows: it checks the programs that run.
5. Then the same window opens three times with `tests/ui/window_probe.py`, which reads it from the inside, and the colours are measured ("After the seventh run"). A person looks at the rest on the pictures: the window in front, the tool for the date, the icons, the icon of the title bar on Xfce.

The word that finds "Date and time" has only letters that are at the same place on a French keyboard and on a US one: the keyboard of the new session may not be the one of Plasma.

What was tried, on 2026-12-29:

- in a container with systemd, logind and the real sddm 0.21.0: the change of session, to GNOME then from GNOME to Xfce, eight to ten seconds each, then both scenarios to the end, with the real settings of GNOME and the real drakclock. The screens were fake: Xvfb for sddm, `gnome-shell --headless` for GNOME, and a polkit rule in the place of an active session for drakclock;
- in the CI, at each run: `other_desktops.py` in a GNOME Shell and an Xfce without a screen (`tests/ui/test_other_desktops.py`);
- the host script, with the fake VBoxManage.

What was tried after the sixth run, on 2026-12-29, in a container with systemd 258.7, logind, pam_systemd, sudo and the PAM files of Mageia 10. The real function of the change of session was started as the scenario starts it (`sudo -n systemd-run`), through a service with `Restart=on-failure` that opens a PAM session in its own process for each command, as a host that asks every 3 seconds would see it:

- without the change, the failure of the sixth run: the service is moved into `user-1000.slice/session-cN.scope`, ends with the session ("Deactivated successfully"), is not started again, and the host gets no answer while the new session is open;
- with it, twice in a row, to GNOME then from GNOME to Xfce: the service answers again, and the host reads the new session 12 s after it asked for it, with a user manager that takes 8 s to stop (6 s with one that stops at once);
- with the restart placed earlier, right after `loginctl terminate-user`: the questions of the host start the user manager again, the wait never sees it stop, and the host reads the new session after 36 s instead of 12;
- with a unit that cannot be restarted: the message is in the journal, and the unit of the change fails.

Fake in that container: VBoxService (a small program written for this test, which makes the PAM calls authenticate, acct_mgmt, setcred, open_session and close_session); sddm (a service that reads the same files and opens the session through PAM, with the type and the name of the desktop of the session file); the desktops (no GNOME, no Xfce: a session that sleeps). The real sddm and the real desktops were in the container of M3d, above, without the guest additions. This program and these services are not in the repository.

Read again for a run of `gnome` then `xfce` in the VM, and left as it is:

- `task-gnome-minimal` and `task-xfce-minimal`, without their optional packages, bring no assistant of a first login (no gnome-initial-setup, no gnome-tour) and no screen saver for Xfce: lists of `dnf install` read on 2026-12-29. `task-gnome-minimal` brings gdm 49.2: the test starts sddm by its name, never gdm.
- Each of the two scenarios asks for 3 GB free before it installs its desktop: with less than that after GNOME, `xfce` is KO with the reason.
- A crash of the old session while it is ended falls between two scenarios: it is written in `events.txt`, and counted for none.

The seventh run then played the change of session with the real VBoxService, and the real sessions. Not tried: a graphics card.

## After a run

Copy the classes that `windows.toml` does not have yet into it: from then on, another window is an error.

## The files

- `vm-acceptance.sh`: on the computer that hosts the VM. bash, coreutils, grep, sed, find and tar; ImageMagick makes the report smaller when it is there.
- `vm-acceptance-guest.sh`: in the VM, started by the first one.
- `screen_reader.py`: starts Orca and reads what it says, for `scenarios.py` and `tests/ui/test_screen_reader.py`.
- `scenarios.py`: the scenarios, in the session of the VM. It drives the installed Arcana, and asks the host for pictures, keys and the password.
- `fresh.py`: the scenarios `fresh` and `double-click`, in the same session, with the tools of `scenarios.py`.
- `other_desktops.py`: the scenarios `gnome` and `xfce`, in the session of that desktop.
- `measure.py`: the background and the contrast of the texts, for `scenarios.py` and `other_desktops.py`.
- `windows.toml`: the class of the window of each tool.

The two shell scripts come from Emporium, by the same author, under BSD-3-Clause (`LICENSES/BSD-3-Clause.txt`), and were changed. So do two files of their tests, `fake-vboxmanage.sh` and `test_vm_acceptance.py`. Their headers name the commit.

## What the tests prove

- `tests/acceptance/`: the host script with a fake VBoxManage: the report, the refusals, the stops, the VM powered off, the password in no file, and no other command of VBoxManage. For the other desktops: a session that does not come while the VM answers, a VM that gives no answer after `prepare gnome`, the place of the restart of the guest additions in the change of session, and the names of the pictures that the scenarios ask for. The step `install` and the return of Emporium, with fake commands. The measure of the colours, on a small window made of data.
- `tests/ui/test_scenarios.py`: every scenario in a real KWin without a screen, with the real window of Arcana, one page of System Settings and BleachBit. The password window, the other tools (Emporium, dnfdragora, Mageia Update and gurpmi included) and the host are fake.
- `tests/ui/test_other_desktops.py`: the scenarios `gnome` and `xfce` in a real GNOME Shell and a real Xfce without a screen, with real keys. The session is already open, and drakclock is fake.
- `tests/ui/test_real_tools.py`: every page of System Settings of the catalog, really opened from Arcana and closed, in the CI.
- By hand, on 2026-12-25, in a container: the step `install` with the packages of Mageia (build, dnf, `rpm -V`).
