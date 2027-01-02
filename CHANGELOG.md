# Changelog

All notable changes to this project are written in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.10.2] - 2026-12-31

Only fixes: what three reviews of 0.10.1 found.

### Fixed

- On a busy computer, a screen reader said "Arcana" when the window opened, but not that the keyboard was in the search field. It says it each time now.
- "Printers" no longer says that System Settings is not installed when only its page of the printers is missing: Arcana says that a component is missing. The same for every page of System Settings.
- When a tool opens by itself after its installation, Arcana says that a password may be asked for.
- "No" to the first question of Mageia Update: Arcana no longer says that it was not opened, but that it closed before the end.
- "Printers" outside Plasma and GNOME: "No" to the packages that system-config-printer asks for is no longer an error in red. Arcana says that it closed before the end.
- The French messages are right for every name of a tool: "L'outil « Disques (GNOME) » n'est pas installé".
- The search for "cups" shows "System services", where the print service is switched on, before "Printers".
- In French, the search finds "ram", "télécharger un jeu", "flatpak" and "dnf", and shows the right tool first for "nettoyer mon ordinateur" and "mettre en veille".
- A double-click on the package no longer asks to choose between two interfaces of dnfdragora, GTK or Qt.
- Enter presses the buttons of a message, "Install" first of all. Only the space bar did.
- Without a graphics driver, the lines of "Choose the tools" that are out of its list no longer hide its title and its buttons.

### Added

- "Printers" says how to switch printing on, when it is off. Mageia leaves it off, and Arcana does not touch it.

### Changed

- The message of a missing tool says what to do in dnfdragora: click Ok, then type the administrator password.

## [0.10.1] - 2026-12-31

No new function: Arcana was tried from a new Mageia that has nothing but its package, and its documents read again.

### Added

- A software center can show pictures of Arcana.
- [SECURITY.md](SECURITY.md) says how to check the package, what Arcana writes on the disk, and which services its package brings.
- The README says what a new system shows: the print service is off until you switch it on, and "System logs" shows an ordinary user their own session only.

### Fixed

- ManaFirewall and firewall-config, the tools of "Firewall" when firewalld runs, have their padlock: they ask for a password when they open.
- The search finds more words in the plural: "servers", "errors", "miroirs", "programmes".

### Changed

- The acceptance test begins as a new user does: without Emporium, with every tool opened for the first time, the updates, the button "Install", and the package opened with a double-click.

## [0.10.0] - 2026-12-30

The tools: the usual ones come with Arcana, and a window chooses them.

### Added

- A window, "Choose the tools...", in the general menu: for each task, the tools that can do it, the one that opens now, the default one, and the ones that are not installed, with a button to install them. A few words say what each one is good for, and a warning what to know before a change, when it matters. A button goes back to the default choices. A right click on an entry, the Menu key or Shift+F10 opens it on that entry.
- The usual tools come with the package: dnf installs, for your desktop, what a new Mageia does not have (backups, disks, disk space, logs, fonts, printers). They are recommended, not required: `--setopt=install_weak_deps=False` leaves them out.
- A tool installed with the button "Install" opens by itself once it is there. No second click on the entry.
- An entry "Updates", apart from "Install and remove software". It opens Emporium on its updates, or Mageia Update.
- A padlock shows what asks for a password, on the entries and in the window of the tools. A screen reader says it.

### Changed

- "System services" opens the tool of Mageia, drakxservices, in your language. SystemdGenie, more complete but in English, stays a choice.
- "Free up space" shows first what takes up room, with the tool of your desktop. BleachBit, for experienced users, stays a choice.
- The message of a missing tool says what comes next: which program the button opens, and that the tool then opens by itself.

### Removed

- The entry "Old kernels": it opened a terminal.
- The menu of the other tools on each entry: the new window replaces it.

### Fixed

- "Date and time" on Plasma: the tab of the time zone was empty on a new Mageia, because a package was missing (`qtlocation6`). It comes with Arcana now; without it, the clock of Mageia opens.
- "Printers" on Plasma: the page and the print service were missing on a new Mageia. Their packages come with Arcana now. Mageia leaves the service off: the page says so until you switch `cups` on in "System services".
- Closing Mageia Update at its first question is not an error.
- In the list, the label of a missing tool stays on one line when there is room for it.

## [0.9.0] - 2026-12-30

A new window. The tools, their names and the search do not change.

### Added

- The entries are cards, each with its own drawing on a dark disc, in a ring of stars. The four arrows, Home and End go from one card to the other.
- A second view, the list. Two buttons at the top choose, and Arcana keeps the choice.
- A general menu, with its button or F10: the keyboard shortcuts, "Report a problem..." (the page of the issues, in the browser), and "About Arcana".
- Arcana has its own icon, in the menu of the desktop and in the title bar. It had the one of the settings of Plasma.
- The title of the open category at the top, and the name of Arcana at the foot of the column, when there is room for them.
- The drawings made for Arcana replace the icons of the theme for the entries. The package asks for `qtsvg6`, which was installed already.

