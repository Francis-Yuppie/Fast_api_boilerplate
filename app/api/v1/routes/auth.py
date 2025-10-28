# from fastapi import APIRouter, Depends, HTTPException, status, Response
# from sqlalchemy.orm import Session
# from app.db.session import get_db
# from app.models.user import User
# from app.models.token import RefreshToken
# from app.core.security import create_access_token, create_refresh_token, verify_token
# from passlib.context import CryptContext
# from app.schemas.auth import Token
# from datetime import datetime

# router = APIRouter(prefix="/auth", tags=["Auth"])

# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# @router.post("/login", response_model=Token)
# def login(email: str, password: str, response: Response, db: Session = Depends(get_db)):
#     user = db.query(User).filter(User.email == email).first()
#     if not user or not pwd_context.verify(password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Invalid credentials")

#     access_token = create_access_token({"sub": str(user.id)})
#     refresh_token = create_refresh_token({"sub": str(user.id)})

#     # Save refresh token in DB
#     db_token = RefreshToken(user_id=user.id, token=refresh_token)
#     db.add(db_token)
#     db.commit()

#     # Set refresh token as HTTP-only cookie
#     response.set_cookie(
#         key="refresh_token",
#         value=refresh_token,
#         httponly=True,
#         samesite="lax",
#         secure=False  # change to True in production (HTTPS)
#     )

#     return {"access_token": access_token, "token_type": "bearer"}


# @router.post("/refresh", response_model=Token)
# def refresh_token(response: Response, db: Session = Depends(get_db), refresh_token: str | None = None):
#     if not refresh_token:
#         raise HTTPException(status_code=401, detail="Missing refresh token")

#     payload = verify_token(refresh_token)
#     if not payload or payload.get("type") != "refresh":
#         raise HTTPException(status_code=403, detail="Invalid refresh token")

#     user_id = int(payload.get("sub"))
#     stored = db.query(RefreshToken).filter_by(user_id=user_id, token=refresh_token).first()
#     if not stored:
#         raise HTTPException(status_code=403, detail="Invalid or expired refresh token")

#     access_token = create_access_token({"sub": str(user_id)})
#     new_refresh_token = create_refresh_token({"sub": str(user_id)})

#     stored.token = new_refresh_token
#     db.commit()

#     response.set_cookie("refresh_token", new_refresh_token, httponly=True)
#     return {"access_token": access_token, "token_type": "bearer"}

# app/api/v1/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
from datetime import datetime
from app.db.session import get_db
from app.db.models.refresh_token import RefreshToken
from app.models.user import User  # your user model
from app.schemas.auth import TokenResponse
from app.core.security import create_access_token, create_refresh_token, decode_token, _hash_jti
from app.core.config import settings
from passlib.context import CryptContext

router = APIRouter(prefix="/auth", tags=["Auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@router.post("/login", response_model=TokenResponse)
def login(response: Response, email: str, password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user or not pwd_context.verify(password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token(sub=str(user.id))
    refresh_token_jwt, jti_hash = create_refresh_token(sub=str(user.id))

    # Save refresh token record
    payload = decode_token(refresh_token_jwt)
    expires_at = datetime.fromisoformat(payload["exp"])
    db_token = RefreshToken(user_id=user.id, jti_hash=jti_hash, expires_at=expires_at)
    db.add(db_token)
    db.commit()

    # set refresh token in HTTP-only cookie
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token_jwt,
        httponly=settings.REFRESH_TOKEN_COOKIE_HTTPONLY,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    cookie_name = settings.REFRESH_TOKEN_COOKIE_NAME
    refresh_jwt = request.cookies.get(cookie_name)
    if not refresh_jwt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    payload = decode_token(refresh_jwt)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid refresh token")

    user_id = int(payload.get("sub"))
    jti = payload.get("jti")
    if not jti:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid refresh token (missing jti)")

    jti_hash = _hash_jti(jti)
    stored = db.query(RefreshToken).filter(RefreshToken.jti_hash == jti_hash).first()
    if not stored or stored.revoked or stored.expires_at < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Refresh token revoked or expired")

    # rotate: revoke old, create new refresh token record + issue new access token
    stored.revoked = True
    db.add(stored)

    new_refresh_jwt, new_jti_hash = create_refresh_token(sub=str(user_id))
    new_payload = decode_token(new_refresh_jwt)
    expires_at = datetime.fromisoformat(new_payload["exp"])
    new_rec = RefreshToken(user_id=user_id, jti_hash=new_jti_hash, expires_at=expires_at)
    db.add(new_rec)
    db.commit()

    # set new cookie
    response.set_cookie(
        key=cookie_name,
        value=new_refresh_jwt,
        httponly=settings.REFRESH_TOKEN_COOKIE_HTTPONLY,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    )

    access_token = create_access_token(sub=str(user_id))
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    cookie_name = settings.REFRESH_TOKEN_COOKIE_NAME
    refresh_jwt = request.cookies.get(cookie_name)
    if refresh_jwt:
        payload = decode_token(refresh_jwt)
        if payload and payload.get("type") == "refresh":
            jti = payload.get("jti")
            if jti:
                jti_hash = _hash_jti(jti)
                stored = db.query(RefreshToken).filter(RefreshToken.jti_hash == jti_hash).first()
                if stored:
                    stored.revoked = True
                    db.add(stored)
                    db.commit()

    # clear cookie client-side
    response.delete_cookie(
        key=cookie_name,
        path=settings.REFRESH_TOKEN_COOKIE_PATH
    )
    return {"msg": "Logged out"}
