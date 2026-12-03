"""Text normalization shared by the graders."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")
_D_STROKE = str.maketrans({"đ": "d", "Đ": "D"})


def strip_diacritics(text: str) -> str:
    """Remove Vietnamese diacritics (including the stroke of đ)."""
    decomposed = unicodedata.normalize("NFD", text.translate(_D_STROKE))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def squash(text: str) -> str:
    """Collapse whitespace and trim."""
    return _WHITESPACE.sub(" ", text).strip()


def fold(text: str) -> str:
    """Lower-case, diacritics-free, single-spaced form used for loose containment checks."""
    return squash(strip_diacritics(text)).casefold()


def contains(haystack: str, needle: str) -> bool:
    """Loose containment; a ``re:`` prefix makes ``needle`` a regular expression over the folded text."""
    if needle.startswith("re:"):
        return re.search(fold(needle[3:]), fold(haystack), re.IGNORECASE) is not None
    return fold(needle) in fold(haystack)
