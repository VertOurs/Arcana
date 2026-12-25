# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import check_identities
import pytest


@pytest.mark.parametrize(
    ("name", "address"),
    [
        ("VertOurs", "1234+VertOurs@users.noreply.github.com"),
        ("VertOurs", "vertours@users.noreply.github.com"),
        ("GitHub", "noreply@github.com"),
        ("Claude", "noreply@anthropic.com"),
        ("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com"),
        ("Someone Else", "someone@users.noreply.github.com"),
    ],
)
def test_accepts_public_identities(name: str, address: str) -> None:
    assert check_identities.find_problems([f"abc1234\tauthor\t{name}\t{address}"]) == []


def test_reports_the_owner_under_another_name() -> None:
    line = "abc1234\tauthor\tJane Doe\t1234+VertOurs@users.noreply.github.com"
    assert check_identities.find_problems([line]) == ["abc1234: the author is VertOurs under another name"]


@pytest.mark.parametrize(
    "address", ["jane@example.org", "", "noreply@github.com.example.org", "a@b@users.noreply.github.com"]
)
def test_reports_a_personal_address(address: str) -> None:
    problems = check_identities.find_problems([f"abc1234\tcommitter\tJane Doe\t{address}"])
    assert problems == ["abc1234: the committer has an address that is not a noreply address"]


def test_never_repeats_the_name_nor_the_address() -> None:
    lines = [
        "abc1234\tauthor\tJane Doe\tjane@example.org",
        "abc1234\tauthor\tJane Doe\tvertours@users.noreply.github.com",
    ]
    assert not any("ane" in problem for problem in check_identities.find_problems(lines))
