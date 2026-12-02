"""Password hashing and sign-in."""

from __future__ import annotations

import hmac
from dataclasses import dataclass
from enum import IntEnum

import bcrypt

from ems import db


class Role(IntEnum):
    """Values stored in `userlogin.Login_type`."""

    HR = 1
    MANAGER = 2
    EMPLOYEE = 3

    @property
    def label(self) -> str:
        return {Role.HR: "HR", Role.MANAGER: "Manager", Role.EMPLOYEE: "Employee"}[self]


@dataclass(frozen=True)
class User:
    user_id: int
    username: str
    role: Role
    emp_id: int | None = None
    manager_id: int | None = None


MIN_PASSWORD_LENGTH = 6


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def is_hashed(stored: str) -> bool:
    return stored.startswith(("$2a$", "$2b$", "$2y$"))


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a bcrypt hash, or a legacy plain-text value."""
    if is_hashed(stored):
        try:
            return bcrypt.checkpw(password.encode("utf-8"), stored.encode("utf-8"))
        except ValueError:
            return False
    return hmac.compare_digest(password.encode("utf-8"), stored.encode("utf-8"))


def authenticate(username: str, password: str) -> User | None:
    """Return the user for valid credentials, otherwise None."""
    username = username.strip()
    if not username or not password:
        return None

    row = db.fetch_one(
        "SELECT User_id, Username, Password, Login_type, Emp_id, Manager_id FROM userlogin WHERE Username = %s",
        (username,),
    )
    if row is None or not verify_password(password, row["Password"]):
        return None

    if not is_hashed(row["Password"]):
        # Upgrade legacy plain-text passwords the first time they are used.
        db.execute(
            "UPDATE userlogin SET Password = %s WHERE User_id = %s",
            (hash_password(password), row["User_id"]),
        )

    return User(
        user_id=row["User_id"],
        username=row["Username"],
        role=Role(row["Login_type"]),
        emp_id=row["Emp_id"],
        manager_id=row["Manager_id"],
    )


def change_password(user_id: int, current: str, new: str) -> bool:
    row = db.fetch_one("SELECT Password FROM userlogin WHERE User_id = %s", (user_id,))
    if row is None or not verify_password(current, row["Password"]):
        return False
    db.execute(
        "UPDATE userlogin SET Password = %s WHERE User_id = %s",
        (hash_password(new), user_id),
    )
    return True
