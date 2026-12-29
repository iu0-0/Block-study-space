import hashlib
import logging
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..dependencies import check_password, current_user, hash_password, make_token
from ..models import User
from ..schemas.auth import ChangePassword, Credentials, ForgotPassword, ProfileUpdate, ResetPassword, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger(__name__)
RESET_TOKEN_MINUTES = 15


def _password_fingerprint(password_hash: str) -> str:
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()[:16]


def _make_reset_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_MINUTES)
    return jwt.encode(
        {
            "sub": str(user.id),
            "scope": "password_reset",
            "fp": _password_fingerprint(user.password_hash),
            "exp": exp,
        },
        settings.jwt_secret,
        algorithm="HS256",
    )


def _smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


def _send_reset_email(to_email: str, reset_url: str, token: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Reset your Block Study Space password"
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    msg.set_content(
        "We received a request to reset your Block Study Space password.\n\n"
        f"Open this link (valid for {RESET_TOKEN_MINUTES} minutes):\n{reset_url}\n\n"
        f"Or paste this reset token in the app:\n{token}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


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


@router.post("/change-password")
def change_password(body: ChangePassword, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.password_hash or not check_password(body.current_password, user.password_hash):
        raise HTTPException(401, "Current password is incorrect.")
    if body.current_password == body.new_password:
        raise HTTPException(422, "New password must be different from your current password.")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True, "message": "Password updated."}


@router.post("/forgot-password")
def forgot_password(body: ForgotPassword, db: Session = Depends(get_db)):
    if not _smtp_configured():
        raise HTTPException(
            503,
            "Password reset emails are not configured on the server yet. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, and SMTP_FROM.",
        )
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user and user.password_hash:
        token = _make_reset_token(user)
        base = settings.frontend_origin.rstrip("/")
        reset_url = f"{base}/?reset_token={token}"
        try:
            _send_reset_email(user.email, reset_url, token)
        except Exception:
            log.exception("Failed to send password reset email")
            raise HTTPException(502, "Could not send password reset email. Please try again later.")
    return {"ok": True, "message": "If an account exists for that email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(body: ResetPassword, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(body.token.strip(), settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(400, "Reset link has expired. Request a new one.")
    except jwt.PyJWTError:
        raise HTTPException(400, "Invalid reset token.")

    if payload.get("scope") != "password_reset":
        raise HTTPException(400, "Invalid reset token.")

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError):
        raise HTTPException(400, "Invalid reset token.")

    user = db.get(User, user_id)
    if not user or not user.password_hash:
        raise HTTPException(400, "Invalid reset token.")

    # Single-use guarantee: once password changes, the fingerprint no longer matches
    if payload.get("fp") != _password_fingerprint(user.password_hash):
        raise HTTPException(400, "This reset link has already been used.")

    user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True, "message": "Password reset. You can now sign in."}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
