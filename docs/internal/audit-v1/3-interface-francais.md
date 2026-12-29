# Audit V1, review 3 of 4: interface, keyboard, accessibility and French texts

Status: done

- Axis: interface, keyboard, accessibility, French and English texts.
- Commit examined: `30f01f7a028f29c21102b61cd3cc8426f63634fd` (`origin/main`, version 0.8.0).
- Date: 2026-12-29.
- Verdict for V1: **ready with reservations**. The window is sound: keyboard, screen reader, contrast, small window, scales and French typography all hold when tried. The reservations are the search, which fails on everyday sentences and sometimes puts a wrong entry first, the dark mode outside Plasma (already known), and a window that never says that it is unofficial, which version it is, or where to report a problem.

Counts: 0 Critical, 1 High, 6 Medium, 12 Low. No blocker; 9 "before-tag".

How it was examined: the RPM 0.8.0 built from the commit and installed with dnf in the official `mageia:10` image, then the installed package opened in a KWin without a screen (Plasma, Wayland), a GNOME Shell without a screen (Wayland) and Xfce under Xvfb (X11), with the session classes of `tests/ui/`. Real keys on Xfce (xdotool) and a real mouse there; the keys of the window probe on Plasma. Orca 49.5 in French in the KWin session. Every picture was looked at; none is committed. Details and limits: section 8.

## 2. Findings

| ID | Severity | V1 | Area | File:line | Title | Certainty | Effort | Already known |
|---|---|---|---|---|---|---|---|---|
| ARC-INT-01 | High | before-tag | Search | `src/arcana/core/search.py:18`, `src/arcana/core/control_center.py:115` | Everyday sentences find nothing, and some requests put a wrong entry first | verified | M | no |
| ARC-INT-02 | Medium | before-tag | Dark mode | `src/arcana/ui/colors.py:82`, `src/arcana/core/colors.py:38` | Outside Plasma, the window stays light under a dark title bar when the user's `kdeglobals` holds colours | verified | S | yes |
| ARC-INT-03 | Medium | before-tag | Search words | `src/arcana/data/catalog.toml:73-806`, `po/fr.po` (keywords) | Missing everyday words: verbs, the other number, common spellings | verified | S | no |
| ARC-INT-04 | Medium | before-tag | Empty search | `src/arcana/ui/qml/Main.qml:441-448` | "Nothing found, try another word" is a dead end for what the desktop sets itself (sound, text size, Bluetooth, wallpaper) | verified | S | no |
| ARC-INT-05 | Medium | before-tag | First impression | `src/arcana/ui/qml/Main.qml:137`, `src/arcana/__main__.py:16-36`, `packaging/io.github.vertours.Arcana.desktop.in:5` | The window never says "unofficial", shows no version and no place to report a problem | verified | M | no |
| ARC-INT-06 | Medium | before-tag | Keyboard, screen reader | `src/arcana/ui/qml/Main.qml:96-101`, `:307-329` | The button "Install" of the message gets neither the keyboard nor a word from the screen reader | verified | S | no |
| ARC-INT-07 | Medium | before-tag | Update | `src/arcana/data/catalog.toml:68-73` | Nothing in the window speaks of updating the system | verified | S | no |
| ARC-INT-08 | Low | before-tag | Dark mode | `src/arcana/ui/colors.py:62`, `:85-97` | After a change of mode while Arcana is open, GNOME and Xfce: new texts are drawn in a fixed-width font until the next start | verified | S | no |
| ARC-INT-09 | Low | after | Dark mode | `src/arcana/ui/colors.py:92` | GNOME, change of mode while open: the icons of "Computer startup" and "Users" cannot be seen (contrast 1.04) | verified | M | yes |
| ARC-INT-10 | Low | after | Other desktops | ADR 0010; `docs/internal/STATE.md` "Notes for later" | LXQt stays light; Cinnamon shows three categories as plain shapes | read | M | yes |
| ARC-INT-11 | Low | before-tag | Another tool | `src/arcana/ui/qml/EntryDelegate.qml:103-116`, `src/arcana/ui/qml/Main.qml:185-236` | The line never says which tool it opens, the menu does not name the default one, and a choice is confirmed by nothing | verified | S | no |
| ARC-INT-12 | Low | after | Look | `src/arcana/ui/qml/EntryDelegate.qml:68-80` | Outside Plasma, the name of an entry and its sentence have the same size and weight | verified | S | no |
| ARC-INT-13 | Low | after | Keyboard | `src/arcana/ui/qml/Main.qml:344-424` | Home and End do nothing in the lists; a letter typed in a list is lost | verified | S | no |
| ARC-INT-14 | Low | after | Messages | `src/arcana/ui/qml/Main.qml:313` | A tool that is not installed is announced as a red error | verified | S | no |
| ARC-INT-15 | Low | after | Messages | `src/arcana/core/control_center.py:148`, `:226`, `:223` | Three messages say what happened but not enough to act: the file that could not be written, a negative status, a tool "not opened" | verified, read | S | partly (ADR 0009) |
| ARC-INT-16 | Low | after | Screen reader | `src/arcana/ui/qml/EntryDelegate.qml:20`, `:39`, `:110`; `src/arcana/ui/qml/Main.qml:447` | Orca says the way to the menu twice on each line, and never "Try another word" | verified | S | no |
| ARC-INT-17 | Low | after | English texts | `po/fr.po:54`, `:251`, `:638` (msgid) | Three English texts to polish: "...", "Backup firewall", "the heart of the system" | read | S | no |
| ARC-INT-18 | Low | after | Large text | `src/arcana/ui/colors.py:62` (upstream: Qt) | GNOME's "Large text" setting changes nothing in Arcana | verified | L | no |
| ARC-INT-19 | Low | after | Contrast | upstream: Breeze, Kirigami | The word "Search" in the empty field has a contrast of 4.21 in light (4.5 is asked) | verified | S | no |

