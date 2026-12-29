# State (internal, remove before publication)

Updated: 2026-12-29

## Now

Milestone M4, version 0.8.0, the release candidate, on the branch `milestone/m4-release-candidate`, based on `milestone/m3d-other-desktops` (pull request 8). No new function: the proof of the definition of done, the RPM on a new system, the acceptance test made safe, the public texts, the publication checklist, the French texts, the cleaning. Its pull request is the third of the stack. The scenarios `screen-reader`, `gnome` and `xfce` were not run on a VM yet: one acceptance test is planned, on this branch.

Three milestones are a stack of pull requests, each one based on the branch of the one before, merged together at the end by VertOurs: M3c (the rest of the keyboard, the screen reader, the contrast, the title "Arcana"), M3d (GNOME, Xfce, the other pictures of the README), M4 (release candidate). While the stack is open, nothing else goes into `main`, and no milestone of the stack changes a locked file.

What each run of the acceptance test confirmed and found: `scripts/acceptance/README.md`. One defect is left, the firewall: it comes from Mageia, and it was reported to Mageia on 2026-12-28.

On 2026-12-25, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private.

## Review

For VertOurs. Only what no automatic test checks.

From M3b, not done yet:

- [ ] On the real Plasma, with the mouse: the bubble "Choose another tool" under the pointer, the menu, and "Disks and partitions" with GParted instead of KDE Partition Manager.

From M2, not done yet:

- [ ] Apply one harmless change in one tool, for example the time zone: the acceptance test opens and closes, it applies nothing.
- [ ] Read the texts below again: a test knows that a translation exists, not that it is right.

From M3c, not done yet:

- [ ] Listen to Orca in the virtual machine, or read what it said in the report (scenario `screen-reader`, not run on a VM yet).
- [ ] On the real Plasma: the chosen line and its border, in light and in dark.

From M3d, not done yet:

- [ ] The pictures of the scenarios `gnome` and `xfce` of the acceptance test (not run on a VM yet).
- [ ] The two new French texts, below.

MATE, LXQt and Cinnamon: Arcana was opened once in a container, their tools never from their own session (`docs/INVENTORY.md`, "Seen on the other desktops").

### Texts to read again

File: `po/fr.po`. The program replaces the words between braces.

Added in M3d (search field, message):

| English | French |
|---|---|
| Clear the search | Effacer la recherche |
| {tool} cannot open in this Wayland session. Log out, choose an X11 session on the login screen, then try again. | {tool} ne peut pas s’ouvrir dans cette session Wayland. Fermez la session, choisissez une session X11 sur l’écran de connexion, puis réessayez. |

Added in M3c (subtitle in the menu of the desktop, screen reader):

| English | French |
|---|---|
| Alternative control center for Mageia | Centre de contrôle alternatif pour Mageia |
| Results: {count} | Résultats : {count} |
| Menu key: other tools. | Touche Menu : autres outils. |

Added in M3c, the names of the tools. Added by Claude, not asked by VertOurs: they are alone in the commit "feat: show the French names of the tools", easy to revert. Each one is the `Name[fr]` of the desktop file in the Mageia 10 package, read on 2026-12-29, with the desktop in brackets. The other tools keep their name (BleachBit, GParted, drakclock), and those that the catalog calls by their command too (firewall-config, system-config-printer, nm-connection-editor):

| English | French |
|---|---|
| Plasma System Settings | Configuration du système (Plasma) |
| GNOME Settings | Paramètres (GNOME) |
| Cinnamon Settings | Paramètres du système (Cinnamon) |
| GNOME Files | Fichiers (GNOME) |
| Xfce Display Settings | Affichage (Xfce) |
| MATE Display Preferences | Affichage (MATE) |
| LXQt Monitor Settings | Écran (LXQt) |
| Xfce Keyboard Settings | Clavier (Xfce) |
| MATE Keyboard Preferences | Clavier (MATE) |
| LXQt Input Settings | Clavier et Souris (LXQt) |
| Xfce Mouse Settings | Souris et pavé tactile (Xfce) |
| MATE Mouse Preferences | Souris (MATE) |
| Xfce Window Manager Tweaks | Peaufinage des fenêtres (Xfce) |
| MATE Window Preferences | Fenêtres (MATE) |
| GNOME Fonts | Polices (GNOME) |
| KDE Partition Manager | Gestionnaire de partitions de KDE |
| GNOME Disks | Disques (GNOME) |
| Xfce Power Manager | Gestionnaire d’alimentation (Xfce) |
| MATE Power Management | Gestionnaire d’énergie (MATE) |
| LXQt Power Management | Gestion de l’énergie (LXQt) |
| GNOME Logs | Journaux (GNOME) |

