from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..dependencies import check_password, current_user, hash_password, make_token
from ..models import User
from ..schemas.auth import Credentials, ProfileUpdate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def cookie_options(request: Request):
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    secure = settings.cookie_secure or request.url.scheme == "https" or forwarded_proto == "https"
    return {"secure": secure, "samesite": "none" if secure else "lax"}


def sign_in(request: Request, response: Response, user: User) -> User:
    response.set_cookie("session", make_token(user.id), httponly=True,
                        max_age=7 * 86400, **cookie_options(request))
    return user


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    display_name = body.name.strip() if body.name and body.name.strip() else body.email.split("@")[0]
    user = User(
        email=body.email.lower(),
        name=display_name,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email already has an account.")
    return sign_in(request, response, user)


@router.post("/login", response_model=UserOut)
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not user.password_hash or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    return sign_in(request, response, user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response):
    response.delete_cookie("session", **cookie_options(request))


@router.put("/profile", response_model=UserOut)
def update_profile(body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Name cannot be empty.")
    if body.profile_picture is not None and body.profile_picture:
        if not body.profile_picture.startswith("data:image/"):
            raise HTTPException(422, "Profile picture must be an uploaded image.")

    user.name = name
    user.profile_picture = body.profile_picture or None
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
