from fastapi import Header, HTTPException, status, Depends
from app.core.security import decode_token
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User

def get_current_user(authorization: str = Header(...), db: Session = Depends(get_db)) -> User:
    """
    Expect header: Authorization: Bearer <access_token>
    """
    try:
        scheme, token = authorization.split()
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing Authorization header")

    if scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth scheme")

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token")

    user_id = int(payload.get("sub"))
    user = db.query(User).get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return user
