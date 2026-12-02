"""All SQL used by the app. Every query is parameterised."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

from ems import db

Row = dict[str, Any]

PROJECT_STATUSES = ["Created", "In Progress", "Completed", "Delayed", "Cancelled", "On Hold"]
ATTENDANCE_STATUSES = ["Present", "Absent", "Personal Leave", "Medical Leave", "Business Trip"]
GENDERS = ["Male", "Female", "Other"]


def next_id(table: str, column: str, start: int) -> int:
    """Suggest the next free numeric id for tables that do not auto-increment."""
    allowed = {
        ("employee", "Emp_id"),
        ("department", "Dept_id"),
        ("job", "Job_id"),
        ("project", "Project_id"),
        ("manager", "Manager_id"),
    }
    if (table, column) not in allowed:
        raise ValueError(f"Unsupported id column {table}.{column}")
    current = db.fetch_value(f"SELECT MAX({column}) AS max_id FROM {table}")
    return max(int(current or 0) + 1, start)


# Dashboard -----------------------------------------------------------------


def dashboard_counts() -> Row:
    return db.fetch_one(
        """
        SELECT
          (SELECT COUNT(*) FROM employee)   AS employees,
          (SELECT COUNT(*) FROM department) AS departments,
          (SELECT COUNT(*) FROM project WHERE Status IN ('Created', 'In Progress', 'Delayed', 'On Hold'))
                                            AS active_projects,
          (SELECT COUNT(*) FROM attendance WHERE Date = CURDATE() AND Status = 'Present')
                                            AS present_today
        """
    )


def headcount_by_department() -> list[Row]:
    return db.fetch_all(
        """
        SELECT d.Dept_name AS department, COUNT(e.Emp_id) AS employees
        FROM department d
        LEFT JOIN employee e ON e.Dept_id = d.Dept_id
        GROUP BY d.Dept_id, d.Dept_name
        ORDER BY employees DESC, d.Dept_name
        """
    )


def projects_by_status() -> list[Row]:
    return db.fetch_all(
        "SELECT Status AS status, COUNT(*) AS projects FROM project GROUP BY Status ORDER BY projects DESC"
    )


# Employees -----------------------------------------------------------------

EMPLOYEE_SELECT = """
    SELECT e.Emp_id, e.First_name, e.Last_name, e.email, e.DOB, e.Gender, e.mb_number,
           e.Join_date, e.Job_id, j.Job_desig, e.Dept_id, d.Dept_name, e.Salary
    FROM employee e
    LEFT JOIN job j ON j.Job_id = e.Job_id
    LEFT JOIN department d ON d.Dept_id = e.Dept_id
