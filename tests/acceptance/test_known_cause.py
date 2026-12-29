# SPDX-License-Identifier: GPL-2.0-or-later
"""The report of the acceptance test names a known defect of Mageia, and only when it is there."""

from __future__ import annotations

import runpy
from collections.abc import Callable
from pathlib import Path

import pytest

SCENARIOS = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "scenarios.py"
KEY = "org.freedesktop.policykit.exec.path"


@pytest.mark.parametrize(
    ("command", "answer", "is_known"),
    [
        ("drakfirewall", f"annotation: {KEY} -> /usr/libexec/drakfirewall6", True),
        ("drakfirewall", f"annotation: {KEY} -> /usr/libexec/drakfirewall", False),
        ("drakfirewall", "No action with action id org.mageia.drakfirewall.pkexec.run", False),
        ("drakboot", f"annotation: {KEY} -> /usr/libexec/drakfirewall6", False),
    ],
)
def test_firewall(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str, answer: str, is_known: bool
) -> None:
    pkaction = tmp_path / "pkaction"
    pkaction.write_text(f"#!/bin/sh\necho '{answer}'\n")
    pkaction.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    # As when the file is started: the modules next to it can be imported.
    monkeypatch.syspath_prepend(str(SCENARIOS.parent))
    known_cause: Callable[[str], str] = runpy.run_path(str(SCENARIOS))["known_cause"]
    cause = known_cause(command)
    assert bool(cause) is is_known
    assert not is_known or "/usr/libexec/drakfirewall6 au lieu de /usr/libexec/drakfirewall," in cause
