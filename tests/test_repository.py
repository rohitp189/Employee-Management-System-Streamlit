"""Integration tests against a real MySQL database.

They run only when EMS_TEST_DATABASE is set, and they reload database/schema.sql and
database/seed.sql into that database first, so never point it at real data.

    EMS_TEST_DATABASE=ems_test EMS_DB_USER=... EMS_DB_PASSWORD=... pytest
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import mysql.connector
import pytest

from ems import auth, db
from ems import repository as repo
from scripts.setup_database import run_script

TEST_DB = os.getenv("EMS_TEST_DATABASE")
pytestmark = pytest.mark.skipif(not TEST_DB, reason="EMS_TEST_DATABASE is not set")

DATABASE_DIR = Path(__file__).resolve().parent.parent / "database"


@pytest.fixture(autouse=True)
def fresh_database(monkeypatch):
    monkeypatch.setenv("EMS_DB_DATABASE", TEST_DB)
    conn = mysql.connector.connect(
        host=os.getenv("EMS_DB_HOST", "localhost"),
        port=int(os.getenv("EMS_DB_PORT", "3306")),
        user=os.getenv("EMS_DB_USER", "root"),
        password=os.getenv("EMS_DB_PASSWORD", ""),
    )
    schema = (DATABASE_DIR / "schema.sql").read_text().replace("EmployeeDBMS", TEST_DB)
    run_script(conn, schema)
    conn.database = TEST_DB
    run_script(conn, (DATABASE_DIR / "seed.sql").read_text())
    conn.close()
    db.reset_pool()
    yield
    db.reset_pool()


def test_demo_accounts_sign_in_with_roles():
    hr = auth.authenticate("hr1", "123456")
    manager = auth.authenticate("mr1", "123456")
    employee = auth.authenticate("emp1", "123456")
    assert hr.role is auth.Role.HR
    assert manager.role is auth.Role.MANAGER and manager.manager_id == 101
    assert employee.role is auth.Role.EMPLOYEE and employee.emp_id == 1011
    assert auth.authenticate("hr1", "wrong") is None


def test_sql_injection_in_login_is_harmless():
    assert auth.authenticate("hr1' OR '1'='1", "' OR '1'='1") is None


def test_add_update_and_delete_employee():
    record = {
        "Emp_id": repo.next_id("employee", "Emp_id", 1001),
        "First_name": "O'Brien",
        "Last_name": "Test",
        "email": "obrien@example.com",
        "DOB": date(1990, 1, 1),
        "Gender": "Male",
        "mb_number": "+911112223334",
        "Join_date": date(2024, 1, 1),
        "Job_id": 101,
        "Dept_id": 3,
        "Salary": 50000,
    }
    repo.add_employee(record)
    assert repo.get_employee(record["Emp_id"])["First_name"] == "O'Brien"

    repo.update_employee({**record, "Salary": 65000})
    assert float(repo.get_employee(record["Emp_id"])["Salary"]) == 65000

    repo.mark_attendance(record["Emp_id"], date(2024, 2, 1), "Present")
    repo.delete_employee(record["Emp_id"])
    assert repo.get_employee(record["Emp_id"]) is None
    assert repo.attendance_for(record["Emp_id"]) == []


def test_duplicate_email_is_rejected():
    with pytest.raises(mysql.connector.IntegrityError):
        repo.add_employee(
            {
                "Emp_id": 5000,
                "First_name": "Dup",
                "Last_name": "Email",
                "email": "john.doe@example.com",
                "DOB": date(1990, 1, 1),
                "Gender": "Male",
                "mb_number": "+911112223334",
                "Join_date": date(2024, 1, 1),
                "Job_id": 101,
                "Dept_id": 3,
                "Salary": 1,
            }
        )


def test_marking_attendance_twice_replaces_the_entry():
    repo.mark_attendance(1001, date(2024, 9, 30), "Present")
    repo.mark_attendance(1001, date(2024, 9, 30), "Medical Leave")
    rows = repo.attendance_for(1001, date(2024, 9, 30), date(2024, 9, 30))
    assert [r["Status"] for r in rows] == ["Medical Leave"]


def test_assign_project_records_employee_job():
    repo.assign_project(1004, 2011, 101)
    mine = repo.list_assignments(101)
    assert {"Emp_id": 1004, "Project_id": 2011} in [{k: r[k] for k in ("Emp_id", "Project_id")} for r in mine]
    assert any(p["Project_id"] == 2011 for p in repo.projects_for_employee(1004))
    with pytest.raises(mysql.connector.IntegrityError):
        repo.assign_project(1004, 2011, 101)
    assert repo.unassign_project(1004, 2011) == 1


def test_project_status_must_be_known():
    assert repo.set_project_status(2001, "Completed") == 1
    with pytest.raises(ValueError):
        repo.set_project_status(2001, "Done; DROP TABLE project")


def test_dashboard_counts():
    counts = repo.dashboard_counts()
    assert counts["employees"] == 11
    assert counts["departments"] == 11


def test_create_and_delete_user():
    repo.create_user("new.hire", auth.hash_password("welcome1"), int(auth.Role.EMPLOYEE), 1003, None)
    assert repo.username_exists("new.hire")
    user = auth.authenticate("new.hire", "welcome1")
    assert user.emp_id == 1003
    assert repo.delete_user(user.user_id) == 1
