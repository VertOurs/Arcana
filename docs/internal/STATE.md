# State (internal, remove before publication)

Updated: 2026-12-30

## Now

`main` is at version 0.8.1 (2026-12-30).

Version 0.9.0, the new window (branch `feature/new-window`, pull request 13, commit `13dd123`), passed a full run of the acceptance test on 2026-12-30: thirteen scenarios of thirteen, no defect that blocks (`scripts/acceptance/README.md`, "After the ninth run"). It waits for the merge.

The branch `milestone/0.10.0-tools`, version 0.10.0, starts from it, before the merge (VertOurs, 2026-12-30): the tools (ADR 0012). Its plan and what is not verified: "Current task plan". Stop point: VertOurs plays the acceptance test, answers "Decisions waiting for VertOurs", reviews and merges.

The freeze ("only fixes") began with 0.8.0. VertOurs opened it on 2026-12-29 for these two versions. It begins again after 0.10.0. Next: the acceptance test from a new Mageia and the screenshots, then `ROADMAP.md`, "From the release candidate to 1.0.0".

The CI of GitHub gives no machine since 2026-12-30, 18:42 (Paris): the jobs wait in the queue without playing a step. It is not a defect of the branches. Meanwhile, the proof is `scripts/checks/mageia.sh` with Docker on the last commit pushed.

On 2026-12-25, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private.

## Review

For VertOurs. Only what no automatic test checks.

What the sixth run already shows (2026-12-29, version 0.8.0, Plasma on Wayland; its report and its 89 pictures were read again): the start from the menu and each category in light and in dark, the password window closed, the real keyboard, the choice of another tool, the button "Install", the software sources with and without Emporium, the missing tools, a tool left open, and 26 of the 28 entries opened and closed. The screen reader: 17 checks, all good, and every sentence of Orca is in the report. Not good: the firewall (Mageia) and "System services" (the scenario `screen-reader` was the cause: `scripts/acceptance/README.md`, "After the seventh run"). GNOME and Xfce: the seventh run.

The eighth run (2026-12-30, version 0.8.1) shows the rest of 0.8.1: the dark mode on GNOME and Xfce, "System services", the colours measured on the three desktops.

From 0.10.0, not done yet:

- [ ] The report of a full run of the acceptance test on the branch. Nothing of 0.10.0 ran on a VM yet.
- [ ] On a new Mageia with Plasma that has nothing but the RPM of Arcana: which entries still say "Not installed" (only the scanner is expected), and the first opening of each tool. The session of the acceptance test prepares it.
- [ ] After "Install", with Emporium then with dnfdragora: does the window of the tool come in front of the one of the installer? No container tells it.
- [ ] "System logs", as an ordinary user: Mageia does not put users in the group `systemd-journal`, so KSystemLog may show only the logs of the user (not checked). If it is empty, the entry does not keep its promise.
- [ ] With your eyes: the window "Choose the tools", the padlocks, a right click on "Disks and partitions".
- [ ] The new French texts (the first table below).

From 0.9.0:

- [x] The report of a full run of the acceptance test: the ninth run.
- [ ] On the real Plasma, with your eyes: the ring that turns once under the mouse, and nothing that turns when the animations are off.
- [ ] The French texts of 0.9.0 (the second table below).
- [ ] "Report a problem..." and the address in "About Arcana": the browser opens the page. Only a fake browser was tried.

From 0.8.1, not done yet, and not proved by the eighth run:

- [ ] The search, with your own words: a sentence that does not find its entry is a keyword to add.
- [ ] `arcana --version`, `arcana --help` and Ctrl-C in Konsole.
- [ ] The voice of the screen reader on the button "Install".

From M2, not done yet:

- [ ] Apply one harmless change in one tool, for example the time zone: the acceptance test opens and closes, it applies nothing.

From M3c, not done yet:

- [ ] Listen to Orca in the virtual machine, or read what it said in the report of the sixth run (scenario `screen-reader`: 17 checks, all good).
- [ ] On the real Plasma: the chosen line and its border, in light and in dark. The pictures of `start-light` and `start-dark` of the sixth run show each category chosen in its turn.

From M3d, not done yet:

- [x] The pictures of the scenarios `gnome` and `xfce` of the acceptance test: the seventh run, good except the dark mode (corrected in 0.8.1).

From M4:

- [x] The French texts, and the French names of the tools: confirmed by VertOurs on 2026-12-29 (the table below).

MATE, LXQt and Cinnamon: Arcana was opened once in a container, their tools never from their own session (`docs/INVENTORY.md`, "Seen on the other desktops").

### French texts, read again in M4

File: `po/fr.po`, read again as a whole on 2026-12-29, and confirmed by VertOurs the same day: a test knows that a translation exists, not that it is right. The program replaces the words between braces. `&nbsp;` stands for a no-break space.

