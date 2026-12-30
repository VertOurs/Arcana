# SPDX-License-Identifier: GPL-2.0-or-later
"""vm-acceptance-guest.sh gives back the settings of the screen reader, with a fake session bus."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ACCEPTANCE = Path(__file__).resolve().parents[2] / "scripts" / "acceptance"
# at-spi turns the second setting on with the first one, and leaves it on.
BUSCTL = """() {
    name=$6 file=$SETTINGS/$6
    if [ "$2" = get-property ]; then cat "$file"; return; fi
    echo "$7 $8" > "$file"
    if [ "$name $8" = "ScreenReaderEnabled true" ]; then echo "b true" > "$SETTINGS/IsEnabled"; fi
}"""
NOTHING = "() { :; }"
NAMES = ("ScreenReaderEnabled", "IsEnabled")


@pytest.mark.parametrize("before", [("false", "false"), ("false", "true"), ("true", "true")])
def test_both_settings_are_as_before(tmp_path: Path, before: tuple[str, str]) -> None:
    folder = tmp_path / "scripts" / "acceptance"
    folder.mkdir(parents=True)
    script = shutil.copy(ACCEPTANCE / "vm-acceptance-guest.sh", folder)
    settings = tmp_path / "settings"
    settings.mkdir()

    def read() -> tuple[str, ...]:
        return tuple(settings.joinpath(name).read_text(encoding="utf-8").strip() for name in NAMES)

    for name, value in zip(NAMES, before, strict=True):
        settings.joinpath(name).write_text(f"b {value}\n", encoding="utf-8")
    # The script chooses its own PATH: functions of bash stand for the commands.
    functions = {f"BASH_FUNC_{name}%%": NOTHING for name in ("sudo", "rpm", "systemctl")}
    environment = os.environ | functions | {"BASH_FUNC_busctl%%": BUSCTL, "SETTINGS": str(settings)}

    def run(command: str) -> str:
        arguments = ["bash", script, command, "screen-reader"]
        result = subprocess.run(arguments, env=environment, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        return result.stdout

    run("prepare")
    # What the scenario does, stopped before its end.
    for name in NAMES:
        settings.joinpath(name).write_text("b true\n", encoding="utf-8")
    assert "again" in run("stop")
    assert read() == tuple(f"b {value}" for value in before)
    # Only once.
    assert "again" not in run("stop")
