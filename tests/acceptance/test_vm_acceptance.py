# SPDX-FileCopyrightText: 2026 VertOurs
# SPDX-License-Identifier: GPL-2.0-or-later AND BSD-3-Clause
# From the cases of tools/tests/vm-acceptance-mock.sh of Emporium, commit
# cb6c3e1a6e73a3118c4d11b9d33b5a1d68c4d7ee, BSD-3-Clause (LICENSES/BSD-3-Clause.txt), written again in Python.
"""scripts/acceptance/vm-acceptance.sh without VirtualBox: fake-vboxmanage.sh plays the VM.

Every run, whatever its end, is checked for what the script must never do: a command of VBoxManage
that is not allowed, a VM left on, a file that holds the password.
"""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import tarfile
import time
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "acceptance" / "vm-acceptance.sh"
SHA = "0123456789abcdef0123456789abcdef01234567"
# Made of the letters that are at the same place on an AZERTY and on a US keyboard
NEUTRAL = "nbvcxkjhgfdlp"
ALLOWED = re.compile(
    r"showvminfo |startvm |guestcontrol "
    r"|snapshot Mageia-arcana (list --machinereadable|restore arcana-base-1)$"
    r"|controlvm Mageia-arcana (screenshotpng|keyboardputfile|keyboardputscancode|poweroff)\b"
)


@dataclass
class Run:
    folder: Path
    status: int
    said: str

    def text(self, name: str) -> str:
        """A file of the state of the fake VBoxManage. Empty when nothing was written."""
        file = self.folder / "state" / name
        return file.read_text(encoding="utf-8") if file.exists() else ""

    def written(self, pattern: str) -> list[Path]:
        return sorted((self.folder / "out").glob(f"*/{pattern}"))

    @property
    def calls(self) -> str:
        return self.text("calls.log")

    @property
    def keyboard(self) -> list[str]:
        return self.text("keyboard.log").splitlines()

    @property
    def report(self) -> str:
        (report,) = self.written("rapport.html")
        return report.read_text(encoding="utf-8")

    @property
    def events(self) -> str:
        (events,) = self.written("events.txt")
        return events.read_text(encoding="utf-8")


class Computer:
    """The computer that hosts the VM: its password file, its VBoxManage, its folders."""

    def __init__(self, folder: Path, password: str = NEUTRAL) -> None:
        self.folder = folder
        self.password = password
        self.script = SCRIPT
        self.password_file = folder / "password"
        self.reference = ["--commit", SHA]
        for name in ("bin", "state", "out"):
            folder.joinpath(name).mkdir()
        shutil.copy(Path(__file__).with_name("fake-vboxmanage.sh"), folder / "bin" / "VBoxManage")
        folder.joinpath("state", "vmstate").write_text("poweroff\n")

    def write_password(self, content: str | None = None, mode: int = 0o600) -> None:
        self.password_file.touch()
        self.password_file.chmod(mode)
        self.password_file.write_text(f"{self.password}\n" if content is None else content)

    def start(self, *scenarios: str, **variables: str) -> subprocess.Popen[str]:
        if not self.password_file.exists():
            self.write_password()
        pauses = ("SHOT_PAUSE", "WINDOW_PAUSE", "KEY_PAUSE", "FETCH_PAUSE", "LOCK_PAUSE")
        environment = {
            **{name: value for name, value in os.environ.items() if not name.startswith("ARCANA_VM_")},
            "PATH": f"{self.folder / 'bin'}:{os.environ['PATH']}",
            "MOCK_STATE": str(self.folder / "state"),
            "MOCK_PASSWORD": self.password,
            "MOCK_SHA": SHA,
            "ARCANA_VM_POLL_SECONDS": "0.05",
            "ARCANA_VM_NETWORK_POLL": "0.05",
            **{f"ARCANA_VM_{pause}": "0" for pause in pauses},
            **variables,
        }
        options = ["--password-file", str(self.password_file), "--out", str(self.folder / "out")]
        # A shell that starts these tests in the background ("&") makes them ignore Ctrl-C.
        listening = ("env", "--default-signal=INT")
        return subprocess.Popen(
            [*listening, str(self.script), *self.reference, *options, *scenarios],
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )

    def end(self, process: subprocess.Popen[str]) -> Run:
        said, _ = process.communicate(timeout=60)
        run = Run(self.folder, process.returncode, said)
        self.check_what_never_changes(run)
        return run

    def run(self, *scenarios: str, **variables: str) -> Run:
        return self.end(self.start(*scenarios, **variables))

    def check_what_never_changes(self, run: Run) -> None:
        refused = [call for call in run.calls.splitlines() if not ALLOWED.match(call)]
        assert refused == []
        if "startvm" in run.calls:
            assert run.text("vmstate") == "poweroff\n"
        word = re.compile(rf"(?<!\w){self.password}(?!\w)" if len(self.password) < 8 else self.password)
        assert not word.search(run.said)
        texts = [
            file
            for file in self.folder.joinpath("out").rglob("*")
            if file.suffix in (".txt", ".html", ".log")
        ]
        assert [file for file in texts if word.search(file.read_text(encoding="utf-8"))] == []
        for archive in self.folder.joinpath("out").glob("*.tar.gz"):
            with tarfile.open(archive) as content:
                for member in filter(tarfile.TarInfo.isfile, content.getmembers()):
                    file = content.extractfile(member)
                    assert file
                    assert not word.search(file.read().decode()), member.name


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path)


