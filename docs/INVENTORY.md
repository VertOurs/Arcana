# Inventory of the current control center

Status: VertOurs's decisions, December 2026. Commands and Mageia package names were checked on 2026-12-12 in a clean, up-to-date Mageia 10 virtual machine (see "Packages" below). Milestone M2 built the catalog from it, with choices that VertOurs accepted on 2026-12-28 ("Chosen in M2").

## Rules

- A retired tool keeps its entry in Arcana: the entry opens the matching setting of the current desktop, or the replacement below.
- The first tool of an entry is the one of the desktop when it does the job, otherwise the one of Mageia, otherwise a neutral one (Claude, 2026-12-30; accepted by VertOurs, 2027-01-02; ADR 0012). The others stay a choice of the user. The disks were decided one by one (VertOurs, 2026-12-25).
- Tools that do not work are removed clearly rather than kept.

## Replaced

| Current tool | In Arcana |
|---|---|
| draksnapshot | Timeshift (rsync on ext4) |
| Network center, drakconnect | With NetworkManager running: the desktop's network settings, or nm-connection-editor. Without it: `draknetcenter` stays (VertOurs, 2026-12-25), because the pages above are empty when the service `network` has the connections |
| VPN | NetworkManager VPN plugins, installed by default |
| draknetprofile | NetworkManager |
| drakgw | NetworkManager connection sharing |
| drakups | UPower and the desktop's power settings |
| drakauth | SSSD and realmd. No entry: realmd is not in Mageia 10 |
| drakedm, drakautologin | SDDM as the only login screen for every desktop; automatic login through the desktop's settings. The entry "Login screen" exists on Plasma only: no tool sets SDDM elsewhere |
| drakguard | Timekpr-nExT (time limits) and a family DNS (web filtering). No entry: Timekpr-nExT is not in Mageia 10 |
| drakxservices | Kept since 0.10.0: it is on every Mageia, and in the language of the user. SystemdGenie, which replaced it until 0.9.0, stays a choice: more complete, but its menus are in English (60 of its 62 texts of QML are in no translation file of version 0.100.0) |
| drakfont | The desktop's font manager, otherwise GNOME Fonts (VertOurs, 2026-12-25: Font Manager is not in Mageia 10); option to get the Windows fonts (from a Windows partition, or by downloading the Microsoft core fonts) |
| logdrake | KSystemLog on Plasma, GNOME Logs elsewhere |
| Printers | The desktop's page on Plasma and GNOME, system-config-printer elsewhere (VertOurs, 2026-12-25). No web interface |
| Samba shares (draksambashare) | The file manager of each desktop. The entry "Network folders" opens it on the network (see "Chosen in M2") |
| diskdrake (partitions) | KDE Partition Manager on Plasma, GNOME Disks on GNOME, GParted elsewhere (VertOurs, 2026-12-25; see "Disks and scanners") |
| scannerdrake | Skanpage on Plasma, Simple Scan ("Document Scanner") elsewhere, with sane-airscan (see "Disks and scanners") |
| Network shares in diskdrake (Samba, NFS, WebDAV) | The file manager and its bookmarks, or `fstab` by hand |

## Removed

| Current tool | What the user does instead |
|---|---|
| draknfs | NFS shares are configured by hand, in configuration files (no graphical setting) |
| draksec | Arcana and its tools use polkit: the password is asked only when applying |
| drakhosts | mDNS, the router, or editing the hosts file by hand |
| transfugdrake | Copy documents with the file manager |
| drakbug, drakbug_report | Mageia's bug tracker |
| draksound | PipeWire by default |
| drak3d, keyboarddrake, mousedrake | The entries open the desktop's settings |
| XFdrake | The desktop's display settings |
| The 7 drakwizard assistants | Nothing |
| Administrator console | Nothing |
| CD/DVD burner setup | K3b, Brasero, or Xfburn for desktops without burning software. No entry: these are applications, found in the menu, and not settings of the system |
| Partition sharing | Nothing |
| lspcidrake, lsnetdrake | Nothing |

## Kept