Added in M3b (button of a line, menu, message):

| English | French |
|---|---|
| Choose another tool | Choisir un autre outil |
| Back to the default choice | Revenir au choix par défaut |
| Your choice could not be saved. Reason given by the system: {reason} | Votre choix n’a pas pu être enregistré. Raison donnée par le système : {reason} |

Added in M2 (button, category, entries):

| English | French |
|---|---|
| Install | Installer |
| Screen, keyboard and mouse | Écran, clavier et souris |
| Backup firewall | Pare-feu de secours |
| Let a second computer take over when the one that runs the firewall stops. | Laisser un second ordinateur prendre le relais quand celui du pare-feu s’arrête. |
| Proxy | Serveur mandataire (proxy) |
| Go through another computer to reach the Internet. | Passer par un autre ordinateur pour aller sur Internet. |
| Network folders | Dossiers du réseau |
| Open the files that other computers share. | Ouvrir les fichiers que d’autres ordinateurs partagent. |
| Screen | Écran |
| Set the resolution and arrange several screens. | Régler la définition et disposer plusieurs écrans. |
| Night light | Lumière nocturne |
| Make the colours of the screen warmer in the evening. | Rendre les couleurs de l’écran plus chaudes le soir. |
| Keyboard | Clavier |
| Choose the layout of the keys and how they repeat. | Choisir la disposition des touches et leur répétition. |
| Mouse and touchpad | Souris et pavé tactile |
| Set the speed, the buttons and the scrolling. | Régler la vitesse, les boutons et le défilement. |
| Desktop effects | Effets du bureau |
| Choose how the windows move, appear and disappear. | Choisir comment les fenêtres bougent, apparaissent et disparaissent. |
| Users | Utilisateurs |
| Add and remove accounts, and change passwords. | Ajouter et supprimer des comptes, et changer les mots de passe. |
| Language and region | Langue et région |
| Choose the language of the system and the format of dates and numbers. | Choisir la langue du système et le format des dates et des nombres. |
| Fonts | Polices de caractères |
| See the installed fonts and add new ones. | Voir les polices installées et en ajouter. |
| Login screen | Écran de connexion |
| Choose its look, or open the session without a password when the computer starts. | Choisir son apparence, ou ouvrir la session sans mot de passe au démarrage. |
| Printers | Imprimantes |
| Add a printer and look at its print jobs. | Ajouter une imprimante et voir ses impressions en cours. |
| Scanner | Numériseur (scanner) |
| Scan documents and pictures. | Numériser des documents et des images. |
| Power | Énergie |
| Choose when the screen turns off and when the computer goes to sleep. | Choisir quand l’écran s’éteint et quand l’ordinateur se met en veille. |
| System logs | Journaux du système |
| Read what the system noted, to understand a problem. | Lire ce que le système a noté, pour comprendre un problème. |
| Old kernels | Anciens noyaux |
| Remove the old versions of the heart of the system, which updates leave behind. | Supprimer les anciennes versions du cœur du système, que les mises à jour laissent. |

Keywords, added in M2 ("nvidia", for "Hardware", in M3b). Nobody sees them, the search uses them. Each language has its own list:

