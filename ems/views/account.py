"""Account settings available to every signed-in user."""

from __future__ import annotations

import streamlit as st

from ems import auth
from ems.session import current_user
from ems.ui import show_errors
from ems.validation import validate_new_password


def page() -> None:
    user = current_user()
    st.title("My account")
    st.write(f"Signed in as **{user.username}** ({user.role.label}).")

    st.subheader("Change password")
    with st.form("change_password", clear_on_submit=True):
        current = st.text_input("Current password", type="password", autocomplete="current-password")
        new = st.text_input("New password", type="password", autocomplete="new-password")
        confirm = st.text_input("Confirm new password", type="password", autocomplete="new-password")
        submitted = st.form_submit_button("Update password", type="primary")

    if not submitted:
        return
    if show_errors(validate_new_password(new, confirm, auth.MIN_PASSWORD_LENGTH)):
        return
    if auth.change_password(user.user_id, current, new):
        st.success("Password updated.", icon=":material/check_circle:")
    else:
        st.error("Current password is incorrect.", icon=":material/error:")