- msecgui, in an advanced section. Not in the catalog of version 1: it refuses an ordinary user ("For later" below).
- drakfirewall and drakinvictus (Shorewall), decided on 2026-12-15: in version 1, the firewall entry opens the tool of the firewall that Mageia ships. Arcana never switches firewalls.
  - Done in M2: while firewalld runs, the entry opens manafirewall (Mageia's tool for firewalld, 0.99.2 in Mageia 10 core), otherwise firewall-config when only this one is installed. Reason: drakfirewall sets Shorewall, so it would change nothing for a firewall that firewalld runs.
- drakxservices, for the services of the system, since 0.10.0 (see "Replaced").
- drakrpm-update ("Mageia Update"), for the entry "Updates", when Emporium is not there (0.10.0).
- harddrake2 and drakboot, as they are in version 1 (rewrite planned later, see below).
- Kept only on desktops without a matching setting: drakproxy, userdrake (for example on Xfce), drakclock, localedrake.
- Any other Mageia-specific tool without an equivalent.

## Added

- Gear Lever (AppImage management). No entry: it is not in Mageia 10.
- A "Maintenance" category (VertOurs, 2026-12-15):
  - Timeshift (see "Replaced").
  - The disk usage tool of the desktop, for "Free up space", since 0.10.0: Filelight on Plasma, the one of MATE on MATE, Disk Usage Analyzer (`baobab`) elsewhere. They show what takes up room, and the user deletes. BleachBit (source package bleachbit 5.0.2 in Mageia 10 core), the first tool until 0.9.0, stays a choice: a tool for experienced users, which deletes for good.
  - remove-old-kernels had an entry, "Old kernels", until 0.9.0. Gone (VertOurs, 2026-12-29): it is a command for the terminal. dnf keeps three versions of a package of the same name, but Mageia writes the version of a kernel in the name of its package: no old kernel leaves by itself. A page of the kernels is an idea for after version 1 (`ROADMAP.md`).
- Night light (VertOurs, 2026-12-25): the entry opens the setting of the desktop on Plasma, GNOME and Cinnamon. Xfce, MATE and LXQt have none: the entry is not shown there.

## Not decided

- Firmware updates (fwupd, with GNOME Firmware or Discover): Emporium may already handle them (to verify). On 2026-12-23, fwupd and discover are in Mageia 10 core; no source package named gnome-firmware was found.

## Software management

Decided on 2026-12-15: the entry that installs and removes software launches Emporium (separate project, VertOurs/Emporium). Launch command: `emporium` (given by VertOurs on 2026-12-24 from its spec file; opened in the virtual machine since 2026-12-26).

What the entries open:

- If Emporium is not installed, the entry launches rpmdrake. Emporium is not in the Mageia repositories, so the entry does not offer to install it. It is recommended by the package of Arcana, and never required (VertOurs, 2026-12-30).
- Updates have their own entry since 0.10.0 (VertOurs, 2026-12-29): the page of the updates of Emporium (`emporium --mode update`), otherwise Mageia Update (`drakrpm-update`).
- Media setup: the page "Sources" of Emporium (`emporium --mode sources`), otherwise drakrpm-editmedia when Emporium is not installed (VertOurs, 2026-12-25). The option was checked in Emporium 1.0.0. When Emporium is already open, its window changes page (seen in the virtual machine on 2026-12-26).
- Update notifications stay mgaapplet.

### Two lists of sources

Read and seen on 2026-12-30, in containers. Mageia has two lists of sources, and a change of one does not change the other:

- `drakrpm-editmedia`, which "Software sources" opens without Emporium, sets the sources of urpmi (`/etc/urpmi/urpmi.cfg`). rpmdrake and Mageia Update use them.
- dnf has its own (`/etc/yum.repos.d`). dnfdragora uses them, so the button "Install" too. dnfdragora has a window of its own to switch them on and off: its menu, "Repository Management" (read in its code, `ui.py` and `dialogs.py`, 2.99.7).

A system installed from an ISO without the network may have only the sources of that ISO in the first list (seen in the virtual machine on 2026-12-30). Mageia Update then asks to add a mirror.

## Disks and scanners

Decided on 2026-12-12; the disks were decided again on 2026-12-25: KDE Partition Manager on Plasma, GNOME Disks on GNOME, GParted elsewhere. On Plasma, when only GParted is installed, it is the one that opens. task-plasma does not install KDE Partition Manager: the package of Arcana recommends it on Plasma since 0.10.0. Availability and maintainers checked in the Mageia 10 repositories; what the old tools do in addition is **to verify** in a virtual machine.

| Tool | Source package | Mageia 10 maintainer |
|---|---|---|
| GParted | gparted | none |
| KDE Partition Manager | partitionmanager, kpmcore | daviddavid |
| GNOME Disks | gnome-disk-utility | none |
| Skanpage | skanpage | neoclust |
| Skanlite | skanlite | daviddavid |
| Simple Scan | simple-scan | none |
| SANE backends | sane | none |
| sane-airscan | sane-airscan | julien |

Epson proprietary scanner drivers (iscan, epsonscan2) are not in Mageia 10.

What the old tools do that the replacements may not (to verify):

- diskdrake: mount points and `fstab` options (GParted does not, GNOME Disks does); creating software RAID (none of the three does it simply).
- scannerdrake: installing proprietary drivers and firmware (already planned in the harddrake2 rewrite, see below); sharing a scanner on the network (saned).

## Packages

Command to binary package to source package, from `dnf repoquery --whatprovides` in a clean Mageia 10 virtual machine on 2026-12-12. Maintainers come from Mageia's `maintdb` ("none" means `nobody`, also in Mageia's list of unmaintained packages). Raw data: `docs/data/commands-2026-12-12.tsv` and `docs/data/srpm-maintainers-2026-12-12.tsv`.