| Entry | English | French |
|---|---|---|
| Install and remove software | app;program;package;uninstall;update;rpmdrake;emporium | application;programme;paquet;désinstaller;mise à jour;mettre à jour;rpmdrake;emporium |
| Software sources | repository;media;mirror;package;rpmdrake;drakrpm-edit-media | dépôt;média;miroir;paquet;rpmdrake;drakrpm-edit-media |
| Network connections | wifi;wireless;internet;ethernet;cable;box;router;draknetcenter;drakconnect;drakvpn;drakgw | wifi;sans fil;internet;ethernet;câble;box;routeur;partage de connexion;draknetcenter;drakconnect;drakvpn;drakgw |
| Firewall | security;block;allow;port;shorewall;firewalld;drakfirewall | sécurité;bloquer;autoriser;port;firewall;shorewall;firewalld;drakfirewall |
| Backup firewall | high availability;redundancy;failover;ucarp;drakinvictus | haute disponibilité;redondance;relais;ucarp;drakinvictus |
| Proxy | http;socks;company;school;drakproxy | mandataire;http;socks;entreprise;école;drakproxy |
| Network folders | share;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare | partage;partagés;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare |
| Screen | monitor;display;resolution;projector;refresh rate;scale;xfdrake | moniteur;affichage;résolution;vidéoprojecteur;fréquence;échelle;xfdrake |
| Night light | blue light;night mode;night color;warm;eyes;redshift | lumière bleue;mode nuit;night light;yeux;fatigue;redshift |
| Keyboard | layout;azerty;qwerty;numlock;keyboarddrake | azerty;qwerty;bépo;verr num;keyboarddrake |
| Mouse and touchpad | pointer;cursor;click;left-handed;trackpad;mousedrake | pointeur;curseur;clic;gaucher;touchpad;mousedrake |
| Desktop effects | animation;transparency;shadow;compositing;3d;drak3d | animation;transparence;ombre;composition;3d;drak3d |
| Date and time | clock;hour;timezone;summer time;ntp;drakclock | horloge;fuseau;heure d’été;pendule;ntp;drakclock |
| System services | daemon;systemd;server;drakxservices | démon;daemon;systemd;serveur;drakxservices |
| Computer startup | boot;bootloader;grub;kernel options;dual boot;drakboot | boot;amorçage;chargeur;grub;options du noyau;double démarrage;drakboot |
| Users | account;password;group;family;userdrake;drakuser | compte;mot de passe;groupe;famille;userdrake;drakuser |
| Language and region | translation;country;locale;currency;localedrake;draklocale | traduction;pays;locale;monnaie;localedrake;draklocale |
| Fonts | typeface;lettering;ttf;otf;drakfont | typographie;écriture;fontes;ttf;otf;drakfont |
| Login screen | automatic login;autologin;display manager;sddm;drakedm;drakautologin | connexion automatique;autologin;gestionnaire de connexion;sddm;drakedm;drakautologin |
| Hardware | device;driver;graphics card;sound card;peripheral;nvidia;harddrake | pilote;carte graphique;carte son;composant;nvidia;harddrake |
| Disks and partitions | hard drive;ssd;usb stick;format;mount;partitioning;diskdrake | disque dur;ssd;clé usb;formater;monter;partitionner;partitionnement;diskdrake |
| Printers | print;printing;cups;ink;paper;printerdrake | imprimer;impression;cups;encre;papier;printerdrake |
| Scanner | scan;digitize;sane;airscan;scannerdrake | scanneur;scan;numérisation;photocopie;sane;airscan;scannerdrake |
| Power | battery;sleep;suspend;hibernate;laptop;brightness;ups;drakups | batterie;veille;hibernation;portable;luminosité;onduleur;drakups |
| System backups | backup;restore;snapshot;undo;timeshift;draksnapshot | restaurer;restauration;instantané;revenir en arrière;timeshift;draksnapshot |
| Free up space | clean;cleaner;cleanup;full disk;trash;history;bleachbit | nettoyer;nettoyage;ménage;disque plein;corbeille;historique;bleachbit |
| System logs | journal;log;error;crash;syslog;logdrake | log;historique;erreur;plantage;syslog;logdrake |
| Old kernels | kernel;boot menu;full disk;remove-old-kernels | kernel;linux;menu de démarrage;disque plein;remove-old-kernels |

From M1, not confirmed yet (categories and entries):

| English | French |
|---|---|
| Software | Logiciels |
| Network and security | Réseau et sécurité |
| System | Système |
| Hardware and disks | Matériel et disques |
| Maintenance | Maintenance |
| Install and remove software | Installer et supprimer des logiciels |
| Find, add and remove applications. | Trouver, ajouter et supprimer des applications. |
| Software sources | Sources de logiciels |
| Choose where software and updates come from. | Choisir d’où viennent les logiciels et les mises à jour. |
| Network connections | Connexions réseau |
| Set up Wi-Fi, wired and VPN connections. | Régler les connexions Wi-Fi, filaires et VPN. |
| Firewall | Pare-feu |
| Choose which services of this computer the network can reach. | Choisir les services de cet ordinateur que le réseau peut joindre. |
| Date and time | Date et heure |
| Set the clock and the time zone. | Régler l’horloge et le fuseau horaire. |
| System services | Services du système |
| Start, stop and check the programs that run in the background. | Démarrer, arrêter et vérifier les programmes qui tournent en arrière-plan. |
| Computer startup | Démarrage de l’ordinateur |
| Choose the system that starts by default and how long the menu waits. | Choisir le système lancé par défaut et la durée d’attente du menu. |
| Hardware | Matériel |
| See the devices of this computer and set them up. | Voir les périphériques de cet ordinateur et les régler. |
| Disks and partitions | Disques et partitions |
| Create, resize and delete partitions. | Créer, redimensionner et supprimer des partitions. |
| System backups | Sauvegardes du système |
| Save the state of the system and go back to it after a problem. | Enregistrer l’état du système et y revenir après un problème. |
| Free up space | Libérer de l’espace |
| Delete caches, temporary files and other files you do not need. | Supprimer les caches, les fichiers temporaires et d’autres fichiers inutiles. |