## 3. Details

### ARC-INT-01: everyday sentences find nothing, and some requests put a wrong entry first

- Problem: the search keeps an entry only when every word typed is found, as a run of letters, in its name, keywords or description (`matches()`). An article, a pronoun or an elided article that is in none of these texts removes every result: "un", "mon", "le", "l'heure". And any run of letters counts, so "son" is found in "son apparence", "pas" in "mot de passe", "log" in "Login".
- Why it matters: `docs/SPEC.md` says "Search is the way in", and the cursor is in the field at the start. A beginner types a sentence, in French with elisions. The answer is then "Aucun résultat", or a wrong entry in first place, which is worse: "mise à jour du système" offers only "Anciens noyaux", a tool that removes kernels.
- Evidence (verified, the real `ControlCenter.search()` of the commit, French, desktop KDE; "internet marche pas" and "l'heure" give the same on XFCE):

| Typed | Results | First | Expected |
|---|---|---|---|
| internet marche pas | 0 | | Connexions réseau ("internet" alone finds it) |
| ajouter un utilisateur | 0 | | Utilisateurs ("ajouter utilisateur" finds it) |
| plus de place sur le disque | 0 | | Libérer de l'espace ("disque plein" finds it) |
| changer mon mot de passe | 0 | | Utilisateurs ("mot de passe" finds it) |
| installer un logiciel | 0 | | Installer et supprimer des logiciels |
| l'heure | 0 | | Date et heure ("heure" finds it) |
| changer la langue | 0 | | Langue et région |
| connecter une imprimante | 0 | | Imprimantes |
| formater une clé usb | 0 | | Disques et partitions ("clé usb" finds it) |
| l'écran | 2 | Lumière nocturne, then Énergie | Écran, which is not in the list at all |
| mise à jour du système | 1 | Anciens noyaux | the software entry |
| pas de son | 1 | Écran de connexion | nothing (no entry for sound) |
| son | 2 | Matériel, Écran de connexion | nothing |
| ram | 2 | Installer et supprimer des logiciels, Services du système | nothing ("programme") |

  In English: "internet not working" 0, "no space left" 0, "update the system" gives only "Old kernels", "log" puts "Login screen" before "System logs". "add a user" works by chance: "a" is a letter of "Users".
  To reproduce: `ControlCenter(load_catalog(), load_translations(languages=["fr"]), ("KDE",), Path("/nonexistent")).search("l'heure")` in the development environment.