What was looked at: everyday words, one word for one thing, French typography, and nothing cut in the smallest window (540 by 360, `tests/ui/test_window.py`, in French, at three scales: passed on 2026-12-29 in a Mageia 10 container).

Changed in M4, before and after:

| Before | After | Why |
|---|---|---|
| A plain space before each colon, in eleven texts | A no-break space | French typography: the colon never starts a line. The record of Orca has the same sentences as before, without a word for that space (`tests/ui/test_screen_reader.py`); the voice itself was not listened to |
| Ouverture de {tool}… | Ouverture&nbsp;: {tool}… | "de Emporium", "de Affichage (Xfce)": wrong before a vowel |
| Régler la définition et disposer plusieurs écrans. | Régler la résolution et disposer plusieurs écrans. | The everyday word, and the one of the tools that open |
| Supprimer les anciennes versions du cœur du système, que les mises à jour laissent. | Supprimer les anciennes versions du cœur du système, que les mises à jour laissent derrière elles. | The sentence stopped short |

Not changed, and right already: the apostrophes are all typographic (’), the ellipsis is one character (…), every sentence says "vous", and the same thing has the same word ("outil", "réglages", "supprimer", "écran de connexion").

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
| {tool} is not installed. "Install" opens {installer}, then {tool} will open by itself. | {tool} n’est pas installé. «&nbsp;Installer&nbsp;» ouvre {installer}, puis {tool} s’ouvrira tout seul. | The message of a missing tool |
| {tool} is installed and opens. You can close {installer}. | {tool} est installé et s’ouvre. Vous pouvez fermer {installer}. | After an installation |
| {tool} is installed. It now opens "{entry}". | {tool} est installé. Il ouvre maintenant «&nbsp;{entry}&nbsp;». | After an installation from the window |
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

Every text as it was in M4, the doubtful ones first (those with a remark, down to "LXQt Input Settings"). 31 names of tools are the same in both languages and are not listed: Maintenance, Emporium, dnfdragora, rpmdrake, drakrpm-editmedia, nm-connection-editor, draknetcenter, ManaFirewall, firewall-config, drakfirewall, drakinvictus, drakproxy, Dolphin, Thunar, Caja, PCManFM-Qt, Nemo, drakclock, SystemdGenie, drakboot, drakuser, draklocale, HardDrake, GParted, system-config-printer, Simple Scan, Skanpage, Timeshift, BleachBit, KSystemLog, remove-old-kernels.

