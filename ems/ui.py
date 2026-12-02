"""Shared Streamlit UI helpers."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import mysql.connector
import pandas as pd
import streamlit as st

from ems.db import DatabaseError

ASSETS = Path(__file__).resolve().parent.parent / "assets"

MONEY = st.column_config.NumberColumn(format="₹ %.2f")
DATE = st.column_config.DateColumn(format="DD MMM YYYY")


def asset(name: str) -> str:
    return str(ASSETS / name)


def apply_global_style() -> None:
    st.markdown(
        """
        <style>
        [data-testid="stMetric"] {
            background: var(--secondary-background-color);
            border-radius: 12px;
            padding: 0.75rem 1rem;
        }
        video, [data-testid="stImage"] img { border-radius: 14px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def show_table(
    rows: list[dict[str, Any]],
    columns: dict[str, str],
    *,
    empty_message: str = "Nothing to show yet.",
    column_config: dict[str, Any] | None = None,
    download_name: str | None = None,
) -> pd.DataFrame:
    """Render rows as a dataframe with friendly column names and an optional CSV download."""
    if not rows:
        st.info(empty_message)
        return pd.DataFrame(columns=list(columns.values()))

    df = pd.DataFrame(rows)[list(columns)].rename(columns=columns)
    st.dataframe(df, hide_index=True, column_config=column_config)
    if download_name:
        st.download_button(
            "Download CSV",
            df.to_csv(index=False).encode("utf-8"),
            file_name=download_name,
            mime="text/csv",
            icon=":material/download:",
        )
    return df


def option_map(rows: Iterable[dict[str, Any]], key: str, label: Callable[[dict[str, Any]], str]) -> dict[Any, str]:
    """Build {id: label} for use with a selectbox's format_func."""
    return {row[key]: label(row) for row in rows}


def select_from(label: str, options: dict[Any, str], **kwargs: Any) -> Any:
    return st.selectbox(label, list(options), format_func=lambda value: options.get(value, str(value)), **kwargs)


def show_errors(errors: list[str]) -> bool:
    """Show validation errors; return True when there were any."""
    for message in errors:
        st.error(message, icon=":material/error:")
    return bool(errors)


def run_db_action(action: Callable[[], Any], success: str) -> bool:
    """Run a write action, turning database errors into readable messages."""
    try:
        action()
    except mysql.connector.IntegrityError as exc:
        if exc.errno == 1062:
            st.error("A record with the same ID or unique value already exists.", icon=":material/error:")
        elif exc.errno in (1451, 1452):
            st.error("This change refers to, or is referenced by, other records.", icon=":material/error:")
        else:
            st.error(f"The database rejected this change: {exc.msg}", icon=":material/error:")
        return False
    except (mysql.connector.Error, DatabaseError) as exc:
        st.error(f"Database error: {getattr(exc, 'msg', exc)}", icon=":material/error:")
        return False
    st.toast(success, icon=":material/check_circle:")
    return True
