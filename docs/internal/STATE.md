# State (internal, remove before publication)

Updated: 2026-12-25

## Now

Milestone M2, branch `milestone/m2-catalog` (VertOurs, 2026-12-25). The acceptance test ran for the first time in the virtual machine on 2026-12-25, on commit 34b89ee: nine scenarios, ten minutes, the VM powered off at the end. What it confirmed and found: `scripts/acceptance/README.md`, "After the first run".

The same day, the project moved from the repository `ccm` to `VertOurs/Arcana`. The history was written again as one commit for each merged pull request of `ccm`: the numbers of pull requests before that date are the ones of `ccm`, kept private.

## M2 review

For VertOurs. Only what no automatic test checks, with the reason. The rest is in the tests of the window, the tests with real tools and the acceptance test.

- [ ] Run the acceptance test on this branch: what changed since the first run was **not run on a VM yet**. In its report, look at the pictures: a test knows that a text is there, not that the window is pleasant.
- [ ] Apply one harmless change in one tool, for example the time zone: the acceptance test opens and closes, it applies nothing.
- [ ] Read the texts below again: a test knows that a translation exists, not that it is right.

Later, in M3: GNOME and Xfce (the acceptance test runs on Plasma only), and a real screen reader (the tests read what a screen reader receives, nobody has listened to it).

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
- Defects of M1, tests with real tools and acceptance test in the virtual machine (merged, pull request 2, 2026-12-25).
- New repository `VertOurs/Arcana` (2026-12-25): links and names, one CI job `test` that sums up the others, a check of the names and addresses in the history, Dependabot, templates for issues and pull requests, README with a picture. The picture `docs/screenshots/arcana.png` was taken in a Mageia 10 container, with fake commands in place of the tools.

## Current task plan

Branch `milestone/m2-catalog` (VertOurs, 2026-12-25). Goal: every entry decided in `docs/INVENTORY.md`, each with a tool that really opens, and a button that installs a missing tool. Version 0.3.0. One commit for each task, in this order; a part is delivered finished or not at all.

- [x] A. What the first run taught: classes of the windows, Esperanto really installed and really checked, cause of the firewall in the report (`scripts/acceptance/`, `tests/acceptance/`, `tests/ui/test_scenarios.py`).
- [ ] B. A tool that is there but cannot be used: files that must exist next to the command, network without NetworkManager.
- [ ] C. Search with everyday words: translated keywords.
- [ ] D. Button "Install": Emporium, otherwise dnfdragora.
- [ ] E. The entries of `docs/INVENTORY.md`, checked on six desktops.
- [ ] F. The acceptance test follows the catalog, and new real tools in the CI.

## Blockers

None.

## Decisions waiting for VertOurs

- The firewall does not open on Mageia 10: a defect of drakx-net-text 2.65 (`docs/INVENTORY.md`, "Facts to keep in mind"). Report it to Mageia?
- ADR 0006 (translations), ADR 0008 (the two CI jobs) and ADR 0009 (catalog schema, missing tools, launch errors): accept or change.
- "Control Center" in Esperanto: "Stircentro" or a word in "-Regejo".
- `docs/internal/PROPOSALS.md`, number 2: start the RPM alone with the theme of Plasma too (locked file).
- A missing tool: which graphical tool installs it (open question of `docs/SPEC.md`)? M1 only gives the name of the package.

## Notes for later

- The page "Date and time" of Plasma shows an error instead of the time zone map when the QtLocation module is missing (`module "QtLocation" is not installed`, seen on 2026-12-25 in the container, which has only plasma-desktop without its optional packages). To look at on a real Plasma.
- M2: msecgui refuses an ordinary user and has no polkit rule: Arcana cannot open it as it is (`docs/INVENTORY.md`, "For M2").
- M2: a desktop setting counts as installed when its command exists, even if the page it must open belongs to a missing package (ADR 0009).
- M3: every icon of the catalog exists in Adwaita (through adwaita-icon-theme-legacy, which it requires), Breeze, elementary-xfce, MATE and Mint-Y (file lists of the packages, 2026-12-24). The generic icon used otherwise is `preferences-system`.
- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

`docs/internal/PROPOSALS.md`, point 2: start the installed RPM on a system with the theme of Plasma too.
