# State (internal, remove before publication)

Updated: 2026-12-24

## Now

Milestone M0 is finished on the branch `milestone/m0-foundation`. Stop point: Raf reviews, merges, and relaunches. Nothing of M1 is started.

## M0 review

For Raf. The control files become read-only for the agent after the merge, so look at them first.

1. The control files: `scripts/check.sh`, `scripts/checks/`, `.githooks/pre-commit`, `.github/workflows/ci.yml`, `ruff.toml`, `mypy.ini`, `pytest.ini`, `.coveragerc`.
2. Two decisions marked "proposed": ADR 0006 (translations with gettext, `qsTr()` in QML) and ADR 0008 (the two CI jobs, in containers).
3. The French and Esperanto texts below.
4. The RPM in the Mageia 10 virtual machine, below.
5. A setting of the repository that only Raf can change: `SECURITY.md` sends people to "Report a vulnerability", which is off (checked on 2026-12-24). To turn it on: Settings, Advanced Security, "Private vulnerability reporting" (menu names: to verify).

### Try the RPM in the Mageia 10 virtual machine

1. On GitHub, open the last green run of the workflow "CI" for `milestone/m0-foundation`, and download the artifact `arcana-rpm` (GitHub account needed). Unzip it in the virtual machine.
2. In a terminal, in that folder:

   ```bash
   su -c "dnf install ./arcana-0.1.0-1.mga10.noarch.rpm"
   ```

   Expected: dnf offers `arcana` and the missing Qt, PySide6 and Kirigami packages, all from the Mageia repositories, and installs them without error.
3. As an ordinary user:

   ```bash
   arcana
   ```

   Expected: a window titled "Centre de contrôle", with "Pas encore d’outils" in the middle, and no error in the terminal. Closing the window gives the terminal back.
4. In the menu of the desktop: "Arcana", with an icon, in the settings part. It opens the same window.
5. In Esperanto (expected title: "Stircentro"):

   ```bash
   LANGUAGE=eo arcana
   ```

6. As root (expected: a message that says Arcana does not start as root, and no window):

   ```bash
   su -c arcana
   ```

7. To remove it (expected: `arcana` is gone from the menu):

   ```bash
   su -c "dnf remove arcana"
   ```

Could not be tested automatically: the real look on Plasma, GNOME and Xfce, Wayland, the icon in the menu and in the task bar.

### Texts to read again

Files: `po/fr.po` and `po/eo.po`. The Esperanto needs the most attention.

| English | French | Esperanto |
|---|---|---|
| Control Center | Centre de contrôle | Stircentro |
| No tools yet | Pas encore d’outils | Ankoraŭ neniuj iloj |
| This early version only opens its window. The tools come with the next one. | Cette première version ne fait qu’ouvrir sa fenêtre. Les outils arrivent avec la suivante. | Ĉi tiu frua versio nur malfermas sian fenestron. La iloj venos kun la sekva. |
| Arcana does not run as root. Start it as an ordinary user: the tools it opens ask for the administrator password themselves. | Arcana ne se lance pas en tant qu’administrateur (root). Lancez-le avec un compte ordinaire : les outils qu’il ouvre demandent eux-mêmes le mot de passe administrateur. | Arcana ne funkcias kiel ĉefuzanto (root). Lanĉu ĝin per ordinara konto: la iloj, kiujn ĝi malfermas, mem petas la pasvorton de la administranto. |
| Arcana could not open its window. Check that Kirigami and qqc2-desktop-style are installed. | Arcana n’a pas pu ouvrir sa fenêtre. Vérifiez que Kirigami et qqc2-desktop-style sont installés. | Arcana ne povis malfermi sian fenestron. Kontrolu, ĉu Kirigami kaj qqc2-desktop-style estas instalitaj. |
| Find and open the settings of Mageia | Trouver et ouvrir les réglages de Mageia | Trovi kaj malfermi la agordojn de Mageia |
| settings;configuration;system;administration; (search words) | réglages;paramètres;configuration;système;administration; | agordoj;agordado;sistemo;administrado; |
| Arcana gathers the system settings of Mageia in one window. It does not replace the tools: it finds them and opens them. | Arcana rassemble les réglages système de Mageia dans une seule fenêtre. Il ne remplace pas les outils : il les trouve et les ouvre. | Arcana kunigas la sistemajn agordojn de Mageia en unu fenestro. Ĝi ne anstataŭas la ilojn: ĝi trovas kaj malfermas ilin. |
| Arcana is an unofficial project, not made by Mageia. | Arcana est un projet non officiel, qui n’est pas réalisé par Mageia. | Arcana estas neoficiala projekto, ne farita de Mageia. |

The Esperanto translation of drakconf writes "-Regejo" for "Control Center" (read on 2026-12-24). "Stircentro" is a different choice: Raf decides.

## Done

- Starter kit: safeguards (`.claude/`), `CLAUDE.md`, `docs/SPEC.md`, ADR 0001 to 0005, `ROADMAP.md`, `LICENSE`.
- Raf's decisions of December 2026 synced: licence GPL-2.0-or-later (ADR 0002), missing tools offered for installation, tool inventory in `docs/INVENTORY.md`.
- Framing of 2026-12-15, 18 and 23 synced: name Arcana (formerly CCA), Kirigami (ADR 0007), software management through Emporium, firewall, maintenance, first usable version (M1), ideas after version 1.
- M0: verified dependencies, minimal window, root refused, translations, checks, git hook, two CI jobs, RPM built and proven alone on a bare Mageia 10, documentation.

## Current task plan

None: M0 is finished, M1 waits for Raf.

## Blockers

None.

## Decisions waiting for Raf

- ADR 0006 and ADR 0008: accept or change.
- For M2: on Plasma, does the "Disks" entry open GParted (decision of 2026-12-12) or KDE Partition Manager with GParted as an alternative (Raf's example of 2026-12-18)?

## Notes for later

- Antivirus idea (after version 1): the Flathub page of ClamUI says that it is built with Tauri, so its interface is a web view (read on 2026-12-24). To weigh against "native windows only" when the tool is chosen.

## Proposals for protected or locked files

None open (`docs/internal/PROPOSALS.md`, point 1, was accepted and applied on 2026-12-24).
