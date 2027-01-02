# SPDX-License-Identifier: GPL-2.0-or-later
"""vm-acceptance-guest.sh prepares a new Mageia, and puts back what it changed, with fake commands."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

GUEST = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "vm-acceptance-guest.sh"
# The first program is known to systemd, and open; the others are not there.
SYSTEMCTL = """() {
    if [ "$1 $2" = "is-enabled avahi-daemon.service" ]; then echo enabled; return; fi
    if [ "$1" = is-active ]; then echo inactive; return 3; fi
    if [ "$1" = is-enabled ]; then echo not-found; return 4; fi
}"""
# "sudo -n COMMAND": without the root rights, and without dnf.
SUDO = """() {
    shift
    case $1 in
        ss) printf '%s\\n' 'udp UNCONN 0 0 0.0.0.0:5353 0.0.0.0:* users:(("avahi-daemon",pid=9,fd=12))' ;;
        dnf) echo "$*" >> "$DNF" ;;
        mv) "$@" ;;
    esac
}"""
# "rpm -qa": the packages of the build are there once dnf has installed them.
RPM = """() { if [ "$1" = -qa ]; then echo bash; grep -o -m 1 rpm-build "$DNF" || true; echo zlib; fi; }"""
RPMBUILD = """() {
    mkdir -p "${3#_topdir }/RPMS/noarch"
    touch "${3#_topdir }/RPMS/noarch/arcana-1.2.3-1.noarch.rpm"
}"""


class Guest:
    """A copy of the script, where the command of Emporium is a file of the test."""

    def __init__(self, folder: Path) -> None:
        self.emporium = folder / "emporium"
        self.emporium.touch()
        self.dnf = folder / "dnf.log"
        self.dnf.touch()
        self.run_folder = folder / "build" / "vm-acceptance"
        script = GUEST.read_text(encoding="utf-8")
        assert script.count("EMPORIUM=/usr/bin/emporium\n") == 1
        self.script = folder / "scripts" / "acceptance" / GUEST.name
        self.script.parent.mkdir(parents=True)
        self.script.write_text(script.replace("/usr/bin/emporium", str(self.emporium)), encoding="utf-8")
        functions = {"systemctl": SYSTEMCTL, "sudo": SUDO, "rpm": RPM, "rpmbuild": RPMBUILD}
        functions |= {"git": "() { :; }", "rpmspec": "() { echo python3-devel; }"}
        self.environment = os.environ | {f"BASH_FUNC_{name}%%": text for name, text in functions.items()}
        self.environment["DNF"] = str(self.dnf)

    def run(self, *arguments: str) -> str:
        command = ["bash", str(self.script), *arguments]
        result = subprocess.run(command, env=self.environment, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        return result.stdout

    def call(self, function: str) -> str:
        """One function of the script, which has no command of its own."""
        code = f'set -- --help; source "{self.script}" > /dev/null; {function}'
        return subprocess.check_output(["bash", "-c", code], env=self.environment, text=True)


@pytest.fixture
def guest(tmp_path: Path) -> Guest:
    return Guest(tmp_path)


@pytest.mark.parametrize("scenario", ["fresh", "double-click"])
def test_emporium_is_hidden_then_back(guest: Guest, scenario: str) -> None:
    assert "Emporium: hidden" in guest.run("prepare", scenario)
    assert not guest.emporium.exists()
    assert "Emporium: back" in guest.run("stop", scenario)
    assert guest.emporium.exists()
    # Only once.
    assert "Emporium" not in guest.run("stop", scenario)


def test_emporium_is_back_after_a_failure(guest: Guest) -> None:
    """The VM did not answer to "stop": the next scenario still has Emporium."""
    guest.run("prepare", "fresh")
    assert "Emporium: back" in guest.run("prepare", "missing-tools")
    assert guest.emporium.exists()


def test_arcana_comes_back_with_its_tools(guest: Guest) -> None:
    """gurpmi leaves out most of the recommended tools: dnf installs Arcana again, once."""
    package = guest.run_folder / "rpmbuild" / "RPMS" / "noarch" / "arcana-1.2.3-1.noarch.rpm"
    package.parent.mkdir(parents=True)
    package.touch()
    guest.run("prepare", "double-click")
    guest.run("stop", "double-click")
    assert guest.dnf.read_text(encoding="utf-8") == ""
    code = "french_is_there() { :; }; restore_arcana"
    guest.call(code)
    assert guest.dnf.read_text(encoding="utf-8").splitlines() == [
        "dnf -y remove arcana",
        f"dnf -y install {package}",
    ]
    guest.call(code)
    assert len(guest.dnf.read_text(encoding="utf-8").splitlines()) == 2


def test_the_packages_of_the_build_leave_before_arcana_comes(guest: Guest) -> None:
    """One left there could hide a package that Arcana forgets to ask for."""
    version = guest.script.parents[2] / "src" / "arcana" / "__init__.py"
    version.parent.mkdir(parents=True)
    version.write_text('__version__ = "1.2.3"\n', encoding="utf-8")
    guest.call("french_is_there() { :; }; cmd_install")
    package = guest.run_folder / "rpmbuild" / "RPMS" / "noarch" / "arcana-1.2.3-1.noarch.rpm"
    assert guest.dnf.read_text(encoding="utf-8").splitlines() == [
        "dnf -y --setopt=install_weak_deps=False install rpm-build rpm-mageia-setup-build",
        "dnf -y --setopt=install_weak_deps=False install python3-devel",
        "dnf -y --setopt=clean_requirements_on_remove=False remove rpm-build",
        "dnf -y remove arcana",
        f"dnf -y install {package}",
    ]
    # Read by the scenario "fresh".
    services = [
        (guest.run_folder / f"services-{when}.txt").read_text("utf-8") for when in ("before", "after")
    ]
    assert services == [guest.call("services_now")] * 2


def test_the_services_and_the_ports(guest: Guest) -> None:
    lines = guest.call("services_now").splitlines()
    assert lines[0] == "avahi-daemon.service enabled inactive"
    assert lines[2] == "cups.service not-found inactive"
    assert lines[-1] == "port udp 0.0.0.0:5353 avahi-daemon"


def test_a_crash_that_is_still_written_is_waited_for(guest: Guest) -> None:
    """The list of the units comes in two parts, as from a busy system: the first one is enough to wait."""
    units = "systemctl() { echo first; command sleep 0.2; echo second; }; sudo() { :; }"
    said = guest.call(f"{units}; sleep() {{ echo waited; }}; seq() {{ echo 0; }}; crash_list")
    assert said.splitlines()[1:] == ["waited"]
    said = guest.call("systemctl() { :; }; sudo() { :; }; sleep() { echo waited; }; crash_list")
    assert said.splitlines()[1:] == []
