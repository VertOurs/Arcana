# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import pytest

from arcana.core.search import matches

TEXTS = ("Démarrage de l’ordinateur", "Choisir le système lancé par défaut.")


@pytest.mark.parametrize(
    "query",
    [
        "démarrage",
        "demarrage",
        "DÉMARRAGE",
        "l'ordi",
        "l’ordi",
        "defaut demarr",
        "  systeme  ",
        "",
        "de\u0301m",
    ],
)
def test_finds(query: str) -> None:
    assert matches(query, *TEXTS)


@pytest.mark.parametrize("query", ["disque", "demarrage disque", "ordinateur choisir!"])
def test_does_not_find(query: str) -> None:
    assert not matches(query, *TEXTS)


@pytest.mark.parametrize("query", ["horloĝo", "horlogo", "ĝisdatigi", "gisdatigi", "ĜISDATIGI"])
def test_ignores_the_accents_of_esperanto(query: str) -> None:
    assert matches(query, "Horloĝo", "Ĝisdatigi la horloĝon.")


def test_does_not_join_the_end_of_a_text_with_the_next_one() -> None:
    assert not matches("onetwo", "one", "two")
