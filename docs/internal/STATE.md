# State (internal, remove before publication)

Updated: 2026-12-28

## Now

Milestone M3b, the setting "choose another tool", is finished: branch `milestone/m3b-other-tool`, version 0.5.0, pull request to review. M3a is merged (pull request 4, `3bbea81`, 2026-12-28). Next, after the merge: M3c (the rest of the keyboard, the screen reader, GNOME and Xfce, the other pictures of the README).

The acceptance test ran twice on every scenario (2026-12-25 on 34b89ee, 2026-12-26 on dd20f79), once on 2026-12-26 on `install-button` alone (commit 4861c42), and once on 2026-12-28 on the six scenarios of M3a: all good, no crash, 38 pictures read by VertOurs, who then merged. What each run confirmed and found: `scripts/acceptance/README.md`. One defect is left, the firewall: it comes from Mageia, and it was reported to Mageia on 2026-12-28.

On 2026-12-25, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private.

## M3b review

For VertOurs. Only what no automatic test checks. The tests already choose a tool with the mouse and with the keyboard in the real window, open it, start Arcana again, go back to the default choice, and try a removed tool, a damaged file and a folder that cannot be written; at 540 x 360, in French and in Esperanto, no line and no menu is cut. The new scenario `other-tool` was played in a KWin without a screen, with fake tools.

- [ ] Look at the two pictures of the window, `docs/screenshots/arcana.png` and `docs/screenshots/arcana-dark.png`: four lines now end with a small button.
- [ ] Play the scenarios in the virtual machine (**not run on a VM yet**), then read the report:

  ```bash
  cd ~/outil-recette-arcana
  git fetch origin && git switch --detach origin/milestone/m3b-other-tool
  bash scripts/acceptance/vm-acceptance.sh --branch milestone/m3b-other-tool start-light start-dark keyboard other-tool
  ```

- [ ] In the report of `other-tool`: the window of drakclock is not the one of System Settings; on the two last pictures the menu is open (Shift+F10, then the Menu key: their scancodes were never sent to the VM). Copy the class of the window of drakclock into `scripts/acceptance/windows.toml`, where it is still `?`.
- [ ] On the real Plasma, with the mouse: the bubble "Choose another tool" under the pointer, the menu, and "Disks and partitions" with GParted instead of KDE Partition Manager.

From M2, not done yet:

- [ ] Apply one harmless change in one tool, for example the time zone: the acceptance test opens and closes, it applies nothing.
- [ ] Read the texts below again: a test knows that a translation exists, not that it is right.

Later, in M3c: the real GNOME, Xfce, MATE, LXQt and Cinnamon (the acceptance test runs on Plasma only; their tools were opened one by one in a container, `docs/INVENTORY.md`, "Entries added in M2"), and a real screen reader (the tests read what a screen reader receives, nobody has listened to it).

### Texts to read again

Files: `po/fr.po` and `po/eo.po`. The Esperanto needs the most attention. The program replaces the words between braces.

Added in M3b (button of a line, menu, message):

| English | French | Esperanto |
|---|---|---|
| Choose another tool | Choisir un autre outil | Elekti alian ilon |
| Back to the default choice | Revenir au choix par défaut | Reveni al la defaŭlta elekto |
| Your choice could not be saved. Reason given by the system: {reason} | Votre choix n’a pas pu être enregistré. Raison donnée par le système : {reason} | Via elekto ne povis esti konservita. Kialo donita de la sistemo: {reason} |

Added in M2 (button, category, entries):

