# SPDX-License-Identifier: GPL-2.0-or-later
"""The rules of the search, on small texts. The real catalog: test_shipped_catalog.py."""

from __future__ import annotations

import pytest

from arcana.core.search import SMALL_WORDS, search, simplify

TEXTS = ("Démarrage de l’ordinateur", "", "Choisir le système lancé par défaut, au cœur du Wi-Fi.")


def finds(query: str, *texts: str) -> bool:
    return search(query, [("entry", texts)]) == ["entry"]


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
        "  ",
        "de\u0301m",
        "coeur",
        "cœur",
        "wi-fi",
        "wi fi",
        "ordinateur choisir!",
        # Small words: they are in no text, and ask for nothing.
        "le démarrage de mon ordinateur",
        # Nothing else is left: they are looked for as typed.
        "de l'",
    ],
)
def test_finds(query: str) -> None:
    assert finds(query, *TEXTS)


@pytest.mark.parametrize(
    "query",
    [
        "disque",
        # The middle of a word is not a word: neither "dinateur" nor "rage".
        "dinateur",
        "rage",
        # Longer than the word of the text.
        "ordinateurs",
        # Signs alone.
        "?",
        "- '",
        # A small word that no text has, alone.
        "vos",
    ],
)
def test_does_not_find(query: str) -> None:
    assert not finds(query, *TEXTS)


@pytest.mark.parametrize("query", ["horloĝo", "horlogo", "ĝisdatigi", "gisdatigi", "ĜISDATIGI"])
def test_ignores_the_accents_of_esperanto(query: str) -> None:
    assert finds(query, "Horloĝo", "Ĝisdatigi la horloĝon.")


def test_does_not_join_the_end_of_a_text_with_the_next_one() -> None:
    assert not finds("onetwo", "one", "two")


def test_only_the_entries_that_have_the_most_words() -> None:
    entries = {"both": ("red green",), "one": ("green",), "other": ("red",), "none": ("blue",)}
    assert search("red green", entries.items()) == ["both"]
    # No entry has the three words: the one that has two of them.
    assert search("red green yellow", entries.items()) == ["both"]
    # Each has one, and no entry more: all of them, in their order.
    assert search("blue green yellow", entries.items()) == ["both", "one", "none"]
    # A word typed twice counts once.
    assert search("red red blue", entries.items()) == ["both", "other", "none"]
    assert search("yellow", entries.items()) == []


def test_the_order_of_the_results() -> None:
    entries = {
        "description": ("x", "x", "disk"),
        "keywords": ("x", "disk", "x"),
        "start of the name": ("disks", "x", "x"),
        "name": ("disk", "x", "x"),
        "name again": ("a disk", "x", "x"),
    }
    # The whole words first, then the name, the keywords and the description, then the first one.
    expected = ["name", "name again", "keywords", "description", "start of the name"]
    assert search("disk", entries.items()) == expected
    # With two words, the last text that is needed counts.
    entries = {"far": ("disk", "x", "format"), "near": ("x", "disk format", "x")}
    assert search("format disk", entries.items()) == ["near", "far"]


def test_the_small_words() -> None:
    assert all(simplify(word) == word for word in SMALL_WORDS)
    # "Son" is the French for "his" and for "sound". "Sans fil" is the French for "wireless".
    assert not {"son", "sans"} & SMALL_WORDS
