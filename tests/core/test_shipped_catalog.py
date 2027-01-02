# SPDX-License-Identifier: GPL-2.0-or-later
"""The catalog of the repository follows the rules of ADR 0009."""

from __future__ import annotations

import re
from collections.abc import Callable
from gettext import NullTranslations
from pathlib import Path

import pytest

import arcana
from arcana.core.catalog import Entry, load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.i18n import load_translations
from arcana.core.search import simplify
from arcana.core.selection import choose, current_desktops, installation, offered, suggest

CATALOG = load_catalog()
# Read as files: the core knows nothing of the interface.
DRAWINGS = Path(arcana.__file__).parent / "ui" / "images" / "entries"
# Values of XDG_CURRENT_DESKTOP on Mageia 10 (docs/INVENTORY.md, "Desktop names").
DESKTOPS = {"GNOME", "KDE", "LXQt", "MATE", "X-Cinnamon", "XFCE"}


@pytest.fixture(params=CATALOG.entries, ids=lambda entry: entry.id)
def entry(request: pytest.FixtureRequest) -> Entry:
    found = request.param
    assert isinstance(found, Entry)
    return found


def test_the_neutral_tools_come_first(entry: Entry) -> None:
    tied = [bool(tool.desktops) for tool in entry.alternatives]
    assert tied == sorted(tied)


def test_desktop_names_are_known(entry: Entry) -> None:
    assert {name for tool in entry.alternatives for name in tool.desktops} <= DESKTOPS


def test_the_categories_have_one_colour() -> None:
    assert all(category.icon.endswith("-symbolic") for category in CATALOG.categories)


def test_every_entry_has_its_own_drawing() -> None:
    """Without one, the window shows entry.svg: correct, but the same for everything."""
    drawings = {file.stem: file.read_text(encoding="utf-8") for file in DRAWINGS.glob("*.svg")}
    entries = {entry.id for entry in CATALOG.entries}
    assert entries - set(drawings) == set(), "no drawing (CONTRIBUTING.md, Add or replace a tool)"
    assert set(drawings) - entries == set(), "a drawing without an entry"
    # No entry may look like another one.
    assert len(set(drawings.values())) == len(drawings)


@pytest.mark.parametrize("file", sorted(DRAWINGS.parent.rglob("*.svg")), ids=lambda file: file.stem)
def test_the_drawings_say_their_licence_and_stand_alone(file: Path) -> None:
    text = file.read_text(encoding="utf-8")
    assert text.startswith("<!-- SPDX-License-Identifier: GPL-2.0-or-later -->\n")
    # Nothing comes from another file nor from the network, and nothing depends on an installed font.
    addresses = re.findall(r"\b\w+:/+[^\"\s]*", text)
    assert set(addresses) == {"http://www.w3.org/2000/svg"}
    assert not re.search(r"<(text|image|script|style|foreignObject)\b", text)