The binary package matters for installation: many tools come from `drakxtools-curses` or `drakx-net-text`, not from the package that carries their name.

### Kept tools

| Command | Binary package | Source package | Installed by default | Maintainer |
|---|---|---|---|---|
| msecgui | msec-gui | msec | yes | none |
| harddrake2 | harddrake-ui | drakxtools | yes | tv |
| drakboot | drakxtools-curses | drakxtools | yes | tv |
| drakclock | drakxtools | drakxtools | yes | tv |
| localedrake | drakxtools-curses | drakxtools | yes | tv |
| drakproxy | drakx-net-text | drakx-net | yes | tv |
| userdrake | userdrake | userdrake | yes | none |
| drakfirewall, drakinvictus | drakx-net-text | drakx-net | yes | tv |
| rpmdrake, drakrpm-edit-media | rpmdrake | rpmdrake | yes | tv |
| mgaapplet | mgaonline | mgaonline | yes | none |
| drakconf (current control center) | drakconf | drakconf | yes | tv |

### Replaced or removed tools

| Commands | Binary package | Source package | Installed by default | Maintainer |
|---|---|---|---|---|
| drakgw, drakconnect, drakvpn | drakx-net-text | drakx-net | yes | tv |
| draknetcenter, draknetprofile, draksambashare, draknfs, drakhosts | drakx-net | drakx-net | yes | tv |
| diskdrake, scannerdrake, drakxservices, drakauth, drakedm, draksound | drakxtools-curses | drakxtools | yes | tv |
| drakfont, drakups, drakautologin, logdrake, draksec, drakbug | drakxtools | drakxtools | yes | tv |
| lsnetdrake | drakxtools-backend | drakxtools | yes | tv |
| lspcidrake | ldetect | ldetect | yes | tv |
| XFdrake, keyboarddrake, mousedrake, drakkeyboard | drakx-kbd-mouse-x11 | drakx-kbd-mouse-x11 | yes | tv |
| drakguard | drakguard | drakguard | yes | none |
| drak3d | drak3d | drak3d | yes | none |
| transfugdrake | transfugdrake | transfugdrake | yes | none |
| drakwizard | drakwizard-base | drakwizard | no | tv |
| draksnapshot | command not found (source package present) | draksnapshot | to verify | tv |
| printerdrake | no such command in Mageia 10 | none | no | none |

### Replacements and additions

