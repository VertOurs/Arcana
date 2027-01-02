# State (internal, remove before publication)

Updated: 2026-12-31

## Now

`main` is at version 0.8.1 (2026-12-30). Four versions wait for the merge, each one made from the branch of the one before:

| Version | Pull request | Branch | Proof |
|---|---|---|---|
| 0.9.0, the new window | 13 | `feature/new-window` | A full run of the acceptance test on 2026-12-30, thirteen scenarios of thirteen |
| 0.10.0, the tools | 14 | `milestone/0.10.0-tools` | The CI. The tenth run of the acceptance test, on 0.10.2, on 2026-12-31 |
| 0.10.1, a new Mageia and the documents | 15 | `milestone/0.10.1-acceptance` | The CI, and a whole Plasma session in a container with the real tools. The same run |
| 0.10.2, fixes | 16 | `milestone/0.10.2-fixes` | The CI, and a full run of the acceptance test on 2026-12-31, fifteen scenarios of fifteen, no defect of Arcana |

VertOurs merges, and nobody else. The order (VertOurs, 2026-12-31): 13, then 16 alone, once it is linked to `main` again. It holds 14 and 15, which are then closed.

What 0.10.2 corrects: what three reviews of 0.10.1 found, on the code and the security, on the window, and on the documents (`CHANGELOG.md`). None of them found a defect that blocks version 1. What was left for later is in "Notes for later".

What 0.10.1 answers, all of it seen in containers with the packages of Mageia 10 (`scripts/acceptance/README.md`, "The scenarios `fresh` and `double-click`"):

- On a new Mageia with Plasma, only the scanner says "Not installed" after `dnf install`. After a double-click on the RPM: the disks, the printers, the disk space and the logs too.
- Each tool opens the first time, Timeshift included, without a crash. The firewall does not: the known defect of Mageia.
- The window of a tool that was just installed comes in front, with Emporium and with dnfdragora.
- The recommended packages switch on one service, Avahi. The print service stays off, so "Printers" says that it is not available (`SECURITY.md`).
- "System logs" is not empty for an ordinary user, but only has the messages of their session.
- Two defects of Arcana found and corrected: the two tools of firewalld ask for a password, and had no padlock; the search did not find some words in the plural ("servers", "miroirs").

The freeze ("only fixes") goes on after 0.10.2. Next: `ROADMAP.md`, "From the release candidate to 1.0.0".

The CI of GitHub gave no machine on 2026-12-30 from 18:42 to 23:35 (Paris). If that comes back, the proof is `scripts/checks/mageia.sh` with Docker on the last commit pushed.

On 2026-12-25, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private. What each version did: `CHANGELOG.md`.

## Review

For VertOurs. Only what no automatic test and no container shows.

- [x] A full run of the acceptance test in the VM, on 0.10.2, on 2026-12-31: `scripts/acceptance/README.md`, "After the tenth run".
- [ ] On a real computer, with your eyes: the window "Choose the tools", the padlocks, a right click on "Disks and partitions"; the ring that turns once under the mouse, and nothing that turns when the animations are off; the chosen line and its border, in light and in dark.
- [ ] Without Emporium, ten minutes as a new user: "Install and remove software", "Updates", the button "Install" of the scanner.
- [ ] Print a page: "Printers" must say how to switch `cups` on in "System services". Do it, open "Printers" again: the message is gone.
- [ ] With the scanner missing, the button "Install": the message says to click Ok, then to type the password. Is it what dnfdragora shows?
- [ ] One harmless change in a tool, for example the time zone: the acceptance test opens and closes, it applies nothing.
- [ ] The search, with your own words: a sentence that does not find its entry is a keyword to add.
- [ ] `arcana --version`, `arcana --help` and Ctrl-C in Konsole. "Report a problem..." and the address in "About Arcana": the browser opens the page.
- [ ] The voice of the screen reader, on the button "Install" at least. Only its record was read.
- [ ] The new French texts, below.

Not verified by anyone: the tools of MATE, LXQt and Cinnamon from their own session (`docs/INVENTORY.md`, "Seen on the other desktops").

