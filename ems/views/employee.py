"""Pages for employees. Every page shows only the signed-in employee's own data."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from ems import repository as repo
from ems.auth import Role, User
from ems.session import require_role
from ems.ui import DATE, MONEY, run_db_action, show_table


def _employee_user() -> User:
    user = require_role(Role.EMPLOYEE)
    if user.emp_id is None:
        st.warning("Your account is not linked to an employee record yet. Please ask HR to link it.")
        st.stop()
    return user


def profile() -> None:
    user = _employee_user()
    emp = repo.get_employee(user.emp_id)
    if emp is None:
        st.error("Your employee record could not be found. Please contact HR.")
        return

    st.title(f"Hello, {emp['First_name']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Employee ID", emp["Emp_id"])
    c2.metric("Department", emp["Dept_name"] or "-")
    c3.metric("Role", emp["Job_desig"] or "-")

    with st.container(border=True):
        left, right = st.columns(2)
        left.markdown(f"**Name**  \n{emp['First_name']} {emp['Last_name']}")
        left.markdown(f"**Email**  \n{emp['email']}")
        left.markdown(f"**Mobile**  \n{emp['mb_number']}")
        right.markdown(f"**Date of birth**  \n{emp['DOB']:%d %b %Y}")
        right.markdown(f"**Joined**  \n{emp['Join_date']:%d %b %Y}")
        right.markdown(f"**Gender**  \n{emp['Gender']}")


def projects() -> None:
    user = _employee_user()
    st.title("My projects")
    show_table(
        repo.projects_for_employee(user.emp_id),
        {
            "Project_id": "ID",
            "Project_name": "Project",
            "Status": "Status",
            "Timespan": "Timespan",
            "Budget": "Budget",
            "Manager_name": "Manager",
        },
        empty_message="You have not been assigned to any projects yet.",
        column_config={"Budget": MONEY},
    )


def attendance() -> None:
    user = _employee_user()
    st.title("My attendance")

    with st.form("mark_attendance"):
        c1, c2 = st.columns(2)
        day = c1.date_input("Date", value=date.today(), max_value=date.today())
        status = c2.selectbox("Status", repo.ATTENDANCE_STATUSES)
        submitted = st.form_submit_button("Mark attendance", type="primary")
    st.caption("Marking a day again replaces the earlier entry.")

    if submitted and run_db_action(
        lambda: repo.mark_attendance(user.emp_id, day, status), f"Marked {status} for {day:%d %b %Y}"
    ):
        st.rerun()

    rows = repo.attendance_for(user.emp_id)
    if rows:
        summary = pd.DataFrame(rows)["Status"].value_counts()
        cols = st.columns(len(repo.ATTENDANCE_STATUSES))
        for col, label in zip(cols, repo.ATTENDANCE_STATUSES, strict=True):
            col.metric(label, int(summary.get(label, 0)))

    show_table(
        rows,
        {"Date": "Date", "Status": "Status"},
        empty_message="No attendance recorded yet.",
        column_config={"Date": DATE},
        download_name="my_attendance.csv",
    )