| English | French | Remark |
|---|---|---|
| Opening {tool}... | Ouverture&nbsp;: {tool}… | Changed. Before: "Ouverture de {tool}…", wrong before a vowel ("de Emporium", "de Affichage (Xfce)"). The colon avoids it |
| Set the resolution and arrange several screens. | Régler la résolution et disposer plusieurs écrans. | Changed. Before: "la définition", the exact word. "Résolution" is the everyday one, and the one of the tools that open (Plasma: "Résolution :") |
| Remove the old versions of the heart of the system, which updates leave behind. | Supprimer les anciennes versions du cœur du système, que les mises à jour laissent derrière elles. | Changed. Before: "que les mises à jour laissent.", which stopped short |
| {tool} is not installed. | {tool} n’est pas installé. | Masculine, also after a feminine name: "Configuration du système (Plasma) n’est pas installé". The name is read as a title. The same for "n’a pas été ouvert" and "s’est arrêté". Not changed |
| {tool} could not start. Reason given by the system: {reason} | {tool} n’a pas pu démarrer. Raison donnée par le système&nbsp;: {reason} | "démarrer" here, "ouvrir" in the other messages: as in English (start, open). Not changed |
| Not installed | Pas installé | Everyday French. "Non installé" is the written form. Not changed |
| Scanner | Numériseur (scanner) | "Scanner" is the everyday word, "numériseur" the official one: both are there. Not changed |
| Proxy | Serveur mandataire (proxy) | The same choice: the French term, then the word that people know. Not changed |
| Results: {count} | Résultats&nbsp;: {count} | Said by the screen reader only. Plural even for one result. Not changed |
| LXQt Input Settings | Clavier et Souris (LXQt) | The capital S is the one of the desktop file of LXQt. Not changed |
| Arcana does not run as root. Start it as an ordinary user: the tools it opens ask for the administrator password themselves. | Arcana ne se lance pas en tant qu’administrateur (root). Lancez-le avec un compte ordinaire&nbsp;: les outils qu’il ouvre demandent eux-mêmes le mot de passe administrateur. |  |
| Arcana could not read its list of tools: | Arcana n’a pas pu lire sa liste d’outils&nbsp;: |  |
| Your choice could not be saved. Reason given by the system: {reason} | Votre choix n’a pas pu être enregistré. Raison donnée par le système&nbsp;: {reason} |  |
| {tool} cannot open in this Wayland session. Log out, choose an X11 session on the login screen, then try again. | {tool} ne peut pas s’ouvrir dans cette session Wayland. Fermez la session, choisissez une session X11 sur l’écran de connexion, puis réessayez. |  |
| Not installed (Mageia package: {package}) | Pas installé (paquet Mageia&nbsp;: {package}) |  |
| {tool} is not installed. The Mageia package to install is: {package} | {tool} n’est pas installé. Le paquet Mageia à installer est&nbsp;: {package} |  |
| {tool} was not opened. | {tool} n’a pas été ouvert. |  |
| {tool} stopped with an error (status {status}). To see the details, run this command in a terminal: {command} | {tool} s’est arrêté sur une erreur (code {status}). Pour voir les détails, lancez cette commande dans un terminal&nbsp;: {command} |  |
| Arcana could not open its window. Check that Kirigami and qqc2-desktop-style are installed. | Arcana n’a pas pu ouvrir sa fenêtre. Vérifiez que Kirigami et qqc2-desktop-style sont installés. |  |
| Cause given by Qt: {cause} | Cause donnée par Qt&nbsp;: {cause} |  |
| Menu key: other tools. | Touche Menu&nbsp;: autres outils. |  |
| Back to the default choice | Revenir au choix par défaut |  |
| Search | Rechercher |  |
| Clear the search | Effacer la recherche |  |
| Install | Installer |  |
| Categories | Catégories |  |
| Tools | Outils |  |
| Nothing found | Aucun résultat |  |
| Software | Logiciels |  |
| Network and security | Réseau et sécurité |  |
| Screen, keyboard and mouse | Écran, clavier et souris |  |
| System | Système |  |
| Hardware and disks | Matériel et disques |  |
| Install and remove software | Installer et supprimer des logiciels |  |
| Find, add and remove applications. | Trouver, ajouter et supprimer des applications. |  |
| app;program;package;uninstall;update;rpmdrake;emporium | application;programme;paquet;désinstaller;mise à jour;mettre à jour;rpmdrake;emporium | Keywords: nobody sees them, the search uses them |
| Software sources | Sources de logiciels |  |
| Choose where software and updates come from. | Choisir d’où viennent les logiciels et les mises à jour. |  |
| repository;media;mirror;package;rpmdrake;drakrpm-edit-media | dépôt;média;miroir;paquet;rpmdrake;drakrpm-edit-media | Keywords: nobody sees them, the search uses them |
| Network connections | Connexions réseau |  |
| Set up Wi-Fi, wired and VPN connections. | Régler les connexions Wi-Fi, filaires et VPN. |  |
| wifi;wireless;internet;ethernet;cable;box;router;draknetcenter;drakconnect;drakvpn;drakgw | wifi;sans fil;internet;ethernet;câble;box;routeur;partage de connexion;draknetcenter;drakconnect;drakvpn;drakgw | Keywords: nobody sees them, the search uses them |
| Firewall | Pare-feu |  |
| Choose which services of this computer the network can reach. | Choisir les services de cet ordinateur que le réseau peut joindre. |  |
| security;block;allow;port;shorewall;firewalld;drakfirewall | sécurité;bloquer;autoriser;port;firewall;shorewall;firewalld;drakfirewall | Keywords: nobody sees them, the search uses them |
| Backup firewall | Pare-feu de secours |  |
| Let a second computer take over when the one that runs the firewall stops. | Laisser un second ordinateur prendre le relais quand celui du pare-feu s’arrête. |  |
| high availability;redundancy;failover;ucarp;drakinvictus | haute disponibilité;redondance;relais;ucarp;drakinvictus | Keywords: nobody sees them, the search uses them |
| Go through another computer to reach the Internet. | Passer par un autre ordinateur pour aller sur Internet. |  |
| http;socks;company;school;drakproxy | mandataire;http;socks;entreprise;école;drakproxy | Keywords: nobody sees them, the search uses them |
| Network folders | Dossiers du réseau |  |
| Open the files that other computers share. | Ouvrir les fichiers que d’autres ordinateurs partagent. |  |
| share;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare | partage;partagés;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare | Keywords: nobody sees them, the search uses them |
| Screen | Écran |  |
| monitor;display;resolution;projector;refresh rate;scale;xfdrake | moniteur;affichage;résolution;vidéoprojecteur;fréquence;échelle;xfdrake | Keywords: nobody sees them, the search uses them |
| Night light | Lumière nocturne |  |
| Make the colours of the screen warmer in the evening. | Rendre les couleurs de l’écran plus chaudes le soir. |  |
| blue light;night mode;night color;warm;eyes;redshift | lumière bleue;mode nuit;night light;yeux;fatigue;redshift | Keywords: nobody sees them, the search uses them |
| Keyboard | Clavier |  |
| Choose the layout of the keys and how they repeat. | Choisir la disposition des touches et leur répétition. |  |
| layout;azerty;qwerty;numlock;keyboarddrake | azerty;qwerty;bépo;verr num;keyboarddrake | Keywords: nobody sees them, the search uses them |
| Mouse and touchpad | Souris et pavé tactile |  |
| Set the speed, the buttons and the scrolling. | Régler la vitesse, les boutons et le défilement. |  |
| pointer;cursor;click;left-handed;trackpad;mousedrake | pointeur;curseur;clic;gaucher;touchpad;mousedrake | Keywords: nobody sees them, the search uses them |
| Desktop effects | Effets du bureau |  |
| Choose how the windows move, appear and disappear. | Choisir comment les fenêtres bougent, apparaissent et disparaissent. |  |
| animation;transparency;shadow;compositing;3d;drak3d | animation;transparence;ombre;composition;3d;drak3d | Keywords: nobody sees them, the search uses them |
| Date and time | Date et heure |  |
| Set the clock and the time zone. | Régler l’horloge et le fuseau horaire. |  |
| clock;hour;timezone;summer time;ntp;drakclock | horloge;fuseau;heure d’été;pendule;ntp;drakclock | Keywords: nobody sees them, the search uses them |
| System services | Services du système |  |
| Start, stop and check the programs that run in the background. | Démarrer, arrêter et vérifier les programmes qui tournent en arrière-plan. |  |
| daemon;systemd;server;drakxservices | démon;daemon;systemd;serveur;drakxservices | Keywords: nobody sees them, the search uses them |
| Computer startup | Démarrage de l’ordinateur |  |
| Choose the system that starts by default and how long the menu waits. | Choisir le système lancé par défaut et la durée d’attente du menu. |  |
| boot;bootloader;grub;kernel options;dual boot;drakboot | boot;amorçage;chargeur;grub;options du noyau;double démarrage;drakboot | Keywords: nobody sees them, the search uses them |
| Users | Utilisateurs |  |
| Add and remove accounts, and change passwords. | Ajouter et supprimer des comptes, et changer les mots de passe. |  |
| account;password;group;family;userdrake;drakuser | compte;mot de passe;groupe;famille;userdrake;drakuser | Keywords: nobody sees them, the search uses them |
| Language and region | Langue et région |  |
| Choose the language of the system and the format of dates and numbers. | Choisir la langue du système et le format des dates et des nombres. |  |
| translation;country;locale;currency;localedrake;draklocale | traduction;pays;locale;monnaie;localedrake;draklocale | Keywords: nobody sees them, the search uses them |
| Fonts | Polices de caractères |  |
| See the installed fonts and add new ones. | Voir les polices installées et en ajouter. |  |
| typeface;lettering;ttf;otf;drakfont | typographie;écriture;fontes;ttf;otf;drakfont | Keywords: nobody sees them, the search uses them |
| Login screen | Écran de connexion |  |
| Choose its look, or open the session without a password when the computer starts. | Choisir son apparence, ou ouvrir la session sans mot de passe au démarrage. |  |
| automatic login;autologin;display manager;sddm;drakedm;drakautologin | connexion automatique;autologin;gestionnaire de connexion;sddm;drakedm;drakautologin | Keywords: nobody sees them, the search uses them |
| Hardware | Matériel |  |
| See the devices of this computer and set them up. | Voir les périphériques de cet ordinateur et les régler. |  |
| device;driver;graphics card;sound card;peripheral;nvidia;harddrake | pilote;carte graphique;carte son;composant;nvidia;harddrake | Keywords: nobody sees them, the search uses them |
| Disks and partitions | Disques et partitions |  |
| Create, resize and delete partitions. | Créer, redimensionner et supprimer des partitions. |  |
| hard drive;ssd;usb stick;format;mount;partitioning;diskdrake | disque dur;ssd;clé usb;formater;monter;partitionner;partitionnement;diskdrake | Keywords: nobody sees them, the search uses them |
| Printers | Imprimantes |  |
| Add a printer and look at its print jobs. | Ajouter une imprimante et voir ses impressions en cours. |  |
| print;printing;cups;ink;paper;printerdrake | imprimer;impression;cups;encre;papier;printerdrake | Keywords: nobody sees them, the search uses them |
| Scan documents and pictures. | Numériser des documents et des images. |  |
| scan;digitize;sane;airscan;scannerdrake | scanneur;scan;numérisation;photocopie;sane;airscan;scannerdrake | Keywords: nobody sees them, the search uses them |
| Power | Énergie |  |
| Choose when the screen turns off and when the computer goes to sleep. | Choisir quand l’écran s’éteint et quand l’ordinateur se met en veille. |  |
| battery;sleep;suspend;hibernate;laptop;brightness;ups;drakups | batterie;veille;hibernation;portable;luminosité;onduleur;drakups | Keywords: nobody sees them, the search uses them |
| System backups | Sauvegardes du système |  |
| Save the state of the system and go back to it after a problem. | Enregistrer l’état du système et y revenir après un problème. |  |
| backup;restore;snapshot;undo;timeshift;draksnapshot | restaurer;restauration;instantané;revenir en arrière;timeshift;draksnapshot | Keywords: nobody sees them, the search uses them |
| Free up space | Libérer de l’espace |  |
| Delete caches, temporary files and other files you do not need. | Supprimer les caches, les fichiers temporaires et d’autres fichiers inutiles. |  |
| clean;cleaner;cleanup;full disk;trash;history;bleachbit | nettoyer;nettoyage;ménage;disque plein;corbeille;historique;bleachbit | Keywords: nobody sees them, the search uses them |
| System logs | Journaux du système |  |
| Read what the system noted, to understand a problem. | Lire ce que le système a noté, pour comprendre un problème. |  |
| journal;log;error;crash;syslog;logdrake | log;historique;erreur;plantage;syslog;logdrake | Keywords: nobody sees them, the search uses them |
| Old kernels | Anciens noyaux |  |
| kernel;boot menu;full disk;remove-old-kernels | kernel;linux;menu de démarrage;disque plein;remove-old-kernels | Keywords: nobody sees them, the search uses them |
| Plasma System Settings | Configuration du système (Plasma) |  |
| GNOME Settings | Paramètres (GNOME) |  |
| Cinnamon Settings | Paramètres du système (Cinnamon) |  |
| GNOME Files | Fichiers (GNOME) |  |
| Xfce Display Settings | Affichage (Xfce) |  |
| MATE Display Preferences | Affichage (MATE) |  |
| LXQt Monitor Settings | Écran (LXQt) |  |
| Xfce Keyboard Settings | Clavier (Xfce) |  |
| MATE Keyboard Preferences | Clavier (MATE) |  |
| Xfce Mouse Settings | Souris et pavé tactile (Xfce) |  |
| MATE Mouse Preferences | Souris (MATE) |  |
| Xfce Window Manager Tweaks | Peaufinage des fenêtres (Xfce) |  |
| MATE Window Preferences | Fenêtres (MATE) |  |
| GNOME Fonts | Polices (GNOME) |  |
| KDE Partition Manager | Gestionnaire de partitions de KDE |  |
| GNOME Disks | Disques (GNOME) |  |
| Xfce Power Manager | Gestionnaire d’alimentation (Xfce) |  |
| MATE Power Management | Gestionnaire d’énergie (MATE) |  |
| LXQt Power Management | Gestion de l’énergie (LXQt) |  |
| GNOME Logs | Journaux (GNOME) |  |
| Alternative control center for Mageia | Centre de contrôle alternatif pour Mageia |  |
| Find and open the settings of Mageia | Trouver et ouvrir les réglages de Mageia |  |
| settings;configuration;system;administration; | réglages;paramètres;configuration;système;administration; |  |
| Arcana gathers the system settings of Mageia in one window. It does not replace the tools: it finds them and opens them. | Arcana rassemble les réglages système de Mageia dans une seule fenêtre. Il ne remplace pas les outils&nbsp;: il les trouve et les ouvre. |  |
| Arcana is an unofficial project, not made by Mageia. | Arcana est un projet non officiel, qui n’est pas réalisé par Mageia. |  |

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
- M3c, M3d and M4, a stack of three pull requests (9 into 8, 8 into 7, 7 into `main`: `8a961d7`, 2026-12-29), after the sixth run of the acceptance test:
  - M3c (pull request 7): the rest of the keyboard, the screen reader, the contrast, the title "Arcana", the French names of the tools, version 0.6.0.
  - M3d (pull request 8): the dark mode outside Plasma, the icon on X11, the message of a Wayland session that refuses a tool of Mageia, tests in a real GNOME Shell and a real Xfce, version 0.7.0.
  - M4 (pull request 9): the release candidate, version 0.8.0. No new function: the proof of the definition of done, the RPM updated, removed and measured in containers, the README and the public texts, the publication checklist, the French texts, the cleaning.