### French texts

Every text of 0.8.0 was read again and confirmed by VertOurs on 2026-12-29. `&nbsp;` stands for a no-break space. Since then:

Written for 0.10.2. Accepted by VertOurs on 2026-12-31: "A component is missing", the sentence of "Install" with dnfdragora, the advice on printing, and "closed before the end". The other ones are **not confirmed yet**. A message is made of these sentences:

| English | French | When |
|---|---|---|
| {tool} is not installed. | L’outil «&nbsp;{tool}&nbsp;» n’est pas installé. | A missing tool |
| A component is missing for "{entry}". | Il manque un composant pour «&nbsp;{entry}&nbsp;». | The program is there, not its page: "Printers" on Plasma without print-manager |
| A component is missing | Il manque un composant | The same, in "Choose the tools" |
| "Install" opens {installer}: click Ok, then type the administrator password. The tool will then open by itself. | «&nbsp;Installer&nbsp;» ouvre {installer}&nbsp;: cliquez sur Ok, puis tapez le mot de passe administrateur. L’outil s’ouvrira tout seul. | With dnfdragora |
| "Install" opens {installer}, then the tool will open by itself. | «&nbsp;Installer&nbsp;» ouvre {installer}, puis l’outil s’ouvrira tout seul. | With Emporium |
| {tool} is installed and opens. | L’outil «&nbsp;{tool}&nbsp;» est installé et s’ouvre. | After the installation |
| The missing component is installed, and "{entry}" opens. | Le composant est installé, et «&nbsp;{entry}&nbsp;» s’ouvre. | After the installation |
| A password may be asked for. You can close {installer}. | Un mot de passe peut être demandé. Vous pouvez fermer {installer}. | Then, the first one only for the tools with a padlock |
| {tool} is installed. It now opens "{entry}". | L’outil «&nbsp;{tool}&nbsp;» est installé. Il ouvre maintenant «&nbsp;{entry}&nbsp;». | After an installation from "Choose the tools" |
| The missing component is installed. {tool} now opens "{entry}". | Le composant est installé. {tool} ouvre maintenant «&nbsp;{entry}&nbsp;». | The same |
| Printing is off on this computer. To switch it on: "System services", line "cups", "On boot", then "Start". | L’impression est éteinte sur cet ordinateur. Pour l’allumer&nbsp;: «&nbsp;Services du système&nbsp;», ligne «&nbsp;cups&nbsp;», «&nbsp;Au démarrage&nbsp;», puis «&nbsp;Démarrer&nbsp;». | "Printers", while the print service is off. The names of the buttons were read in the French texts of drakxservices |
| {tool} was not opened. | L’outil «&nbsp;{tool}&nbsp;» n’a pas été ouvert. | The password window was closed |
| {tool} closed before the end. | L’outil «&nbsp;{tool}&nbsp;» s’est fermé avant la fin. | "No" to the first question of Mageia Update or of system-config-printer, or their crash |
| {tool} stopped with an error (status {status}). | L’outil «&nbsp;{tool}&nbsp;» s’est arrêté sur une erreur (code {status}). | Only the first words changed |

Written for 0.10.1, **not confirmed yet** by VertOurs, for the software centers only:

| English | French |
|---|---|
| The settings of the system, as cards | Les réglages du système, en cartes |
| The same window in dark mode | La même fenêtre en mode sombre |
| The hardware and the disks, as a list | Le matériel et les disques, en liste |
| Another tool for the same task | Un autre outil pour la même tâche |

Written for 0.10.0, **not confirmed yet** by VertOurs:

