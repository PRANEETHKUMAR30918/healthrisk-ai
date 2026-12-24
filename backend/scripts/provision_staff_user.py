"""Provision a privileged user from operator-supplied environment variables.

Run from the backend directory after database migrations:
    STAFF_EMAIL=... STAFF_FULL_NAME=... STAFF_PASSWORD=... STAFF_ROLE=clinician \
        python -m scripts.provision_staff_user

No default credentials are created. Keep STAFF_PASSWORD out of shell history
and never commit a populated environment file.
"""
import asyncio
import os
import re
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import AsyncSessionLocal
from app.models.user import User


ALLOWED_ROLES = {"clinician", "researcher", "admin"}


async def provision() -> None:
    email = os.environ.get("STAFF_EMAIL", "").strip().lower()
    full_name = os.environ.get("STAFF_FULL_NAME", "").strip()
    password = os.environ.get("STAFF_PASSWORD", "")
    role = os.environ.get("STAFF_ROLE", "clinician").strip().lower()

    if not email or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise SystemExit("STAFF_EMAIL must be a valid email address.")
    if not full_name:
        raise SystemExit("STAFF_FULL_NAME is required.")
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        raise SystemExit("STAFF_PASSWORD must be 12–72 UTF-8 bytes.")
    if role not in ALLOWED_ROLES:
        raise SystemExit(f"STAFF_ROLE must be one of: {', '.join(sorted(ALLOWED_ROLES))}.")

    async with AsyncSessionLocal() as db:
        existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if existing:
            raise SystemExit("A user with this email already exists; no changes were made.")

        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role=role,
            is_active=True,
        )
        db.add(user)
        await db.commit()
        print(f"Created {role} account for {email}.")


if __name__ == "__main__":
    try:
        asyncio.run(provision())
    except KeyboardInterrupt:
        sys.exit("Provisioning cancelled.")
