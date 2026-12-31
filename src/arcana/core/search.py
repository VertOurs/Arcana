# SPDX-License-Identifier: GPL-2.0-or-later
"""Search by words or by a whole sentence, without regard to capital letters and accents (ADR 0009)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence

# What a sentence holds and an entry does not: articles, pronouns, prepositions, negations, as simplify()
# writes them, with the letters that an apostrophe leaves alone ("l'heure", "don't"). Never "son": it is
# the French for "his", and for "sound" too.
FRENCH = """
ai au aux avec c ca ce ces cet cette d dans de des du elle en es est et il ils j je l la le les leur leurs
lui m ma me mes mettre mon n ne nos notre nous on ordi ordinateur ou par pas pc plus pour qu que qui s sa se
ses si sur t ta te tes toi ton tu un une vos votre vous y
"""
ENGLISH = """
a an and are at by can do does don for from how i in is it its my no not of or our that the this to up we
with you your
"""
# One list, whatever the language of the window: nobody types in one language only.
SMALL_WORDS = frozenset((FRENCH + ENGLISH).split())


def simplify(text: str) -> str:
    """Remove what people often leave out when they type: capitals, accents, ligatures, curly apostrophes."""
    folded = text.casefold().replace("’", "'").replace("œ", "oe").replace("æ", "ae")
    decomposed = unicodedata.normalize("NFKD", folded)
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def split(text: str) -> list[str]:
    """The words of a text, simplified. An apostrophe and a hyphen separate two words."""
    return re.findall(r"[^\W_]+", simplify(text))


def search[T](query: str, entries: Iterable[tuple[T, Sequence[str]]]) -> list[T]:
    """The entries that answer a query, the best one first. Each one comes with its texts, the name first.

    A word of the query counts when a word of the texts starts with it. Only the entries that have the
    most words stay: all of them when it is possible. Among these, first those that have the most words
    exactly as typed, then those whose first texts are enough, then the order of the entries.
    """
    typed = list(dict.fromkeys(split(query)))
    if not typed:
        # Without any word, everything. Signs alone ("?") are not a word, and nothing holds them.
        return [] if query.strip() else [entry for entry, _ in entries]
    wanted = [word for word in typed if word not in SMALL_WORDS] or typed
    found: list[tuple[int, int, int, T]] = []
    for entry, texts in entries:
        words = [split(text) for text in texts]
        # For each word that counts, the first text that has it.
        places = [
            next(place for place, text in enumerate(words) if any(word.startswith(start) for word in text))
            for start in wanted
            if any(word.startswith(start) for text in words for word in text)
        ]
        if places:
            whole = sum(any(word in text for text in words) for word in wanted)
            found.append((len(places), whole, max(places), entry))
    most = max((count for count, *_ in found), default=0)
    # sorted() keeps the order of the equals.
    best = sorted((item for item in found if item[0] == most), key=lambda item: (-item[1], item[2]))
    return [entry for *_, entry in best]
