"""Input validation helpers. Each returns a list of human-readable error messages."""

from __future__ import annotations

import re
from datetime import date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
MIN_EMPLOYEE_AGE = 18


def required(**fields: str) -> list[str]:
    return [
        f"{name.replace('_', ' ').capitalize()} is required."
        for name, value in fields.items()
        if not str(value).strip()
    ]


def is_valid_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def is_valid_phone(value: str) -> bool:
    return bool(PHONE_RE.match(value.strip().replace(" ", "").replace("-", "")))


def normalise_phone(value: str) -> str:
    return value.strip().replace(" ", "").replace("-", "")


def age_on(born: date, on: date) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def validate_employee(
    *,
    first_name: str,
    last_name: str,
    email: str,
    phone: str,
    dob: date,
    join_date: date,
    salary: float,
    today: date | None = None,
) -> list[str]:
    today = today or date.today()
    errors = required(first_name=first_name, last_name=last_name, email=email, mobile_number=phone)

    if email.strip() and not is_valid_email(email):
        errors.append("Email address is not valid.")
    if phone.strip() and not is_valid_phone(phone):
        errors.append("Mobile number must be 7 to 15 digits, optionally starting with +.")
    if dob >= today:
        errors.append("Date of birth must be in the past.")
    elif age_on(dob, join_date) < MIN_EMPLOYEE_AGE:
        errors.append(f"Employee must be at least {MIN_EMPLOYEE_AGE} years old on the joining date.")
    if join_date < dob:
        errors.append("Joining date cannot be before date of birth.")
    if salary < 0:
        errors.append("Salary cannot be negative.")
    return errors


def validate_new_password(password: str, confirm: str, min_length: int) -> list[str]:
    errors = []
    if len(password) < min_length:
        errors.append(f"Password must be at least {min_length} characters.")
    if password != confirm:
        errors.append("Passwords do not match.")
    return errors