"""


def list_employees(search: str = "", dept_id: int | None = None) -> list[Row]:
    sql = EMPLOYEE_SELECT + " WHERE 1 = 1"
    params: list[Any] = []
    if search.strip():
        like = f"%{search.strip()}%"
        sql += (
            " AND (CONCAT(e.First_name, ' ', e.Last_name) LIKE %s OR e.email LIKE %s OR CAST(e.Emp_id AS CHAR) LIKE %s)"
        )
        params += [like, like, like]
    if dept_id is not None:
        sql += " AND e.Dept_id = %s"
        params.append(dept_id)
    return db.fetch_all(sql + " ORDER BY e.Emp_id", params)


def get_employee(emp_id: int) -> Row | None:
    return db.fetch_one(EMPLOYEE_SELECT + " WHERE e.Emp_id = %s", (emp_id,))


def employee_options() -> list[Row]:
    return db.fetch_all(
        "SELECT Emp_id, CONCAT(First_name, ' ', Last_name) AS name, Job_id FROM employee ORDER BY First_name, Last_name"
    )


def add_employee(emp: Row) -> None:
    db.execute(
        """
        INSERT INTO employee
          (Emp_id, First_name, Last_name, email, DOB, Gender, mb_number, Join_date, Job_id, Dept_id, Salary)
        VALUES
          (%(Emp_id)s, %(First_name)s, %(Last_name)s, %(email)s, %(DOB)s, %(Gender)s, %(mb_number)s,
           %(Join_date)s, %(Job_id)s, %(Dept_id)s, %(Salary)s)
        """,
        emp,
    )


def update_employee(emp: Row) -> None:
    db.execute(
        """
        UPDATE employee SET
          First_name = %(First_name)s, Last_name = %(Last_name)s, email = %(email)s, DOB = %(DOB)s,
          Gender = %(Gender)s, mb_number = %(mb_number)s, Join_date = %(Join_date)s,
          Job_id = %(Job_id)s, Dept_id = %(Dept_id)s, Salary = %(Salary)s
        WHERE Emp_id = %(Emp_id)s
        """,
        emp,
    )


def delete_employee(emp_id: int) -> None:
    db.execute("DELETE FROM employee WHERE Emp_id = %s", (emp_id,))


# Departments, jobs and managers -------------------------------------------


def list_departments() -> list[Row]:
    return db.fetch_all(
        """
        SELECT d.Dept_id, d.Dept_name, d.Manager_id, m.Manager_name, COUNT(e.Emp_id) AS Employees
        FROM department d
        LEFT JOIN manager m ON m.Manager_id = d.Manager_id
        LEFT JOIN employee e ON e.Dept_id = d.Dept_id
        GROUP BY d.Dept_id, d.Dept_name, d.Manager_id, m.Manager_name
        ORDER BY d.Dept_id
        """
    )


def add_department(dept_id: int, name: str, manager_id: int | None) -> None:
    db.execute(
        "INSERT INTO department (Dept_id, Dept_name, Manager_id) VALUES (%s, %s, %s)",
        (dept_id, name.strip(), manager_id),
    )


def list_jobs() -> list[Row]:
    return db.fetch_all(
        """
        SELECT j.Job_id, j.Job_desig, j.Dept_id, d.Dept_name
        FROM job j LEFT JOIN department d ON d.Dept_id = j.Dept_id
        ORDER BY j.Job_id
        """
    )


def add_job(job_id: int, designation: str, dept_id: int) -> None:
    db.execute(
        "INSERT INTO job (Job_id, Job_desig, Dept_id) VALUES (%s, %s, %s)",
        (job_id, designation.strip(), dept_id),
    )


def list_managers() -> list[Row]:
    return db.fetch_all("SELECT Manager_id, Manager_name FROM manager ORDER BY Manager_name")


# Projects ------------------------------------------------------------------


def list_projects() -> list[Row]:
    return db.fetch_all(
        """
        SELECT p.Project_id, p.Project_name, p.Timespan, p.Budget, p.Status,
               COUNT(a.Emp_id) AS Team_size
        FROM project p
        LEFT JOIN assigned_project a ON a.Project_id = p.Project_id
        GROUP BY p.Project_id, p.Project_name, p.Timespan, p.Budget, p.Status
        ORDER BY p.Project_id
        """
    )


def add_project(project_id: int, name: str, timespan: str, budget: float, status: str) -> None:
    db.execute(
        "INSERT INTO project (Project_id, Project_name, Timespan, Budget, Status) VALUES (%s, %s, %s, %s, %s)",
        (project_id, name.strip(), timespan.strip(), budget, status),
    )


def set_project_status(project_id: int, status: str) -> int:
    if status not in PROJECT_STATUSES:
        raise ValueError(f"Unknown project status: {status}")
    return db.execute("UPDATE project SET Status = %s WHERE Project_id = %s", (status, project_id))


def assign_project(emp_id: int, project_id: int, manager_id: int) -> None:
    """Assign an employee to a project, recording the employee's current job."""
    db.execute(
        """
        INSERT INTO assigned_project (Emp_id, Job_id, Project_id, Manager_id)
        SELECT e.Emp_id, e.Job_id, %s, %s FROM employee e WHERE e.Emp_id = %s
        """,
        (project_id, manager_id, emp_id),
    )


def unassign_project(emp_id: int, project_id: int) -> int:
    return db.execute("DELETE FROM assigned_project WHERE Emp_id = %s AND Project_id = %s", (emp_id, project_id))


def list_assignments(manager_id: int | None = None) -> list[Row]:
    sql = """
        SELECT a.Emp_id, CONCAT(e.First_name, ' ', e.Last_name) AS Employee,
               a.Project_id, p.Project_name, p.Timespan, p.Budget, p.Status,
               a.Manager_id, m.Manager_name
        FROM assigned_project a
        JOIN project p ON p.Project_id = a.Project_id
        LEFT JOIN employee e ON e.Emp_id = a.Emp_id
        LEFT JOIN manager m ON m.Manager_id = a.Manager_id
    """
    params: tuple = ()
    if manager_id is not None:
        sql += " WHERE a.Manager_id = %s"
        params = (manager_id,)
    return db.fetch_all(sql + " ORDER BY a.Project_id, a.Emp_id", params)


def projects_for_employee(emp_id: int) -> list[Row]:
    return db.fetch_all(
        """
        SELECT p.Project_id, p.Project_name, p.Timespan, p.Budget, p.Status, m.Manager_name
        FROM assigned_project a
        JOIN project p ON p.Project_id = a.Project_id
        LEFT JOIN manager m ON m.Manager_id = a.Manager_id
        WHERE a.Emp_id = %s
        ORDER BY p.Project_id
        """,
        (emp_id,),
    )