@dataclass
class Case:
    """What makes a run different from the others. Without a scenario, the script plays them all."""

    scenarios: tuple[str, ...]
    variables: dict[str, str] = field(default_factory=dict)
    password: str = NEUTRAL


# The runs that only have to be started, by the name that their test gives to "played". The others change
# something before, or count the seconds.
CASES = {
    "full": Case((), {"MOCK_SCENARIO": "judge"}),
    "two scenarios": Case(("tools", "cancelled")),
    "keys fr": Case(("keyboard",), {"MOCK_LAYOUT": "fr"}),
    "keys us": Case(("keyboard",), {"MOCK_LAYOUT": "us"}),
    "keys de": Case(("keyboard",), {"MOCK_LAYOUT": "de"}),
    "requests": Case(("tools",), {"MOCK_SCENARIO": "orders"}),
    "unknown key": Case(("tools",), {"MOCK_SCENARIO": "bad-keys"}),
    "failure": Case(("left-open", "tools"), {"MOCK_SCENARIO": "fail"}),
    "leak": Case(("tools",), {"MOCK_SCENARIO": "leak"}),
    "short leak": Case(("tools",), {"MOCK_SCENARIO": "leak"}, "kfj"),
    "short leak-word": Case(("tools",), {"MOCK_SCENARIO": "leak-word"}, "kfj"),
    "uid": Case(("tools",), {"MOCK_ID": "thrice-first", "ARCANA_VM_LOCK_PAUSE": "0"}),
    "screen": Case(("tools",)),
    "crash": Case(("tools", "cancelled"), {"MOCK_CRASH": "late"}),
    "colours": Case(("start-dark",), {"MOCK_THEME_FAIL": "1"}),
    "azerty on us": Case(("tools",), {"MOCK_LAYOUT": "us"}, "azerty12"),
    "desktops": Case(("gnome", "tools", "xfce")),
}


@pytest.fixture(scope="module")
def played(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, Future[Run]]]:
    """The runs of CASES, all started by the first test that asks for one: one by one takes a minute more.

    A run that goes wrong fails the test that asks for its result, and no other one.
    """

    def play(name: str) -> Future[Run]:
        case = CASES[name]
        computer = Computer(tmp_path_factory.mktemp("computer"), case.password)
        return pool.submit(computer.run, *case.scenarios, **case.variables)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        yield {name: play(name) for name in CASES}