# What each entry opens on each desktop when everything is installed and NetworkManager runs. None: the
# desktop has no such setting, the entry is not shown. "*": the same everywhere.
OPENS: dict[str, dict[str, str | None]] = {
    "install-software": {"*": "emporium"},
    "updates": {"*": "emporium --mode update"},
    "software-sources": {"*": "emporium --mode sources"},
    "network-connections": {
        "*": "nm-connection-editor",
        "KDE": "systemsettings kcm_networkmanagement",
        "GNOME": "gnome-control-center network",
        "X-Cinnamon": "cinnamon-settings network",
    },
    "firewall": {"*": "manafirewall"},
    "backup-firewall": {"*": "drakinvictus"},
    "proxy": {
        "*": "drakproxy",
        "KDE": "systemsettings kcm_proxy",
        "GNOME": "gnome-control-center network",
    },
    "network-folders": {
        "KDE": "dolphin remote:/",
        "GNOME": "nautilus network:///",
        "XFCE": "thunar network:///",
        "MATE": "caja network:///",
        "LXQt": "pcmanfm-qt network:///",
        "X-Cinnamon": "nemo network:///",
    },
    "display": {
        "KDE": "systemsettings kcm_kscreen",
        "GNOME": "gnome-control-center display",
        "XFCE": "xfce4-display-settings",
        "MATE": "mate-display-properties",
        "LXQt": "lxqt-config-monitor",
        "X-Cinnamon": "cinnamon-settings display",
    },
    "night-light": {
        "*": None,
        "KDE": "systemsettings kcm_nightlight",
        "GNOME": "gnome-control-center display night-light",
        "X-Cinnamon": "cinnamon-settings nightlight",
    },
    "keyboard": {
        "KDE": "systemsettings kcm_keyboard",
        "GNOME": "gnome-control-center keyboard",
        "XFCE": "xfce4-keyboard-settings",
        "MATE": "mate-keyboard-properties",
        "LXQt": "lxqt-config-input",
        "X-Cinnamon": "cinnamon-settings keyboard",
    },
    "mouse": {
        "KDE": "systemsettings kcm_mouse",
        "GNOME": "gnome-control-center mouse",
        "XFCE": "xfce4-mouse-settings",
        "MATE": "mate-mouse-properties",
        "LXQt": "lxqt-config-input",
        "X-Cinnamon": "cinnamon-settings mouse",
    },
    "desktop-effects": {
        "KDE": "systemsettings kcm_kwin_effects",
        "GNOME": None,
        "XFCE": "xfwm4-tweaks-settings",
        "MATE": "mate-window-properties",
        "LXQt": None,
        "X-Cinnamon": "cinnamon-settings effects",
    },
    "date-time": {
        "*": "drakclock",
        "KDE": "systemsettings kcm_clock",
        "GNOME": "gnome-control-center system datetime",
        "X-Cinnamon": "cinnamon-settings calendar",
    },
    "services": {"*": "drakxservices"},
    "startup": {"*": "drakboot"},
    "users": {
        "*": "drakuser",
        "KDE": "systemsettings kcm_users",
        "GNOME": "gnome-control-center system users",
    },
    "language": {
        "*": "draklocale",
        "KDE": "systemsettings kcm_regionandlang",
        "GNOME": "gnome-control-center system region",
    },
    "fonts": {"*": "gnome-font-viewer", "KDE": "systemsettings kcm_fontinst"},
    "login-screen": {"*": None, "KDE": "systemsettings kcm_sddm"},
    "hardware": {"*": "drakhardware"},
    "disks": {"*": "gparted", "KDE": "partitionmanager", "GNOME": "gnome-disks"},
    "printers": {
        "*": "system-config-printer",
        "KDE": "systemsettings kcm_printer_manager",
        "GNOME": "gnome-control-center printers",
    },
    "scanner": {"*": "simple-scan", "KDE": "skanpage"},
    "power": {
        "KDE": "systemsettings kcm_powerdevilprofilesconfig",
        "GNOME": "gnome-control-center power",
        "XFCE": "xfce4-power-manager-settings",
        "MATE": "mate-power-preferences",
        "LXQt": "lxqt-config-powermanagement",
        "X-Cinnamon": "cinnamon-settings power",
    },
    "system-backups": {"*": "timeshift-launcher"},
    "free-space": {"*": "baobab", "KDE": "filelight", "MATE": "mate-disk-usage-analyzer"},
    "logs": {"*": "gnome-logs", "KDE": "ksystemlog"},
}


def test_the_table_has_every_entry() -> None:
    assert len(CATALOG.entries) == 28
    assert list(OPENS) == [entry.id for entry in CATALOG.entries]
    assert all("*" in row or set(row) == DESKTOPS for row in OPENS.values())


@pytest.mark.parametrize("desktop", sorted(DESKTOPS))
def test_what_each_entry_opens(
    install: Callable[..., Path], add_file: Callable[[str], Path], settings: Path, entry: Entry, desktop: str
) -> None:
    row = OPENS[entry.id]
    expected = row[desktop] if desktop in row else row["*"]
    center = ControlCenter(CATALOG, NullTranslations(), [desktop], settings)
    shown = {item.id: item for item in center.search("")}
    assert (entry.id in shown) is (expected is not None)
    if expected is None:
        return
    # Nothing is installed: the entry stays, and says what to install.
    package = suggest(entry, [desktop]).package
    assert package
    assert shown[entry.id].notice == f"Not installed (Mageia package: {package})"
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        install(tool.command[0])
        for path in tool.needs:
            add_file(path)
    chosen = choose(entry, [desktop])
    assert chosen
    assert " ".join(chosen.command) == expected


