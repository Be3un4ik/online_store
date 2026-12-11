
from argon2 import PasswordHasher, Type


password_hasher = PasswordHasher(
    type=Type.ID
)


def hash_password(password: str) -> str:
    """Создаёт Argon2id-хеш пароля."""
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет соответствие пароля хешу."""
    from argon2.exceptions import VerifyMismatchError, VerificationError

    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False
