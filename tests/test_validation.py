from datetime import date

from ems import validation as v

VALID = dict(
    first_name="Asha",
    last_name="Rao",
    email="asha.rao@example.com",
    phone="+91 98765-43210",
    dob=date(1995, 5, 17),
    join_date=date(2024, 1, 2),
    salary=55000.0,
    today=date(2024, 6, 1),
)


def test_valid_employee_has_no_errors():
    assert v.validate_employee(**VALID) == []


def test_missing_fields_are_reported():
    errors = v.validate_employee(**{**VALID, "first_name": " ", "email": ""})
    assert "First name is required." in errors
    assert "Email is required." in errors


def test_bad_email_and_phone():
    errors = v.validate_employee(**{**VALID, "email": "not-an-email", "phone": "12ab"})
    assert any("Email" in e for e in errors)
    assert any("Mobile" in e for e in errors)


def test_employee_must_be_adult_on_joining():
    errors = v.validate_employee(**{**VALID, "dob": date(2010, 1, 1)})
    assert any("at least 18" in e for e in errors)


def test_negative_salary_rejected():
    assert "Salary cannot be negative." in v.validate_employee(**{**VALID, "salary": -1})


def test_age_on_birthday_boundary():
    assert v.age_on(date(2000, 6, 2), date(2018, 6, 1)) == 17
    assert v.age_on(date(2000, 6, 2), date(2018, 6, 2)) == 18


def test_normalise_phone():
    assert v.normalise_phone(" +91 98765-43210 ") == "+919876543210"


def test_new_password_rules():
    assert v.validate_new_password("abc", "abc", 6) == ["Password must be at least 6 characters."]
    assert v.validate_new_password("abcdef", "abcdeg", 6) == ["Passwords do not match."]
    assert v.validate_new_password("abcdef", "abcdef", 6) == []
