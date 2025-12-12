import bcrypt
from app.core.config import settings

BCRYPT_ROUNDS = settings.BCRYPT_ROUNDS


def _truncate_password_for_bcrypt(password: str) -> bytes:
    # bcrypt поддерживает максимум 72 байта — обрежем по байтам
    return password.encode("utf-8")[:72]


def get_password_hash(password: str) -> str:
    pw = _truncate_password_for_bcrypt(password)
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    return bcrypt.hashpw(pw, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pw = _truncate_password_for_bcrypt(plain_password)
        return bcrypt.checkpw(pw, hashed_password.encode("utf-8"))
    except Exception:
        return False