def test_gnome_classic_is_gnome(
    install: Callable[..., Path], add_file: Callable[[str], Path], settings: Path
) -> None:
    """Its session gives two names, "GNOME-Classic:GNOME": the same entries and the same tools."""
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        install(tool.command[0])
        for path in tool.needs:
            add_file(path)
    classic = current_desktops({"XDG_CURRENT_DESKTOP": "GNOME-Classic:GNOME"})
    shown, expected = (
        [item.id for item in ControlCenter(CATALOG, NullTranslations(), desktops, settings).search("")]
        for desktops in (classic, ("GNOME",))
    )
    assert shown == expected
    assert [choose(entry, classic) for entry in CATALOG.entries] == [
        choose(entry, ["GNOME"]) for entry in CATALOG.entries
    ]


@pytest.mark.parametrize("desktops", [[], *([name] for name in sorted(DESKTOPS))], ids=str)
def test_no_category_is_empty(settings: Path, desktops: list[str]) -> None:
    center = ControlCenter(CATALOG, NullTranslations(), desktops, settings)
    assert all(center.entries(category.id) for category in center.categories())
    # Without a known desktop, the category of its settings goes away.
    assert len(center.categories()) == len(CATALOG.categories) - (not desktops)
    assert len(CATALOG.categories) <= 7


FIREWALLD = "/sys/fs/cgroup/system.slice/firewalld.service"
SOFTWARE = ["Emporium", "rpmdrake"]
SOURCES = ["Emporium", "drakrpm-editmedia"]
FIREWALLS = ["ManaFirewall", "firewall-config"]
PLASMA, GNOME, CINNAMON = "Plasma System Settings", "GNOME Settings", "Cinnamon Settings"
# The entries that have a choice on each desktop when everything is installed and neither
# NetworkManager nor firewalld runs: the tools offered, the default one first. "*": the same on the
# desktops that are not named. Every other entry has one tool.
CHOICES: dict[str, dict[str, list[str]]] = {
    "install-software": {"*": SOFTWARE},
    "updates": {"*": ["Emporium", "Mageia Update"]},
    "software-sources": {"*": SOURCES},
    # On GNOME, the page of the proxy is the one of the network: empty without NetworkManager.
    "proxy": {"KDE": [PLASMA, "drakproxy"]},
    "date-time": {
        "KDE": [PLASMA, "drakclock"],
        "GNOME": [GNOME, "drakclock"],
        "X-Cinnamon": [CINNAMON, "drakclock"],
    },
    "services": {"*": ["drakxservices", "SystemdGenie"]},
    "users": {"KDE": [PLASMA, "drakuser"], "GNOME": [GNOME, "drakuser"]},
    "language": {"KDE": [PLASMA, "draklocale"], "GNOME": [GNOME, "draklocale"]},
    "fonts": {"KDE": [PLASMA, "GNOME Fonts"]},
    "disks": {
        "*": ["GParted", "KDE Partition Manager", "GNOME Disks"],
        "KDE": ["KDE Partition Manager", "GParted", "GNOME Disks"],
        "GNOME": ["GNOME Disks", "GParted", "KDE Partition Manager"],
    },
    "printers": {"KDE": [PLASMA, "system-config-printer"], "GNOME": [GNOME, "system-config-printer"]},
    "scanner": {"*": ["Simple Scan", "Skanpage"], "KDE": ["Skanpage", "Simple Scan"]},
    "free-space": {
        "*": ["Disk Usage Analyzer", "BleachBit", "Filelight"],
        "KDE": ["Filelight", "Disk Usage Analyzer", "BleachBit"],
        "MATE": ["MATE Disk Usage Analyzer", "Disk Usage Analyzer", "BleachBit", "Filelight"],
    },
    "logs": {"*": ["GNOME Logs", "KSystemLog"], "KDE": ["KSystemLog", "GNOME Logs"]},
}
# What changes while both services run. drakfirewall and draknetcenter are never offered then, and
# on GNOME the proxy keeps the page of the network alone.
WITH_SERVICES: dict[str, dict[str, list[str]]] = {
    "network-connections": {
        "KDE": [PLASMA, "nm-connection-editor"],
        "GNOME": [GNOME, "nm-connection-editor"],
        "X-Cinnamon": [CINNAMON, "nm-connection-editor"],
    },
    "firewall": {"*": FIREWALLS},
}


