from datetime import datetime, timedelta, timezone
from jose import jwt
from passlib.context import CryptContext
import secrets
import hashlib
from app.core.config import settings

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_context.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode({"sub": subject, "exp": expires_at}, settings.secret_key, algorithm=settings.jwt_algorithm)

def generate_reset_token() -> str:
    """Raw token shown to the user once (via email/dev response). Never stored as-is."""
    return secrets.token_urlsafe(32)


def hash_reset_token(raw_token: str) -> str:
    """Deterministic hash for DB lookup — not bcrypt, since we need exact-match lookup, not verify-only."""
    return hashlib.sha256(raw_token.encode()).hexdigest()