| English | French | Esperanto |
|---|---|---|
| Install | Installer | Instali |
| Screen, keyboard and mouse | Écran, clavier et souris | Ekrano, klavaro kaj muso |
| Backup firewall | Pare-feu de secours | Rezerva fajromuro |
| Let a second computer take over when the one that runs the firewall stops. | Laisser un second ordinateur prendre le relais quand celui du pare-feu s’arrête. | Lasi duan komputilon transpreni, kiam tiu de la fajromuro haltas. |
| Proxy | Serveur mandataire (proxy) | Retperanto (prokurilo) |
| Go through another computer to reach the Internet. | Passer par un autre ordinateur pour aller sur Internet. | Iri tra alia komputilo por atingi la interreton. |
| Network folders | Dossiers du réseau | Retaj dosierujoj |
| Open the files that other computers share. | Ouvrir les fichiers que d’autres ordinateurs partagent. | Malfermi la dosierojn, kiujn aliaj komputiloj kundividas. |
| Screen | Écran | Ekrano |
| Set the resolution and arrange several screens. | Régler la définition et disposer plusieurs écrans. | Agordi la distingivon kaj aranĝi plurajn ekranojn. |
| Night light | Lumière nocturne | Nokta lumo |
| Make the colours of the screen warmer in the evening. | Rendre les couleurs de l’écran plus chaudes le soir. | Varmigi la kolorojn de la ekrano vespere. |
| Keyboard | Clavier | Klavaro |
| Choose the layout of the keys and how they repeat. | Choisir la disposition des touches et leur répétition. | Elekti la aranĝon de la klavoj kaj ilian ripetadon. |
| Mouse and touchpad | Souris et pavé tactile | Muso kaj tuŝplato |
| Set the speed, the buttons and the scrolling. | Régler la vitesse, les boutons et le défilement. | Agordi la rapidon, la butonojn kaj la rulumadon. |
| Desktop effects | Effets du bureau | Labortablaj efektoj |
| Choose how the windows move, appear and disappear. | Choisir comment les fenêtres bougent, apparaissent et disparaissent. | Elekti, kiel la fenestroj moviĝas, aperas kaj malaperas. |
| Users | Utilisateurs | Uzantoj |
| Add and remove accounts, and change passwords. | Ajouter et supprimer des comptes, et changer les mots de passe. | Aldoni kaj forigi kontojn, kaj ŝanĝi pasvortojn. |
| Language and region | Langue et région | Lingvo kaj regiono |
| Choose the language of the system and the format of dates and numbers. | Choisir la langue du système et le format des dates et des nombres. | Elekti la lingvon de la sistemo kaj la formon de datoj kaj nombroj. |
| Fonts | Polices de caractères | Tiparoj |
| See the installed fonts and add new ones. | Voir les polices installées et en ajouter. | Vidi la instalitajn tiparojn kaj aldoni novajn. |
| Login screen | Écran de connexion | Ensaluta ekrano |
| Choose its look, or open the session without a password when the computer starts. | Choisir son apparence, ou ouvrir la session sans mot de passe au démarrage. | Elekti ĝian aspekton, aŭ malfermi la seancon sen pasvorto dum la starto. |
| Printers | Imprimantes | Printiloj |
| Add a printer and look at its print jobs. | Ajouter une imprimante et voir ses impressions en cours. | Aldoni printilon kaj vidi ĝiajn presotaskojn. |
| Scanner | Numériseur (scanner) | Skanilo |
| Scan documents and pictures. | Numériser des documents et des images. | Skani dokumentojn kaj bildojn. |
| Power | Énergie | Energio |
| Choose when the screen turns off and when the computer goes to sleep. | Choisir quand l’écran s’éteint et quand l’ordinateur se met en veille. | Elekti, kiam la ekrano malŝaltiĝas kaj kiam la komputilo dormas. |
| System logs | Journaux du système | Sistemaj protokoloj |
| Read what the system noted, to understand a problem. | Lire ce que le système a noté, pour comprendre un problème. | Legi, kion la sistemo notis, por kompreni problemon. |
| Old kernels | Anciens noyaux | Malnovaj kernoj |
| Remove the old versions of the heart of the system, which updates leave behind. | Supprimer les anciennes versions du cœur du système, que les mises à jour laissent. | Forigi la malnovajn versiojn de la koro de la sistemo, kiujn la ĝisdatigoj postlasas. |

Keywords, added in M2 ("nvidia", for "Hardware", in M3b). Nobody sees them, the search uses them. Each language has its own list:

