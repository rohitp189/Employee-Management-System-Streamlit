"""Page registry: which pages each role can see."""

from __future__ import annotations

import streamlit as st

from ems.auth import Role, User
from ems.views import account, analytics, employee, home, hr, login, manager

HOME_PAGE = st.Page(home.page, title="Home", icon=":material/home:", url_path="home", default=True)
LOGIN_PAGE = st.Page(login.page, title="Sign in", icon=":material/login:", url_path="login")
ACCOUNT_PAGE = st.Page(account.page, title="My account", icon=":material/manage_accounts:", url_path="account")

ANALYTICS_PROJECTS = st.Page(
    analytics.projects, title="Project analytics", icon=":material/query_stats:", url_path="analytics-projects"
)
ANALYTICS_PAGES = {
    Role.HR: [
        st.Page(analytics.overview, title="Overview", icon=":material/insights:", url_path="analytics"),
        st.Page(analytics.workforce, title="Workforce", icon=":material/diversity_3:", url_path="analytics-workforce"),
        st.Page(analytics.salary, title="Salary", icon=":material/payments:", url_path="analytics-salary"),
        st.Page(
            analytics.attendance,
            title="Attendance trends",
            icon=":material/monitoring:",
            url_path="analytics-attendance",
        ),
        ANALYTICS_PROJECTS,
    ],
    Role.MANAGER: [ANALYTICS_PROJECTS],
}

ROLE_PAGES: dict[Role, list] = {
    Role.HR: [
        st.Page(hr.dashboard, title="Dashboard", icon=":material/dashboard:", url_path="hr-dashboard"),
        st.Page(hr.employees, title="Employees", icon=":material/groups:", url_path="employees"),
        st.Page(hr.departments, title="Departments and jobs", icon=":material/apartment:", url_path="departments"),
        st.Page(hr.attendance, title="Attendance", icon=":material/event_available:", url_path="attendance"),
        st.Page(hr.user_accounts, title="User accounts", icon=":material/key:", url_path="users"),
    ],
    Role.MANAGER: [
        st.Page(manager.projects, title="Projects", icon=":material/assignment:", url_path="projects"),
        st.Page(manager.assignments, title="Project teams", icon=":material/group_work:", url_path="teams"),
    ],
    Role.EMPLOYEE: [
        st.Page(employee.profile, title="My profile", icon=":material/person:", url_path="profile"),
        st.Page(employee.projects, title="My projects", icon=":material/assignment:", url_path="my-projects"),
        st.Page(
            employee.attendance, title="My attendance", icon=":material/event_available:", url_path="my-attendance"
        ),
    ],
}


def pages_for(user: User | None) -> dict[str, list]:
    if user is None:
        return {"": [HOME_PAGE, LOGIN_PAGE]}
    pages = {"": [HOME_PAGE], user.role.label: ROLE_PAGES[user.role]}
    if user.role in ANALYTICS_PAGES:
        pages["Analytics"] = ANALYTICS_PAGES[user.role]
    pages["Account"] = [ACCOUNT_PAGE]
    return pages
