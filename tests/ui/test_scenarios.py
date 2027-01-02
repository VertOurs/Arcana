# SPDX-License-Identifier: GPL-2.0-or-later
"""The scenarios of the acceptance test, in a KWin without a screen, with a fake host and fake tools.

The windows, KWin, Arcana, System Settings and BleachBit are real. The password window, the tools
that need a real system, and the host that has the keyboard are fake (fake_tools.py): this proves
that the scenarios see and say the right things, not that the real tools behave.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from arcana.core.catalog import load_catalog
from arcana.core.selection import by_preference
from arcana.ui.application import APPLICATION_ID, MAIN_QML

if TYPE_CHECKING:
    from tests.ui.conftest import Desktop

SCENARIOS = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "scenarios.py"
FRESH = SCENARIOS.with_name("fresh.py")
FAKES = Path(__file__).with_name("fake_tools.py")
CATALOG = load_catalog()
# The tool of each entry on Plasma. BleachBit is real (fake_tools.py says what else is).
TOOLS = {by_preference(entry, ["KDE"])[0].command[0] for entry in CATALOG.entries}
COMMANDS = (
    *("systemd-run", "systemctl", "kstart", "rpm", "sudo", "pkaction", "journalctl", "urpmq", "gurpmi"),
    *(
        "drakrpm",
        "drakrpm-update",
        "drakrpm-editmedia",
        "draknetcenter",
        "drakfirewall",
        "drakproxy",
        "dnfdragora",
    ),
    # The other tool for the date: with it, the entry has a choice.
    "drakclock",
    *TOOLS,
)
Play = Callable[..., list[str]]


@pytest.fixture
def play(desktop: Desktop, locale_dir: Path, tmp_path: Path, picture_name: re.Pattern[str]) -> Iterator[Play]:
    """Play a scenario, answer it as vm-acceptance.sh does, and return what it said."""
    folder = tmp_path / "fakes"
    commands = folder / "bin"
    commands.mkdir(parents=True)
    for name in COMMANDS:
        command = commands / name
        command.write_text(f'#!/bin/sh\nexec {sys.executable} {FAKES} {name} "$@"\n')
        command.chmod(0o755)
    # Every file that a tool needs is there. No service runs.
    desktop.root.joinpath("usr").unlink()
    for path in {path for entry in CATALOG.entries for tool in entry.alternatives for path in tool.needs}:
        if not path.startswith("/sys/"):
            file = desktop.root / path.removeprefix("/").replace("*", "64")
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
    os.mkfifo(folder / "arcana")
    keyboard = os.open(folder / "arcana", os.O_RDWR)

    def press(verb: str, argument: str) -> None:
        if desktop.active() != APPLICATION_ID and argument != "AltF4":
            folder.joinpath("keys").write_text(argument)
            return
        for name in argument.split():
            if name == "AltF4":
                desktop.close_active()
            else:
                # The probe writes the keys that are held with a "+".
                name = name.replace("ShiftF10", "Shift+F10")
                os.write(keyboard, f"{'type:' if verb == 'TYPE' else ''}{name}\n".encode())
                # The probe reads one step at a time.
                desktop.wait_until("the key", lambda: not key_is_waiting(keyboard))

    def play(name: str, faults: str = "", program: Path = SCENARIOS, language: str = "en") -> list[str]:
        folder.joinpath("faults").write_text(faults)
        # As vm-acceptance-guest.sh does before each scenario.
        for used in ("scenario", "answers"):
            shutil.rmtree(folder / used, ignore_errors=True)
            folder.joinpath(used).mkdir()
        environment = desktop.environment | {
            "ARCANA_VM_LOCALES": str(locale_dir),
            "ARCANA_VM_PATIENCE": "40",
            "ARCANA_VM_SETTLE": "0.6",
            "FAKE_FOLDER": str(folder),
            "FAKE_LOCALES": str(locale_dir),
            "FAKE_QML": str(MAIN_QML),
            "LANGUAGE": language,
            "PATH": f"{commands}:{os.environ['PATH']}",
            "PYTHONPATH": str(MAIN_QML.parents[3]),
        }
        log = folder / "scenario" / "errors.log"
        with log.open("w") as errors:
            scenario = subprocess.Popen(
                [
                    *(sys.executable, str(program), "run", name),
                    str(folder / "scenario"),
                    str(folder / "answers"),
                ],
                env=environment,
                stdout=subprocess.PIPE,
                stderr=errors,
                text=True,
            )
        assert scenario.stdout
        said = []
        requests = 0
        for line in scenario.stdout:
            assert line.startswith("vm: "), line
            verb, _, argument = line.removeprefix("vm: ").strip().partition(": ")
            said.append(f"{verb}: {argument}")
            if verb not in ("SHOT", "PASSWORD", "KEYS", "TYPE"):
                continue
            requests += 1
            assert verb != "SHOT" or picture_name.search(argument), f"the host refuses {argument}"
            if verb == "PASSWORD":
                answer = {"type": "typed", "cancel": "cancelled"}[argument]
                folder.joinpath("password").write_text(answer)
            else:
                answer = "ok"
                if verb != "SHOT":
                    press(verb, argument)
            file = folder / "answers" / f".{requests}"
            file.write_text(answer)
            file.rename(folder / "answers" / str(requests))
        assert scenario.wait() == 0, log.read_text()
        assert log.read_text() == ""
        return said

    yield play
    os.close(keyboard)


def key_is_waiting(pipe: int) -> bool:
    """Tell whether Arcana has not read the last key yet."""
    import array
    import fcntl
    import termios

    waiting = array.array("i", [0])
    fcntl.ioctl(pipe, termios.FIONREAD, waiting)
    return waiting[0] > 0


def of(said: list[str], verb: str) -> list[str]:
    return [line.partition(": ")[2] for line in said if line.startswith(f"{verb}: ")]


def passed(said: list[str]) -> bool:
    return of(said, "RESULT")[-1].startswith("PASS")


CATEGORIES = ["software", "network", "screen", "system", "hardware", "maintenance"]


def use_colors(desktop: Desktop, scheme: str) -> None:
    """The colours that vm-acceptance-guest.sh asks Plasma for."""
    settings = desktop.folder / "home" / ".config"
    settings.mkdir(exist_ok=True)
    colors = Path("/usr/share/color-schemes", f"{scheme}.colors").read_text(encoding="utf-8")
    settings.joinpath("kdeglobals").write_text(f"{colors}\n[General]\nColorScheme={scheme}\n")


@pytest.mark.parametrize(("name", "scheme"), [("start-light", "BreezeLight"), ("start-dark", "BreezeDark")])
def test_start(play: Play, desktop: Desktop, name: str, scheme: str) -> None:
    use_colors(desktop, scheme)
    # The view that the user chose comes back at the end, in the file as it was.
    settings = desktop.folder / "home" / ".config" / "arcana" / "settings.json"
    settings.parent.mkdir()
    settings.write_text('{"view": "list", "other": 1}', encoding="utf-8")
    said = play(name)
    assert passed(said), said
    assert of(said, "SHOT") == [*CATEGORIES, "list-view", "general-menu", "tools-window", "about"]
    assert of(said, "KEYS") == ["Down Left", *["Down"] * 5]
    mode = "sombre" if scheme == "BreezeDark" else "clair"
    measured = [line.partition(" : ")[0] for line in of(said, "INFO") if line.startswith("mesuré, ")]
    parts = ("vue en icônes", "vue en liste", "fenêtre des outils")
    assert measured == [f"mesuré, {mode}, {part}" for part in parts]
    assert settings.read_text(encoding="utf-8") == '{"view": "list", "other": 1}'


def test_start_with_the_wrong_colours(play: Play, desktop: Desktop) -> None:
    """The window does not follow the desktop: the scenario sees it, not only a person."""
    use_colors(desktop, "BreezeLight")
    said = play("start-dark")
    (result,) = of(said, "RESULT")
    # In both views.
    assert result.startswith("2 échec(s) sur ")
    assert "vue en icônes : Software : le fond est #" in result
    assert "vue en liste : Software : le fond est #" in result
    # Nothing was there before, and nothing is left.
    assert not (desktop.folder / "home" / ".config" / "arcana" / "settings.json").exists()


def tools_of(said: list[str]) -> dict[str, list[str]]:
    """The lines about the tools, by entry."""
    lines = [line.split(" | ") for line in of(said, "TOOL")]
    assert all(len(line) == 9 for line in lines)
    return {line[0]: line[1:] for line in lines}


@pytest.fixture
def new_system(tmp_path: Path) -> Path:
    """What vm-acceptance-guest.sh prepares: no Emporium, and what the installation of Arcana changed."""
    folder = tmp_path / "fakes"
    before = ["avahi-daemon.service not-found inactive", "port udp 127.0.0.1:323 chronyd"]
    after = ["avahi-daemon.service enabled active", *before[1:], "port udp 0.0.0.0:5353 avahi-daemon"]
    for name, lines in (("before", before), ("after", after)):
        folder.joinpath(f"services-{name}.txt").write_text("\n".join(lines), encoding="utf-8")
    return folder


def test_fresh(play: Play, desktop: Desktop, new_system: Path) -> None:
    """A new Mageia: every entry, opened for the first time, and the installers without Emporium."""
    commands = new_system / "bin"
    for name in ("emporium", "skanpage"):
        commands.joinpath(name).unlink()
    # The page of System Settings is missing: drakproxy, whose class is not known yet.
    (page,) = desktop.root.rglob("kcm_proxy.so")
    page.unlink()
    # The catalog is wrong about two tools: one asks for a password and has no padlock, the other one has
    # a padlock and asks for nothing.
    hardware = commands.joinpath("drakhardware").read_text()
    commands.joinpath("ksystemlog").write_text(hardware)
    commands.joinpath("timeshift-launcher").write_text(hardware.replace("drakhardware", "ksystemlog"))
    said = play("fresh", "drakboot drakfirewall", FRESH)
    lines = tools_of(said)
    assert len(lines) == len(CATALOG.entries) - 1
    results = {name: (line[0], line[2], line[5], line[7].partition(" :")[0]) for name, line in lines.items()}
    assert results["Date and time"] == ("Plasma System Settings", "kdesystemsettings", "0", "OK")
    assert results["Software sources"] == ("drakrpm-editmedia", "Drakrpm-editmedia", "0", "OK")
    # A window whose class is not known yet is shown, and is not an error.
    assert results["Proxy"] == ("drakproxy", "fake-drakproxy", "0", "à compléter")
    # NetworkManager does not run: the network center of Mageia.
    assert results["Network connections"] == ("draknetcenter", "Draknetcenter", "0", "OK")
    facts = "\n".join(of(said, "INFO"))
    assert "NetworkManager : inactive" in facts
    # A tool that stops with an error: its status, and the message of Arcana.
    assert results["Computer startup"] == ("drakboot", "-", "3", "KO")
    assert lines["Computer startup"][6].startswith("drakboot stopped with an error (status 3)")
    # The firewall without a window: the report names the defect of Mageia.
    assert lines["Firewall"][7].startswith("KO : aucune fenêtre (bogue de Mageia, ")
    assert "/usr/libexec/drakfirewall6 au lieu de /usr/libexec/drakfirewall," in lines["Firewall"][7]
    # The padlock of the window, and the password that was really asked for.
    assert lines["Hardware"][4] == "cadenas, demandé"
    assert lines["Date and time"][4] == "pas demandé"
    problem = "KO : mot de passe demandé sans cadenas, autre fenêtre que prévu"
    assert lines["System logs"][4:] == ["demandé", "0", "-", problem]
    problem = "KO : cadenas, mais aucun mot de passe demandé, autre fenêtre que prévu"
    assert lines["System backups"][4:] == ["cadenas, pas demandé", "0", "-", problem]
    (result,) = of(said, "RESULT")
    assert result.startswith("4 échec(s) sur ")

    # What the installation of Arcana switched on.
    assert "service avahi-daemon.service : avant Arcana not-found inactive ; après enabled active" in facts
    assert "ports ouverts en plus après : udp 0.0.0.0:5353 avahi-daemon" in facts
    assert "journaux : 1 lignes lisibles par l'utilisateur sur 2" in facts
    # The updates: refused, then accepted, up to the list.
    said_by_arcana = "Arcana dit « Mageia Update closed before the end. »"
    assert f"Mageia Update refusé : code de sortie [255], {said_by_arcana}" in facts
    assert lines["Updates"][5:] == ["0", "-", "OK"]
    pictures = of(said, "SHOT")
    assert [name for name in pictures if name.startswith("updates")] == [
        *("updates-question", "updates-refused", "updates", "updates-mirrors", "updates-list")
    ]
    assert not [line for line in of(said, "JUDGE") if "PAS VÉRIFIÉ" in line]
    # The missing tool: cancelled, then accepted while rpmdrake is open.
    assert "pas installés après « dnf install » : Scanner (skanpage)" in facts
    assert pictures[-6:] == [
        *("button-scanner", "dnfdragora-cancelled-question", "dnfdragora-cancelled-end"),
        *("button-scanner", "dnfdragora-accepted-question", "dnfdragora-accepted-end"),
    ]
    assert "Skanpage s'est ouvert tout seul" in facts
    assert "[('dnfdragora', 0), ('skanpage', 0)] ; skanpage-1.2.3-1.mga10" in facts.replace(
        "[('skanpage', 0), ('dnfdragora', 0)]", "[('dnfdragora', 0), ('skanpage', 0)]"
    )
    assert desktop.windows() == []

    # What the scenario "tools" does not open again: neither what failed, nor what was missing.
    proved = new_system.joinpath("proved-on-a-new-system.txt").read_text(encoding="utf-8").splitlines()
    left = {"firewall", "startup", "scanner", "system-backups", "logs"}
    assert {line.partition(" ")[0] for line in proved} == {entry.id for entry in CATALOG.entries} - left
    assert "install-software drakrpm" in proved


def test_updates_without_a_network(play: Play, tmp_path: Path) -> None:
    """The mirrors do not answer: the report says that it is not verified, and Arcana is not to blame."""
    tmp_path.joinpath("fakes", "bin", "emporium").unlink()
    # Only this entry of the scenario "fresh".
    program = tmp_path / "updates.py"
    program.write_text(
        f"""import sys