| Entry | English | French | Esperanto |
|---|---|---|---|
| Install and remove software | app;program;package;uninstall;update;rpmdrake;emporium | application;programme;paquet;désinstaller;mise à jour;mettre à jour;rpmdrake;emporium | aplikaĵo;programo;pakaĵo;malinstali;ĝisdatigi;rpmdrake;emporium |
| Software sources | repository;media;mirror;package;rpmdrake;drakrpm-edit-media | dépôt;média;miroir;paquet;rpmdrake;drakrpm-edit-media | deponejo;spegulo;pakaĵo;datumportilo;rpmdrake;drakrpm-edit-media |
| Network connections | wifi;wireless;internet;ethernet;cable;box;router;draknetcenter;drakconnect;drakvpn;drakgw | wifi;sans fil;internet;ethernet;câble;box;routeur;partage de connexion;draknetcenter;drakconnect;drakvpn;drakgw | vifio;sendrata;interreto;eterreto;kablo;enkursigilo;draknetcenter;drakconnect;drakvpn;drakgw |
| Firewall | security;block;allow;port;shorewall;firewalld;drakfirewall | sécurité;bloquer;autoriser;port;firewall;shorewall;firewalld;drakfirewall | sekureco;bloki;permesi;pordo;shorewall;firewalld;drakfirewall |
| Backup firewall | high availability;redundancy;failover;ucarp;drakinvictus | haute disponibilité;redondance;relais;ucarp;drakinvictus | alta disponeblo;redundo;transpreno;ucarp;drakinvictus |
| Proxy | http;socks;company;school;drakproxy | mandataire;http;socks;entreprise;école;drakproxy | proxy;http;socks;entrepreno;lernejo;drakproxy |
| Network folders | share;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare | partage;partagés;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare | kundividado;samba;windows;nfs;webdav;nas;ftp;sftp;draksambashare |
| Screen | monitor;display;resolution;projector;refresh rate;scale;xfdrake | moniteur;affichage;résolution;vidéoprojecteur;fréquence;échelle;xfdrake | monitoro;vidigilo;projekciilo;frekvenco;skalo;xfdrake |
| Night light | blue light;night mode;night color;warm;eyes;redshift | lumière bleue;mode nuit;night light;yeux;fatigue;redshift | blua lumo;nokta reĝimo;night light;okuloj;redshift |
| Keyboard | layout;azerty;qwerty;numlock;keyboarddrake | azerty;qwerty;bépo;verr num;keyboarddrake | azerty;qwerty;supersignoj;keyboarddrake |
| Mouse and touchpad | pointer;cursor;click;left-handed;trackpad;mousedrake | pointeur;curseur;clic;gaucher;touchpad;mousedrake | montrilo;kursoro;klako;maldekstrulo;tuŝtabulo;mousedrake |
| Desktop effects | animation;transparency;shadow;compositing;3d;drak3d | animation;transparence;ombre;composition;3d;drak3d | animacio;travidebleco;ombro;kunmetado;3d;drak3d |
| Date and time | clock;hour;timezone;summer time;ntp;drakclock | horloge;fuseau;heure d’été;pendule;ntp;drakclock | horloĝo;horzono;somera tempo;ntp;drakclock |
| System services | daemon;systemd;server;drakxservices | démon;daemon;systemd;serveur;drakxservices | demono;systemd;servilo;drakxservices |
| Computer startup | boot;bootloader;grub;kernel options;dual boot;drakboot | boot;amorçage;chargeur;grub;options du noyau;double démarrage;drakboot | praŝargo;ekŝargilo;grub;opcioj de la kerno;drakboot |
| Users | account;password;group;family;userdrake;drakuser | compte;mot de passe;groupe;famille;userdrake;drakuser | konto;pasvorto;grupo;familio;userdrake;drakuser |
| Language and region | translation;country;locale;currency;localedrake;draklocale | traduction;pays;locale;monnaie;localedrake;draklocale | traduko;lando;lokaĵaro;valuto;localedrake;draklocale |
| Fonts | typeface;lettering;ttf;otf;drakfont | typographie;écriture;fontes;ttf;otf;drakfont | litertipo;presliteroj;ttf;otf;drakfont |
| Login screen | automatic login;autologin;display manager;sddm;drakedm;drakautologin | connexion automatique;autologin;gestionnaire de connexion;sddm;drakedm;drakautologin | aŭtomata ensaluto;ensalutilo;sddm;drakedm;drakautologin |
| Hardware | device;driver;graphics card;sound card;peripheral;nvidia;harddrake | pilote;carte graphique;carte son;composant;nvidia;harddrake | pelilo;grafika karto;sonkarto;ekipaĵo;nvidia;harddrake |
| Disks and partitions | hard drive;ssd;usb stick;format;mount;partitioning;diskdrake | disque dur;ssd;clé usb;formater;monter;partitionner;partitionnement;diskdrake | fiksita disko;ssd;usb-memoro;formati;surmeti;dispartigi;diskdrake |
| Printers | print;printing;cups;ink;paper;printerdrake | imprimer;impression;cups;encre;papier;printerdrake | presi;presado;presilo;cups;inko;papero;printerdrake |
| Scanner | scan;digitize;sane;airscan;scannerdrake | scanneur;scan;numérisation;photocopie;sane;airscan;scannerdrake | skanado;ciferecigi;sane;airscan;scannerdrake |
| Power | battery;sleep;suspend;hibernate;laptop;brightness;ups;drakups | batterie;veille;hibernation;portable;luminosité;onduleur;drakups | baterio;akumulatoro;dormigi;pasivumigi;tekkomputilo;heleco;drakups |
| System backups | backup;restore;snapshot;undo;timeshift;draksnapshot | restaurer;restauration;instantané;revenir en arrière;timeshift;draksnapshot | restaŭri;momentfoto;malfari;timeshift;draksnapshot |
| Free up space | clean;cleaner;cleanup;full disk;trash;history;bleachbit | nettoyer;nettoyage;ménage;disque plein;corbeille;historique;bleachbit | purigi;purigado;plena disko;rubujo;historio;bleachbit |
| System logs | journal;log;error;crash;syslog;logdrake | log;historique;erreur;plantage;syslog;logdrake | ĵurnalo;protokolo;eraro;kraŝo;syslog;logdrake |
| Old kernels | kernel;boot menu;full disk;remove-old-kernels | kernel;linux;menu de démarrage;disque plein;remove-old-kernels | linux;startmenuo;plena disko;remove-old-kernels |