| Tool | Command | Binary package | Source package | Maintainer |
|---|---|---|---|---|
| Timeshift | timeshift-launcher (graphical), timeshift (terminal) | timeshift | timeshift | joequant |
| firewall-config | firewall-config | firewall-config | firewalld | neoclust |
| nm-connection-editor | nm-connection-editor | networkmanager-applet | networkmanager-applet | none |
| NetworkManager | | | networkmanager | none |
| VPN plugins (OpenVPN, vpnc, OpenConnect, L2TP, PPTP, Libreswan) | | | networkmanager-openvpn, -vpnc, -openconnect, -l2tp, -pptp, -libreswan | none |
| VPN plugins (strongSwan, Fortinet, SSH) | | | networkmanager-strongswan, -fortisslvpn, -ssh | daviddavid |
| WireGuard tools | | | wireguard-tools | none |
| UPower | | | upower | none |
| SSSD | | | sssd | none |
| SDDM | | | sddm | neoclust |
| SystemdGenie | systemdgenie | systemdgenie | systemdgenie | daviddavid |
| KSystemLog | ksystemlog | ksystemlog | ksystemlog | neoclust |
| GNOME Logs | gnome-logs | gnome-logs | gnome-logs | none |
| Printers (tool to choose) | system-config-printer | system-config-printer | system-config-printer | neoclust |
| Printers on Plasma | | | print-manager | neoclust |
| K3b, Brasero, Xfburn | | | k3b; brasero; xfburn | neoclust; none; none |
| PipeWire | | | pipewire | tv |
| GNOME Fonts (fallback) | | | gnome-font-viewer | none |
| cabextract (Microsoft fonts) | | | cabextract | none |

Not in Mageia 10 nor Cauldron under the expected package names (checked on 2026-12-10 and 2026-12-12): realmd, Timekpr-nExT, Font Manager, Gear Lever, Microsoft core fonts. Decided on 2026-12-15: package all of them for Mageia, outside this repository. On 2026-12-31, none of them is in Mageia 10 (core). Microsoft core fonts: their licence probably forbids redistribution, so the package would likely be a downloader (to verify).

## Checked for the first catalog (M1)

Read on 2026-12-24 in the packages of the official Mageia 10 repositories (core/release and core/updates, x86_64): file lists, launch scripts, polkit rules, desktop files. Nothing was started that day. The real behaviour was seen later, in a virtual machine (`scripts/acceptance/README.md`). The catalog is `src/arcana/data/catalog.toml`.

| Entry | Command | Package that holds it | Password |
|---|---|---|---|
| Install and remove software | `emporium`, otherwise `drakrpm` | none; rpmdrake 6.36 | drakrpm: at start |
| Software sources | `emporium --mode sources`, otherwise `drakrpm-editmedia` | none; rpmdrake 6.36 | drakrpm-editmedia: at start |
| Network connections | `draknetcenter` when NetworkManager does not run | drakx-net 2.65 (2026-12-25) | **never** for the user of the active session |
| | `systemsettings kcm_networkmanagement` on Plasma | plasma-applet-nm 6.5.5 (module) | asked by the tool when needed |
| | `gnome-control-center network` on GNOME | gnome-control-center 49.3 | asked by the tool when needed |
| | `nm-connection-editor` elsewhere | networkmanager-applet 1.36.0 | asked by the tool when needed |
| Firewall | `drakfirewall` | drakx-net-text 2.65 | at start |
| Date and time | `systemsettings kcm_clock` on Plasma | plasma-desktop 6.5.5 (module), and qtlocation6 6.10.0 for the time zone (2026-12-30) | when applying |
| | `gnome-control-center system datetime` on GNOME | gnome-control-center 49.3 | asked by the tool when needed |
| | `drakclock` elsewhere | drakxtools 18.87 | **never** for the user of the active session |
| Updates | `emporium --mode update`, otherwise `drakrpm-update` | none; rpmdrake 6.36 (2026-12-30) | drakrpm-update: at start, the one of the user |
| System services | `drakxservices` | drakxtools-curses 18.87 (2026-12-30) | at start |
| | `systemdgenie`, a choice | systemdgenie 0.100.0 | when acting on a service |
| Computer startup | `drakboot` | drakxtools-curses 18.87 | at start |
| Hardware | `drakhardware` | drakxtools 18.87 | at start |
| Disks and partitions | `partitionmanager` on Plasma | partitionmanager 25.12.1 (2026-12-25) | asked by the tool, through polkit |
| | `gnome-disks` on GNOME | gnome-disk-utility 46.1 (2026-12-25) | asked by the tool when needed |
| | `gparted` elsewhere | gparted 1.7.0 | at start |
| System backups | `timeshift-launcher` | timeshift 25.12.2 | at start |
| Free up space | `filelight` on Plasma | filelight 25.12.1 (2026-12-30) | **never** |
| | `mate-disk-usage-analyzer` on MATE | mate-disk-usage-analyzer 1.28.0 (2026-12-30) | **never** |
| | `baobab` elsewhere | baobab 49.1 (2026-12-30) | **never** |
| | `bleachbit`, a choice | bleachbit 5.0.2 | **never**: it cleans the files of the user only |

