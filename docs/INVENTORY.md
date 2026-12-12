# Inventory of the current control center

Status: Raf's decisions, December 2026. Commands and Mageia package names are not verified yet: milestone M2 verifies them on official sources, adds the entries this file does not cover (marked "proposed"), and builds the catalog from it.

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

## Later (after version 1)

- harddrake2 rewritten in Python with a modern interface, keeping Mageia's hardware database, and merged with the graphics driver part of XFdrake and the proprietary scanner driver installation of scannerdrake (other scanners: sane-airscan and the scanning apps).
- drakboot rewritten in Python, same functions: default system, delay, kernel options, Plymouth theme.
- A common error window for the new Python tools, with a prefilled report to Mageia's bug tracker.
- A "Recovery" entry in GRUB that boots a small live image with Timeshift.
- userdrake rewritten in Python (much later).

## Ideas (not decided)

- A desktop layout switcher (Windows, macOS, Ubuntu style, Zorin-like) for Cinnamon, MATE, Xfce and Plasma.