From M1, not confirmed yet (categories and entries):

| English | French | Esperanto |
|---|---|---|
| Software | Logiciels | Programaro |
| Network and security | Réseau et sécurité | Reto kaj sekureco |
| System | Système | Sistemo |
| Hardware and disks | Matériel et disques | Aparataro kaj diskoj |
| Maintenance | Maintenance | Prizorgado |
| Install and remove software | Installer et supprimer des logiciels | Instali kaj forigi programojn |
| Find, add and remove applications. | Trouver, ajouter et supprimer des applications. | Trovi, aldoni kaj forigi aplikaĵojn. |
| Software sources | Sources de logiciels | Fontoj de programaro |
| Choose where software and updates come from. | Choisir d’où viennent les logiciels et les mises à jour. | Elekti, de kie venas la programoj kaj la ĝisdatigoj. |
| Network connections | Connexions réseau | Retaj konektoj |
| Set up Wi-Fi, wired and VPN connections. | Régler les connexions Wi-Fi, filaires et VPN. | Agordi la sendratajn, kablajn kaj VPN-konektojn. |
| Firewall | Pare-feu | Fajromuro |
| Choose which services of this computer the network can reach. | Choisir les services de cet ordinateur que le réseau peut joindre. | Elekti, kiujn servojn de ĉi tiu komputilo la reto povas atingi. |
| Date and time | Date et heure | Dato kaj horo |
| Set the clock and the time zone. | Régler l’horloge et le fuseau horaire. | Agordi la horloĝon kaj la horzonon. |
| System services | Services du système | Sistemaj servoj |
| Start, stop and check the programs that run in the background. | Démarrer, arrêter et vérifier les programmes qui tournent en arrière-plan. | Startigi, haltigi kaj kontroli la programojn, kiuj funkcias fone. |
| Computer startup | Démarrage de l’ordinateur | Starto de la komputilo |
| Choose the system that starts by default and how long the menu waits. | Choisir le système lancé par défaut et la durée d’attente du menu. | Elekti la sistemon, kiu startas defaŭlte, kaj la atendotempon de la menuo. |
| Hardware | Matériel | Aparataro |
| See the devices of this computer and set them up. | Voir les périphériques de cet ordinateur et les régler. | Vidi la aparatojn de ĉi tiu komputilo kaj agordi ilin. |
| Disks and partitions | Disques et partitions | Diskoj kaj subdiskoj |
| Create, resize and delete partitions. | Créer, redimensionner et supprimer des partitions. | Krei, regrandigi kaj forigi subdiskojn. |
| System backups | Sauvegardes du système | Savkopioj de la sistemo |
| Save the state of the system and go back to it after a problem. | Enregistrer l’état du système et y revenir après un problème. | Konservi la staton de la sistemo kaj reveni al ĝi post problemo. |
| Free up space | Libérer de l’espace | Liberigi spacon |
| Delete caches, temporary files and other files you do not need. | Supprimer les caches, les fichiers temporaires et d’autres fichiers inutiles. | Forigi kaŝmemorojn, provizorajn dosierojn kaj aliajn nenecesajn dosierojn. |