- 0.8.1 (merged, pull request 12, `da915e3`, 2026-12-30): what the audit and the seventh run found: dark mode outside Plasma, search with sentences, tools of the system only, `--version`, `--help`, Ctrl-C.
- New repository `VertOurs/Arcana` (2026-12-25): links and names, one CI job `test` that sums up the others, a check of the names and addresses in the history, Dependabot, templates for issues and pull requests, README with a picture. The picture `docs/screenshots/arcana.png` was taken in a Mageia 10 container, with fake commands in place of the tools (taken again on 2026-12-26 for M3a, with `arcana-dark.png`).

## Current task plan

Branch `milestone/0.10.0-tools`, from `feature/new-window` (2026-12-30), version 0.10.0. One part, one commit.

- [x] A. The catalog: the entry "Updates", the first tools that a new user expects, "Old kernels" gone, four new fields (`asks_password`, `note`, `about_change`, `change_is_risky`).
- [x] B. The package recommends the tools of each desktop, and a test compares it with the catalog. The way without Emporium: a status for "never mind" (`cancel_status`), dnfdragora tried with three tools.
- [x] C. A tool opens by itself once it is installed.
- [x] D. The window "Choose the tools", in place of the menu of each entry.
- [x] E. The padlock.
- [x] G. The acceptance test follows, played in a KWin without a screen.
- [x] H. The window looked at, on Plasma, GNOME and Xfce, in light and in dark, in the two sizes.
- [x] I. The documents.
- [x] One defect of 0.9.0, found by the ninth run: the label of a missing tool on two lines, in the list.

