"""Entry point: `streamlit run app.py`."""

from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Employee Management System",
    page_icon=str(Path(__file__).parent / "assets" / "logo.png"),
    layout="wide",
)

from ems.navigation import pages_for  # noqa: E402  (set_page_config must run first)
from ems.session import current_user, sign_out  # noqa: E402
from ems.ui import apply_global_style, asset  # noqa: E402

apply_global_style()
st.logo(asset("logo.png"), size="large")

user = current_user()
if user is not None:
    with st.sidebar:
        st.caption(f"Signed in as **{user.username}** · {user.role.label}")
        if st.button("Sign out", icon=":material/logout:", width="stretch"):
            sign_out()
            st.rerun()

st.navigation(pages_for(user)).run()