From M1, not confirmed yet (window and messages):

| English | French | Esperanto |
|---|---|---|
| Arcana could not read its list of tools: | Arcana n’a pas pu lire sa liste d’outils : | Arcana ne povis legi sian liston de iloj: |
| {tool} could not start. Reason given by the system: {reason} | {tool} n’a pas pu démarrer. Raison donnée par le système : {reason} | {tool} ne povis starti. Kialo donita de la sistemo: {reason} |
| Opening {tool}... | Ouverture de {tool}… | Malfermado de {tool}… |
| Not installed | Pas installé | Ne instalita |
| Not installed (Mageia package: {package}) | Pas installé (paquet Mageia : {package}) | Ne instalita (pakaĵo de Mageia: {package}) |
| {tool} is not installed. | {tool} n’est pas installé. | {tool} ne estas instalita. |
| {tool} is not installed. The Mageia package to install is: {package} | {tool} n’est pas installé. Le paquet Mageia à installer est : {package} | {tool} ne estas instalita. La instalenda pakaĵo de Mageia estas: {package} |
| {tool} was not opened. | {tool} n’a pas été ouvert. | {tool} ne estis malfermita. |
| {tool} stopped with an error (status {status}). To see the details, run this command in a terminal: {command} | {tool} s’est arrêté sur une erreur (code {status}). Pour voir les détails, lancez cette commande dans un terminal : {command} | {tool} haltis pro eraro (kodo {status}). Por vidi la detalojn, rulu ĉi tiun komandon en terminalo: {command} |
| Cause given by Qt: {cause} | Cause donnée par Qt : {cause} | Kialo donita de Qt: {cause} |
| Search | Rechercher | Serĉi |
| Categories | Catégories | Kategorioj |
| Tools | Outils | Iloj |
| Nothing found | Aucun résultat | Nenio trovita |
| Try another word. | Essayez un autre mot. | Provu alian vorton. |

From M0, not confirmed yet:

| English | French | Esperanto |
|---|---|---|
| Control Center | Centre de contrôle | Stircentro |
| Arcana does not run as root. Start it as an ordinary user: the tools it opens ask for the administrator password themselves. | Arcana ne se lance pas en tant qu’administrateur (root). Lancez-le avec un compte ordinaire : les outils qu’il ouvre demandent eux-mêmes le mot de passe administrateur. | Arcana ne funkcias kiel ĉefuzanto (root). Lanĉu ĝin per ordinara konto: la iloj, kiujn ĝi malfermas, mem petas la pasvorton de la administranto. |
| Arcana could not open its window. Check that Kirigami and qqc2-desktop-style are installed. | Arcana n’a pas pu ouvrir sa fenêtre. Vérifiez que Kirigami et qqc2-desktop-style sont installés. | Arcana ne povis malfermi sian fenestron. Kontrolu, ĉu Kirigami kaj qqc2-desktop-style estas instalitaj. |
| Find and open the settings of Mageia | Trouver et ouvrir les réglages de Mageia | Trovi kaj malfermi la agordojn de Mageia |
| settings;configuration;system;administration; | réglages;paramètres;configuration;système;administration; | agordoj;agordado;sistemo;administrado; |
| Arcana gathers the system settings of Mageia in one window. It does not replace the tools: it finds them and opens them. | Arcana rassemble les réglages système de Mageia dans une seule fenêtre. Il ne remplace pas les outils : il les trouve et les ouvre. | Arcana kunigas la sistemajn agordojn de Mageia en unu fenestro. Ĝi ne anstataŭas la ilojn: ĝi trovas kaj malfermas ilin. |
| Arcana is an unofficial project, not made by Mageia. | Arcana est un projet non officiel, qui n’est pas réalisé par Mageia. | Arcana estas neoficiala projekto, ne farita de Mageia. |

