"""Pages for HR users."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from ems import auth
from ems import repository as repo
from ems.auth import Role
from ems.session import require_role
from ems.ui import DATE, MONEY, option_map, run_db_action, select_from, show_errors, show_table
from ems.validation import normalise_phone, validate_employee, validate_new_password

EARLIEST_DOB = date(1940, 1, 1)
PRIMARY = "#5C42FF"

EMPLOYEE_COLUMNS = {
    "Emp_id": "ID",
    "First_name": "First name",
    "Last_name": "Last name",
    "email": "Email",
    "mb_number": "Mobile",
    "Gender": "Gender",
    "DOB": "Date of birth",
    "Join_date": "Joined",
    "Job_desig": "Job",
    "Dept_name": "Department",
    "Salary": "Salary",
}


def _lookups() -> tuple[dict[int, str], dict[int, str]]:
    jobs = option_map(repo.list_jobs(), "Job_id", lambda r: f"{r['Job_desig']} (#{r['Job_id']})")
    depts = option_map(repo.list_departments(), "Dept_id", lambda r: f"{r['Dept_name']} (#{r['Dept_id']})")
    return jobs, depts


def dashboard() -> None:
    require_role(Role.HR)
    st.title("HR dashboard")

    counts = repo.dashboard_counts()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Employees", counts["employees"])
    c2.metric("Departments", counts["departments"])
    c3.metric("Active projects", counts["active_projects"])
    c4.metric("Present today", counts["present_today"])

    left, right = st.columns(2)
    with left:
        st.subheader("Headcount by department")
        headcount = pd.DataFrame(repo.headcount_by_department())
        if not headcount.empty:
            st.bar_chart(headcount, x="department", y="employees", x_label="", y_label="Employees", color=PRIMARY)
    with right:
        st.subheader("Projects by status")
        statuses = pd.DataFrame(repo.projects_by_status())
        if not statuses.empty:
            st.bar_chart(statuses, x="status", y="projects", x_label="", y_label="Projects", color=PRIMARY)


def employees() -> None:
    require_role(Role.HR)
    st.title("Employees")

    jobs, depts = _lookups()
    search_col, dept_col = st.columns([2, 1])
    search = search_col.text_input("Search", placeholder="Name, email or ID")
    dept_filter = dept_col.selectbox(
        "Department", [None, *depts], format_func=lambda d: "All departments" if d is None else depts[d]
    )

    show_table(
        repo.list_employees(search, dept_filter),
        EMPLOYEE_COLUMNS,
        empty_message="No employees match your filters.",
        column_config={"Salary": MONEY, "Date of birth": DATE, "Joined": DATE},
        download_name="employees.csv",
    )

    st.divider()
    add_tab, edit_tab = st.tabs([":material/person_add: Add employee", ":material/edit: Edit or remove"])
    with add_tab:
        _employee_form(jobs, depts)
    with edit_tab:
        _edit_employee(jobs, depts)


def _employee_form(jobs: dict[int, str], depts: dict[int, str], existing: dict | None = None) -> None:
    if not jobs or not depts:
        st.warning("Add at least one department and one job first.")
        return

    editing = existing is not None
    e = existing or {}
    key = f"employee_form_{e.get('Emp_id', 'new')}"

    with st.form(key, clear_on_submit=not editing):
        c1, c2 = st.columns(2)
        emp_id = c1.number_input(
            "Employee ID",
            min_value=1,
            step=1,
            value=e.get("Emp_id") or repo.next_id("employee", "Emp_id", 1001),
            disabled=editing,
        )
        gender = c2.selectbox(
            "Gender", repo.GENDERS, index=repo.GENDERS.index(e["Gender"]) if e.get("Gender") in repo.GENDERS else 0
        )
        first_name = c1.text_input("First name", value=e.get("First_name", ""))
        last_name = c2.text_input("Last name", value=e.get("Last_name", ""))
        email = c1.text_input("Email", value=e.get("email", ""))
        phone = c2.text_input("Mobile number", value=e.get("mb_number", ""), placeholder="+911234567890")
        dob = c1.date_input(
            "Date of birth",
            value=e.get("DOB", date(1995, 1, 1)),
            min_value=EARLIEST_DOB,
            max_value=date.today(),
        )
        join_date = c2.date_input("Joining date", value=e.get("Join_date", date.today()), min_value=EARLIEST_DOB)
        job_ids, dept_ids = list(jobs), list(depts)
        job_id = c1.selectbox(
            "Job",
            job_ids,
            format_func=jobs.get,
            index=job_ids.index(e["Job_id"]) if e.get("Job_id") in jobs else 0,
        )
        dept_id = c2.selectbox(
            "Department",
            dept_ids,
            format_func=depts.get,
            index=dept_ids.index(e["Dept_id"]) if e.get("Dept_id") in depts else 0,
        )
        salary = st.number_input("Salary", min_value=0.0, step=1000.0, value=float(e.get("Salary", 0.0)))
        submitted = st.form_submit_button("Save changes" if editing else "Add employee", type="primary")

    if not submitted:
        return

    errors = validate_employee(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        dob=dob,
        join_date=join_date,
        salary=salary,
    )
    if show_errors(errors):
        return

    record = {
        "Emp_id": int(emp_id),
        "First_name": first_name.strip(),
        "Last_name": last_name.strip(),
        "email": email.strip().lower(),
        "DOB": dob,
        "Gender": gender,
        "mb_number": normalise_phone(phone),
        "Join_date": join_date,
        "Job_id": job_id,
        "Dept_id": dept_id,
        "Salary": salary,
    }
    if editing:
        if run_db_action(lambda: repo.update_employee(record), "Employee updated"):
            st.rerun()
    elif run_db_action(lambda: repo.add_employee(record), f"Added {first_name} {last_name}"):
        st.rerun()


def _edit_employee(jobs: dict[int, str], depts: dict[int, str]) -> None:
    options = option_map(repo.employee_options(), "Emp_id", lambda r: f"{r['name']} (#{r['Emp_id']})")
    if not options:
        st.info("There are no employees yet.")
        return

    emp_id = select_from("Employee", options, index=None, placeholder="Choose an employee")
    if emp_id is None:
        return

    employee = repo.get_employee(emp_id)
    if employee is None:
        st.warning("That employee no longer exists.")
        return

    _employee_form(jobs, depts, employee)

    with st.expander("Remove employee", icon=":material/delete:"):
        st.warning(
            "This permanently deletes the employee together with their attendance, "
            "project assignments and login account."
        )
        confirm = st.checkbox(f"Yes, remove {employee['First_name']} {employee['Last_name']}")
        if st.button("Remove employee", disabled=not confirm) and run_db_action(
            lambda: repo.delete_employee(emp_id), "Employee removed"
        ):
            st.rerun()


def departments() -> None:
    require_role(Role.HR)
    st.title("Departments and jobs")

    dept_tab, job_tab = st.tabs([":material/apartment: Departments", ":material/work: Jobs"])

    with dept_tab:
        show_table(
            repo.list_departments(),
            {"Dept_id": "ID", "Dept_name": "Department", "Manager_name": "Manager", "Employees": "Employees"},
            empty_message="No departments yet.",
        )
        managers = option_map(repo.list_managers(), "Manager_id", lambda r: f"{r['Manager_name']} (#{r['Manager_id']})")
        st.subheader("Add department")
        with st.form("dept_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            dept_id = c1.number_input(
                "Department ID", min_value=1, step=1, value=repo.next_id("department", "Dept_id", 1)
            )
            name = c2.text_input("Department name")
            manager_id = st.selectbox(
                "Manager", [None, *managers], format_func=lambda m: "No manager yet" if m is None else managers[m]
            )
            submitted = st.form_submit_button("Add department", type="primary")
        name_errors = ["Department name is required."] if submitted and not name.strip() else []
        if (
            submitted
            and not show_errors(name_errors)
            and run_db_action(lambda: repo.add_department(int(dept_id), name, manager_id), f"Added {name}")
        ):
            st.rerun()

    with job_tab:
        show_table(
            repo.list_jobs(),
            {"Job_id": "ID", "Job_desig": "Designation", "Dept_name": "Department"},
            empty_message="No jobs yet.",
        )
        _, depts = _lookups()
        st.subheader("Add job")
        if not depts:
            st.warning("Add a department first.")
            return
        with st.form("job_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            job_id = c1.number_input("Job ID", min_value=1, step=1, value=repo.next_id("job", "Job_id", 101))
            designation = c2.text_input("Designation")
            dept_id = st.selectbox("Department", list(depts), format_func=depts.get)
            submitted = st.form_submit_button("Add job", type="primary")
        designation_errors = ["Designation is required."] if submitted and not designation.strip() else []
        if (
            submitted
            and not show_errors(designation_errors)
            and run_db_action(lambda: repo.add_job(int(job_id), designation, dept_id), f"Added {designation}")
        ):
            st.rerun()


def attendance() -> None:
    require_role(Role.HR)
    st.title("Attendance")

    employees = option_map(repo.employee_options(), "Emp_id", lambda r: f"{r['name']} (#{r['Emp_id']})")
    c1, c2 = st.columns([2, 1])
    emp_id = c1.selectbox(
        "Employee", [None, *employees], format_func=lambda e: "All employees" if e is None else employees[e]
    )
    period = c2.date_input("Period", value=(date.today() - timedelta(days=30), date.today()))
    start, end = (period[0], period[-1]) if period else (None, None)

    rows = repo.attendance_for(emp_id, start, end)
    if rows:
        summary = pd.DataFrame(rows)["Status"].value_counts()
        cols = st.columns(len(repo.ATTENDANCE_STATUSES))
        for col, status in zip(cols, repo.ATTENDANCE_STATUSES, strict=True):
            col.metric(status, int(summary.get(status, 0)))

    show_table(
        rows,
        {"Date": "Date", "Emp_id": "ID", "Employee": "Employee", "Status": "Status"},
        empty_message="No attendance recorded for this selection.",
        column_config={"Date": DATE},
        download_name="attendance.csv",
    )


def user_accounts() -> None:
    require_role(Role.HR)
    st.title("User accounts")

    users = repo.list_users()
    for row in users:
        row["Role"] = Role(row["Login_type"]).label
        row["Linked to"] = row["Employee"] or row["Manager_name"] or ""
    show_table(users, {"Username": "Username", "Role": "Role", "Linked to": "Linked to"})

    st.subheader("Create account")
    role = st.segmented_control(
        "Role", list(Role), format_func=lambda r: r.label, default=Role.EMPLOYEE, selection_mode="single"
    )
    if role is None:
        return

    employees = option_map(repo.employee_options(), "Emp_id", lambda r: f"{r['name']} (#{r['Emp_id']})")
    managers = option_map(repo.list_managers(), "Manager_id", lambda r: f"{r['Manager_name']} (#{r['Manager_id']})")

    with st.form("user_form", clear_on_submit=True):
        username = st.text_input("Username")
        emp_id = manager_id = None
        if role is Role.EMPLOYEE:
            emp_id = select_from("Employee", employees)
        elif role is Role.MANAGER:
            manager_id = select_from("Manager", managers)
        password = st.text_input("Temporary password", type="password", autocomplete="new-password")
        confirm = st.text_input("Confirm password", type="password", autocomplete="new-password")
        submitted = st.form_submit_button("Create account", type="primary")

    if submitted:
        errors = [] if username.strip() else ["Username is required."]
        errors += validate_new_password(password, confirm, auth.MIN_PASSWORD_LENGTH)
        if role is Role.EMPLOYEE and emp_id is None:
            errors.append("Choose the employee this account belongs to.")
        if role is Role.MANAGER and manager_id is None:
            errors.append("Choose the manager this account belongs to.")
        if username.strip() and repo.username_exists(username):
            errors.append("That username is already taken.")
        if not show_errors(errors) and run_db_action(
            lambda: repo.create_user(username, auth.hash_password(password), int(role), emp_id, manager_id),
            f"Created account {username.strip()}",
        ):
            st.rerun()

    if users:
        st.subheader("Delete account")
        accounts = option_map(users, "User_id", lambda r: f"{r['Username']} ({r['Role']})")
        with st.form("delete_user_form"):
            user_id = select_from("Account", accounts)
            confirm_delete = st.checkbox("I understand this account will no longer be able to sign in")
            submitted_delete = st.form_submit_button("Delete account")
        if submitted_delete:
            if not confirm_delete:
                st.error("Tick the confirmation box to delete the account.")
            elif user_id == require_role(Role.HR).user_id:
                st.error("You cannot delete the account you are signed in with.")
            elif run_db_action(lambda: repo.delete_user(user_id), "Account deleted"):
                st.rerun()