| English | French | Where |
|---|---|---|
| Choose the tools...; Choose the tools | Choisir les outils…; Choisir les outils | The first line of the general menu; the title of the window |
| For each task, Arcana opens the tool chosen for your desktop. You can take another one here. | Pour chaque tâche, Arcana ouvre l’outil choisi pour votre bureau. Vous pouvez en prendre un autre ici. | The top of the window |
| Default; Not installed; Asks for a password | Par défaut; Pas installé; Demande un mot de passe | The labels of a tool. The third one: the bubble of the padlock too |
| Tool of your desktop; Tool of Mageia; Works on every desktop | Outil de votre bureau; Outil de Mageia; Marche sur tous les bureaux | Under the name of a tool |
| More complete, menus in English | Plus complet, menus en anglais | SystemdGenie |
| For experienced users | Pour utilisateurs avertis | BleachBit |
| Changing the tool changes no setting of the computer. | Changer d’outil ne modifie aucun réglage de l’ordinateur. | Under the tools of most entries |
| Read this before you change. | À savoir avant de changer. | The title of a warning |
| SystemdGenie shows every service, even those that the system needs to start. Stopping one at random can block the computer. | SystemdGenie montre tous les services, même ceux dont le système a besoin pour démarrer. En arrêter un au hasard peut bloquer l’ordinateur. | System services, a warning |
| BleachBit deletes files for good. Read what is ticked before you start the cleaning. | BleachBit supprime des fichiers pour de bon. Lisez ce qui est coché avant de lancer le nettoyage. | Free up space, a warning |
| Changing the tool is safe. Changing a disk can erase data: make a backup first. | Changer d’outil est sans risque. C’est modifier un disque qui peut effacer des données&nbsp;: faites une sauvegarde avant. | Disks and partitions |
| Changing the tool is safe: they all set the same clock. | Changer d’outil est sans risque&nbsp;: ils règlent tous la même horloge. | Date and time |
| Changing the tool is safe: they all read the same logs. | Changer d’outil est sans risque&nbsp;: ils lisent tous les mêmes journaux. | System logs |
| Back to the default choices | Revenir aux choix par défaut | The button at the foot |
| Expanded; Collapsed | Déplié; Replié | Said by the screen reader only |
| Opening {tool}... A password may be asked for. | Ouverture&nbsp;: {tool}… Un mot de passe peut être demandé. | The notification of the opening |
| Updates | Mises à jour | The new entry |
| Install the new versions of the system and of the applications. | Installer les nouvelles versions du système et des applications. | Its sentence |
| Find, add and remove applications. | Trouver, ajouter et supprimer des applications. | The sentence of "Install and remove software" |
| See what takes up room, and delete what you no longer need. | Voir ce qui prend de la place, et supprimer ce qui ne sert plus. | The sentence of "Free up space" |
| Mageia Update; Disk Usage Analyzer; MATE Disk Usage Analyzer | Mise à jour de Mageia; Analyseur d’utilisation des disques; Analyseur d’utilisation des disques (MATE) | Names of tools, from their own desktop files. drakxservices and Filelight are the same in both languages |

Written for 0.9.0, **not confirmed yet** by VertOurs:

| English | French | Where |
|---|---|---|
| View as icons; View as a list | Vue en icônes; Vue en liste | The two buttons at the top (words of VertOurs) |
| General menu | Menu général | Its button |
| Search results | Résultats de la recherche | The title at the top (words of VertOurs) |
| Keyboard shortcuts | Raccourcis clavier | The menu (words of VertOurs) |
| Report a problem... | Signaler un problème… | The menu (words of VertOurs) |
| About Arcana | À propos d’Arcana | The menu (words of VertOurs) |
| No browser could open this page: {address} | Aucun navigateur n’a pu ouvrir cette page&nbsp;: {address} | A message |
| Enter, Space: Open the tool | Entrée, Espace&nbsp;: Ouvrir l’outil | The shortcuts |
| Arrows: Go from one tool or category to another | Flèches&nbsp;: Passer d’un outil ou d’une catégorie à l’autre | The shortcuts |
| Home, End: Go to the first or the last tool | Début, Fin&nbsp;: Aller au premier ou au dernier outil | The shortcuts |
| Menu, Shift+F10: Choose another tool, when there are several | Menu, Maj+F10&nbsp;: Choisir un autre outil, quand il y en a plusieurs | The shortcuts |
| Escape: Clear the search, or close what is open | Échap&nbsp;: Effacer la recherche, ou fermer ce qui est ouvert | The shortcuts |
| Tab: Go to the next part of the window | Tab&nbsp;: Aller à la partie suivante de la fenêtre | The shortcuts |
| F10: Open the general menu; Ctrl+Q: Close Arcana | F10&nbsp;: Ouvrir le menu général; Ctrl+Q&nbsp;: Fermer Arcana | The shortcuts |
| Author: VertOurs; License: GPL-2.0-or-later | Auteur&nbsp;: VertOurs; Licence&nbsp;: GPL-2.0-or-later | About |
| Open this page in the browser | Ouvrir cette page dans le navigateur | Said by the screen reader only |
| Close | Fermer | The two small windows |