- Suggested fix: before matching, drop the short words of a small list in each language (articles, "de", "mon", "pas", "ne", "the", "a", "my") and the elided article in front of a word; when no entry holds every word, show the entries that hold the most words. Compare whole words or starts of words, not any run of letters. Each case of the table above becomes a test.

### ARC-INT-02: outside Plasma, the window stays light under a dark title bar (already known)

- Problem: `follow_dark_mode()` gives up as soon as the user's `kdeglobals` holds colours, and Plasma writes them there at its first start.
- Why it matters: every account that has opened Plasma once gets a light window under a dark title bar on a dark GNOME or Xfce. The README and `docs/SPEC.md` promise the dark mode there. The text stays readable.
- Evidence (verified): GNOME Shell 49.7 without a screen, `color-scheme` `prefer-dark`, `~/.config/kdeglobals` made of `ColorScheme=BreezeLight` and the `[Colors:*]` groups of `BreezeLight.colors`: dark title bar, light window; worst contrast of a text 9.0. Without the file, the same session went dark when the mode changed (worst contrast 5.9, the selected line); the start in dark is covered by `tests/ui/test_other_desktops.py`, which passed in the run of section 5.
- Does it block V1: no data is lost and everything can be read, so not a blocker by itself; it should be corrected before the tag because the README states the opposite.
- The correction that the owner plans (outside Plasma, always follow the desktop, `BreezeLight.colors` in light and `BreezeDark.colors` in dark) is the right one for the user: the window then always matches its title bar, in both directions, whatever was opened before. Fonts and icons of `kdeglobals` do not leak into Arcana on GNOME (tried with `[General] font=` and `[Icons] Theme=`: no effect), so colours are the only thing to handle. What it would forget:
  1. ARC-INT-08: the font after a change of mode. Look at the font, not only at the colours, when the correction is tried.
  2. A desktop that tells nothing (Qt answers "unknown": LXQt, a plain window manager). "Always follow" would then force the light colours on a user who chose dark ones in `kdeglobals` on purpose. Keep today's behaviour when the answer is "unknown".
  3. A user who set `QT_QPA_PLATFORMTHEME` (qt6ct for example): `arguments()` already steps aside for them, `follow_dark_mode()` does not. Their palette would be replaced.
  4. Without breeze-common neither file exists: the window follows nothing, in both directions. The README limit should say so.
  5. `tests/ui/test_colors.py` and ADR 0010, point 4, state the rule that goes away.
- Suggested fix: the planned one, with points 2 and 3 as guards.

### ARC-INT-03: missing everyday words: verbs, the other number, common spellings

- Problem: the keywords were written as single nouns. Verbs, the other number and common spellings are missing.
- Why it matters: with ARC-INT-01 corrected, these requests still find nothing.
- Evidence (verified, same method as ARC-INT-01), French: "journal" 0 and "logs" 0 (entry "Journaux du système", keyword "log"), "sauvegarder" 0, "parefeu" 0, "mise en veille" 0, "depots" 0 (keyword "dépôt"), "mises à jour" does not find the software entry (keyword "mise à jour"), "partager" 0, "français" 0, "administrateur" 0, "dual boot" 0, "double écran" 0, "mémoire" 0. English: "drivers" 0 (keyword "driver"), "updates" does not find the software entry.
- Suggested fix: add to the keywords, in both languages. French, by entry: software "mises à jour;installation;logiciel;appli"; sources "dépôts;depot"; network "connexion internet;réseau wifi;wi-fi;box internet"; firewall "parefeu;pare feu"; network folders "partager;partage de fichiers;dossier partagé"; screen "double écran;deuxième écran;second écran;hdmi;taille de l'écran"; keyboard "langue du clavier;clavier français;disposition"; mouse "clic droit;double clic"; users "utilisateur;nouveau compte;mot de passe oublié;administrateur"; language "français;changer la langue"; hardware "pilotes;processeur;mémoire;carte réseau;webcam"; disks "disque externe"; power "mise en veille;éteindre;économie d'énergie"; backups "sauvegarde;sauvegarder"; cleaning "place;espace disque;faire de la place;vider"; logs "journal;logs". The plural form is free once whole words or starts of words are compared (ARC-INT-01).

