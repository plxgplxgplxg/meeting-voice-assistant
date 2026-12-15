"""Short codes people type to enter a meeting room."""

import secrets

CODE_LENGTH = 8
# 0, O, 1 and I are left out because they are easy to mix up when read aloud or copied by hand.
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_join_code() -> str:
    """Return a random join code of ``CODE_LENGTH`` unambiguous uppercase characters."""
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def normalize_join_code(raw: str) -> str:
    """Normalize user input: strip spaces and dashes, upper-case.

    Args:
        raw: Text typed or pasted by the user.

    Returns:
        The canonical code, which may still be invalid.
    """
    return raw.replace(" ", "").replace("-", "").strip().upper()