@pytest.mark.parametrize("services", [False, True], ids=["without services", "with services"])
@pytest.mark.parametrize("desktop", sorted(DESKTOPS))
def test_which_tools_are_offered(
    install: Callable[..., Path], add_file: Callable[[str], Path], desktop: str, services: bool
) -> None:
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        install(tool.command[0])
        for path in tool.needs:
            if services or not path.startswith("/sys/"):
                add_file(path)
    table = CHOICES | WITH_SERVICES if services else CHOICES
    expected = {
        name: row[desktop] if desktop in row else row["*"]
        for name, row in table.items()
        if desktop in row or "*" in row
    }
    shown = [entry for entry in CATALOG.entries if choose(entry, [desktop])]
    found = {entry.id: [tool.tool for tool in offered(entry, [desktop])] for entry in shown}
    assert {name: tools for name, tools in found.items() if len(tools) > 1} == expected
    # Without a choice of the user, nothing changes: the default tool is the first one offered.
    assert all(offered(entry, [desktop])[0] == choose(entry, [desktop]) for entry in shown)
    # A tool is on one line only.
    assert all(len(set(tools)) == len(tools) for tools in found.values())


def test_only_these_tools_are_offered_on_every_desktop() -> None:
    everywhere = {tool.tool for entry in CATALOG.entries for tool in entry.alternatives if tool.elsewhere}
    assert everywhere == {"KDE Partition Manager", "GNOME Disks", "Skanpage", "Filelight", "KSystemLog"}


def commands(desktop: str, *entries: str) -> list[tuple[str, ...] | None]:
    """The command that each entry runs on a desktop, or None when no tool of the entry is installed."""
    found = {entry.id: choose(entry, [desktop]) for entry in CATALOG.entries}
    return [tool.command if (tool := found[name]) else None for name in entries]


NETWORK_MANAGER = "/sys/fs/cgroup/system.slice/NetworkManager.service"
NETWORK_PAGE = "/usr/lib*/qt6/plugins/plasma/kcms/systemsettings_qwidgets/kcm_networkmanagement.so"


@pytest.mark.parametrize(
    ("desktop", "own_tool", "package"),
    [
        ("KDE", ("systemsettings", "kcm_networkmanagement"), "plasma-applet-nm"),
        ("GNOME", ("gnome-control-center", "network"), "gnome-control-center"),
        ("XFCE", ("nm-connection-editor",), "networkmanager-applet"),
    ],
)
def test_the_network_without_network_manager(
    install: Callable[..., Path],
    add_file: Callable[[str], Path],
    desktop: str,
    own_tool: tuple[str, ...],
    package: str,
) -> None:
    """The pages of the desktops and nm-connection-editor are empty when NetworkManager does not run."""
    entry = next(entry for entry in CATALOG.entries if entry.id == "network-connections")
    assert suggest(entry, [desktop]).package == "drakx-net"
    for name in ("draknetcenter", "nm-connection-editor", "systemsettings", "gnome-control-center"):
        install(name)
    add_file(NETWORK_PAGE)
    assert commands(desktop, "network-connections") == [("draknetcenter",)]
    add_file(NETWORK_MANAGER)
    assert commands(desktop, "network-connections") == [own_tool]
    assert suggest(entry, [desktop]).package == package


def test_a_page_of_plasma_whose_module_is_missing(
    install: Callable[..., Path], add_file: Callable[[str], Path]
) -> None:
    """System Settings would open on its first page."""
    install("systemsettings")
    install("draknetcenter")
    add_file(NETWORK_MANAGER)
    assert commands("KDE", "network-connections", "date-time") == [("draknetcenter",), None]
    packages = [suggest(entry, ["KDE"]).package for entry in CATALOG.entries]
    assert "systemsettings" not in packages
    assert {"plasma-applet-nm", "plasma-desktop"} <= set(packages)