The Esperanto translation of drakconf writes "-Regejo" for "Control Center" (read on 2026-12-24). "Stircentro" is a different choice: VertOurs decides.

## Done

- Starter kit: safeguards (`.claude/`), `CLAUDE.md`, `docs/SPEC.md`, ADR 0001 to 0005, `ROADMAP.md`, `LICENSE`.
- VertOurs's decisions of December 2026 synced: licence GPL-2.0-or-later (ADR 0002), missing tools offered for installation, tool inventory in `docs/INVENTORY.md`.
- Framing of 2026-12-15, 18 and 23 synced: name Arcana (formerly CCA), Kirigami (ADR 0007), software management through Emporium, firewall, maintenance, first usable version (M1), ideas after version 1.
- M0 (merged, pull request 9 of `ccm`): verified dependencies, minimal window, root refused, translations, checks, git hook, two CI jobs, RPM built and proven alone on a bare Mageia 10, documentation.
- M1 (merged, pull request 10 of `ccm`): catalog in TOML with eleven entries, choice of the tool for the desktop, launch with clear errors, search, two-column window that works with the keyboard, three languages, version 0.2.0.
- Defects of M1, tests with real tools and acceptance test in the virtual machine (merged, pull request 2, 2026-12-25).
- M2 (merged, pull request 3, 2026-12-26): twenty-eight entries on six desktops, everyday words in the search, button "Install", version 0.3.0.
- M3a (merged, pull request 4, `3bbea81`, 2026-12-28): readable label "Not installed", no banner, spacing of the KDE guidelines, one style of icon in each column, version 0.4.0. Its six scenarios passed in the virtual machine the same day.
- New repository `VertOurs/Arcana` (2026-12-25): links and names, one CI job `test` that sums up the others, a check of the names and addresses in the history, Dependabot, templates for issues and pull requests, README with a picture. The picture `docs/screenshots/arcana.png` was taken in a Mageia 10 container, with fake commands in place of the tools (taken again on 2026-12-26 for M3a, with `arcana-dark.png`).

## Current task plan

Branch `milestone/m3b-other-tool` (VertOurs, 2026-12-28). Goal: point 5 of M3, a small button on each line to prefer another installed tool, and to go back to the default choice. Without a choice of the user, every entry opens the same tool as before. Version 0.5.0. One commit for each task; each one brings its test.

- [x] A. Bring the documents up to date after the merge of M3a (`STATE.md`, `ROADMAP.md`, `scripts/acceptance/README.md`).
- [x] B. Which tools are offered (`core/selection.py`, field `elsewhere` in `core/catalog.py` and `catalog.toml`; the offered tools of every entry on the six desktops, `tests/core/test_shipped_catalog.py`).
- [x] C. Keep the choice (`core/settings.py`, `core/control_center.py`; file `settings.json`, damaged file, refused writing, `tests/core/`).
- [x] D. The button and the menu (`Main.qml`, `EntryDelegate.qml`, `ui/backend.py`; mouse, keyboard, smallest window, `tests/ui/test_window.py`).
- [x] E. No test touches the real `~/.config` (`tests/`, `%check` of the spec file).
- [x] F. The word "nvidia" finds "Hardware" (`catalog.toml`, `po/`, `tests/core/test_shipped_catalog.py`).
- [x] G. Scenario `other-tool` of the acceptance test (`scripts/acceptance/`, `tests/ui/test_scenarios.py`, `tests/acceptance/`).
- [x] H. Look at the window in every state, take the pictures of `docs/screenshots/` again, ADR 0009, `SPEC.md`, `ARCHITECTURE.md`.