### Changed

- The window opens larger, with four cards in a row. Its smallest size is the same.
- A tool that is not installed is not an error any more: its message is blue, not red. The real errors stay red.
- In the list, the name of an entry is in bold: outside Plasma, the name and the sentence looked the same.

### Removed

- The small button at the end of a line. The menu of the other tools opens with a right click, the Menu key or Shift+F10, in both views. A window to choose the tools comes in the next version.

### Fixed

- After a change between light and dark while Arcana is open, on GNOME and Xfce, no icon is dark on dark or white on white any more: "Computer startup", "Users", "System backups", "Nothing found".
- A screen reader says the message of a missing tool once, not twice, before the button "Install".

## [0.8.1] - 2026-12-30

### Added

- `arcana --version` and `arcana --help` answer in the terminal, without opening the window.

### Fixed

- Ctrl-C in a terminal stops Arcana. It did nothing.
- On GNOME and Xfce, the window follows the light or dark mode of the desktop also when the account has opened Plasma before. It stayed light under a dark title bar: Plasma leaves its colours in the settings of the account, and Arcana took them for a choice.
- The search understands a sentence: "add a user", "no space left" or "internet marche pas" find their entry, and so do "l'heure" and "coeur". It looks for whole words or their beginning: "ram" no longer finds "programme". More everyday words are known, in both languages: "drivers", "sauvegarder", "journal", "mises à jour".
- The button "Install" of a message takes the keyboard when the message comes from a key: Enter or Space presses it, Escape closes the message and goes back to the line. A screen reader says it.
- "Install and remove software" says that it updates too. A search without any result says where the sound, the appearance and the accessibility are: in the settings of the desktop.
- Arcana opens the tools of the system, never a command with the same name in the personal folder of the user (`~/bin`, `~/.local/bin`).
- After a change between light and dark while Arcana is open, the new lines no longer have a fixed-width font.

## [0.8.0] - 2026-12-29

The release candidate of version 1. Nothing was released before it, so this section describes the whole of Arcana. Its known limits are in the [README](README.md#known-limits).

### Added

- The `arcana` command, and "Arcana" in the menu of the desktop. It opens one window. It refuses to start as root: the tools ask for the administrator password themselves.
- Twenty-eight entries in six categories, each with an everyday name and one sentence. Each one opens an existing tool: the one of the desktop when there is one, a widely used tool elsewhere.
- The settings of the desktop on Plasma, GNOME, Xfce, MATE, LXQt and Cinnamon. An entry that a desktop has no tool for is not shown there.
- Search by name, everyday words ("wifi", "clean", "nvidia", "diskdrake") and description, in the language of the user, without regard to capital letters and accents. The entries whose name matches come first.
- A tool that is not installed stays visible, with the name of its Mageia package and a button "Install". The button opens the page of the application in Emporium, or dnfdragora with the package. The entry is up to date as soon as the tool is installed.
- A small button on each entry that two installed tools or more can open: prefer another tool, GParted instead of KDE Partition Manager for example, and go back to the default choice. The right button of the mouse, the Menu key and Shift+F10 open the same menu. The choice is kept in `~/.config/arcana/settings.json`: an update keeps it, and so does a removal of the package.
- A message when a tool cannot start or stops with an error, with the reason. When the password window is closed, only a short reminder.
- The keyboard alone is enough: the cursor starts in the search field, the arrows go through both lists, Enter opens, and the keyboard is always on something that shows.
- A screen reader says the lines, the messages, the number of results once the search is typed, and the menu of the tools. It tells which entries have such a menu, and the key that opens it.
- Light and dark: the window follows the desktop, and a change while it is open. Outside Plasma, the dark mode needs the package `breeze-common`, installed with Arcana by default; without it, the window stays light.
- Easy to read with every theme: the chosen line, the label "Not installed", and the icons of the categories and of the small buttons, which follow the colour of the text. Nothing is cut in the smallest window, also with the larger letters of GNOME.
- English and French. In French, a tool has the name of its own window: "Configuration du système (Plasma)", "Disques (GNOME)".
- "Install and remove software" and "Software sources" open Emporium when it is installed, rpmdrake and its media manager otherwise.
- "Network connections" opens the network center of Mageia when NetworkManager does not run: the other settings are empty in that case.
- "Disks and partitions" opens KDE Partition Manager on Plasma, GNOME Disks on GNOME, GParted elsewhere.
- A page of System Settings whose module is missing counts as not installed, with the package of the module.
- A tool of Mageia that runs as root cannot open its window in some Wayland sessions (Xfce and LXQt). Arcana says so, and to use an X11 session.
- An RPM package for Mageia 10. dnf installs it on a system that only has Plasma, GNOME or Xfce, updates it from an older version, and removes it without leaving a file of the package (tried in containers).

### Fixed

- In French, a no-break space comes before each colon, "Ouverture" no longer reads wrong before a name that starts with a vowel, and two sentences are clearer ("Écran", "Anciens noyaux").