Facts to keep in mind:

- The drak* tools do not use consolehelper any more. In `/usr/bin`, `drakclock`, `drakboot`, `drakfirewall`, `drakrpm`, `drakrpm-editmedia`, `drakhardware` and `drakuser` are small scripts: for an ordinary user they run `/usr/bin/pkexec /usr/libexec/<tool>` and return its exit status.
- The old names are links: rpmdrake to drakrpm, drakrpm-edit-media to drakrpm-editmedia, harddrake2 to drakhardware, userdrake to drakuser. harddrake2 exists only in `/usr/sbin`, which may be missing from the `PATH` of an ordinary user. The catalog uses the new names, all in `/usr/bin`.
- `drakhardware` takes its pictures from the package harddrake-ui, which requires drakxtools. So the entry names harddrake-ui as the package to install.
- The polkit rule of `drakclock` says `yes` for the active session: no password. The other drak* tools above ask for the password of the administrator at each opening ("Passwords" below).
- BleachBit has a polkit rule, used only when it is started with `pkexec bleachbit`. Arcana never does it: it cleans the files of the user only, never the system (VertOurs, 2026-12-25).
- The firewall does not open for an ordinary user on Mageia 10, whatever starts it (seen in the virtual machine and proven in a container, 2026-12-25). In drakx-net-text 2.65, `org.mageia.drakfirewall6.policy` uses again the action name `org.mageia.drakfirewall.pkexec.run` of `org.mageia.drakfirewall.policy`. polkitd keeps one of the two, the one of `/usr/libexec/drakfirewall6`; pkexec then uses the generic action for `/usr/libexec/drakfirewall` and removes `DISPLAY`: no window after the password. To check: `pkaction --verbose --action-id org.mageia.drakfirewall.pkexec.run`. Arcana does not work around it. VertOurs reported it to Mageia on 2026-12-28.
- The page "Date and time" of Plasma needs the QML module QtLocation (`qtlocation6`) for its tab of the time zone. Without it the tab is empty, and Plasma does not ask for the package (seen in a container, 2026-12-29 and 30). Arcana recommends it, and opens drakclock when it is missing.
- `drakrpm-update` gives the status 255 when the user refuses or closes its first question, and 0 when its list is closed or when nothing is to update (seen in containers, 2026-12-30; ADR 0009, "Launch").
- `system-config-printer` asks at each opening for the packages `task-printing-server` and `task-printing-hp`, as long as they are not both there. "No", or the question closed, gives the status 1 (seen in a container, 2026-12-31; ADR 0009, "Launch").
- "Printers" on Plasma says that the print services are not available as long as CUPS is off, and Mageia leaves it off (seen in a container, 2026-12-31; ADR 0012, "Consequences"). The user switches `cups` on in "System services".
- KSystemLog shows an ordinary user the messages of their own session only, and does not say so (seen in a container, 2026-12-31). The messages of the system need one of the groups `adm`, `systemd-journal` or `wheel`, which Mageia does not give by default (the first user of the installer: to verify).
- Emporium 1.0.0 often crashes (signal 11) when its window is closed in its first seconds, whoever starts it: 5 times of 7 in a container without Arcana, on 2026-12-31. Arcana then says that it ended with an error, which is true. To correct in Emporium.
- `gnome-control-center` refuses to run outside GNOME and Unity (message read in the program). It is the last alternative of its entries.