def verdict(run: Run, scenario: str) -> str:
    found = re.search(f'<h2 id="{scenario}">{scenario} : ([^<]*)</h2>', run.report)
    assert found
    return found.group(1)


def test_each_point_of_the_report_has_its_scenarios(played: dict[str, Future[Run]]) -> None:
    run = played["two scenarios"].result()
    assert run.status == 0
    points = re.findall(r'<tr><td>(\d+)\. [^<]*</td><td class="(\w+)">', run.report)
    assert points == [
        ("1", "none"),
        # Its scenario "fresh" was not played.
        ("2", "none"),
        ("3", "ok"),
        *[(str(number), "none") for number in range(4, 14)],
    ]


@pytest.mark.parametrize(("layout", "letters"), [("fr", "20 10 14 12"), ("us", "20 1e 14 12")])
def test_real_keys(played: dict[str, Future[Run]], layout: str, letters: str) -> None:
    run = played[f"keys {layout}"].result()
    assert run.status == 0
    typed = [f"scancode {place} {int(place, 16) + 0x80:02x}" for place in letters.split()]
    arrows = ["scancode e0 50 e0 d0", "scancode e0 4b e0 cb", "scancode 38 3e be b8"]
    assert run.keyboard == ["typed", *arrows, *typed]


def test_letters_on_a_keyboard_that_is_not_known(played: dict[str, Future[Run]]) -> None:
    run = played["keys de"].result()
    assert verdict(run, "keyboard") == "KO"
    assert "ni français ni américain" in run.report
    assert run.keyboard[-1] == "scancode 38 3e be b8"


def test_requests_that_are_not_allowed(played: dict[str, Future[Run]]) -> None:
    """What the VM says is data: a wrong name is refused, never used."""
    run = played["requests"].result()
    assert verdict(run, "tools") == "KO"
    assert "une capture a été demandée avec un nom refusé" in run.report
    assert len(run.written("*/*.png")) == 2
    assert not list(run.folder.glob("*.png"))
    assert run.keyboard[-1] == "scancode 12 92"


def test_the_keys_of_the_scenarios_are_known() -> None:
    """A key that the host does not know makes the scenario fail, and only a real run would tell."""
    files = ("scenarios.py", "fresh.py", "other_desktops.py")
    scenarios = "".join(SCRIPT.with_name(name).read_text(encoding="utf-8") for name in files)
    asked = " ".join(re.findall(r'host\.keys\("([^"]+)"', scenarios)).split()
    # The keys that have a name at the top of the file.
    for constant in re.findall(r"host\.keys\(([A-Z_]+)", scenarios):
        (keys,) = re.findall(rf'^{constant} = "([^"]+)"$', scenarios, re.MULTILINE)
        asked += keys.split()
    known = re.findall(r'\[(\w+)\]="(?:[0-9a-f]{2} ?)+"', SCRIPT.read_text(encoding="utf-8"))
    assert {"Space", "CtrlF"} <= set(asked)
    assert set(asked) <= set(known)


def test_unknown_key(played: dict[str, Future[Run]]) -> None:
    run = played["unknown key"].result()
    assert verdict(run, "tools") == "KO"
    assert "des touches n'ont pas pu être envoyées (KEYS Delete)" in run.report


def test_a_scenario_that_fails(played: dict[str, Future[Run]]) -> None:
    run = played["failure"].result()
    assert run.status == 0
    assert verdict(run, "left-open") == "KO"
    assert "<li>1 échec(s) sur 2 vérifications : HardDrake ne se ferme pas</li>" in run.report
    # The next one is played all the same.
    assert re.findall(r" start ([\w-]+)$", run.calls, re.MULTILINE) == ["left-open", "tools"]
    assert verdict(run, "tools") == "KO"


def test_the_order_of_a_full_run() -> None:
    """The new system comes first, before anything else is installed, and Plasma ends last.

    The screen reader changes how the programs of the session start: after every other one of Plasma.
    """
    listed = subprocess.run(
        [str(SCRIPT), "--list"], capture_output=True, text=True, check=True
    ).stdout.split()
    # gurpmi needs the sources that "fresh" accepts.
    assert listed[:2] == ["fresh", "double-click"]
    assert listed[-3:] == ["screen-reader", "gnome", "xfce"]