Not verified: everything on a VM; the window that comes in front after an installation; Timeshift, which may crash at its first start in the version of Mageia 10 (25.12.2; corrected by its authors in 26.11.0); ManaFirewall and firewall-config, which may ask for a password without a padlock; the voice of the screen reader (only the record of Orca was read).

For the security review: print-manager, recommended on Plasma, brings CUPS and Avahi. The presets of Mageia then switch on `avahi-daemon`, `cups.socket` and `cups.path` (read in the presets, not seen on a system that was started). To look at on a real one: `systemctl is-enabled` and `is-active` of these three and of `cups-browsed`, and `ss -tulpn`.

### Plan of 0.9.0, done

Branch `feature/new-window`, from `main` (2026-12-30), version 0.9.0. One part, one commit.

- [x] A. The drawings, found by the `id` of the entry, and the icon of the program.
- [x] B. The top band: search, title, views, general menu.
- [x] C. The cards. D. The list, and the choice that is kept. F. No button at the end of a line.
- [x] E. The general menu. G. The foot of the column, and a missing tool that is not an error.
- [x] H. The tests of the window in both views, light and dark, on Plasma, GNOME and Xfce.
- [x] I. The acceptance test uses the cards, and only asks for names of pictures that the host takes.
- [x] J. The window looked at beside the mockups, and the four screenshots.
- [x] K. The documents.

