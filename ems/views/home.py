"""Public landing page."""

from __future__ import annotations

import streamlit as st

from ems.session import current_user
from ems.ui import asset


def page() -> None:
    st.image(asset("banner.png"))
    st.header("Welcome")
    st.write("One place for HR, managers and employees to manage people, departments, projects and attendance.")

    col_hr, col_manager, col_employee = st.columns(3)
    with col_hr, st.container(border=True):
        st.markdown("#### :material/badge: HR")
        st.caption("Manage employees, departments, jobs, attendance and user accounts.")
    with col_manager, st.container(border=True):
        st.markdown("#### :material/assignment: Managers")
        st.caption("Create projects, build teams and keep project status up to date.")
    with col_employee, st.container(border=True):
        st.markdown("#### :material/person: Employees")
        st.caption("See your projects, mark attendance and review your history.")

    if current_user() is None:
        from ems.navigation import LOGIN_PAGE

        st.page_link(LOGIN_PAGE, label="Sign in to get started", icon=":material/login:")

    st.video(asset("intro.mp4"))
    st.caption("Developed by Rohit Pawra")