def test_a_password_that_leaks_into_a_log(played: dict[str, Future[Run]]) -> None:
    run = played["leak"].result()
    assert "Fichiers supprimés, ils contenaient le mot de passe" in run.report
    assert run.written("*/scenario.log") == []


@pytest.mark.parametrize(("scenario", "is_kept"), [("leak", False), ("leak-word", True)])
def test_a_short_password(played: dict[str, Future[Run]], scenario: str, is_kept: bool) -> None:
    """Three letters are in many words: only a whole word is the password."""
    run = played[f"short {scenario}"].result()
    assert "comme mot entier" in run.report
    assert bool(run.written("*/scenario.log")) == is_kept
    assert ("Fichiers supprimés" in run.report) != is_kept


def test_a_password_window_that_nobody_asked_for(computer: Computer) -> None:
    run = computer.run("tools", MOCK_UNASKED="1", ARCANA_VM_UNEXPECTED_WAIT="1")
    assert "scancode 01 81" in run.keyboard
    assert verdict(run, "tools") == "KO"
    assert "2 fenêtre(s) de mot de passe, attendu de 1 à 1" in run.report


def test_the_uid_is_read_from_one_line(played: dict[str, Future[Run]]) -> None:
    run = played["uid"].result()
    assert run.status == 0
    assert r'id -u, try 1: code 0, output "1000\n1000\n1000\n" (15 bytes)' in run.events
    assert "XDG_RUNTIME_DIR=/run/user/1000 " in run.calls
    assert "100010001000" not in run.calls


def test_the_screen_is_kept_on_and_unlocked(played: dict[str, Future[Run]]) -> None:
    run = played["screen"].result()
    written = run.text("written").splitlines()
    assert written == [
        "--file kscreenlockerrc --group Daemon --key Autolock",
        "--file powerdevilrc --group AC --group Display --key DimDisplayWhenIdle",
        "--file powerdevilrc --group AC --group Display --key TurnOffDisplayWhenIdle",
    ]
    assert run.text("screen.log").split() == ["configure", "refreshStatus"]
    # Before the screen stage, before the scenario, before the password
    assert run.calls.count("--property=LockedHint --value") == 3


def test_the_network_comes_late(computer: Computer) -> None:
    computer.reference = ["--branch", "milestone/acceptance"]
    run = computer.run("tools", MOCK_NETWORK="3", MOCK_FETCH_FAILS="1")
    assert run.status == 0
    assert run.calls.count("ls-remote --heads origin milestone/acceptance\n") == 4
    assert run.calls.count(" fetch --quiet origin milestone/acceptance\n") == 2
    assert "GIT_TERMINAL_PROMPT=0" in run.calls


# What goes wrong: the step that the report names, the reason, and a call that must not come after.
STOPS = {
    "uid": ({"MOCK_ID": "whole"}, "Lecture du compte", "the uid of vertours could not be read", " fetch "),
    "locked": ({"MOCK_LOCKED": "start"}, "Écran de la VM", "a été pris écran verrouillé", "kwriteconfig6"),
    "screen call": ({"MOCK_SCREEN_FAIL": "busctl"}, "Écran de la VM", "pas pu être tenu allumé", " fetch "),
    "screen setting": (
        {"MOCK_SCREEN_FAIL": "readback"},
        "Écran de la VM",
        "pas pu être tenu allumé",
        " fetch ",
    ),
    "network": (
        {"MOCK_NETWORK": "never", "ARCANA_VM_NETWORK_TIMEOUT": "1"},
        *("Attente du réseau", "is not reachable from the VM", " fetch "),
    ),
    "protocol": ({"MOCK_PROTOCOL": "99"}, "Récupération de", "this script speaks protocol", " install"),
    "install": ({"MOCK_INSTALL_FAIL": "1"}, "Construction et", "rpmbuild failed", " prepare "),
    "locked later": ({"MOCK_LOCKED": "password"}, "Scénario tools", "VM est verrouillé", "keyboardputfile"),
}


