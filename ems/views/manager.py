"""Pages for managers."""

from __future__ import annotations

import streamlit as st

from ems import repository as repo
from ems.auth import Role
from ems.session import require_role
from ems.ui import MONEY, option_map, run_db_action, select_from, show_errors, show_table

PROJECT_COLUMNS = {
    "Project_id": "ID",
    "Project_name": "Project",
    "Timespan": "Timespan",
    "Budget": "Budget",
    "Status": "Status",
    "Team_size": "Team size",
}


def _project_options() -> dict[int, str]:
    return option_map(repo.list_projects(), "Project_id", lambda r: f"{r['Project_name']} (#{r['Project_id']})")


def projects() -> None:
    require_role(Role.MANAGER)
    st.title("Projects")

    show_table(
        repo.list_projects(),
        PROJECT_COLUMNS,
        empty_message="No projects yet.",
        column_config={"Budget": MONEY},
        download_name="projects.csv",
    )

    st.divider()
    add_tab, status_tab = st.tabs([":material/add: New project", ":material/sync: Update status"])

    with add_tab:
        with st.form("project_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            project_id = c1.number_input(
                "Project ID", min_value=1, step=1, value=repo.next_id("project", "Project_id", 2001)
            )
            name = c2.text_input("Project name")
            timespan = c1.text_input("Timespan", placeholder="e.g. 6 months")
            budget = c2.number_input("Budget", min_value=0.0, step=10000.0)
            status = st.selectbox("Status", repo.PROJECT_STATUSES)
            submitted = st.form_submit_button("Create project", type="primary")

        if submitted:
            errors = []
            if not name.strip():
                errors.append("Project name is required.")
            if not timespan.strip():
                errors.append("Timespan is required.")
            if not show_errors(errors) and run_db_action(
                lambda: repo.add_project(int(project_id), name, timespan, budget, status), f"Created {name}"
            ):
                st.rerun()

    with status_tab:
        options = _project_options()
        if not options:
            st.info("Create a project first.")
        else:
            with st.form("status_form"):
                project_id = select_from("Project", options)
                status = st.selectbox("New status", repo.PROJECT_STATUSES)
                submitted = st.form_submit_button("Update status", type="primary")
            if submitted and run_db_action(
                lambda: repo.set_project_status(project_id, status), f"{options[project_id]} is now {status}"
            ):
                st.rerun()


def assignments() -> None:
    user = require_role(Role.MANAGER)
    st.title("Project teams")

    only_mine = user.manager_id is not None and st.toggle("Only projects I assigned", value=True)
    rows = repo.list_assignments(user.manager_id if only_mine else None)
    show_table(
        rows,
        {
            "Project_name": "Project",
            "Status": "Status",
            "Employee": "Employee",
            "Emp_id": "Employee ID",
            "Manager_name": "Assigned by",
            "Budget": "Budget",
        },
        empty_message="No assignments yet.",
        column_config={"Budget": MONEY},
        download_name="assignments.csv",
    )

    st.divider()
    assign_tab, remove_tab = st.tabs([":material/group_add: Assign", ":material/group_remove: Remove"])

    projects = _project_options()
    employees = option_map(repo.employee_options(), "Emp_id", lambda r: f"{r['name']} (#{r['Emp_id']})")

    with assign_tab:
        if not projects or not employees:
            st.info("You need at least one project and one employee.")
        else:
            with st.form("assign_form"):
                project_id = select_from("Project", projects)
                emp_id = select_from("Employee", employees)
                manager_id = user.manager_id
                if manager_id is None:
                    managers = option_map(
                        repo.list_managers(), "Manager_id", lambda r: f"{r['Manager_name']} (#{r['Manager_id']})"
                    )
                    manager_id = select_from("Assigning manager", managers)
                submitted = st.form_submit_button("Assign", type="primary")
            if submitted and run_db_action(
                lambda: repo.assign_project(emp_id, project_id, manager_id),
                f"Assigned {employees[emp_id]} to {projects[project_id]}",
            ):
                st.rerun()

    with remove_tab:
        if not rows:
            st.info("There is nothing to remove.")
        else:
            pairs = {(r["Emp_id"], r["Project_id"]): f"{r['Employee']} from {r['Project_name']}" for r in rows}
            with st.form("unassign_form"):
                pair = select_from("Assignment", pairs)
                submitted = st.form_submit_button("Remove from project")
            if submitted and run_db_action(lambda: repo.unassign_project(*pair), f"Removed {pairs[pair]}"):
                st.rerun()
