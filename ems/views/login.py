"""Sign-in page. The user's role is read from their account, so there is one form for everyone."""

from __future__ import annotations

import streamlit as st

from ems import auth
from ems.db import DatabaseError
from ems.session import sign_in


def page() -> None:
    _, centre, _ = st.columns([1, 2, 1])
    with centre:
        st.title("Sign in")
        st.caption("HR, managers and employees all sign in here.")

        with st.form("login_form"):
            username = st.text_input("Username", autocomplete="username")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

        if not submitted:
            return

        try:
            user = auth.authenticate(username, password)
        except DatabaseError as exc:
            st.error(str(exc), icon=":material/cloud_off:")
            return

        if user is None:
            st.error("Incorrect username or password.", icon=":material/error:")
            return

        sign_in(user)
        st.rerun()
