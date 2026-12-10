"""Hash de senha, sessões opacas e limites de tentativas locais."""

import hashlib
import secrets
import threading
import time
from collections import deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_password_hasher = PasswordHasher()
_dummy_hash = _password_hasher.hash("senha-ficticia-para-tempo-de-verificacao")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        valid = _password_hasher.verify(password_hash or _dummy_hash, password)
    except (InvalidHashError, VerificationError):
        return False
    return bool(valid and password_hash)


def needs_rehash(password_hash: str) -> bool:
    return _password_hasher.check_needs_rehash(password_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class RateLimiter:
    """Janela de 60 segundos por rota e IP, válida para um processo local."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        with self._lock:
            attempts = self._attempts.setdefault(key, deque())
            while attempts and current - attempts[0] >= 60:
                attempts.popleft()
            if len(attempts) >= limit:
                return False
            attempts.append(current)
            return True