### ARC-INT-04: "Nothing found" is a dead end for what the desktop sets itself

- Problem: Arcana has no entry for sound, text size and accessibility, Bluetooth, wallpaper, themes, shortcuts: the desktop sets them, a rule of the product. The empty search only says "Aucun résultat. Essayez un autre mot."
- Why it matters: these are among the first needs of a beginner ("agrandir le texte" and "pas de son" are in the brief of this audit). A control center that answers "nothing" lets them think that Mageia cannot do it, and "try another word" sends them to try words that cannot work.
- Evidence (verified): "agrandir le texte", "taille du texte", "volume", "bluetooth", "fond d'écran", "thème", "mode sombre", "accessibilité", "raccourcis", "antivirus", "webcam": 0 result each. `Main.qml:446-447` holds the only two texts.
- Suggested fix: a second sentence under "Nothing found", for example "Sound, appearance and accessibility are in the settings of your desktop." A button or an entry that opens those settings is a decision for the owner (section 7).

### ARC-INT-05: the window never says "unofficial", shows no version and no place to report

- Problem: the window has a search field and two lists, and nothing else: no "About", no menu, no link. `arcana --version` and `arcana --help` print nothing and open the window. The menu entry reads "Alternative control center for Mageia" ("Centre de contrôle alternatif pour Mageia").
- Why it matters: someone who installs Arcana without reading sees a "control center for Mageia" with the generic gear icon. Nothing tells them that Mageia does not make it, so its problems will go to Mageia, which the README asks to avoid. A report without a version is hard to use, and the only way to get the version is `rpm -q arcana`. "Alternative" is not "unofficial".
- Evidence (verified): pictures of the window on the three desktops; `Main.qml` has no `Kirigami.AboutPage`, no action and no link (read); in the Xfce session, `/usr/bin/arcana --version` and `--help` gave an empty output and an open window. The unofficial status is only in the AppStream description and in the README.
- Suggested fix: a small "About Arcana" (Kirigami has the page): name, version, "unofficial, not made by Mageia", licence, and the address for problems. Let `--version` print the version. The decision "no contextual help" is not touched: this is not help. The wording of the menu entry is for the owner (section 7).

### ARC-INT-06: the button "Install" gets neither the keyboard nor a word from the screen reader

- Problem: Enter on an entry whose tool is missing shows the message and its button "Install", and the keyboard stays on the line. The button is two Tab presses away, through the search field (three during a search, with the button that clears it). The screen reader says the sentence, not that a button came with it.
- Why it matters: for a blind user the message "rpmdrake n'est pas installé. Le paquet Mageia à installer est : rpmdrake" ends the story; nothing says that Arcana can install it. For a keyboard user the offered action is the farthest thing from where they are.
- Evidence (verified, Orca 49.5 in French, KWin session, installed RPM): after Enter, Orca says only the sentence. Tab: "Rechercher texte." Tab: "alerte. rpmdrake n'est pas installé. […] Installer bouton." Tab: "Fermer bouton."
- Suggested fix: when the message has a button, give it the keyboard (Escape already closes the message and goes back), or add "Bouton Installer" to what `say()` announces. `focusEntries()` after the installation already brings the keyboard back.

### ARC-INT-07: nothing in the window speaks of updating the system

- Problem: no name and no sentence holds the word "update" for the system. The request works only through a keyword of "Install and remove software", whose sentence is "Find, add and remove applications."
- Why it matters: "mettre à jour" is one of the first things asked of a control center. Here the user must guess that updates are behind "Install and remove". Until Emporium is published the entry opens rpmdrake with the command `drakrpm`; its update mode is not used (ADR 0009, "Consequences").
- Evidence (verified): "mettre à jour" gives "Installer et supprimer des logiciels" first; "mise à jour du système" gives only "Anciens noyaux"; "mettre à jour le système" gives nothing. Read: `catalog.toml:68-73`.
- Suggested fix: say it in the sentence of the entry ("Find, add, update and remove applications"), with its French text. Whether updates deserve their own entry, and with which tool, is for the owner (section 7).

### ARC-INT-08: after a change of mode while open, new texts are in a fixed-width font