# Attendance ----------------------------------------------------------------


def mark_attendance(emp_id: int, day: date, status: str) -> None:
    """Record attendance for a day, replacing any earlier entry for the same day."""
    if status not in ATTENDANCE_STATUSES:
        raise ValueError(f"Unknown attendance status: {status}")
    db.execute(
        """
        INSERT INTO attendance (Emp_id, Date, Status) VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE Status = VALUES(Status)
        """,
        (emp_id, day, status),
    )


def attendance_for(emp_id: int | None = None, start: date | None = None, end: date | None = None) -> list[Row]:
    sql = """
        SELECT a.Emp_id, CONCAT(e.First_name, ' ', e.Last_name) AS Employee, a.Date, a.Status
        FROM attendance a
        LEFT JOIN employee e ON e.Emp_id = a.Emp_id
        WHERE 1 = 1
    """
    params: list[Any] = []
    if emp_id is not None:
        sql += " AND a.Emp_id = %s"
        params.append(emp_id)
    if start is not None:
        sql += " AND a.Date >= %s"
        params.append(start)
    if end is not None:
        sql += " AND a.Date <= %s"
        params.append(end)
    return db.fetch_all(sql + " ORDER BY a.Date DESC, a.Emp_id", params)


# User accounts -------------------------------------------------------------


def list_users() -> list[Row]:
    return db.fetch_all(
        """
        SELECT u.User_id, u.Username, u.Login_type, u.Emp_id,
               CONCAT(e.First_name, ' ', e.Last_name) AS Employee,
               u.Manager_id, m.Manager_name
        FROM userlogin u
        LEFT JOIN employee e ON e.Emp_id = u.Emp_id
        LEFT JOIN manager m ON m.Manager_id = u.Manager_id
        ORDER BY u.Username
        """
    )


def username_exists(username: str) -> bool:
    return db.fetch_one("SELECT 1 AS found FROM userlogin WHERE Username = %s", (username.strip(),)) is not None


def create_user(username: str, password_hash: str, login_type: int, emp_id: int | None, manager_id: int | None) -> None:
    db.execute(
        "INSERT INTO userlogin (Username, Password, Login_type, Emp_id, Manager_id) VALUES (%s, %s, %s, %s, %s)",
        (username.strip(), password_hash, login_type, emp_id, manager_id),
    )


def delete_user(user_id: int) -> int:
    return db.execute("DELETE FROM userlogin WHERE User_id = %s", (user_id,))


# Analysis ------------------------------------------------------------------


def analysis_frames() -> dict[str, pd.DataFrame]:
    """Load every table needed for analysis as typed pandas DataFrames."""
    employees = pd.DataFrame(
        db.fetch_all(
            """
            SELECT e.Emp_id, e.First_name, e.Last_name, e.Gender, e.DOB, e.Join_date,
                   e.Job_id, j.Job_desig, e.Dept_id, d.Dept_name, e.Salary
            FROM employee e
            LEFT JOIN job j ON j.Job_id = e.Job_id
            LEFT JOIN department d ON d.Dept_id = e.Dept_id
            """
        ),
        columns=[
            "Emp_id",
            "First_name",
            "Last_name",
            "Gender",
            "DOB",
            "Join_date",
            "Job_id",
            "Job_desig",
            "Dept_id",
            "Dept_name",
            "Salary",
        ],
    )
    attendance = pd.DataFrame(
        db.fetch_all("SELECT Emp_id, Date, Status FROM attendance"), columns=["Emp_id", "Date", "Status"]
    )
    projects = pd.DataFrame(
        db.fetch_all("SELECT Project_id, Project_name, Timespan, Budget, Status FROM project"),
        columns=["Project_id", "Project_name", "Timespan", "Budget", "Status"],
    )
    assignments = pd.DataFrame(
        db.fetch_all("SELECT Emp_id, Job_id, Project_id, Manager_id FROM assigned_project"),
        columns=["Emp_id", "Job_id", "Project_id", "Manager_id"],
    )

    for column in ("DOB", "Join_date"):
        employees[column] = pd.to_datetime(employees[column])
    employees["Salary"] = employees["Salary"].astype(float)
    attendance["Date"] = pd.to_datetime(attendance["Date"])
    projects["Budget"] = projects["Budget"].astype(float)
    return {"employees": employees, "attendance": attendance, "projects": projects, "assignments": assignments}