def test_the_clock_of_plasma_needs_its_map(
    install: Callable[..., Path], add_file: Callable[[str], Path]
) -> None:
    """Without QtLocation, the page of the time zone is empty: the clock of Mageia opens."""
    page, qt_location = next(
        tool.needs
        for entry in CATALOG.entries
        for tool in entry.alternatives
        if entry.id == "date-time" and tool.desktops == ("KDE",)
    )
    assert page.endswith("/kcm_clock.so")
    install("systemsettings")
    add_file(page)
    entry = next(entry for entry in CATALOG.entries if entry.id == "date-time")
    assert commands("KDE", "date-time") == [None]
    # What is missing on a Mageia with Plasma.
    assert suggest(entry, ["KDE"]).package == "qtlocation6"
    install("drakclock")
    assert commands("KDE", "date-time") == [("drakclock",)]
    add_file(qt_location)
    assert commands("KDE", "date-time") == [("systemsettings", "kcm_clock")]


def test_every_page_of_plasma_names_its_module() -> None:
    pages = [
        (tool.command[1], Path(tool.needs[0]).stem)
        for entry in CATALOG.entries
        for tool in entry.alternatives
        if tool.command[0] == "systemsettings"
    ]
    assert pages
    assert all(page == module for page, module in pages)


@pytest.mark.parametrize("desktop", ["KDE", "GNOME", "XFCE"])
def test_emporium_or_the_tools_of_mageia_for_the_software(install: Callable[..., Path], desktop: str) -> None:
    entries = ("install-software", "updates", "software-sources")
    assert commands(desktop, *entries) == [None] * 3
    without = ["drakrpm", "drakrpm-update", "drakrpm-editmedia"]
    for command in without:
        install(command)
    assert commands(desktop, *entries) == [(command,) for command in without]
    install("emporium")
    assert commands(desktop, *entries) == [
        ("emporium",),
        ("emporium", "--mode", "update"),
        ("emporium", "--mode", "sources"),
    ]


@pytest.mark.parametrize(
    ("desktop", "own_tool"),
    [("KDE", "partitionmanager"), ("GNOME", "gnome-disks"), ("XFCE", "gparted")],
)
def test_the_disks_open_the_tool_of_the_desktop(
    install: Callable[..., Path], desktop: str, own_tool: str
) -> None:
    assert commands(desktop, "disks") == [None]
    # The neutral tool goes before the one of another desktop, and after the one of this desktop.
    install("gparted")
    assert commands(desktop, "disks") == [("gparted",)]
    install("partitionmanager")
    install("gnome-disks")
    assert commands(desktop, "disks") == [(own_tool,)]


@pytest.mark.parametrize(
    ("desktop", "disks"),
    [("KDE", "partitionmanager"), ("GNOME", "gnome-disk-utility"), ("XFCE", "gparted")],
)
def test_names_the_package_of_a_missing_tool(desktop: str, disks: str) -> None:
    packages = {entry.id: suggest(entry, [desktop]).package for entry in CATALOG.entries}
    assert packages["disks"] == disks
    # Emporium has no Mageia package: the entry names the tool that has one.
    software = ("install-software", "updates", "software-sources")
    assert [packages[name] for name in software] == ["rpmdrake"] * 3


def test_only_these_tools_go_through_emporium() -> None:
    """Emporium prefers Flatpak: a tool that is on Flathub must not be here (ADR 0009, "Missing tool")."""
    names = {tool.package: tool.appstream for entry in CATALOG.entries for tool in entry.alternatives}
    # As written in the AppStream data of Mageia 10 (core), read on 2026-12-25.
    assert {package: name for package, name in names.items() if name} == {
        "timeshift": "com.linuxmint.timeshift",
        "gparted": "gparted.desktop",
        "partitionmanager": "org.kde.partitionmanager.desktop",
        "system-config-printer": "system-config-printer.desktop",
        "gnome-disk-utility": "org.gnome.DiskUtility.desktop",
    }


def test_emporium_then_dnfdragora_install_a_missing_tool(install: Callable[..., Path]) -> None:
    def installers(entry_id: str) -> tuple[str, ...] | None:
        entry = next(entry for entry in CATALOG.entries if entry.id == entry_id)
        tool = installation(CATALOG.installers, suggest(entry, ["KDE"]))
        return tool.command if tool else None

    assert installers("disks") is None
    install("dnfdragora")
    assert installers("disks") == ("dnfdragora", "--install", "partitionmanager")
    install("emporium")
    # One colon, no "//": the name would become a host name, in small letters.
    page = "appstream:org.kde.partitionmanager.desktop"
    assert installers("disks") == ("emporium", "--application", page)
    # Filelight is on Flathub: Emporium could install that version, which adds no command.
    assert installers("free-space") == ("dnfdragora", "--install", "filelight")