### Passwords

Which tools ask for a password when they open: field `asks_password` of the catalog, and the padlock of the window (ADR 0012). Read on 2026-12-30 in the rules of polkit of the packages of Mageia 10 (`/usr/share/polkit-1/actions`). Compared on 2026-12-31 with what the tools of Plasma ask for in a container, with the real password window: the same, for each entry. The rules with `keep` change nothing for Arcana: polkit keeps the answer for one process, and each opening is a new one. Mageia Update, opened twice in a minute, asked twice.

| When it opens | Tools |
|---|---|
| The password of the administrator (`auth_admin_keep`) | drakrpm, drakrpm-editmedia, drakfirewall, drakinvictus, drakproxy, drakxservices, drakboot, drakuser, HardDrake (`drakhardware`), KDE Partition Manager |
| The password of the administrator (`auth_admin`) | GParted, Timeshift |
| The password of the administrator, asked by firewalld (`org.fedoraproject.FirewallD1.all`, `auth_admin_keep`) | ManaFirewall, firewall-config. Seen in a container on 2026-12-31, with firewalld 2.4.0 running: both ask as soon as their window opens |
| The password of the user (`auth_self_keep`) | Mageia Update (`drakrpm-update`) |
| None, although it runs as root (`yes` for the active session) | drakclock, draknetcenter |
| None | draklocale, SystemdGenie, KSystemLog, BleachBit, the disk usage tools, the settings of the desktops. Some ask later, when a change is applied |

### Desktop names

Values of `XDG_CURRENT_DESKTOP`, from `DesktopNames` in the session files of the packages: `KDE` (Plasma, X11 and Wayland), `GNOME`, `GNOME-Classic:GNOME` (two names, session GNOME Classic, read in gnome-classic-session 49.0 on 2026-12-31), `XFCE` (X11 and Wayland), `MATE`, `LXQt` (X11 and Wayland). Cinnamon has no `DesktopNames`: its session files (`/usr/share/cinnamon-session/sessions`) say `DesktopName=X-Cinnamon`, and cinnamon-session sets the variable itself. Real value in a Cinnamon session: to verify.

### Entries added in M2

Read on 2026-12-25 in the file lists of the official repositories (core/release and core/updates, x86_64), then opened one by one in a KWin without a screen, in a Mageia 10 container. "x" in the last column: a window came, and closing it gave status 0; the numbers are explained below. Since then, on Plasma, in a VM (`scripts/acceptance/README.md`). On the other desktops: "Seen on the other desktops" below.