- Problem: on GNOME and on Xfce, when the desktop goes from light to dark or back while Arcana is open, the font of the application becomes "monospace". Texts already drawn keep their font; every line made afterwards (another category, a search) shows its name in the fixed-width font, until Arcana starts again.
- Why it matters: `docs/SPEC.md` says the window "follows a change". After the change it looks broken: names in one font, sentences in another.
- Evidence (verified, installed RPM): GNOME Shell 49.7, `QGuiApplication.font()` is "Adwaita Sans 11" at the start, "monospace 11" after `gsettings set org.gnome.desktop.interface color-scheme prefer-dark`, and stays so after going back to light. Xfce (Xvfb, xfsettingsd): "Sans 10", then "monospace 10" after the theme changes to Adwaita-dark. Pictures looked at on both. Plasma, where Arcana does not follow the mode itself, was not tried. The three statements of `follow()` are not the cause: with each one skipped, and with all three skipped, the font still changes. A bare `QApplication` with the same `-platformtheme xdgdesktopportal` and a label keeps its font. So it comes from Qt Quick, Kirigami or qqc2-desktop-style when the theme changes: cause not found.
- Suggested fix: keep the font of the start and give it back to the application at the end of `follow()`; add the font to what `tests/ui/test_other_desktops.py` checks after a change.

### ARC-INT-09: GNOME, change of mode while open, two icons cannot be seen (already known)

- Problem and evidence (verified): after a change to dark while open, the icons of "Démarrage de l'ordinateur" and "Utilisateurs" are drawn `#232629` on `#202326`, contrast 1.04. They are right after a new start. "Sauvegardes du système" is the third one named by ADR 0010; not looked at here.
- Does it block V1: no. Names and sentences stay readable.
- Suggested fix: as `docs/internal/STATE.md` says, symbolic icons for these three, or leave it.

### ARC-INT-10: LXQt stays light, Cinnamon shows plain shapes (already known)

- Not tried in this review: neither desktop was installed (section 8). Read in ADR 0010 and `docs/internal/STATE.md`. Both are finish, on desktops that the definition of done does not name. Not blockers.

### ARC-INT-11: the line never says which tool it opens

- Problem: three small things around the button with three dots.
  1. A line shows a name and a sentence, never the tool. On Xfce "Disques et partitions" opens GParted, KDE Partition Manager or GNOME Disks, and only the menu tells which.
  2. In the menu, the default tool is the first line and nothing marks it. After a choice, "Revenir au choix par défaut" does not say what the default is.
  3. Choosing closes the menu and nothing else happens: no word on the screen, none from the screen reader, which reads the line again.
  The button itself is fine: 32 by 32 pixels, always visible, contrast 10 or more, a bubble "Choisir un autre outil" after a moment under the mouse, the right button and the Menu key. But Tab does not stop on it and nothing on the screen names the Menu key or Shift+F10: only the screen reader is told.
- Why it matters: the user learns what will open only by opening it, and a person who uses the keyboard and sees the screen has no way to learn the key.
- Evidence (verified): pictures of the menu and of the bubble on Xfce with a real mouse; Orca after a choice says "Outils Liste à 2 éléments. Date et heure. […]", the same words as before the choice.
- Suggested fix: add "(default)" to the first line of the menu; announce the choice with `showReminder()` ("Date and time now opens drakclock"); name the key in the bubble.

### ARC-INT-12: outside Plasma, name and sentence look the same

- Problem: the sentence uses `Kirigami.Theme.smallFont`. Plasma gives a smaller font; on GNOME and Xfce it is the normal font. Nothing else sets the name apart.
- Why it matters: a list of entries reads as a block of text, and the eye does not find the names.
- Evidence (verified): font of the labels read in the running window. Plasma: name 10 points, sentence and notice 8. Xfce: 10 and 10. GNOME: 11 and 11 on the picture.
- Suggested fix: make the name stand out by itself, a medium weight for example, so that the look does not depend on the small font of the desktop.

### ARC-INT-13: Home, End and letters do nothing in the lists

