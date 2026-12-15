"""Symmetric encryption of third-party OAuth tokens stored in the database."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings
from app.core.errors import DomainError


class TokenDecryptionError(DomainError):
    """A stored token cannot be decrypted, so the user has to reconnect the integration."""

    default_code = "INTEGRATION_TOKEN_UNREADABLE"
    default_status = 409


class TokenCipher:
    """Fernet wrapper that encrypts and decrypts short strings."""

    def __init__(self, key: str) -> None:
        """Initialize the cipher.

        Args:
            key: URL-safe base64 Fernet key, or any non-empty secret which is then hashed into one.
        """
        self.fernet = Fernet(_as_fernet_key(key))

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a string and return an ASCII token."""
        return self.fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, token: str) -> str:
        """Decrypt a token.

        Raises:
            TokenDecryptionError: If the token is malformed or was made with another key.
        """
        try:
            return self.fernet.decrypt(token.encode()).decode()
        except InvalidToken as exc:
            raise TokenDecryptionError("Stored token cannot be decrypted.") from exc

    @classmethod
    def from_settings(cls) -> "TokenCipher":
        """Build the cipher from ``INTEGRATION_TOKEN_KEY``.

        Outside production an empty key falls back to one derived from ``SECRET_KEY``, so local runs
        need no extra setup; production refuses to start without the key.
        """
        return cls(settings.integration_token_key or settings.secret_key)


def _as_fernet_key(key: str) -> bytes:
    try:
        if len(base64.urlsafe_b64decode(key.encode())) == 32:
            return key.encode()
    except ValueError:
        pass
    return base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest())