| Entry | Command | Package | Opened |
|---|---|---|---|
| Printers | `systemsettings kcm_printer_manager` on Plasma | print-manager 6.5.5 (module) | x |
| | `gnome-control-center printers` on GNOME | gnome-control-center 49.3 | x |
| | `system-config-printer` elsewhere | system-config-printer 1.5.18 | (4) |
| Scanner | `skanpage` on Plasma | skanpage 25.12.1 | x |
| | `simple-scan` elsewhere | simple-scan 49.1 | x |
| Power | `systemsettings kcm_powerdevilprofilesconfig` on Plasma | powerdevil 6.5.5 (module) | x |
| | `gnome-control-center power`; `xfce4-power-manager-settings`; `mate-power-preferences`; `lxqt-config-powermanagement`; `cinnamon-settings power` | gnome-control-center; xfce4-power-manager 4.21.1; mate-power-manager 1.28.1; lxqt-powermanagement 2.3.0; cinnamon 6.6.7 | x, except MATE (1) and Cinnamon (2) |
| Screen | `systemsettings kcm_kscreen` on Plasma | kscreen 6.5.5 (module) | x |
| | `gnome-control-center display`; `xfce4-display-settings`; `mate-display-properties`; `lxqt-config-monitor`; `cinnamon-settings display` | gnome-control-center; xfce4-settings 4.21.2; mate-control-center 1.28.0; lxqt-config 2.3.2; cinnamon | x, except Xfce (3) and MATE (1) |
| Night light | `systemsettings kcm_nightlight` on Plasma | plasma-workspace 6.5.5 (module) | x |
| | `gnome-control-center display night-light`; `cinnamon-settings nightlight` | gnome-control-center; cinnamon | x |
| Keyboard | `systemsettings kcm_keyboard` on Plasma | plasma-desktop 6.5.5 (module) | x |
| | `gnome-control-center keyboard`; `xfce4-keyboard-settings`; `mate-keyboard-properties`; `lxqt-config-input`; `cinnamon-settings keyboard` | as for the screen | x, except MATE (1) |
| Mouse and touchpad | `systemsettings kcm_mouse` on Plasma | plasma-desktop (module) | x |
| | `gnome-control-center mouse`; `xfce4-mouse-settings`; `mate-mouse-properties`; `lxqt-config-input`; `cinnamon-settings mouse` | as for the screen | x, except GNOME (2), Xfce (3) and MATE (1) |
| Desktop effects | `systemsettings kcm_kwin_effects` on Plasma | kwin-common 6.5.5 (module) | x |
| | `xfwm4-tweaks-settings`; `mate-window-properties`; `cinnamon-settings effects` | xfwm4 4.20.0; mate-control-center; cinnamon | x, except MATE (2) |
| Users | `systemsettings kcm_users` on Plasma | plasma-workspace (module) | x |
| | `gnome-control-center system users` on GNOME | gnome-control-center | x |
| | `drakuser` elsewhere | userdrake 2.23 | asks for the password at start |
| Language and region | `systemsettings kcm_regionandlang` on Plasma | plasma-workspace (module) | x |
| | `gnome-control-center system region` on GNOME | gnome-control-center | x |
| | `draklocale` elsewhere | drakxtools-curses 18.87 | x, without a password |
| Fonts | `systemsettings kcm_fontinst` on Plasma | plasma-workspace (module) | x |
| | `gnome-font-viewer` elsewhere | gnome-font-viewer 49.0 | x |
| Login screen | `systemsettings kcm_sddm`, Plasma only | sddm-kcm 6.5.5 (module) | x |
| Proxy | `systemsettings kcm_proxy` on Plasma (the page exists in Qt 6) | kio-extras 25.12.1 (module) | x |
| | `gnome-control-center network` on GNOME, while NetworkManager runs | gnome-control-center | x |
| | `drakproxy` elsewhere | drakx-net-text 2.65 | asks for the password at start |
| Backup firewall | `drakinvictus` | drakx-net-text 2.65 | asks for the password at start |
| Network folders | `dolphin remote:/`; `nautilus network:///`; `thunar network:///`; `caja network:///`; `pcmanfm-qt network:///`; `nemo network:///` | the package of each file manager | x (5) |
| System logs | `ksystemlog` on Plasma | ksystemlog 25.12.1 | x |
| | `gnome-logs` elsewhere | gnome-logs 49.0 | x |
| Firewall | `manafirewall`, otherwise `firewall-config`, while firewalld runs | manafirewall 0.99.2; firewall-config 2.4.0 | the window and its password came (2026-12-31), not closed as a user does |
| Network connections, Date and time | `cinnamon-settings network`, `cinnamon-settings calendar` on Cinnamon | cinnamon 6.6.7 | x |

1. The settings of MATE need X11: they crashed on Wayland. On X11, the keyboard, the mouse and the power settings opened and closed with status 0; the screen settings did not open, because they want the real session.
2. Needs a part of its own session or a package that the container did not have: the power daemon of Cinnamon, the window manager of MATE (status 1), a GStreamer module for the mouse page of GNOME. To check on the real desktops.
3. On Wayland, the screen settings of Xfce ended with status 1 in KWin (a protocol that KWin does not offer), and the mouse settings say that they only work on X11. The mouse settings opened on X11.
4. At its first start, it asks to install task-printing-server with gurpmi, the tool of Mageia for urpmi. This is the choice of system-config-printer in Mageia, not of Arcana.
5. The window of Caja and Nautilus came, but the program stayed after it closed: they also run the desktop. In their real session they are already running, and the command ends at once.

