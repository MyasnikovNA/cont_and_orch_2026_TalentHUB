"""PostgreSQL connection helpers."""

import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row


def _read_password() -> str:
    """Read the database password from a mounted Kubernetes secret."""
    secret_path = Path(os.environ.get("DB_PASSWORD_FILE", "/run/secrets/postgres_password"))
    password = secret_path.read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError(f"Database password secret is empty: {secret_path}")
    return password


def get_conn():
    """Open a PostgreSQL connection; callers own the connection lifecycle."""
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "postgres"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("POSTGRES_DB", "weather"),
        user=os.environ.get("POSTGRES_USER", "weather"),
        password=_read_password(),
        connect_timeout=5,
        row_factory=dict_row,
    )
