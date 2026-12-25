"""Usage: python -m app.make_admin you@example.com   (register the account first)"""
import sys

from sqlalchemy import select

from .database import SessionLocal
from .models import User

with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
    if not user:
        sys.exit("No account with that email.")
    user.role = "admin"
    db.commit()
    print("Done.")