def test_it_stops_and_says_why(tmp_path: Path) -> None:
    """All at the same time: most of a run is waiting."""
    runs = {}
    for name, (variables, *_) in STOPS.items():
        tmp_path.joinpath(name).mkdir()
        computer = Computer(tmp_path / name)
        runs[name] = (computer, computer.start("tools", **variables))
    for name, (computer, process) in runs.items():
        run = computer.end(process)
        _, stage, reason, not_reached = STOPS[name]
        assert run.status == 1, name
        assert f"Arrêté pendant « {stage}" in run.report, name
        assert reason in run.report, name
        assert "STOPPED during" in run.said, name
        assert not_reached not in run.calls, name


def test_a_crash_goes_to_its_scenario(played: dict[str, Future[Run]]) -> None:
    run = played["crash"].result()
    assert verdict(run, "tools") == "KO"
    assert verdict(run, "cancelled") == "OK"
    assert "plantage pendant le scénario, trouvé après ses vérifications" in run.report
    assert "crash outside the scenarios" in run.events


def test_the_colours_of_the_start_cannot_come_back(played: dict[str, Future[Run]]) -> None:
    run = played["colours"].result()
    assert run.status == 0
    assert 'colour scheme after start-dark: Could not find theme "Breeze"' in run.events


# The names of the scenarios come one after the other, as from a busy computer.
SLOW_PRINTF = """() {
    if [ $# -lt 10 ]; then builtin printf "$@"; return; fi
    local text
    for text in "${@:2}"; do builtin printf "$1" "$text"; sleep 0.05; done
}"""


def test_what_is_there_is_found_on_a_busy_computer(computer: Computer) -> None:
    """In a pipe, "grep -q" ends at the line that it finds, and what still writes to it then fails."""
    run = computer.run("fresh", **{"BASH_FUNC_printf%%": SLOW_PRINTF, "MOCK_SNAPSHOTS": "50000"})
    assert "Unknown scenario" not in run.said
    assert "has no snapshot" not in run.said
    assert run.status == 0
    assert verdict(run, "fresh") == "OK"


def test_an_unknown_scenario_is_refused(computer: Computer) -> None:
    run = computer.run("tool")
    assert run.status == 2
    assert "Unknown scenario: tool (see --list)" in run.said
    assert run.calls == ""


def test_a_running_vm_is_left_alone(computer: Computer) -> None:
    computer.folder.joinpath("state", "vmstate").write_text("running\n")
    run = computer.run("tools")
    assert run.status == 1
    assert "not powered off" in run.said
    assert "restore" not in run.calls
    assert run.text("vmstate") == "running\n"


def test_password_files_that_are_refused(tmp_path: Path) -> None:
    def readable(computer: Computer) -> None:
        computer.write_password(mode=0o644)

    def two_lines(computer: Computer) -> None:
        computer.write_password(content=f"{NEUTRAL}\nsecond\n")

    def inside_the_repository(computer: Computer) -> None:
        # The script judges by its own place: a copy, not the real repository.
        tree = computer.folder / "tree"
        tree.joinpath("scripts", "acceptance").mkdir(parents=True)
        computer.script = Path(shutil.copy(SCRIPT, tree / "scripts" / "acceptance"))
        computer.password_file = tree / "password"

    cases = {
        "can be read by others": readable,
        "has more than one line": two_lines,
        "is inside the repository": inside_the_repository,
    }
    for reason, change in cases.items():
        tmp_path.joinpath(reason).mkdir()
        computer = Computer(tmp_path / reason)
        change(computer)
        run = computer.run("tools")
        assert run.status == 1, reason
        assert reason in run.said
        assert "restore" not in run.calls, reason