The two other sentences of "About Arcana" are the ones of the file of the desktop and of the AppStream file, confirmed on 2026-12-29. "Choose another tool", the text of the small button, is gone.

Written for 0.8.1, **not confirmed yet** by VertOurs:

| English | French |
|---|---|
| Find, add, update and remove applications. | Trouver, ajouter, mettre à jour et supprimer des applications. |
| Sound, appearance and accessibility are in the settings of your desktop. | Le son, l’apparence et l’accessibilité sont dans les réglages de votre bureau. |
| Usage: arcana [options] | Utilisation&nbsp;: arcana [options] |
| Open Arcana, an unofficial control center for Mageia. | Ouvrir Arcana, un centre de contrôle non officiel pour Mageia. |
| show this help and exit; show the version and exit | afficher cette aide et quitter; afficher la version et quitter |
| The other options go to Qt. | Les autres options vont à Qt. |

The first two are the words of VertOurs. The new keywords of the search are only in `po/fr.po`: nobody reads them on the screen.

## The definition of done of version 1, line by line

The lines are those of `docs/SPEC.md`. "Container": Mageia 10, on 2026-12-31, version 0.10.1, and 0.10.2 for the package.

| Line of the definition | Proof | Missing |
|---|---|---|
| The RPM installs on a fresh Mageia 10 | Container: `scripts/rpm-lifecycle.sh`, every step: beside Plasma, GNOME and Xfce alone, updated from 0.8.1, removed. The CI installs it on the bare image at each commit. VM: the tenth run (0.10.2) | Nothing |
| and the control center opens on Plasma, GNOME and Xfce | VM: the tenth run (0.10.2), the three desktops, in light and in dark, with the colours measured. The CI: the window, real keys, light and dark, on the three | Nothing |
| Every catalog entry that is installed launches correctly | Container: the 28 entries on a new Mageia with Plasma, 27 good. VM: the tenth run, the same. The firewall is the known defect of Mageia. The tools of the other desktops: one by one in containers (`docs/INVENTORY.md`) | Nothing |
| (manual checklist run by VertOurs) | | **Missing**: "Review" above |
| English and French are complete | `scripts/checks/check_translations.py`, at each commit. The French file is in the package: `mageia-install.sh` | The new texts, to confirm |
| `scripts/check.sh` is green locally and in CI | The pull request of 0.10.2 | Nothing |
| README with a screenshot | Six pictures, taken again on 2026-12-31 in containers with fake commands: no account, no computer name, no logo | Nothing |
| CHANGELOG with a version number | A section for each version since 0.8.0, compared with the code by `scripts/checks/check_versions.py` | 1.0.0 comes in its own pull request |
| VertOurs creates the tag and the release | The text of the release and the order of the steps: `docs/internal/PUBLICATION.md` | **Missing** on purpose |

## Blockers

None.

## Decisions waiting for VertOurs

Chosen by Claude and applied, unless the line says "open". Each one is easy to take back.

