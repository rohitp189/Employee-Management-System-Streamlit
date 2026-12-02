"""Thin, parameterised wrapper around a MySQL connection pool."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from functools import lru_cache
from typing import Any

import mysql.connector
from mysql.connector import pooling

from ems.config import load_settings

Params = Sequence[Any] | dict[str, Any]


class DatabaseError(RuntimeError):
    """Raised when the database cannot be reached or a query fails."""


@lru_cache(maxsize=1)
def _pool() -> pooling.MySQLConnectionPool:
    settings = load_settings()
    try:
        return pooling.MySQLConnectionPool(
            pool_name="ems",
            pool_size=5,
            host=settings.host,
            port=settings.port,
            user=settings.user,
            password=settings.password,
            database=settings.database,
            autocommit=False,
        )
    except mysql.connector.Error as exc:
        hint = (
            " No password is configured: create .streamlit/secrets.toml from secrets.toml.example (see README)."
            if not settings.password
            else ""
        )
        raise DatabaseError(f"Could not connect to MySQL at {settings.host}:{settings.port}: {exc.msg}.{hint}") from exc


def reset_pool() -> None:
    """Forget the cached pool so the next call reconnects with fresh settings."""
    _pool.cache_clear()


@contextmanager
def cursor(commit: bool = False) -> Iterator[Any]:
    """Yield a dictionary cursor; commit on success when asked, roll back on error."""
    conn = _pool().get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def fetch_all(sql: str, params: Params = ()) -> list[dict[str, Any]]:
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql: str, params: Params = ()) -> dict[str, Any] | None:
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def fetch_value(sql: str, params: Params = ()) -> Any:
    row = fetch_one(sql, params)
    return next(iter(row.values())) if row else None


def execute(sql: str, params: Params = ()) -> int:
    """Run a write statement and return the number of affected rows."""
    with cursor(commit=True) as cur:
        cur.execute(sql, params)
        return cur.rowcount