From M1, not confirmed yet (window and messages):

| English | French |
|---|---|
| Arcana could not read its list of tools: | Arcana n’a pas pu lire sa liste d’outils : |
| {tool} could not start. Reason given by the system: {reason} | {tool} n’a pas pu démarrer. Raison donnée par le système : {reason} |
| Opening {tool}... | Ouverture de {tool}… |
| Not installed | Pas installé |
| Not installed (Mageia package: {package}) | Pas installé (paquet Mageia : {package}) |
| {tool} is not installed. | {tool} n’est pas installé. |
| {tool} is not installed. The Mageia package to install is: {package} | {tool} n’est pas installé. Le paquet Mageia à installer est : {package} |
| {tool} was not opened. | {tool} n’a pas été ouvert. |
| {tool} stopped with an error (status {status}). To see the details, run this command in a terminal: {command} | {tool} s’est arrêté sur une erreur (code {status}). Pour voir les détails, lancez cette commande dans un terminal : {command} |
| Cause given by Qt: {cause} | Cause donnée par Qt : {cause} |
| Search | Rechercher |
| Categories | Catégories |
| Tools | Outils |
| Nothing found | Aucun résultat |
| Try another word. | Essayez un autre mot. |

From M0, not confirmed yet:

| English | French |
|---|---|
| Arcana does not run as root. Start it as an ordinary user: the tools it opens ask for the administrator password themselves. | Arcana ne se lance pas en tant qu’administrateur (root). Lancez-le avec un compte ordinaire : les outils qu’il ouvre demandent eux-mêmes le mot de passe administrateur. |
| Arcana could not open its window. Check that Kirigami and qqc2-desktop-style are installed. | Arcana n’a pas pu ouvrir sa fenêtre. Vérifiez que Kirigami et qqc2-desktop-style sont installés. |
| Find and open the settings of Mageia | Trouver et ouvrir les réglages de Mageia |
| settings;configuration;system;administration; | réglages;paramètres;configuration;système;administration; |
| Arcana gathers the system settings of Mageia in one window. It does not replace the tools: it finds them and opens them. | Arcana rassemble les réglages système de Mageia dans une seule fenêtre. Il ne remplace pas les outils : il les trouve et les ouvre. |
| Arcana is an unofficial project, not made by Mageia. | Arcana est un projet non officiel, qui n’est pas réalisé par Mageia. |

## Done

- Starter kit: safeguards (`.claude/`), `CLAUDE.md`, `docs/SPEC.md`, ADR 0001 to 0005, `ROADMAP.md`, `LICENSE`.
- VertOurs's decisions of December 2026 synced: licence GPL-2.0-or-later (ADR 0002), missing tools offered for installation, tool inventory in `docs/INVENTORY.md`.
- Framing of 2026-12-15, 18 and 23 synced: name Arcana (formerly CCA), Kirigami (ADR 0007), software management through Emporium, firewall, maintenance, first usable version (M1), ideas after version 1.
- M0 (merged, pull request 9 of `ccm`): verified dependencies, minimal window, root refused, translations, checks, git hook, two CI jobs, RPM built and proven alone on a bare Mageia 10, documentation.
- M1 (merged, pull request 10 of `ccm`): catalog in TOML with eleven entries, choice of the tool for the desktop, launch with clear errors, search, two-column window that works with the keyboard, three languages, version 0.2.0.
- Defects of M1, tests with real tools and acceptance test in the virtual machine (merged, pull request 2, 2026-12-25).
- M2 (merged, pull request 3, 2026-12-26): twenty-eight entries on six desktops, everyday words in the search, button "Install", version 0.3.0.
- Esperanto out of version 1, the RPM started with the theme of Plasma in the CI (merged, pull request 6, `5c6bb04`, 2026-12-29).
- M3b (merged, pull request 5, `5f432a3`, 2026-12-29): a button and a menu to prefer another installed tool, the choice kept in `~/.config/arcana/settings.json`, version 0.5.0. Its four scenarios passed in the virtual machine the same day.
- M3a (merged, pull request 4, `3bbea81`, 2026-12-28): readable label "Not installed", no banner, spacing of the KDE guidelines, one style of icon in each column, version 0.4.0. Its six scenarios passed in the virtual machine the same day.
- New repository `VertOurs/Arcana` (2026-12-25): links and names, one CI job `test` that sums up the others, a check of the names and addresses in the history, Dependabot, templates for issues and pull requests, README with a picture. The picture `docs/screenshots/arcana.png` was taken in a Mageia 10 container, with fake commands in place of the tools (taken again on 2026-12-26 for M3a, with `arcana-dark.png`).