@pytest.mark.parametrize(
    ("language", "query", "expected"),
    [
        # The description of the firewall holds this word too, and the firewall is before in the catalog.
        ("en", "services", ["services", "firewall"]),
        ("fr", "services", ["services", "firewall"]),
        ("en", "software", ["install-software", "software-sources"]),
        ("en", "update", ["updates"]),
        ("fr", "mettre à jour", ["updates"]),
        ("fr", "logiciels", ["install-software", "software-sources"]),
        ("en", "disks delete", ["disks"]),
    ],
)
def test_a_name_comes_before_a_description(
    locale_dir: Path, settings: Path, language: str, query: str, expected: list[str]
) -> None:
    center = ControlCenter(CATALOG, load_translations(locale_dir, [language]), (), settings)
    # The first ones: a new entry may have the word too. tests/core/test_search.py has the whole rule.
    assert [item.id for item in center.search(query)][: len(expected)] == expected


@pytest.mark.parametrize(
    ("language", "query", "expected"),
    [
        ("en", "wifi", "network-connections"),
        ("fr", "wifi", "network-connections"),
        ("en", "clean", "free-space"),
        ("fr", "nettoyer", "free-space"),
        ("fr", "clé usb", "disks"),
        ("fr", "imprimante", "printers"),
        ("fr", "imprimer", "printers"),
        ("fr", "impression", "printers"),
        ("fr", "ram", "hardware"),
        ("fr", "flatpak", "install-software"),
        ("fr", "dnf", "install-software"),
        # A small word, which still counts when it is alone.
        ("fr", "ordinateur", "startup"),
        ("en", "print", "printers"),
        ("fr", "écran", "display"),
        ("fr", "mode nuit", "night-light"),
        ("fr", "lumière bleue", "night-light"),
        ("en", "redshift", "night-light"),
        ("fr", "mot de passe", "users"),
        # The tools of the current control center.
        *((language, "diskdrake", "disks") for language in ("en", "fr")),
        *((language, "drakfont", "fonts") for language in ("en", "fr")),
        *((language, "drakxservices", "services") for language in ("en", "fr")),
        # The page of the printers says to switch this service on.
        *((language, "cups", "services") for language in ("en", "fr")),
        # HardDrake leads to the settings of the graphics card.
        *((language, "nvidia", "hardware") for language in ("en", "fr")),
    ],
)
def test_finds_with_everyday_words(
    locale_dir: Path, settings: Path, language: str, query: str, expected: str
) -> None:
    center = ControlCenter(CATALOG, load_translations(locale_dir, [language]), ("KDE",), settings)
    assert center.search(query)[0].id == expected


