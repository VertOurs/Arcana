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
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from arcana.core.catalog import load_catalog
from arcana.core.selection import by_preference
from arcana.ui.application import APPLICATION_ID, MAIN_QML

if TYPE_CHECKING:
    from tests.ui.conftest import Desktop

SCENARIOS = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "scenarios.py"
FAKES = Path(__file__).with_name("fake_tools.py")
CATALOG = load_catalog()
# The tool of each entry on Plasma. BleachBit is real (fake_tools.py says what else is).
TOOLS = {by_preference(entry, ["KDE"])[0].command[0] for entry in CATALOG.entries}
COMMANDS = (
    *("systemd-run", "systemctl", "kstart", "rpm", "sudo", "pkaction"),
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
def play(desktop: Desktop, locale_dir: Path, tmp_path: Path, picture_name: re.Pattern[str]) -> Play:
    """Play a scenario, answer it as vm-acceptance.sh does, and return what it said."""
    folder = tmp_path / "fakes"
    commands = folder / "bin"
    commands.mkdir(parents=True)
    for name in ("scenario", "answers"):
        folder.joinpath(name).mkdir()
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
        if desktop.active() == "org.mageia.dnfdragora":
            folder.joinpath("dnfdragora-keys").write_text(argument)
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

    def play(name: str, faults: str = "", path: str = "", language: str = "en") -> list[str]:
        folder.joinpath("faults").write_text(faults)
        environment = desktop.environment | {
            "ARCANA_VM_LOCALES": str(locale_dir),
            "ARCANA_VM_PATIENCE": "40",
            "ARCANA_VM_SETTLE": "0.6",
            "FAKE_FOLDER": str(folder),
            "FAKE_LOCALES": str(locale_dir),
            "FAKE_QML": str(MAIN_QML),
            "LANGUAGE": language,
            "PATH": path or f"{commands}:{os.environ['PATH']}",
            "PYTHONPATH": str(MAIN_QML.parents[3]),
        }
        log = folder / "scenario" / "errors.log"
        with log.open("w") as errors:
            scenario = subprocess.Popen(
                [
                    *(sys.executable, str(SCENARIOS), "run", name),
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
        os.close(keyboard)
        return said

    return play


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


def test_tools(play: Play, desktop: Desktop, tmp_path: Path) -> None:
    # The page of System Settings is missing: drakproxy, whose class is not known yet.
    (page,) = desktop.root.rglob("kcm_proxy.so")
    page.unlink()
    # Neither the tool of Plasma to free up space nor the neutral one: BleachBit, the real one.
    tmp_path.joinpath("fakes", "bin", "filelight").unlink()
    said = play("tools", "drakboot drakfirewall")
    lines = [line.split(" | ") for line in of(said, "TOOL")]
    assert len(lines) == len(CATALOG.entries)
    assert all(len(line) == 9 for line in lines)
    results = {line[0]: (line[1], line[3], line[6], line[7], line[8].partition(" :")[0]) for line in lines}
    assert results["Date and time"] == ("Plasma System Settings", "kdesystemsettings", "0", "-", "OK")
    assert results["Free up space"] == ("BleachBit", "org.bleachbit.BleachBit", "0", "-", "OK")
    # A window whose class is not known yet is shown, and is not an error.
    assert results["Proxy"] == ("drakproxy", "fake-drakproxy", "0", "-", "à compléter")
    # NetworkManager does not run: the network center of Mageia.
    assert results["Network connections"] == ("draknetcenter", "Draknetcenter", "0", "-", "OK")
    assert [line for line in of(said, "INFO") if "NetworkManager : inactive" in line]
    # The password was typed for each tool that asked for it.
    assert of(said, "PASSWORD") == ["type", "type"]
    assert of(said, "WINDOWS") == ["2-2"]
    # A tool that stops with an error: its status, and the message of Arcana.
    name, window, status, message, verdict = results["Computer startup"]
    assert (name, window, status, verdict) == ("drakboot", "-", "3", "KO")
    assert message.startswith("drakboot stopped with an error (status 3)")
    # The firewall without a window: the report names the defect of Mageia.
    (firewall,) = [line for line in lines if line[0] == "Firewall"]
    assert firewall[8].startswith("KO : aucune fenêtre (bogue de Mageia, ")
    assert "/usr/libexec/drakfirewall6 au lieu de /usr/libexec/drakfirewall," in firewall[8]
    # The padlock of the window, and the password that was really asked for: polkit may keep one.
    passwords = {line[0]: line[5] for line in lines}
    assert passwords["Hardware"] == "cadenas, demandé"
    assert passwords["Computer startup"] == "cadenas, pas demandé"
    assert passwords["Date and time"] == "pas demandé"
    (result,) = of(said, "RESULT")
    assert result.startswith("2 échec(s) sur ")
    assert "drakboot" in result
    assert "Arcana a affiché un message" in result


def test_a_password_without_a_padlock(play: Play, tmp_path: Path) -> None:
    """The catalog is wrong about a tool: the report says it."""
    # A tool without a padlock behaves as another one, which asks for a password.
    commands = tmp_path / "fakes" / "bin"
    commands.joinpath("ksystemlog").write_text(commands.joinpath("drakhardware").read_text())
    said = play("tools")
    (logs,) = [line.split(" | ") for line in of(said, "TOOL") if line.startswith("System logs")]
    assert (logs[5], logs[8]) == (
        "demandé",
        "KO : mot de passe demandé sans cadenas, autre fenêtre que prévu",
    )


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
        *("install-software", "updates", "software-sources"),
    ]
    lines = [line.split(" | ") for line in of(said, "TOOL")]
    assert [line[1] for line in lines] == ["rpmdrake", "Mageia Update", "drakrpm-editmedia"]
    # Closed at its first question: the reminder of Arcana is right, and is not an error.
    assert lines[1][6:8] == ["255", "Mageia Update was not opened."]
    assert "KO" not in lines[1][8]


def test_install_button(play: Play, tmp_path: Path) -> None:
    # Only the fake commands: BleachBit is really installed here.
    commands = tmp_path / "fakes" / "bin"
    commands.joinpath("partitionmanager").unlink()
    commands.joinpath("filelight").unlink()
    commands.joinpath("busctl").symlink_to("/usr/bin/busctl")
    said = play("install-button", path=str(commands))
    assert passed(said), said
    assert of(said, "SHOT") == [
        *("button-disks", "emporium-page"),
        *("button-free-space", "dnfdragora-cancelled-question", "dnfdragora-cancelled-end"),
        *("button-free-space", "dnfdragora-accepted-question", "dnfdragora-accepted-end"),
    ]
    assert of(said, "KEYS") == ["Escape", "Tab Tab Space"]
    assert of(said, "PASSWORD") == ["type"]
    facts = "\n".join(of(said, "INFO"))
    # Cancelled, nothing opens. Accepted, Arcana opens the tool by itself.
    assert "dnfdragora (cancelled) : dnfdragora fermé, code de sortie [0]," in facts
    assert "Filelight s'est ouvert tout seul, " in facts
    (end,) = [line for line in of(said, "INFO") if line.startswith("dnfdragora (accepted)")]
    assert "code de sortie [0, 0], filelight-25.12.1" in end


def test_install_button_when_the_question_stays_open(play: Play, tmp_path: Path) -> None:
    """The keys do nothing: a picture, then the rest, without waiting for a package that cannot come."""
    commands = tmp_path / "fakes" / "bin"
    commands.joinpath("partitionmanager").unlink()
    commands.joinpath("filelight").unlink()
    commands.joinpath("busctl").symlink_to("/usr/bin/busctl")
    start = time.monotonic()
    said = play("install-button", "dnfdragora", path=str(commands))
    # The installation alone may take six times ARCANA_VM_PATIENCE.
    assert time.monotonic() - start < 6 * 40
    assert of(said, "SHOT")[-2:] == ["dnfdragora-accepted-question", "dnfdragora-accepted-end"]
    assert of(said, "PASSWORD") == []
    (result,) = of(said, "RESULT")
    assert result.startswith("5 échec(s) sur "), result
    assert result.count("la question de dnfdragora reste ouverte") == 2
    assert "Filelight ne s'est pas ouvert tout seul" in result
    assert "Filelight n'est pas installé" in result
    assert "l'entrée d'Arcana n'est pas à jour" in result


def test_install_button_when_the_tools_are_there(play: Play) -> None:
    said = play("install-button")
    assert not passed(said)
    assert "KDE Partition Manager est encore installé" in of(said, "RESULT")[-1]


def test_same_name_as_arcana() -> None:
    """The scenarios find Arcana by the name of its window."""
    assert f'ARCANA = "{APPLICATION_ID}"\n' in SCENARIOS.read_text(encoding="utf-8")
