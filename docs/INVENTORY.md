# Inventory of the current control center

Status: Raf's decisions, December 2026. Commands and Mageia package names were checked on 2026-12-12 in a clean, up-to-date Mageia 10 virtual machine (see "Packages" below). Milestone M2 adds the entries this file does not cover (marked "proposed") and builds the catalog from it.

## Rules

- A retired tool keeps its entry in CCA: the entry opens the matching setting of the current desktop, or the replacement below.
- Desktop-neutral tools first (for example GParted rather than a desktop-specific disk tool). One tool per desktop only when no neutral one exists.
- Tools that do not work are removed clearly rather than kept.

## Replaced

| Current tool | In CCA |
|---|---|
| draksnapshot | Timeshift (rsync on ext4) |
| drakfirewall, drakinvictus (Shorewall) | firewalld with firewall-config |
| Network center, drakconnect | The desktop's network settings, or nm-connection-editor |
| VPN | NetworkManager VPN plugins, installed by default |
| draknetprofile | NetworkManager |
| drakgw | NetworkManager connection sharing |
| drakups | UPower and the desktop's power settings |
| drakauth | SSSD and realmd |
| drakedm, drakautologin | SDDM as the only login screen for every desktop; automatic login through the desktop's settings |
| drakguard | Timekpr-nExT (time limits) and a family DNS (web filtering) |
| drakxservices | SystemdGenie |
| drakfont | The desktop's font manager, or Font Manager; option to get the Windows fonts (from a Windows partition, or by downloading the Microsoft core fonts) |
| logdrake | KSystemLog on Plasma, GNOME Logs elsewhere |
| Printers | A CUPS printer tool (exact tool to choose and verify in M2; no web interface) |
| Samba shares (draksambashare) | The file manager of each desktop |
| diskdrake (partitions) | GParted (see "Disks and scanners") |
| scannerdrake | Skanpage on Plasma, Simple Scan ("Document Scanner") elsewhere, with sane-airscan (see "Disks and scanners") |
| Network shares in diskdrake (Samba, NFS, WebDAV) | The file manager and its bookmarks, or `fstab` by hand |

## Removed

| Current tool | What the user does instead |
|---|---|
| draknfs | NFS shares are configured by hand, in configuration files (no graphical setting) |
| draksec | CCA and its tools use polkit: the password is asked only when applying |
| drakhosts | mDNS, the router, or editing the hosts file by hand |
| transfugdrake | Copy documents with the file manager |
| drakbug, drakbug_report | Mageia's bug tracker |
| draksound | PipeWire by default |
| drak3d, keyboarddrake, mousedrake | The entries open the desktop's settings |
| XFdrake | The desktop's display settings |
| The 7 drakwizard assistants | Nothing |
| Administrator console | Nothing |
| CD/DVD burner setup | K3b, Brasero, or Xfburn for desktops without burning software |
| Partition sharing | Nothing |
| lspcidrake, lsnetdrake | Nothing |

## Kept

- msecgui, in an advanced section.
- harddrake2 and drakboot, as they are in version 1 (rewrite planned later, see below).
- Kept only on desktops without a matching setting: drakproxy, userdrake (for example on Xfce), drakclock, localedrake.
- Any other Mageia-specific tool without an equivalent.

## Added

- Gear Lever (AppImage management).
- Timeshift (see "Replaced").

## Not decided

- Software management (rpmdrake, media setup with drakrpm-edit-media, update notifications): a separate software store project may take over later. Until then, keep the current tools.

## Disks and scanners

Decided on 2026-12-12. Availability and maintainers checked in the Mageia 10 repositories; what the old tools do in addition is **to verify** in a virtual machine.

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
| rpmdrake, drakrpm-edit-media | rpmdrake | rpmdrake | yes | tv |
| mgaapplet | mgaonline | mgaonline | yes | none |
| drakconf (current control center) | drakconf | drakconf | yes | tv |

### Replaced or removed tools

| Commands | Binary package | Source package | Installed by default | Maintainer |
|---|---|---|---|---|
| drakfirewall, drakinvictus, drakgw, drakconnect, drakvpn | drakx-net-text | drakx-net | yes | tv |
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
| Timeshift | timeshift | timeshift | timeshift | joequant |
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

Not in Mageia 10 nor Cauldron under the expected package names (checked on 2026-12-10 and 2026-12-12): realmd, Timekpr-nExT, Font Manager, Gear Lever, Microsoft core fonts. Each one needs a decision before M2: package it for Mageia, or drop it.

## Later (after version 1)

- harddrake2 rewritten in Python with a modern interface, keeping Mageia's hardware database, and merged with the graphics driver part of XFdrake and the proprietary scanner driver installation of scannerdrake (other scanners: sane-airscan and the scanning apps).
- drakboot rewritten in Python, same functions: default system, delay, kernel options, Plymouth theme.
- A common error window for the new Python tools, with a prefilled report to Mageia's bug tracker.
- A "Recovery" entry in GRUB that boots a small live image with Timeshift.
- userdrake rewritten in Python (much later).

## Ideas (not decided)

- A desktop layout switcher (Windows, macOS, Ubuntu style, Zorin-like) for Cinnamon, MATE, Xfce and Plasma.
