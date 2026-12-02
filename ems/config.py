"""Database settings, read from Streamlit secrets or environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class DatabaseSettings:
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "EmployeeDBMS"


def _from_streamlit_secrets() -> dict:
    try:
        import streamlit as st

        return dict(st.secrets.get("mysql", {}))
    except Exception:
        # No secrets.toml (or not running under Streamlit): fall back to env vars.
        return {}


def load_settings() -> DatabaseSettings:
    """Build settings from EMS_DB_* env vars, then `.streamlit/secrets.toml` ([mysql] section)."""
    secrets = _from_streamlit_secrets()
    defaults = DatabaseSettings()

    def pick(key: str, default):
        return os.getenv(f"EMS_DB_{key.upper()}") or secrets.get(key) or default

    return DatabaseSettings(
        host=pick("host", defaults.host),
        port=int(pick("port", defaults.port)),
        user=pick("user", defaults.user),
        password=pick("password", defaults.password),
        database=pick("database", defaults.database),
    )