- Evidence (verified, real keys on Xfce): in the list of entries with three results, End and Home leave the first line current; in the list of categories, Home too. A letter typed while a list has the keyboard changes nothing, in the list or in the search field. Page Up and Page Down were not pressed. Everything else that was tried works: Tab and Shift+Tab go round (search, button that clears, categories, entries), Ctrl+F goes to the search from anywhere, Ctrl+Q quits, Escape clears, Space and Enter open, the arrows go between the lists and up to the field.
- Why it matters: finish. With seven lines at most per category the arrows are enough.
- Suggested fix: Home and End in both lists; send a letter typed in a list to the search field.

### ARC-INT-14: a tool that is not installed is announced as a red error

- Problem: every message of the window has the type "error": a red band with a cross, and "alerte" for the screen reader. "rpmdrake n'est pas installé", with its button "Installer", is an expected state and an offer.
- Evidence (verified): `Main.qml:313`; picture on Plasma.
- Suggested fix: the type "information" or "warning" when the message is about a missing tool, "error" for the rest.

### ARC-INT-15: three messages say what happened but not enough to act

- "Votre choix n'a pas pu être enregistré. Raison donnée par le système : Permission denied" (verified with `~/.config/arcana` read-only): no name of the file or folder, so nothing to repair.
- A tool that ends on a signal gives "(code -11)" (read, `control_center.py:226`; the sixth run of the acceptance test met this case with SystemdGenie, status -11). "A crash" would say more than a negative number.
- "{tool} n'a pas été ouvert." covers the closed password window and a script that could not start; known and explained in ADR 0009.
- The long message was tried in the smallest window: three lines, nothing cut (verified).
- Not checked: whether the reason of the system comes in French on a real system. The container image has no French texts for glibc.
- Suggested fix: add the path to the first message; say "crashed" for a negative status.

### ARC-INT-16: Orca says the way to the menu twice

- Evidence (verified, Orca in French): on each line that has a choice, "Date et heure. Régler l'horloge et le fuseau horaire. Touche Menu : autres outils. Choisir un autre outil bouton." The last two say the same thing, at every move. With an empty search Orca says "Aucun résultat" and not "Essayez un autre mot."
- What works (verified): "Arcana. Rechercher texte." at the start; "Résultats : 2" once the typing stops; "Outils Liste à 5 éléments"; each line of the menu with "cochée" or "non cochée"; "Ouverture : drakclock…"; the error of a tool, once; "Effacer la recherche bouton"; "Fermer bouton". Everything is in French, the role names included.
- Suggested fix: hide the button from the screen reader, since the sentence already names the key; announce both lines of the empty search.

### ARC-INT-17: three English texts to polish

- "Opening {tool}..." has three dots; the French text has the ellipsis character.
- "Backup firewall": "backup" also means a saved copy. "Standby firewall" or "Spare firewall" is closer to the French "Pare-feu de secours".
- "the heart of the system": unusual in English. "the core of the system (the kernel)" is plainer.
- The French texts: nothing wrong was found. By script on the 171 texts of `po/fr.po`: no straight apostrophe, no three dots, no dash, a no-break space before every colon, "vous" everywhere. The French names of six tools were compared with the desktop files installed in the container and are the same (System Settings of Plasma, GNOME Settings, and the display, keyboard, mouse and window tweaks of Xfce). Nothing is cut at 540 by 360, at scales 1, 1.5 and 2, or with an 18 point font (verified on Plasma).

### ARC-INT-18: GNOME's "Large text" changes nothing in Arcana

- Evidence (verified): with `text-scaling-factor` 1.5 the top bar of GNOME grows and Arcana keeps "Adwaita Sans 11" at the same size. A bigger font chosen in GNOME (`font-name` "Adwaita Sans 16") is followed, with nothing cut in the smallest window.
- Why it matters: "Large text" is the switch of GNOME's accessibility menu.
- Cause (hypothesis): Qt reads the font of the desktop and not this factor. Not specific to Arcana.
- Suggested fix: none in Arcana for V1; a line in "Known limits".

### ARC-INT-19: the word "Search" in the empty field has a contrast of 4.21

- Evidence (verified on the pixels): `#707d8a` on `#ffffff` in light, on Plasma and on GNOME; 7.62 in dark. Every colour that Arcana chooses itself measured 5.9 or more: selected line 9.0 in light and 5.9 in dark, sentence 13.3, notice "Pas installé" 13.75, error message 10.35, empty search 6.2, three dots 10.1 or more.
- Suggested fix: none in Arcana; the colour is the one of Breeze.