### Seen on the other desktops

On 2026-12-29, with the packages of Mageia 10, in containers. GNOME and Xfce were seen since in a VM, at each full run of the acceptance test (`scripts/acceptance/README.md`, "After the seventh run" and after). None on a real computer.

| Desktop | How | Arcana | Tools opened from Arcana |
|---|---|---|---|
| GNOME Shell 49.7, Wayland | Without a screen, at each run of the CI; once, a whole session opened by sddm | Light, dark, a change while it is open, the keyboard, no message of Qt | "Date and time": the real settings of GNOME, on the right page |
| Xfce (xfwm4 4.20.0), X11 | The same | The same, and the icon of the title bar | "Date and time": the real drakclock, in the session opened by sddm (fake in the CI) |
| Cinnamon 6.6.7, X11 | Once, in Xvfb | Light and dark. With the icons Mint-Y, "Network and security", "Hardware and disks" and "Maintenance" are plain shapes: Mint-Y has no version in one colour of them | None |
| LXQt 2.3 (openbox, theme `lxqt` of Qt), X11 | Once, in Xvfb | Light. It stays light with dark colours: the theme of LXQt does not tell Qt that it is dark | None |
| MATE (marco 1.28.1), X11 | Once, in Xvfb | Light. The dark mode could not be tried: the settings of MATE did not run | None |

The tools of MATE, LXQt and Cinnamon were only opened one by one, outside their desktop (table above).

### Chosen in M2

Choices accepted by VertOurs on 2026-12-28, with their reason:

- **"Network folders"** opens the file manager of the desktop on its page of the network. Reason: `draksambashare` and the network shares of diskdrake are replaced by the file manager, and a retired tool keeps its entry.
- **"Desktop effects"** opens the effects of the window manager. Reason: it is what `drak3d` set. GNOME and LXQt have no such setting: no entry there.
- **"Firewall"** with firewalld: see "Kept".
- **"Backup firewall"** is the everyday name of drakinvictus (high availability of the firewall).
- **A sixth category**, "Screen, keyboard and mouse": the current control center has no page for them on Plasma, and the category "Hardware and disks" would have nine entries.

### For later

- msecgui stops at once for an ordinary user ("you must be root"), and has neither a pkexec script nor a polkit rule. Arcana cannot open it as it is. Not in version 1; after it, ask Mageia (VertOurs, 2026-12-28).

## Later (after version 1)

- harddrake2 rewritten in Python with a modern interface, keeping Mageia's hardware database, and merged with the graphics driver part of XFdrake and the proprietary scanner driver installation of scannerdrake (other scanners: sane-airscan and the scanning apps).
- drakboot rewritten in Python, same functions: default system, delay, kernel options, Plymouth theme.
- A common error window for the new Python tools, with a prefilled report to Mageia's bug tracker.
- A "Recovery" entry in GRUB that boots a small live image with Timeshift.
- userdrake rewritten in Python (much later).
- An "Administrator" checkbox (wheel group) in user management.
- A Conky configuration tool. Candidate: Conky Manager 2 (source package conky-manager 2.7 seen in Mageia 10 core on 2026-12-23); whether it works on Mageia 10 and on Wayland: to verify.
- A Secure Boot tool that automates sbctl. No source package named sbctl in Mageia 10 (core, nonfree, tainted) on 2026-12-23; Cauldron: to verify.
- Outside this repository: help Mageia move to firewalld.

## Ideas (not decided)

- redshift-gtk (redshift 1.12 in Mageia 10 core), as the night light of Xfce, MATE and LXQt, which have no setting for it. To check first: Redshift does not work on every Wayland session.
- A desktop layout switcher (Windows, macOS, Ubuntu style, Zorin-like) for Cinnamon, MATE, Xfce and Plasma.
- To review once the first base is in place: blueman (Bluetooth), pavucontrol (sound), gsmartcontrol (disk health), virt-manager (virtual machines). All four are source packages in Mageia 10 core (seen on 2026-12-23); how well they work there: to verify.