| Choice | Recommendation, and how to take it back |
|---|---|
| **0.10.0** | |
| The first tool of an entry is the one of the desktop, then the one of Mageia, then a neutral one (before: the neutral one first) | Keep. The order of the tools in `src/arcana/data/catalog.toml`, and the table `OPENS` of `tests/core/test_shipped_catalog.py`; principle 3 of `docs/SPEC.md` |
| Timeshift comes with Arcana on every desktop, although its version of Mageia 10 may crash at its first start | Keep: it did not crash in the container. The line `Recommends: timeshift` of `packaging/arcana.spec`, and the table `OPENS` of `tests/core/test_new_system.py` |
| print-manager comes on Plasma, with CUPS and Avahi | Keep, with the two lines of 0.10.1 below. Its line in the spec file. "Printers" then opens system-config-printer, which asks for the packages of HP at each opening |
| No Skanpage on Plasma (28 MB), no Simple Scan outside GNOME (149 MB): the button "Install" brings them | Keep. One line for each in the spec file |
| Arcana waits 30 minutes for an installation, then no longer opens the tool by itself | Keep. `PATIENCE` in `src/arcana/core/awaited.py` |
| The status 255 of Mageia Update is not an error. A real crash of it would look the same | Keep. `cancel_status` in the catalog |
| The right button of the mouse, the Menu key and Shift+F10 open the window of the tools on the entry | Keep. `EntryDelegate.qml`: nothing, or a menu |
| The padlock and its two texts | Keep. `Padlock.qml` and `core/control_center.py` for the texts, `asks_password` in the catalog |
| The French texts of the window, of the notes and of the warnings | To read: "French texts" above. `po/fr.po` |
| **0.10.1** | |
| The print service stays off, and Arcana does not switch it on: "Printers" says that it is not available until the user switches `cups` on in "System services" | Keep: once on, CUPS listens on the network with the settings of Mageia (`SECURITY.md`). The other way: a line in the spec file that enables `cups.socket`, a choice for the whole system |
| Avahi, switched on by Mageia, comes with print-manager and announces the name of the computer on the local network | Keep, and say it (`README.md`, `SECURITY.md`): without it, network printers are not found. The other way: the line of print-manager |
| "System logs" shows an ordinary user their own session only, without a word of KSystemLog | Keep for version 1, said in the README. Open for later: a line in the window, or another tool |
| A double-click on the RPM brings fewer tools than dnf, without a word | Keep, said in the README and in the text of the release. The other way: no condition in the spec file, and each desktop gets the tools of the others |
| Supported versions (`SECURITY.md`): the state of `main` only, then the last release only | Keep |
| **0.10.2**: accepted by VertOurs, 2026-12-31, the five lines and the tools of LXQt and Cinnamon after version 1 | |
| When the program is there and only its page is missing, the message speaks of a component and names the entry, not the program: "Printers" on Plasma after a double-click | Keep: the user may open System Settings every day. `_missing()` in `core/control_center.py` |
| "Install" says what comes next with dnfdragora: Ok, then the administrator password | Keep: its window has a title that says nothing, and no sentence. The line `steps` of dnfdragora in the catalog: without it, the shorter text of Emporium |
| "Printers" opens as before, and Arcana says at the same time how to switch printing on, when it is off | Keep: the page of Plasma sends the user to a button that cannot help. A commit of its own, easy to revert ("tell how to switch printing on"); or only the two lines `advice` of the catalog |
| "No" to the packages that system-config-printer asks for ("Printers" outside Plasma and GNOME) is not an error. A real crash of it would look the same | Keep, as for Mageia Update. The line `cancel_status` in the catalog |
| "closed before the end", and no longer "was not opened", for "no" to the first question of Mageia Update | Keep: true for "no" and for a crash. `_ending()` in `core/control_center.py`, and `po/fr.po` |
Decided, and still to do:

- In the pull request of 1.0.0, and nowhere else: the protected files `CLAUDE.md`, the texts of `.claude/hooks/`, and 45 minutes instead of 30 for the job `mageia` of the CI (VertOurs, 2026-12-31; `docs/internal/PROPOSALS.md`, 7).
- In the pull request of 1.0.0: `docs/internal/` and the section "Central state" of `CLAUDE.md` go, everything else stays (VertOurs, 2026-12-29; `docs/internal/PUBLICATION.md`, point 2).
- Before the tag: a session runs `scripts/rpm-lifecycle.sh`, which does not go into the CI (VertOurs, 2026-12-29).
- After version 1: ask Mageia to let an ordinary user open msecgui (VertOurs, 2026-12-28).