## 4. Upstream

- Qt Quick, Kirigami or qqc2-desktop-style: the font that becomes "monospace" after a change of theme with the platform theme `xdgdesktopportal` (ARC-INT-08). Cause not found; worth a report to KDE or Qt once narrowed down.
- Qt: `text-scaling-factor` of GNOME is not followed (ARC-INT-18).
- Breeze: the colour of the placeholder text (ARC-INT-19).
- KDE's icon loader reads the spare icon theme once (ARC-INT-09, ADR 0010).
- Plasma: the page "Date and time" without the QtLocation module shows an error instead of the map. Not looked at here: it needs a real Plasma with its optional packages.
- Mageia: the firewall tool that does not open for an ordinary user, and SystemdGenie that crashed once when closed, are in the README and in `docs/internal/STATE.md`. Not looked at here.

## 5. Seen outside my scope

- `bash scripts/checks/mageia.sh` is red today on this commit: 14 errors in the tests, and `mageia-install.sh` has the same refusal (read, not reached), because `qqc2-breeze-style-6.5.5-1.1.mga10` (Mageia update of 2026-12-27, "add missing runtime dependency on kguiaddons") now brings kguiaddons, which the tests and `mageia-install.sh` refuse. `docs/DEPENDENCIES.md`, "Traps", describes the old state.
- In the same run, `tests/ui/test_other_desktops.py::test_the_scenario_of_the_acceptance_test[Gnome]` failed once ("Arcana s'est fermé avec l'outil"). The machine was loaded by this review at that time: cause not established.
- In a new cloud session, `scripts/dev-setup.sh` is not enough for a green `scripts/check.sh`: gettext, libEGL and the AppStream rules for gettext had to be installed (with gettext 0.21 alone the check says "po/arcana.pot: out of date: Arcana").

## 6. Root causes

1. The search was tested with the words that its authors had in mind ("wifi", "clean", "diskdrake"), one at a time. No test types what a beginner types. Rule that would avoid it: "Every text that a user types or reads is tried with sentences written as a beginner writes them, in both languages, with articles, elisions and plurals; each one becomes a test."
2. What appears after the start (a message with a button, a new font after a change of mode, the answer to a choice) was checked for its colours and its text, not for where the keyboard is and what the screen reader can do next. Rule: "Whatever appears in the window can be reached with the next key, is announced with its actions, and is looked at on a picture after each change of state."
3. The tests on GNOME and Xfce measure contrast and luminance. Nobody looked at the pictures after a change of mode, where the font is plainly wrong. Rule: "A test of the look ends with a picture that the session reads before saying done."
4. "Publishable at any time" was applied to the repository and its documents, not to the program on the screen: the README says unofficial, the window does not. Rule: "The running window itself says what the program is, its version, and where to report a problem."
5. The owner accepted the French texts on a table of pairs. A table shows that each text is right, not that the right text is missing ("update", the default tool, the settings of the desktop).

## 7. Questions for the owner

1. Search: accept sentences (drop small words, rank by the number of words found), or stay with single words and say so in the field ("Search: wifi, printer, screen")?
2. What the desktop sets itself (sound, text size, Bluetooth, wallpaper): only a sentence in the empty search, or also an entry that opens the settings of the desktop? An entry that only opens them does not duplicate them.
3. Updates: a word in the sentence of the software entry, or an entry "Update the system"? Until Emporium is published, with which tool?
4. An "About" with the version, "unofficial" and the address for problems: accepted for 1.0.0? It is not contextual help.
5. The menu entry: "Alternative control center for Mageia" or "Unofficial control center for Mageia"?
6. The name "Arcana" with the generic gear icon stays, as decided. The risk: in the grid of GNOME, which shows only the name, nothing tells what it is.
7. Dark mode: what should happen when the desktop tells nothing, and when the user set `QT_QPA_PLATFORMTHEME`? (ARC-INT-02)
8. "Backup firewall" is a tool for a rare need, third line of "Network and security", next to "Firewall". Keep its place?

## 8. Coverage

Examined:

