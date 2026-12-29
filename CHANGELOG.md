# Changelog

All notable changes to this project are written in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- The `arcana` command. It opens a window titled "Arcana" and refuses to start as root.
- Twenty-eight entries in six categories. Each one opens an existing tool: the one of the desktop when there is one, a neutral tool elsewhere.
- The settings of the desktop on Plasma, GNOME, Xfce, MATE, LXQt and Cinnamon. An entry that a desktop has no tool for is not shown there.
- Search by name, everyday words ("wifi", "clean", "diskdrake") and description, in the language of the user, without regard to capital letters and accents. The whole window works with the keyboard.
- A tool that is not installed stays visible, with the name of its Mageia package.
- A button "Install" for a missing tool. It opens the page of the application in Emporium, or dnfdragora with the package. The entry is up to date as soon as the tool is installed.
- A message when a tool cannot start or stops with an error. When the user closes the password window, only a short notification.
- A small button on each entry that two installed tools or more can open: the user may prefer another tool, GParted instead of KDE Partition Manager for example, and go back to the default choice. The right button of the mouse, the Menu key and Shift+F10 open the same menu. The choice is kept in `~/.config/arcana/settings.json`.
- English and French.
- An RPM package for Mageia 10, with a menu entry.
- Dark mode outside Plasma: on GNOME, Xfce and the others, the window is dark when the desktop is dark, and follows a change while it is open. It needs the package `breeze-common`, installed with Arcana by default; without it, the window stays light.

### Changed

- "Software sources" opens the page "Sources" of Emporium when it is installed.
- "Network connections" opens the network center of Mageia when NetworkManager does not run. The other settings are empty in that case.
- "Disks and partitions" opens KDE Partition Manager on Plasma and GNOME Disks on GNOME, GParted elsewhere.
- The window no longer repeats its title above the search field. Two entries are easier to tell apart, and nothing is cut in the smallest window.
- In French, a tool has the name of its own window: "Configuration du système (Plasma)", "Disques (GNOME)". The names of its desktop file in Mageia 10, where it has one.
- The categories have icons in one colour, the entries icons in colour when the theme has a good one. "Proxy" and "Network folders" no longer share the same picture.

### Fixed

- The word "nvidia" finds "Hardware", which leads to the settings of the graphics card. Before, the search found nothing.
- Search puts the entries whose name matches first: "services" then Enter opens the services, not the firewall.
- A page of System Settings whose module is missing counts as not installed, with the package of the module. Before, System Settings opened on its first page.
- On Plasma, closing the password window no longer shows an error message.
- On Plasma, the window opens without the package `kguiaddons`, and the terminal no longer fills with "Binding loop" warnings.
- A tool of Mageia that runs as root cannot open its window in some Wayland sessions (Xfce and LXQt with labwc). Arcana now says so, and to use an X11 session. Before, nothing happened.
- When the window cannot open, the message gives the cause found by Qt.
- "Not installed" is easy to read with every theme, also on the selected line. Before, it was pale orange on light grey.
- The chosen line is easy to read: the normal colour of the text on a softer background. Before, it was white on light blue. A thin border shows the line that the Enter key opens.
- The icons of the categories follow the colour of the text with every icon theme. Before, those of Adwaita stayed dark on a dark window.
- The magnifying glass of the search field and the small button "Choose another tool" also follow the colour of the text. With the icons of Adwaita, they were dark on a dark window.
- The name of a category is never cut: with the larger letters of GNOME, "Screen, keyboard and mouse" now takes two lines.
- On X11, the title bar and the list of the windows show the icon of Arcana. Before, on Xfce, there was an empty one.
- In the menu "Choose another tool", every stop of the arrow keys does something. There is no separator any more, and "Back to the default choice" only shows when a tool was chosen.
- The keyboard is always somewhere that shows: after a message is closed, in a search without any result, and on the categories during a search.
- A screen reader says the messages of the window, "Opening...", the number of results once the search is typed, and the menu of the tools as soon as it opens. It tells which entries have such a menu, and the key that opens it. Before, it said nothing of all this. A message that comes while another window is in front is said when the user comes back.