Not verified, after the ninth run: the voice of the screen reader (only the record of Orca was read); a real browser behind the two links; the ring that turns, on a real screen.

What differs from the mockups, and why:

- No padlock: decided by VertOurs, not for this version. It came in 0.10.0.
- The sentence of a card has the normal colour of the text, not a grey: contrast 4.5 at least with every theme.
- The icons of the buttons are the ones of the theme. That of the cards is a grid of small dots in Breeze, and that of the list differs from one theme to the other.
- The chosen colours (button, category, star) are the ones of the theme.
- On the right of the cards, the width of the scroll bar is always free (ADR 0011).
- In English, "Screen, keyboard and mouse" takes two lines while it is the open category: bold, with the star, it is wider than the column.

The double reading of the message of a missing tool by Orca is solved (part G): "... is not installed" once, then the button "Install".

What M4 did, kept for the table below: A, the definition of done with its proofs; B, `scripts/rpm-lifecycle.sh`, run on 2026-12-29, every step passed (`docs/DEPENDENCIES.md`, "What dnf adds, and what it leaves"); C, the scenarios played in a KWin without a screen; D, the README and each of its commands tried as it is; E, the publication checklist and the section 0.8.0 of `CHANGELOG.md`; F, the French texts; G, the cleaning (vulture, unused texts, links). One defect of the development tools was found there and corrected in `scripts/dev-setup.sh` (`docs/DEPENDENCIES.md`, "Traps").

### The definition of done of version 1, line by line

The lines are those of `docs/SPEC.md`. Each proof was played again or read again on 2026-12-29, in the session of M4, unless the line says otherwise. "Sixth run" is the full run of the acceptance test of 2026-12-29 in the VM (commit `ebfc7c8`, the same files as `main`, version 0.8.0, Plasma on Wayland), added to the table after it. "CI" is the job `test`.

