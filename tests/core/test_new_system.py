# SPDX-License-Identifier: GPL-2.0-or-later
"""What a new Mageia has once Arcana is installed: packaging/arcana.spec and the catalog agree (ADR 0012)."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import load_catalog
from arcana.core.selection import by_preference, choose, is_shown

CATALOG = load_catalog()
SPEC = Path(__file__).resolve().parents[2] / "packaging" / "arcana.spec"
# The package that says that a desktop is there, and its name in XDG_CURRENT_DESKTOP.
SESSIONS = {
    "plasma-workspace": "KDE",
    "gnome-shell": "GNOME",
    "xfce4-session": "XFCE",
    "mate-session-manager": "MATE",
    "lxqt-session": "LXQt",
    "cinnamon-session": "X-Cinnamon",
}
DESKTOPS = sorted(SESSIONS.values())
# Recommended for Arcana itself, not opened by an entry.
FOR_ARCANA = {"dnfdragora-qt", "breeze-common"}

# The packages of the catalog that a new Mageia 10 has, whatever its desktop.
OF_MAGEIA = {
    "drakx-net",
    "drakx-net-text",
    "drakxtools",
    "drakxtools-curses",
    "harddrake-ui",
    "rpmdrake",
    "userdrake",
}
# What each desktop adds: read on 2026-12-30 in the list of "dnf install --assumeno task-<desktop>", in a
# container with the official repositories. MATE brings gnome-control-center, which opens nothing there.
OF_THE_DESKTOP = {
    "KDE": {
        *("dolphin", "kio-extras", "kscreen", "kwin-common", "plasma-desktop", "plasma-workspace"),
        *("powerdevil", "sddm-kcm", "system-config-printer"),
    },
    "GNOME": {
        *("baobab", "gnome-control-center", "gnome-disk-utility", "gnome-font-viewer", "nautilus"),
        *("networkmanager-applet", "simple-scan", "system-config-printer"),
    },
    "XFCE": {"system-config-printer", "thunar", "xfce4-power-manager", "xfce4-settings", "xfwm4"},
    "MATE": {
        *("caja", "gnome-control-center", "mate-control-center", "mate-disk-usage-analyzer"),
        *("mate-power-manager", "networkmanager-applet", "system-config-printer"),
    },
    "LXQt": {"lxqt-config", "lxqt-powermanagement", "pcmanfm-qt", "system-config-printer"},
    "X-Cinnamon": {"cinnamon", "nemo", "networkmanager-applet", "system-config-printer"},
}
# What each entry opens there with the RPM of Arcana, where it is not the first tool of the catalog for this
# desktop: NetworkManager and firewalld do not run, and nobody has Emporium. None: nothing to open.
OPENS: dict[str, dict[str, str | None]] = {
    "install-software": {"*": "drakrpm"},
    "updates": {"*": "drakrpm-update"},
    "software-sources": {"*": "drakrpm-editmedia"},
    "network-connections": {"*": "draknetcenter"},
    "firewall": {"*": "drakfirewall"},
    # The page of GNOME needs NetworkManager.
    "proxy": {"GNOME": "drakproxy"},
    # Not brought by the RPM: not everybody has a scanner.
    "scanner": {"*": None, "GNOME": "simple-scan"},
}


def recommended(spec: str, desktop: str | None = None) -> set[str]:
    """The packages that the spec file recommends: for one desktop, or for all of them without a name."""
    found = set()
    for line in re.findall(r"^Recommends:\s+(.+)$", spec, re.MULTILINE):
        package, _, condition = line.strip("()").partition(" if ")
        sessions = [SESSIONS[name] for name in re.findall(r"[a-z0-9-]+", condition) if name != "or"]
        if desktop in sessions or (desktop is None and not sessions):
            found.add(package)
    return found


def unexpected(spec: str) -> list[tuple[str, str]]:
    """Each recommended package that is not the first choice of an entry, and its desktop."""
    return sorted(
        (desktop, package)
        for desktop in DESKTOPS
        for package in (recommended(spec) | recommended(spec, desktop)) - FOR_ARCANA
        if not any(
            package in (tool.package, tool.command[0])
            for tool in (by_preference(entry, [desktop])[0] for entry in CATALOG.entries)
        )
    )


def test_every_recommended_package_is_a_first_choice() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    assert unexpected(spec) == []
    # The test sees a package that has nothing to do there, or not on this desktop.
    more = "Recommends:     (gparted if plasma-workspace)\nRecommends:     (baobab if mate-session-manager)\n"
    assert unexpected(spec + more) == [("KDE", "gparted"), ("MATE", "baobab")]
    assert unexpected(spec + "Recommends:     bleachbit\n") == [(name, "bleachbit") for name in DESKTOPS]


def test_nothing_is_required_for_a_tool() -> None:
    """Arcana works without any of its tools, without Emporium first of all (VertOurs, 2026-12-30)."""
    spec = SPEC.read_text(encoding="utf-8")
    required = {line.split()[0] for line in re.findall(r"^Requires:\s+(.+)$", spec, re.MULTILINE)}
    tools = {tool for entry in CATALOG.entries for tool in entry.alternatives}
    assert required & {name for tool in tools for name in (tool.package, tool.command[0])} == set()
    assert not required & {"dnfdragora", "dnfdragora-qt", "emporium"}


@pytest.mark.parametrize("emporium", [False, True], ids=["without Emporium", "with Emporium"])
@pytest.mark.parametrize("desktop", DESKTOPS)
def test_what_a_new_system_opens(
    install: Callable[..., Path], add_file: Callable[[str], Path], desktop: str, emporium: bool
) -> None:
    spec = SPEC.read_text(encoding="utf-8")
    there = OF_MAGEIA | OF_THE_DESKTOP[desktop] | recommended(spec) | recommended(spec, desktop)
    entries = [entry for entry in CATALOG.entries if is_shown(entry, [desktop])]
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        if tool.package in there or (emporium and tool.command[0] == "emporium"):
            install(tool.command[0])
            for path in tool.needs:
                if not path.startswith("/sys/"):
                    add_file(path)
    expected: dict[str, str | None] = {
        entry.id: by_preference(entry, [desktop])[0].command[0] for entry in entries
    }
    for name, row in OPENS.items():
        if desktop in row or "*" in row:
            expected[name] = row[desktop] if desktop in row else row["*"]
    if emporium:
        expected |= dict.fromkeys(("install-software", "updates", "software-sources"), "emporium")
    chosen = {entry.id: choose(entry, [desktop]) for entry in entries}
    assert {name: tool.command[0] if tool else None for name, tool in chosen.items()} == expected