## Blockers

None.

## Decisions waiting for VertOurs

- The choices of `docs/INVENTORY.md`, "Proposed in M2": network folders, desktop effects, old kernels in a terminal, firewalld, "Backup firewall", the sixth category.
- msecgui (security settings of Mageia) refuses an ordinary user and has no polkit rule, so it has no entry. Three solutions:
  1. **Recommended**: ask Mageia to add a small script and a polkit rule to the package msec-gui, as drakxtools does for its tools. Every user of Mageia gains from it, and Arcana then only adds one entry. It needs a contact with Mageia: VertOurs decides.
  2. The package of Arcana ships that polkit rule itself. Quick, but Arcana would then own a security rule about the tool of someone else, and it would clash with the one of Mageia the day it exists.
  3. Leave msecgui out for good. The current control center still opens it.
- ADR 0006 (translations), ADR 0008 (the two CI jobs) and ADR 0009 (catalog schema, missing tools, launch errors): accept or change.
- "Control Center" in Esperanto: "Stircentro" or a word in "-Regejo".
- `docs/internal/PROPOSALS.md`, number 2: start the RPM alone with the theme of Plasma too (locked file).

## Notes for later

- The page "Date and time" of Plasma shows an error instead of the time zone map when the QtLocation module is missing (`module "QtLocation" is not installed`, seen on 2026-12-25 in the container, which has only plasma-desktop without its optional packages). To look at on a real Plasma.
- Icons: every name of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (files of the packages, looked at again on 2026-12-26), except `weather-clear-night`, which is missing in Mint-Y and in Adwaita (only its symbolic version exists there). The generic icon `preferences-system` shows then. Five of the six symbolic names of the categories are not in Mint-Y itself: it inherits them from Adwaita, or shows its own icon in colour.
- Icons kept although Breeze draws them in one colour, because no other name of the five themes has the same meaning in colour: `system-shutdown` (computer startup), `system-users` (users), `document-open-recent` (system backups).
- M3c, icons: in a container, with the icon themes of the other desktops but without their settings, the symbolic icons keep the grey of their files. They are pale in MATE and Mint-Y, and dark on the blue of a selected line. To look at on the real desktops.
- The menu "Choose another tool" only offers installed tools. Installing another tool from this menu is not decided.
- The tools offered to the user were tried with fake commands on the six desktops (`tests/core/test_shipped_catalog.py`), never on a real GNOME, Xfce, MATE, LXQt or Cinnamon: that KDE Partition Manager, GNOME Disks, Skanpage and KSystemLog work well on every desktop is the word of VertOurs (2026-12-28), to see in M3c.
- M3c, keyboard: the button "Choose another tool" is not reached by Tab, on purpose: Tab still goes from one list to the other, and the Menu key or Shift+F10 opens the menu of the current line. A screen reader does not announce that key yet: the line says nothing about its menu.
- M3c, keyboard: in the menu, the arrow down stops once on the separator, where Enter does nothing: one more press reaches "Back to the default choice" (the arrow up from the top reaches it at once). This is how the menus of qqc2-desktop-style 6.22 behave, seen in a container. To try on a real Plasma.
- Tests of the window: PySide6 6.10 can give back an item of Kirigami as an enumeration named "Icon" when the probe looks at the window several times. `tests/ui/window_probe.py` keeps every item it has seen (`SEEN`), which avoids it.
- M3c, contrast: on a selected line, white on blue gives 2.5 with Breeze light and 2.4 with Breeze dark. Both colours come from the theme. The test of the contrast leaves them out.
- `docs/SPEC.md`, "Open questions", still says that draknetcenter, drakuser, drakproxy, drakinvictus and draklocale were not run on a VM: the second run of the acceptance test opened every entry but the firewall. To check in its report, then correct.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`, point 2: start the installed RPM on a system with the theme of Plasma too.
