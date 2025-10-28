import hashlib
import uuid
from datetime import datetime, timedelta
from jose import jwt, JWTError
from app.core.config import settings

def _hash_jti(jti: str) -> str:
    return hashlib.sha256(jti.encode()).hexdigest()

def create_access_token(sub: str) -> str:
    now = datetime.utcnow()
    exp = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(sub),
        "type": "access",
        "exp": exp.isoformat()
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(sub: str) -> tuple[str, str]:
    """
    returns (refresh_jwt, jti_hash)
    We create a unique jti and include it in the JWT so we can reference it server-side.
    """
    now = datetime.utcnow()
    exp = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(sub),
        "type": "refresh",
        "jti": jti,
        "exp": exp.isoformat()
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, _hash_jti(jti)

def decode_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        return None
