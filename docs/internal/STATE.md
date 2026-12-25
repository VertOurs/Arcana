# State (internal, remove before publication)

Updated: 2026-12-25

## Now

Milestone M1 is merged (2026-12-25). Nothing of M2 is started. Branch `milestone/acceptance`: finished, its pull request waits for VertOurs. The next step is the first run of the acceptance test in the virtual machine ("M1 review").

The same day, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private.

## M1 review

For VertOurs. Only what no automatic test checks, with the reason. The rest is in the tests of the window, the tests with real tools and the acceptance test.

- [ ] Run the acceptance test in the virtual machine and read its report (`scripts/acceptance/README.md`). **Not run on a VM yet**: the real password window, the real drak* tools, Emporium and Timeshift exist only there. It replaces the old steps that opened each tool by hand.
- [ ] In the report, look at the pictures: a test knows that a line is highlighted or that a text is there, not that the window is pleasant or easy to read, in light and in dark.
- [ ] In the report, look at "Connexions réseau" and at the state of NetworkManager: the page may be empty when the service `network` manages the connections, and only you can say if this is acceptable.
- [ ] Apply one harmless change in one tool, for example the time zone: the acceptance test opens and closes, it never applies anything.
- [ ] Install the RPM over version 0.1.0 if you still have it: the acceptance test removes the old package first.
- [ ] Read the texts below again: a test knows that a translation exists, not that it is right.

Later, in M3: GNOME and Xfce (the acceptance test runs on Plasma only), and a real screen reader (the tests read what a screen reader receives, nobody has listened to it).

If a tool shows an error message in Arcana although it worked, the report gives its status: the rule of ADR 0009 may have to change.

### Texts to read again

Files: `po/fr.po` and `po/eo.po`. The Esperanto needs the most attention. The program replaces the words between braces.

Categories and entries (new):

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

Window and messages (new):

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
- New repository `VertOurs/Arcana` (2026-12-25): links and names, one CI job `test` that sums up the others, a check of the names and addresses in the history, Dependabot, templates for issues and pull requests, README with a picture. The picture `docs/screenshots/arcana.png` was taken in a Mageia 10 container, with fake commands in place of the tools.

## Current task plan

Branch `milestone/acceptance` (VertOurs, 2026-12-25). Goal: VertOurs no longer opens the tools one by one. One commit for each task.

- [x] A0. The window opens on Plasma without kguiaddons: `QApplication`, tests with plasma-integration and qqc2-breeze-style.
- [x] A1. Search: the entries whose name matches come first (`core/search.py`, `core/control_center.py`).
- [x] A2. Password window closed: 126 and 127 give the same discreet notification (ADR 0009, `core/control_center.py`, `ui/backend.py`, `Main.qml`).
- [x] A3. Catalog: Emporium for the software sources; partitionmanager on Plasma and gnome-disks on GNOME for the disks.
- [x] B. Missing tests of the window and of `ui/`, each one proven by removing the detail (`tests/ui/`).
- [x] C. Real tools in a KWin without a screen, in the CI job `mageia` (`tests/ui/`).
- [x] D. Acceptance test in the virtual machine of VertOurs (`scripts/acceptance/`), engine taken from Emporium. Proven with a fake VBoxManage and in a KWin without a screen; not run on a VM yet.

## Blockers

None.

## Decisions waiting for VertOurs

- ADR 0006 (translations), ADR 0008 (the two CI jobs) and ADR 0009 (catalog schema, missing tools, launch errors): accept or change.
- "Control Center" in Esperanto: "Stircentro" or a word in "-Regejo".
- `docs/internal/PROPOSALS.md`, number 2: start the RPM alone with the theme of Plasma too (locked file).
- A missing tool: which graphical tool installs it (open question of `docs/SPEC.md`)? M1 only gives the name of the package.

## Notes for later

- After the first run of the acceptance test: write the classes of the windows in `scripts/acceptance/windows.toml` (`?` today), and confirm the list "After the first run" of its README.
- The page "Date and time" of Plasma shows an error instead of the time zone map when the QtLocation module is missing (`module "QtLocation" is not installed`, seen on 2026-12-25 in the container, which has only plasma-desktop without its optional packages). To look at on a real Plasma.
- M2: msecgui refuses an ordinary user and has no polkit rule: Arcana cannot open it as it is (`docs/INVENTORY.md`, "For M2").
- M2: a desktop setting counts as installed when its command exists, even if the page it must open belongs to a missing package (ADR 0009).
- M3: every icon of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (file lists of the packages, 2026-12-24). The generic icon used otherwise is `preferences-system`.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`, point 2: start the installed RPM on a system with the theme of Plasma too.