| Line of the definition | Proof | Missing |
|---|---|---|
| The RPM installs on a fresh Mageia 10 | Played again: `scripts/rpm-lifecycle.sh` (containers, RPM 0.8.0): installed on the bare image, beside Plasma alone, GNOME alone and Xfce alone, `rpm -V` silent each time; updated from 0.5.0; removed. The command of the README, as it is, on the bare image with its own repositories. CI: `scripts/checks/mageia-install.sh`, at each commit. In a VM: step `install` of the sixth run (0.8.0, Plasma): built from the commit, installed with dnf, `rpm -V` | Nothing |
| and the control center opens on Plasma | Played again in a container: 672 tests and the 15 tests of the scenarios, all passed, on the commit ea8977f; the window with the theme of Plasma (`tests/ui/test_window.py`, `mageia-install.sh`). In a VM: `start-light` and `start-dark` of the sixth run (0.8.0), started from the menu, in light and in dark | Nothing |
| on GNOME and Xfce | In a VM: the seventh run (2026-12-29, 0.8.0): both sessions, the window, each category, "Date and time". Played again in a container: `tests/ui/test_other_desktops.py`, in a real GNOME Shell (Wayland) and a real Xfce (X11) without a screen: the window, real keys, light and dark, the icon of the title bar. Read again: a whole session opened by sddm, once, in a container (`docs/INVENTORY.md`, "Seen on the other desktops") | Nothing: the dark mode, wrong in the seventh run, is good in the eighth one (0.8.1), and the new window in the ninth one (0.9.0) |
| Every catalog entry that is installed launches correctly | Read again, in the catalog and the scenarios of the commit dd20f79: the second run (2026-12-26, version 0.3.0, Plasma) opened 27 entries of 28 with the tools of Plasma; rpmdrake and drakrpm-editmedia in `software`; drakclock in the fifth run. Played again in a container: every page of System Settings of the catalog and BleachBit, really opened from Arcana (`tests/ui/test_real_tools.py`); every tool of every desktop with fake commands (`tests/core/test_shipped_catalog.py`). In a VM, with 0.8.0: the scenario `tools` of the sixth run, 26 entries of 28 opened and closed without an error | The eighth run (0.8.1): 27 entries of 28. The firewall: defect of Mageia, a known limit. "System services", good in the eighth run: in the sixth one SystemdGenie crashed (SIGSEGV) when its window was closed, and Arcana showed the right message: a defect of Qt or of SystemdGenie, that the scenario `screen-reader` had set off (`scripts/acceptance/README.md`, "After the seventh run"). The tools that Plasma replaces and those of the other desktops: opened one by one in containers only (`docs/INVENTORY.md`), never from Arcana in their session, except "Date and time" on GNOME and Xfce |
| (manual checklist run by VertOurs) | The pictures of the fourth run were read by VertOurs (2026-12-28, 38 pictures). The 89 pictures of the sixth run were read again (2026-12-29) | **Missing**: the acceptance of VertOurs on the release candidate. The list: "Review" above |
| English and French are complete | Played again: `scripts/checks/check_translations.py` (in `scripts/check.sh`): no text without a French translation, none obsolete. The French file is in the package: `mageia-install.sh` reads the French refusal of root. Every French text read again in M4 (table above), and confirmed by VertOurs on 2026-12-29 | Nothing |
| `scripts/check.sh` is green locally and in CI | Locally: played at each commit of this branch by the git hook, "All checks passed" (in the cloud session, without Kirigami: the tests of the window are skipped there, and played in the container, line 2). CI: the three jobs of the commit `8a961d7` of `main` are green (read on 2026-12-29) | Nothing |
| README with a screenshot | Read again: `README.md` has three pictures, taken in containers with fake commands, without personal data and without metadata. Taken again for the new window of 0.9.0: four pictures | Nothing |
| CHANGELOG with a version number | `CHANGELOG.md`, a section for each version since 0.8.0; `scripts/checks/check_versions.py` compares it with the code | Nothing. 1.0.0 comes in another pull request |
| VertOurs creates the tag and the release | Not for Claude. The text of the release and the order of the steps: `docs/internal/PUBLICATION.md` | **Missing** on purpose: after the audit |

What the table says in one sentence: everything that a container can prove is proved on 0.8.0; what only a real system proves was seen on 0.8.0 for Plasma, with two entries that were not good, and for GNOME and Xfce, with a dark mode that was not. The eighth run saw the three desktops good on 0.8.1, with the firewall as the only entry that does not open. The ninth run saw the same on 0.9.0. 0.10.0 did not run on a VM yet.

## Blockers

None.

## Decisions waiting for VertOurs

Chosen by Claude for 0.10.0, on 2026-12-30, and applied. Each one is easy to take back:

| Choice | To take it back |
|---|---|
| The first tool of an entry is the one of the desktop, then the one of Mageia, then a neutral one (before: the neutral one first) | The order of the tools in `src/arcana/data/catalog.toml`, and the table `OPENS` of `tests/core/test_shipped_catalog.py`; principle 3 of `docs/SPEC.md` |
| Timeshift comes with Arcana on every desktop, although its version of Mageia 10 may crash at its first start | The line `Recommends: timeshift` of `packaging/arcana.spec`, and the table `OPENS` of `tests/core/test_new_system.py`: the button "Install" then brings it |
| print-manager comes on Plasma (45 MB with CUPS, and Avahi) | Its line in the spec file. "Printers" then opens system-config-printer, which asks for the packages of HP at each opening |
| No Skanpage on Plasma (28 MB), no Simple Scan outside GNOME (149 MB): the button "Install" brings them | One line for each in the spec file |
| Arcana waits 30 minutes for an installation, then no longer opens the tool by itself | `PATIENCE` in `src/arcana/core/awaited.py` |
| The status 255 of Mageia Update counts as "not opened", not as an error. A real crash of it would look the same | `cancel_status` in the catalog |
| The right button of the mouse, the Menu key and Shift+F10 open the window of the tools on the entry | `EntryDelegate.qml`: nothing, or a menu |
| The padlock: its two texts, and no padlock for ManaFirewall and firewall-config, not checked | `Padlock.qml` and `core/control_center.py` for the texts, `asks_password` in the catalog |
| The French texts of the window, of the notes and of the warnings | `po/fr.po`; the first table of "French texts" above |

Older:

- More time for the job `mageia` of the CI: 45 minutes instead of 30 (`docs/internal/PROPOSALS.md`, 7).

Taken on 2026-12-29 (VertOurs):

1. **breeze-common** stays recommended by the package, for the dark colours outside Plasma: ADR 0010 is accepted.
2. **The field `root_window`** of the catalog and its message are confirmed (ADR 0009, "Launch"): Arcana does not open a drak* tool in a Wayland session without `XAUTHORITY`, and never opens the access itself (`xhost`).
3. **The French names of the tools** are confirmed (ADR 0009, field `tool`), and the French texts read again in M4.
4. **The internal files** (`docs/internal/PUBLICATION.md`, point 2): the recommendations are accepted. In the pull request of 1.0.0, `docs/internal/` and the section "Central state" of `CLAUDE.md` go; everything else stays, `.claude/hooks/` included. Nothing is removed before.
5. **`scripts/rpm-lifecycle.sh`** does not go into the CI (`docs/internal/PROPOSALS.md`, 4): a session runs it before the tag.

Taken on 2026-12-28, still to do:

- After version 1: ask Mageia to let an ordinary user open msecgui (`docs/SPEC.md`, "Open questions").

## Notes for later

- For the audit, seen in M4:
  - The CI gives the same version and release to the RPM of every commit (`0.8.0-1`). On a system that has one, `dnf install` of a newer build of the same version does nothing: `dnf reinstall` is needed. The acceptance test removes the package first for that reason. For 1.0.0 it does not matter: one build.
  - The AppStream file has neither a picture nor a release: a software center shows Arcana without them. To fill with 1.0.0.
  - `dnf` warns "skipped OpenPGP checks" for the RPM of the CI: it is not signed. The text of the release says so.
  - After `dnf remove arcana`, `~/.cache/arcana` stays (the cache of Qt), beside `~/.config/arcana`. The README says so.
- Icons (since 0.9.0, only the categories have a name of icon in the catalog; the rest of this line is about 0.8.1): every name of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (files of the packages, looked at again on 2026-12-26), except `weather-clear-night`, which is missing in Mint-Y and in Adwaita (only its symbolic version exists there). The generic icon `preferences-system` shows then. Five of the six symbolic names of the categories are not in Mint-Y itself: it inherits them from Adwaita, or shows its own icon in colour.
- With the large letters of GNOME, a message with the button "Install" that is open while the user makes the window narrow: the button then covers the end of the text and the cross. Kirigami 6.22 does not compute the height of its `InlineMessage` again (seen on 2026-12-30 in a container; not in a window that is narrow from the start, nor on Xfce). Closed and opened again, the message is right.
- LXQt: its theme tells Qt neither "light" nor "dark", so Arcana stays light. Comparing the colours of its palette would solve it.
- Cinnamon with Mint-Y: three categories are plain shapes, because Mint-Y has only a version in colour of these icons and Arcana gives them one colour (since M3c).
- The tools offered to the user were tried with fake commands on the six desktops (`tests/core/test_shipped_catalog.py`). That KDE Partition Manager, GNOME Disks, Skanpage, KSystemLog and Filelight work well on every desktop is the word of VertOurs (2026-12-28), not seen yet.
- Tests of the window: PySide6 6.10 can give back an item of Kirigami as an enumeration named "Icon" when the probe looks at the window several times. `tests/ui/window_probe.py` keeps every item it has seen (`SEEN`), which avoids it.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`: the seventh waits for a decision, more time for the job `mageia` of the CI. The sixth is accepted and merged. The fourth (run `scripts/rpm-lifecycle.sh` in the CI) was refused on 2026-12-29. The fifth is accepted, for the pull request of 1.0.0: the section "Central state" of `CLAUDE.md`, a protected file.