def test_a_password_that_moves_on_the_keyboard(tmp_path: Path) -> None:
    computer = Computer(tmp_path, "azerty12")
    run = computer.run("tools")
    assert run.status == 1
    assert 'the keyboard of the VM is "fr"' in run.said
    assert "b c d e f g h i j k l n o p r s t u v x y" in run.said
    assert run.keyboard == []


def test_the_same_password_on_a_us_keyboard(played: dict[str, Future[Run]]) -> None:
    assert played["azerty on us"].result().status == 0


def test_the_other_desktops_come_last(played: dict[str, Future[Run]]) -> None:
    run = played["desktops"].result()
    assert run.status == 0
    assert re.findall(r" prepare ([\w-]+)$", run.calls, re.MULTILINE) == ["tools", "gnome", "xfce"]
    assert [verdict(run, name) for name in ("tools", "gnome", "xfce")] == ["OK", "OK", "OK"]
    # The new session is read again, and its lock before a password.
    assert "session c3: Desktop=GNOME Type=wayland" in run.events
    assert "session c3: Desktop=XFCE Type=x11" in run.events
    assert "show-session c3 --property=LockedHint" in run.calls


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("refused", "il manque de la place pour task-gnome-minimal"),
        ("lost", "la session de gnome ne s'est pas ouverte en 1 s"),
    ],
)
def test_a_desktop_that_does_not_come(computer: Computer, fault: str, reason: str) -> None:
    """The other scenarios are played, and the VM is off at the end."""
    run = computer.run("tools", "gnome", "xfce", MOCK_DESKTOP=fault, ARCANA_VM_BOOT_TIMEOUT="1")
    assert run.status == 0
    assert [verdict(run, name) for name in ("tools", "gnome", "xfce")] == ["OK", "KO", "OK"]
    assert reason in run.report
    assert " start gnome" not in run.calls


def test_a_session_that_does_not_come_while_the_vm_answers(computer: Computer) -> None:
    """The report tells it from a VM that is silent: it shows the last answers of the VM."""
    run = computer.run("gnome", MOCK_DESKTOP="lost", ARCANA_VM_BOOT_TIMEOUT="1")
    assert run.status == 0
    assert "alors que la VM répond toujours" in run.report
    assert "Desktop &quot;KDE\\n&quot;" in run.report
    assert "ne répond plus" not in run.report


def test_the_vm_gives_no_answer_after_a_change_of_session(computer: Computer) -> None:
    """The sixth run: the guest additions stopped with the session of Plasma."""
    run = computer.run("tools", "gnome", "xfce", MOCK_DESKTOP="silent", ARCANA_VM_BOOT_TIMEOUT="1")
    assert run.status == 1
    assert [verdict(run, name) for name in ("tools", "gnome", "xfce")] == ["OK", "KO", "non joué"]
    error = "VBoxManage: error: The guest execution service is not ready (yet)"
    # Why gnome is KO, with the last error of VBoxManage, and a picture of what the screen shows.
    assert (
        f"<li>la VM ne répond plus depuis le changement de session (dernière erreur de VBoxManage : {error})"
        in run.report
    )
    assert len(run.written("*-gnome/01-no-session.png")) == 1
    # Why xfce was not played: at the top of the report, and under its own title.
    assert "Les scénarios qui suivent n'ont pas été joués pour cette raison : xfce." in run.report
    assert (
        "<p>Non joué : la VM ne répondait plus après le changement de session du scénario gnome.</p>"
        in run.report
    )
    assert f"last answers: no answer of the VM ({error})" in run.events
    assert f"({error}); not played for that reason: xfce" in run.said
    assert " prepare xfce" not in run.calls
    assert " start gnome" not in run.calls


def test_the_guest_additions_start_again_last() -> None:
    """Seen in a container: started earlier, they keep the user manager of the old session alive."""
    guest = SCRIPT.with_name("vm-acceptance-guest.sh").read_text(encoding="utf-8")
    function = guest[guest.index("cmd_open_session() {") : guest.index("cmd_prepare() {")]
    commands = [line.strip() for line in function.splitlines() if re.match(r" +(systemctl|loginctl) ", line)]
    assert commands[-2:] == ["systemctl start sddm.service", "systemctl restart vboxguest.service \\"]
    # A restart that fails says so: the journal of the unit is all that is left of it.
    assert '|| fail "vboxguest.service could not be started again' in function