- RPM 0.8.0 built with the spec file from the commit and installed with dnf in `mageia:10` (the pinned image), `rpm -V` silent; the French desktop file, AppStream file and refusal of root read as installed.
- Plasma (KWin without a screen, Wayland, style of Arcana): light, dark (BreezeDark applied with `plasma-apply-colorscheme`), 900 by 576 and 540 by 360, scales 1.5 and 2 (`QT_SCALE_FACTOR`), font of 18 points; every category; cut texts and contrast by the window probe, then pictures.
- GNOME Shell without a screen: light at the start, change while open in both directions, a start in dark with colours in `kdeglobals`, `kdeglobals` with a font and an icon theme, "Large text", a 16 point font.
- Xfce under Xvfb with elementary-xfce: light, change to dark while open, real keys (xdotool) for every key of ARC-INT-13, a real mouse on the button with three dots, `arcana` itself with Ctrl+Q, `--version` and `--help`.
- Orca 49.5 in French in the KWin session: start, search, lines, menu, choice, opening, error of a tool, missing tool and its buttons, empty search, button that clears.
- States: missing tool with and without the button, tool that ends with status 3 and 1, choice that cannot be saved, long message in the smallest window, empty search.
- Search: about 200 requests in French and 50 in English through `ControlCenter.search()`.
- Texts: `po/fr.po` as a whole (by script and by reading the table of `docs/internal/STATE.md`), the English texts, the desktop file, the AppStream file, the two terminal messages.

Not examined, and why:

- Real keys on Plasma: this review had no way to send them to the KWin without a screen; the probe sends the events of Qt instead. Real keys were used on Xfce. A picture of the whole Plasma screen, title bar included, could not be taken (KWin answered "cancelled" to the capture): the pictures of Plasma are the content of the window.
- A real Plasma, GNOME or Xfce session on a screen, and a virtual machine. Everything here is in a container.
- LXQt, Cinnamon, MATE: not installed (time).
- The password window, the real dnfdragora and Emporium behind "Install", an installation refused: no polkit agent and neither tool in the container. The cancelled password was not tried here: the repository's own test covers the status 126 with a fake tool.
- The page "Date and time" of Plasma without QtLocation; the firewall; SystemdGenie.
- Orca on GNOME and on Xfce; the voice itself (only what Orca writes in its record).
- High contrast, reduced motion, right-to-left: not tried.
- Whether the "reason given by the system" is in French on a real system.
- Xfce with a bigger font or DPI; only GNOME and Plasma were tried for large letters.
- A run of `scripts/checks/mageia.sh` on a quiet machine: the only run was made while this review used the same machine, and it is red for the reason of section 5.

Counter-review: two findings were High in the first draft. ARC-INT-01 was challenged (single words work, and the search of other settings programs is not better with sentences) and kept, because of the wrong first results and of the elision, which is how French is typed. The dark mode, ARC-INT-02, was lowered to Medium: nothing is lost and every text stays readable. One of two removed from High; no Critical to review.

## 9. Keep

- The keyboard works without the mouse from end to end: Tab goes round, Ctrl+F, Ctrl+Q, Escape, the Menu key and Shift+F10, and the keyboard always comes back to a line that shows.
- Orca speaks in French at every step, counts the results once, and says a message once, even when it came behind another window.
- Every colour chosen by Arcana measures 5.9 or more, in light and in dark; nothing is cut at 540 by 360, at scale 2 or with an 18 point font.
- The French file is clean by the rules: no-break spaces, typographic apostrophes, "vous" everywhere, and tool names that match the tools.
- A missing tool is never hidden: its line names the package, and one key offers to install it.

## 10. Start here

1. ARC-INT-02 with ARC-INT-08: the planned correction of the dark mode outside Plasma, with the two guards, and the font given back after a change.
2. ARC-INT-01 with ARC-INT-03: small words and elisions dropped, whole words compared, the missing keywords, and the table of ARC-INT-01 as tests.
3. ARC-INT-05: an "About" with the version, "unofficial" and the address for problems; `--version`.
4. ARC-INT-06: the keyboard on the button "Install", or its name in the announcement.
5. ARC-INT-04 with ARC-INT-07: one sentence in the empty search that points to the settings of the desktop, and the word "update" in the sentence of the software entry.
