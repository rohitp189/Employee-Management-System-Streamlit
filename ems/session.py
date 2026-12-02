"""Helpers for the signed-in user stored in Streamlit session state."""

from __future__ import annotations

import streamlit as st

from ems.auth import Role, User

_USER_KEY = "user"


def current_user() -> User | None:
    return st.session_state.get(_USER_KEY)


def sign_in(user: User) -> None:
    st.session_state[_USER_KEY] = user


def sign_out() -> None:
    st.session_state.clear()


def require_role(*roles: Role) -> User:
    """Stop rendering the page unless the signed-in user has one of the given roles."""
    user = current_user()
    if user is None or user.role not in roles:
        st.error("You do not have access to this page.")
        st.stop()
    return user
