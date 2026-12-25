from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..dependencies import check_password, current_user, hash_password, make_token
from ..models import User
from ..schemas.auth import Credentials, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def sign_in(response: Response, user: User) -> User:
    response.set_cookie("session", make_token(user.id), httponly=True, samesite="lax",
                        secure=settings.cookie_secure, max_age=7 * 86400)
    return user


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: Credentials, response: Response, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email already has an account.")
    return sign_in(response, user)


@router.post("/login", response_model=UserOut)
def login(body: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    return sign_in(response, user)


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie("session")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
