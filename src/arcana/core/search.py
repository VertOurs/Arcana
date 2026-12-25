# SPDX-License-Identifier: GPL-2.0-or-later
"""Search that ignores capital letters and accents."""

from __future__ import annotations

import unicodedata


def simplify(text: str) -> str:
    """Remove what people often leave out when they type: capitals, accents, curly apostrophes."""
    decomposed = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def matches(query: str, *texts: str) -> bool:
    """Tell whether every word of the query is somewhere in the texts."""
    content = simplify("\n".join(texts))
    return all(word in content for word in simplify(query).split())