sys.path.insert(0, {str(FRESH.parent)!r})
import fresh, scenarios
class Updates(fresh.Fresh):
    def by_name(self):
        return {{"updates": lambda: self.try_tool(self.open_probe(), "updates", self.accept_the_sources)}}
scenarios.play(Updates, sys.argv[1:])
""",
        encoding="utf-8",
    )
    said = play("updates", "network", program)
    assert passed(said), said
    assert of(said, "SHOT") == ["updates", "updates-mirrors"]
    (judged,) = of(said, "JUDGE")
    assert judged.startswith("PAS VÉRIFIÉ, la liste des miroirs n'est pas venue (réseau ?)")


def test_tools(play: Play, tmp_path: Path) -> None:
    folder = tmp_path / "fakes"
    # Neither the tool of Plasma to free up space nor the neutral one: BleachBit, the real one.
    folder.joinpath("bin", "filelight").unlink()
    # All the others were seen by "fresh". One had another tool: rpmdrake, without Emporium.
    proved = [
        f"{entry.id} {' '.join(by_preference(entry, ['KDE'])[0].command)}"
        for entry in CATALOG.entries
        if entry.id != "free-space"
    ]
    proved[0] = "install-software drakrpm"
    folder.joinpath("proved-on-a-new-system.txt").write_text("\n".join(proved), encoding="utf-8")
    said = play("tools")
    assert passed(said), said
    lines = tools_of(said)
    # Neither NetworkManager nor firewalld runs here: two entries have another tool than the first one.
    names = ["Install and remove software", "Network connections", "Firewall", "Free up space"]
    assert list(lines) == names
    assert lines["Install and remove software"][0] == "Emporium"
    assert lines["Free up space"][0:3:2] == ["BleachBit", "org.bleachbit.BleachBit"]
    assert f"avec le même outil : {len(CATALOG.entries) - 4}" in "\n".join(of(said, "INFO"))


def test_cancelled_password(play: Play) -> None:
    said = play("cancelled")
    assert passed(said), said
    assert of(said, "PASSWORD") == ["cancel", "cancel"]
    facts = "\n".join(of(said, "INFO"))
    assert (
        "HardDrake après Échap : fenêtres aucune ; message rouge : aucun ; rappel : HardDrake was not"
        in facts
    )
    assert "HardDrake : code de sortie [127]" in facts
    assert "KDE Partition Manager après Échap : fenêtres « An empty window »" in facts


def test_keyboard(play: Play, desktop: Desktop) -> None:
    said = play("keyboard")
    assert passed(said), said
    assert of(said, "TYPE") == ["date"]
    assert of(said, "KEYS") == [
        *("Return", "AltF4", "Escape Down Left", "Down Right"),
        *("Return", "AltF4", "AltF4"),
    ]
    assert desktop.windows() == []


def test_other_tool(play: Play, desktop: Desktop) -> None:
    said = play("other-tool")
    assert passed(said), said
    assert of(said, "SHOT") == [
        *("choices", "other-tool-chosen", "choices-after-restart", "other-tool-default"),
        *("choices-shift-f10", "choices-key"),
    ]
    assert of(said, "TYPE") == ["date"]
    assert of(said, "KEYS") == ["Down ShiftF10", "Escape Menu", "Escape"]
    facts = "\n".join(of(said, "INFO"))
    # The window of each of the two tools is known (windows.toml).
    assert "classe à écrire dans windows.toml" not in facts
    assert "« Date and time » a ouvert drakclock : [['drakclock', 0]]" in facts
    assert "« Date and time » a ouvert Plasma System Settings : [['systemsettings', 0]]" in facts
    # At the end, the entry is back to its default tool.
    settings = desktop.folder / "home" / ".config" / "arcana" / "settings.json"
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}}
    assert desktop.windows() == []


def test_other_tool_goes_back_to_the_default_choice_after_a_failure(play: Play, desktop: Desktop) -> None:
    said = play("other-tool", "drakclock")
    assert not passed(said)
    (result,) = of(said, "RESULT")
    assert "drakclock : aucune fenêtre" in result
    settings = desktop.folder / "home" / ".config" / "arcana" / "settings.json"
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}}


def test_other_tool_without_a_second_tool(play: Play, tmp_path: Path) -> None:
    tmp_path.joinpath("fakes", "bin", "drakclock").unlink()
    said = play("other-tool")
    (result,) = of(said, "RESULT")
    assert "drakclock n'est pas proposé pour « Date and time » (outils : Plasma System Settings)" in result


def test_screen_reader(play: Play, desktop: Desktop, require: Callable[[bool, str], None]) -> None:
    require(shutil.which("orca") is not None, "test of the screen reader: orca is not installed")
    # As the virtual machine: in French.
    said = play("screen-reader", language="fr")
    assert passed(said), said
    assert of(said, "TYPE") == ["date", "date"]
    window = ["ShiftF10", "Down", "Down", "Escape"]
    assert of(said, "KEYS") == ["Down", *window, *window, "Down", "Return"]
    # The report has what was said, in the order.
    spoken = [line.removeprefix("Orca, ") for line in of(said, "INFO") if line.startswith("Orca, ")]
    assert [line.partition(" : ")[0] for line in spoken[:4]] == [
        "à l'ouverture",
        "après la recherche « date »",
        "sur l'entrée",
        "dans la fenêtre, la première fois",
    ]
    line = "« Date et heure. » ; « Régler l’horloge et le fuseau horaire. Touche Menu : autres outils. »"
    assert line in spoken[2]
    assert "n’est pas installé. Le paquet Mageia à installer est : " in spoken[-1]
    # Orca is over, and the session is as before.
    assert subprocess.run(["pgrep", "--exact", "orca"], capture_output=True, check=False).returncode == 1
    # Both: with "IsEnabled" left on, SystemdGenie crashes when it closes.
    for name in ("ScreenReaderEnabled", "IsEnabled"):
        setting = ("org.a11y.Bus", "/org/a11y/bus", "org.a11y.Status", name)
        command = ["busctl", "--user", "get-property", *setting]
        said_by_bus = subprocess.check_output(command, env=desktop.environment, text=True)
        assert said_by_bus.split() == ["b", "false"], name


def test_left_open(play: Play) -> None:
    said = play("left-open")
    assert passed(said), said
    assert of(said, "TYPE") == ["hardware"]
    assert of(said, "SHOT") == ["tool-open", "arcana-closed"]


def test_missing_tools(play: Play) -> None:
    said = play("missing-tools")
    assert passed(said), said
    assert of(said, "SHOT")[:6] == CATEGORIES


def test_software(play: Play) -> None:
    said = play("software")
    assert passed(said), said
    assert of(said, "SHOT") == [
        *("updates-emporium", "sources-emporium-closed", "emporium-other-page", "sources-emporium-open"),
    ]


def test_install_button(play: Play, tmp_path: Path) -> None:
    tmp_path.joinpath("fakes", "bin", "partitionmanager").unlink()
    said = play("install-button")
    assert passed(said), said
    assert of(said, "SHOT") == ["button-disks", "emporium-page", "emporium-accepted-end"]
    # One for Emporium, one for the tool, which Arcana opens by itself.
    assert of(said, "PASSWORD") == ["type", "type"]
    facts = "\n".join(of(said, "INFO"))
    assert "KDE Partition Manager s'est ouvert tout seul : " in facts


def test_install_button_when_the_keys_do_nothing(play: Play, tmp_path: Path) -> None:
    """A picture, then the end, without waiting for a package that cannot come."""
    tmp_path.joinpath("fakes", "bin", "partitionmanager").unlink()
    start = time.monotonic()
    said = play("install-button", "emporium-page")
    # The installation alone may take six times ARCANA_VM_PATIENCE.
    assert time.monotonic() - start < 6 * 40
    assert of(said, "PASSWORD") == []
    (result,) = of(said, "RESULT")
    assert result.startswith("4 échec(s) sur "), result
    assert "le bouton d'Emporium n'a pas demandé le mot de passe" in result
    assert "KDE Partition Manager ne s'est pas ouvert tout seul" in result
    assert "KDE Partition Manager n'est pas installé" in result
    assert "l'entrée d'Arcana n'est pas à jour" in result


def test_install_button_when_the_tools_are_there(play: Play) -> None:
    said = play("install-button")
    assert not passed(said)
    assert "KDE Partition Manager est encore installé" in of(said, "RESULT")[-1]


def test_double_click(play: Play, tmp_path: Path) -> None:
    """The RPM opened from a file manager: every question of gurpmi, then Arcana."""
    folder = tmp_path / "fakes"
    package = folder / "rpmbuild" / "RPMS" / "noarch" / "arcana-1.2.3-1.mga10.noarch.rpm"
    package.parent.mkdir(parents=True)
    package.touch()
    # Without a source, gurpmi would find nothing: Arcana is not even removed.
    said = play("double-click", program=FRESH)
    assert "PAS VÉRIFIÉ : urpmi n'a aucune source" in of(said, "JUDGE")[0]
    assert of(said, "SHOT") == []
    folder.joinpath("sources").touch()
    folder.joinpath("bin", "skanpage").unlink()
    said = play("double-click", program=FRESH)
    assert passed(said), said
    assert of(said, "SHOT") == ["gurpmi-1", "gurpmi-2", "gurpmi-3", "arcana-after-double-click"]
    assert of(said, "KEYS") == ["Return"] * 3
    assert "pas installés après un double-clic sur le RPM : Scanner (skanpage)" in "\n".join(of(said, "INFO"))


def test_same_name_as_arcana() -> None:
    """The scenarios find Arcana by the name of its window."""
    assert f'ARCANA = "{APPLICATION_ID}"\n' in SCENARIOS.read_text(encoding="utf-8")