@pytest.mark.parametrize(
    ("language", "query", "expected"),
    [
        ("fr", "internet marche pas", "network-connections"),
        ("fr", "ajouter un utilisateur", "users"),
        ("fr", "changer mon mot de passe", "users"),
        ("fr", "plus de place sur le disque", "free-space"),
        ("fr", "installer un logiciel", "install-software"),
        ("fr", "mettre à jour", "updates"),
        ("fr", "mettre à jour le système", "updates"),
        ("fr", "mise à jour du système", "updates"),
        # "mettre" and "ordinateur" are small words.
        ("fr", "mettre en veille", "power"),
        ("fr", "nettoyer mon ordinateur", "free-space"),
        ("fr", "nettoyer mon pc", "free-space"),
        ("fr", "télécharger un jeu", "install-software"),
        ("fr", "l'heure", "date-time"),
        ("fr", "l’heure", "date-time"),
        ("fr", "changer la langue", "language"),
        ("fr", "connecter une imprimante", "printers"),
        ("fr", "formater une clé usb", "disks"),
        ("fr", "l'écran", "display"),
        ("fr", "noyau", "startup"),
        ("fr", "gros fichiers", "free-space"),
        ("en", "internet not working", "network-connections"),
        ("en", "no space left", "free-space"),
        ("en", "update the system", "updates"),
        # Not "Login screen", whose name only starts like it.
        ("en", "log", "logs"),
        ("en", "add a user", "users"),
        # Verbs, the other number, usual spellings.
        ("fr", "sauvegarder", "system-backups"),
        ("fr", "journal", "logs"),
        ("fr", "logs", "logs"),
        ("fr", "parefeu", "firewall"),
        ("fr", "mises à jour", "updates"),
        ("fr", "depots", "software-sources"),
        ("fr", "mise en veille", "power"),
        ("fr", "partager", "network-folders"),
        ("fr", "français", "language"),
        ("fr", "clavier français", "keyboard"),
        ("fr", "administrateur", "users"),
        ("fr", "dual boot", "startup"),
        ("fr", "double écran", "display"),
        ("fr", "mémoire", "hardware"),
        ("fr", "clic droit", "mouse"),
        ("en", "drivers", "hardware"),
        ("en", "updates", "updates"),
        ("en", "upgrade", "updates"),
        # The plural of a keyword: longer than the word of the entry, so it is a keyword too.
        ("fr", "programmes", "install-software"),
        ("fr", "miroirs", "software-sources"),
        ("fr", "moniteurs", "display"),
        ("fr", "ouvrir des ports", "firewall"),
        ("fr", "animations", "desktop-effects"),
        ("fr", "serveurs", "services"),
        ("fr", "groupes", "users"),
        ("fr", "composants", "hardware"),
        ("fr", "instantanés", "system-backups"),
        ("fr", "erreurs", "logs"),
        ("fr", "plantages", "logs"),
        ("en", "monitors", "display"),
        ("en", "ports", "firewall"),
        ("en", "animations", "desktop-effects"),
        ("en", "servers", "services"),
        ("en", "groups", "users"),
        ("en", "snapshots", "system-backups"),
        ("en", "errors", "logs"),
        ("en", "crashes", "logs"),
    ],
)
def test_finds_with_a_sentence(
    locale_dir: Path, settings: Path, language: str, query: str, expected: str
) -> None:
    center = ControlCenter(CATALOG, load_translations(locale_dir, [language]), ("KDE",), settings)
    assert center.search(query)[0].id == expected


def test_a_word_is_not_found_in_the_middle_of_another_one(locale_dir: Path, settings: Path) -> None:
    """ "ram" was found in "programme"."""
    center = ControlCenter(CATALOG, load_translations(locale_dir, ["fr"]), ("KDE",), settings)
    assert "install-software" not in [item.id for item in center.search("ram")]


@pytest.mark.parametrize("language", ["en", "fr"])
def test_the_keywords_are_a_clean_list(locale_dir: Path, language: str) -> None:
    translate = load_translations(locale_dir, [language]).gettext
    for entry in CATALOG.entries:
        words = translate(entry.keywords).split(";")
        assert all(word and word == word.strip() for word in words), entry.id
        assert len({simplify(word) for word in words}) == len(words), entry.id


def test_every_text_is_translated(locale_dir: Path) -> None:
    class Missing(NullTranslations):
        """Asked only for a text that the French file does not have: left out of po/arcana.pot."""

        def gettext(self, message: str) -> str:
            missing.append(message)
            return message

    missing: list[str] = []
    translations = load_translations(locale_dir, ["fr"])
    translations.add_fallback(Missing())
    texts = [category.name for category in CATALOG.categories]
    texts += [text for entry in CATALOG.entries for text in (entry.name, entry.description, entry.keywords)]
    texts += [text for entry in CATALOG.entries for text in (entry.about_change, entry.advice)]
    texts += [installer.steps for installer in CATALOG.installers]
    texts += [
        text for entry in CATALOG.entries for tool in entry.alternatives for text in (tool.tool, tool.note)
    ]
    for text in filter(None, texts):
        translations.gettext(text)
    assert missing == []