## Current task plan

Milestone M4 (branch `milestone/m4-release-candidate`), one commit for each part:

- [ ] A. The definition of done, line by line, with its proof (table below); `docs/SPEC.md`, "Open questions", checked against the report of the second run.
- [x] B. The RPM in a container: update from 0.5.0, removal, GNOME alone, Xfce alone and Plasma alone, rpmlint and `rpm -V`. Script `scripts/rpm-lifecycle.sh` (not locked, not in the CI), run on 2026-12-29: every step passed. Figures in `docs/DEPENDENCIES.md`, "What dnf adds, and what it leaves".
- [x] C. The acceptance test: every scenario read again after M3c and M3d, nothing to change in them. Played on 2026-12-29 in the KWin without a screen, in a Mageia 10 container: the fifteen tests of `tests/ui/test_scenarios.py`, then the ten scenarios of Plasma once more in French, as in the VM (a temporary test, not kept: the CI would take three minutes more). Two tests added for the order of a full run. Its time and what each point proves: `scripts/acceptance/README.md`.
- [ ] D. README, CONTRIBUTING, SECURITY, AppStream, templates of the issues: one story, each command of the README tried in a container.
- [ ] E. `docs/internal/PUBLICATION.md`, and the section 0.8.0 of `CHANGELOG.md`.
- [ ] F. The French texts of `po/fr.po`, read again; one table, the doubtful sentences first.
- [ ] G. Cleaning: dead files, unused texts, old notes, contradictions, broken links.

## Blockers

None.

## Decisions waiting for VertOurs

- **breeze-common** (39 MB, mostly wallpapers) is now recommended by the package, for one file: the dark colours outside Plasma (ADR 0010, proposed). dnf installs it with Arcana by default, and it can be removed. The other choice: ask for nothing, and stay light outside Plasma unless Breeze is there.
- **The field `root_window`** of the catalog and its message (ADR 0009, "Launch", "to confirm"): Arcana does not open a drak* tool in a Wayland session without `XAUTHORITY`. It never opens the access itself (`xhost`).

Taken on 2026-12-28, still to do:

- After version 1: ask Mageia to let an ordinary user open msecgui (`docs/SPEC.md`, "Open questions").

## Notes for later

- The page "Date and time" of Plasma shows an error instead of the time zone map when the QtLocation module is missing (`module "QtLocation" is not installed`, seen on 2026-12-25 in the container, which has only plasma-desktop without its optional packages). To look at on a real Plasma.
- Icons: every name of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (files of the packages, looked at again on 2026-12-26), except `weather-clear-night`, which is missing in Mint-Y and in Adwaita (only its symbolic version exists there). The generic icon `preferences-system` shows then. Five of the six symbolic names of the categories are not in Mint-Y itself: it inherits them from Adwaita, or shows its own icon in colour.
- Icons kept although Breeze draws them in one colour, because no other name of the five themes has the same meaning in colour: `system-shutdown` (computer startup), `system-users` (users), `document-open-recent` (system backups).
- Dark mode: after a change while Arcana is open, on GNOME, the icons of "Computer startup", "Users" and "System backups" keep the colour of the start (ADR 0010). Symbolic icons for these three would solve it, but would lose their colour on Xfce.
- LXQt: its theme tells Qt neither "light" nor "dark", so Arcana stays light. Comparing the colours of its palette would solve it.
- Cinnamon with Mint-Y: three categories are plain shapes, because Mint-Y has only a version in colour of these icons and Arcana gives them one colour (since M3c).
- The menu "Choose another tool" only offers installed tools. Installing another tool from this menu is not decided.
- The tools offered to the user were tried with fake commands on the six desktops (`tests/core/test_shipped_catalog.py`). That KDE Partition Manager, GNOME Disks, Skanpage and KSystemLog work well on every desktop is the word of VertOurs (2026-12-28), not seen yet.
- Tests of the window: PySide6 6.10 can give back an item of Kirigami as an enumeration named "Icon" when the probe looks at the window several times. `tests/ui/window_probe.py` keeps every item it has seen (`SEEN`), which avoids it.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`: one proposal waits for a decision, the fourth (run `scripts/rpm-lifecycle.sh update remove` in the job `mageia`).