## Notes for later

- For the audit, seen in M4:
  - The CI gives the same version and release to the RPM of every commit (`0.8.0-1`). On a system that has one, `dnf install` of a newer build of the same version does nothing: `dnf reinstall` is needed. The acceptance test removes the package first for that reason. For 1.0.0 it does not matter: one build.
  - The AppStream file has no release: a software center shows Arcana without a version history. To fill with 1.0.0. Its pictures are on `main`: they show once 0.10.1 is merged.
  - `dnf` warns "skipped OpenPGP checks" for the RPM of the CI: it is not signed. The text of the release says so.
  - After `dnf remove arcana`, `~/.cache/arcana` stays (the cache of Qt), beside `~/.config/arcana`. The README says so.
- Icons (since 0.9.0, only the categories have a name of icon in the catalog; the rest of this line is about 0.8.1): every name of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (files of the packages, looked at again on 2026-12-26), except `weather-clear-night`, which is missing in Mint-Y and in Adwaita (only its symbolic version exists there). The generic icon `preferences-system` shows then. Five of the six symbolic names of the categories are not in Mint-Y itself: it inherits them from Adwaita, or shows its own icon in colour.
- With the large letters of GNOME, a message with the button "Install" that is open while the user makes the window narrow: the button then covers the end of the text and the cross. Kirigami 6.22 does not compute the height of its `InlineMessage` again (seen on 2026-12-30 in a container; not in a window that is narrow from the start, nor on Xfce). Closed and opened again, the message is right.
- LXQt: its theme tells Qt neither "light" nor "dark", so Arcana stays light. Comparing the colours of its palette would solve it.
- Cinnamon with Mint-Y: three categories are plain shapes, because Mint-Y has only a version in colour of these icons and Arcana gives them one colour (since M3c).
- The tools offered to the user were tried with fake commands on the six desktops (`tests/core/test_shipped_catalog.py`). That KDE Partition Manager, GNOME Disks, Skanpage, KSystemLog and Filelight work well on the other desktops too is the word of VertOurs (2026-12-28): they were seen on Plasma only.
- Tests of the window: PySide6 6.10 can give back an item of Kirigami as an enumeration named "Icon" when the probe looks at the window several times. `tests/ui/window_probe.py` keeps every item it has seen (`SEEN`), which avoids it.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

- After version 1, seen by the reviews of 0.10.1 (2026-12-31):
  - The message "You can close dnfdragora" stays when the user opens another category.
  - The bubble of the button "View as icons" covers the button "Install" as long as the mouse stays there.
  - "son" and "fond d'écran" find other entries by one of their words, so the sentence about the settings of the desktop never shows.
  - A right click on an entry that has a single tool does nothing, without a word.
  - Two installations one after the other: only the second tool opens by itself.
  - A mistake typed by hand in `settings.json` makes Arcana forget the choices, and the next choice writes the file again without them.
  - The thirty minutes that Arcana waits for an installation do not count the time when the computer sleeps.
  - The message inside "Choose the tools" keeps a button "Close" that Enter does not press. Escape closes the window.
  - Without a graphics driver, small icons of the main window are drawn over "Choose the tools": Qt does not colour them in that mode.
  - `CONTRIBUTING.md` does not say which colours and which part of the disc a drawing uses, nor how to see the window outside Mageia 10.
  - The acceptance test asks for somebody who knows it: no short guide to change a scenario.
  - LXQt has its own tools for the clock and the users (`lxqt-admin-time`, `lxqt-admin-user`), and Cinnamon for the users (`cinnamon-settings-users`). Arcana opens those of Mageia there. A choice of VertOurs.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`: the seventh waits for a decision (above). The fifth is accepted, for the pull request of 1.0.0. The others are done or refused.