def test_the_translated_name_of_a_tool_still_tells_its_desktop(locale_dir: Path) -> None:
    translate = load_translations(locale_dir, ["fr"]).gettext
    names = {tool.tool for entry in CATALOG.entries for tool in entry.alternatives}
    translated = {name: translate(name) for name in names if translate(name) != name}
    # The name of its own window, on the desktop that most users of Mageia have.
    assert translated["Plasma System Settings"] == "Configuration du système (Plasma)"
    # "GNOME Disks" and "Xfce Display Settings" start with their desktop.
    desktops = {"Cinnamon", "GNOME", "KDE", "LXQt", "MATE", "Plasma", "Xfce"}
    first = {name: name.split()[0] for name in translated}
    assert [
        name for name in translated if first[name] in desktops and first[name] not in translated[name]
    ] == []
    # Two tools of one menu never have the same name.
    assert len({translate(name) for name in names}) == len(names)


def test_the_tools_of_mageia_that_run_as_root_are_declared() -> None:
    """Their scripts call pkexec for an ordinary user, except the one of draklocale (docs/INVENTORY.md)."""
    tools = {tool for entry in CATALOG.entries for tool in entry.alternatives}
    declared = {tool.command[0] for tool in tools if tool.root_window}
    of_mageia = {tool.command[0] for tool in tools if tool.command[0].startswith("drak")}
    assert declared == of_mageia - {"draklocale"}


def test_which_tools_ask_for_a_password() -> None:
    """Read in the rules of polkit of their packages (docs/INVENTORY.md, "Passwords")."""
    tools = {tool for entry in CATALOG.entries for tool in entry.alternatives}
    asking = {tool.command[0] for tool in tools if tool.asks_password}
    assert asking == {
        *("drakrpm", "drakrpm-update", "drakrpm-editmedia", "drakfirewall", "drakinvictus", "drakproxy"),
        *("drakxservices", "drakboot", "drakuser", "drakhardware"),
        *("manafirewall", "firewall-config"),
        *("gparted", "partitionmanager", "timeshift-launcher"),
    }
    # A window of root is not enough to tell: polkit lets an active user open these two.
    assert {tool.command[0] for tool in tools if tool.root_window} - asking == {"drakclock", "draknetcenter"}


def test_which_tools_end_with_an_error_when_the_user_says_no() -> None:
    """Seen in containers, with rpmdrake 6.36 and system-config-printer 1.5.18."""
    tools = [tool for entry in CATALOG.entries for tool in entry.alternatives]
    assert {tool.command[0]: tool.cancel_status for tool in tools if tool.cancel_status} == {
        "drakrpm-update": 255,
        "system-config-printer": 1,
    }


def test_what_to_know_before_another_tool_is_chosen() -> None:
    assert {entry.id: entry.change_is_risky for entry in CATALOG.entries if entry.about_change} == {
        **{"date-time": False, "services": True, "disks": False, "free-space": True, "logs": False},
    }
    # Said where there is a choice only.
    assert all(len(entry.alternatives) > 1 for entry in CATALOG.entries if entry.about_change)
    notes = {tool.tool: tool.note for entry in CATALOG.entries for tool in entry.alternatives if tool.note}
    assert set(notes) == {"SystemdGenie", "BleachBit", "draklocale"}


def test_only_the_printers_come_with_an_advice(locale_dir: Path) -> None:
    (printers,) = [entry for entry in CATALOG.entries if entry.advice]
    assert (printers.id, printers.advice_without) == ("printers", "/run/cups/cups.sock")
    # It sends the user to another entry, by its name.
    (services,) = [entry.name for entry in CATALOG.entries if entry.id == "services"]
    for language in ("en", "fr"):
        translate = load_translations(locale_dir, [language]).gettext
        assert translate(services) in translate(printers.advice)


def test_an_old_choice_for_a_removed_entry_is_harmless(install: Callable[..., Path], settings: Path) -> None:
    """ "Old kernels" left the catalog in 0.10.0. The file of the user may still name it."""
    settings.parent.mkdir(parents=True)
    written = '{"tools": {"old-kernels": "gio", "disks": "gparted"}, "view": "list"}'
    settings.write_text(written, encoding="utf-8")
    install("gparted")
    install("partitionmanager")
    center = ControlCenter(CATALOG, NullTranslations(), ["KDE"], settings)
    assert len(center.search("")) == len(CATALOG.entries)
    assert center.open("disks").message.startswith("Opening GParted...")
    assert center.view() == "list"
    assert settings.read_text(encoding="utf-8") == written