def test_interrupted(computer: Computer) -> None:
    """Ctrl-C while a scenario runs: the VM is powered off, and the report is there."""
    process = computer.start("tools", MOCK_SCENARIO="hang")
    deadline = time.monotonic() + 30
    calls = computer.folder / "state" / "calls.log"
    while not calls.exists() or " start tools" not in calls.read_text():
        assert time.monotonic() < deadline
        time.sleep(0.1)
    time.sleep(0.5)
    os.killpg(process.pid, signal.SIGINT)
    run = computer.end(process)
    assert run.status == 130
    assert "interrupted (Ctrl-C)" in run.report


def test_it_never_uses_what_it_must_not() -> None:
    """The words that change a VM or open a browser are not in the scripts at all."""
    code = "\n".join(
        line
        for file in (SCRIPT, SCRIPT.with_name("vm-acceptance-guest.sh"))
        for line in file.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    )
    for word in ("modifyvm", "clonevm", "xdg-open", "urpmi ", '"$VM" take', '"$VM" delete', '"$VM" edit'):
        assert word not in code


def test_the_host_and_the_vm_know_the_same_scenarios() -> None:
    listed = subprocess.run(
        [str(SCRIPT), "--list"], capture_output=True, text=True, check=True
    ).stdout.split()
    texts = [SCRIPT.with_name(name).read_text(encoding="utf-8") for name in ("scenarios.py", "fresh.py")]
    # The table that gives each scenario its name.
    source = "".join(text.partition("def by_name(")[2].partition("}")[0] for text in texts)
    other = SCRIPT.with_name("other_desktops.py").read_text(encoding="utf-8")
    known = re.findall(r'^ +"([a-z-]+)": (?:lambda: )?self\.\w+(?:\(.*\))?,$', source, re.MULTILINE)
    known += re.findall(r'^    "([a-z-]+)": Session\(', other, re.MULTILINE)
    assert sorted(known) == sorted(listed)
    # Those that end the session of Plasma are the last ones.
    assert listed[-2:] == ["gnome", "xfce"]


# The last test of the file: the longest run of CASES goes on while the tests above play theirs.
def test_a_full_run(played: dict[str, Future[Run]]) -> None:
    scenarios = subprocess.run(
        [str(SCRIPT), "--list"], capture_output=True, text=True, check=True
    ).stdout.split()
    run = played["full"].result()
    assert run.status == 0, run.said
    assert [verdict(run, scenario) for scenario in scenarios] == ["à juger sur la capture"] * len(scenarios)
    assert "Avant de partager : vérifier qu'aucune capture ne montre de compte" in run.report
    assert SHA in run.report
    assert "data:image/" in run.report
    # The RPM, and what its installation says
    assert "rpm -V arcana : aucune différence" in run.report
    # What comes from the VM is text, never HTML
    assert "a fact &lt;escaped&gt; of the VM" in run.report
    assert "a point &lt;judged&gt; by a person" in run.report
    assert "<escaped>" not in run.report
    assert "<judged>" not in run.report
    assert "<td>drakfirewall</td><td>pas encore connue</td><td>drakfw</td>" in run.report
    assert "1 ouverte(s) (attendu : 1-1), 1 validée(s)" in run.report
    assert run.keyboard.count("typed") == len(scenarios)
    # The pictures are in the report: the archive has only texts
    (archive,) = run.folder.joinpath("out").glob("*.tar.gz")
    with tarfile.open(archive) as content:
        names = content.getnames()
    assert any(name.endswith("rapport.html") for name in names)
    assert any(name.endswith("scenario.log") for name in names)
    assert not any(name.endswith(".png") for name in names)
