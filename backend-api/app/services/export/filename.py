import re
import unicodedata
from datetime import datetime

DEFAULT_PREFIX = "Tai lieu ban ghi"
DEFAULT_TITLE = "Khong ten"
MAX_TITLE_LENGTH = 60

_DISALLOWED = re.compile(r"[^A-Za-z0-9 _-]+")
_SPACES = re.compile(r"\s+")


def fold_to_ascii(text: str) -> str:
    """Remove Vietnamese diacritics so the result is safe in any file system.

    Args:
        text: Text that may contain accented characters.

    Returns:
        The text with diacritics stripped and ``đ``/``Đ`` mapped to ``d``/``D``.
    """
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def clean_title(title: str, max_length: int = MAX_TITLE_LENGTH) -> str:
    """Turn a meeting title into a readable, file-system-safe fragment.

    Diacritics are folded, path separators and other special characters become
    spaces, repeated whitespace collapses, and the result is cut at a word boundary.

    Args:
        title: Meeting title as typed by the user.
        max_length: Longest fragment to return.

    Returns:
        The cleaned title, or ``DEFAULT_TITLE`` when nothing usable remains.
    """
    folded = _DISALLOWED.sub(" ", fold_to_ascii(title))
    collapsed = _SPACES.sub(" ", folded).strip(" -_")
    if len(collapsed) > max_length:
        cut = collapsed[:max_length]
        collapsed = (cut.rsplit(" ", 1)[0] if " " in cut else cut).strip(" -_")
    return collapsed or DEFAULT_TITLE


def build_export_filename(
    title: str,
    created_at: datetime,
    extension: str,
    prefix: str = DEFAULT_PREFIX,
) -> str:
    """Build the download name of an exported meeting file.

    The shape is ``<prefix> - <title> - <YYYY-MM-DD>.<extension>``, for example
    ``Tai lieu ban ghi - Tien do thu 2 - 2026-12-07.docx``.

    Args:
        title: Meeting title.
        created_at: Meeting creation time, used for the date part.
        extension: File extension without the leading dot.
        prefix: Document kind shown before the title.

    Returns:
        An ASCII-only file name.
    """
    suffix = extension.lower().lstrip(".")
    return f"{prefix} - {clean_title(title)} - {created_at:%Y-%m-%d}.{suffix}"
