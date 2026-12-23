"""Database connection utility for Member 4 Analytics (ShopSphere_Ecommerce_DB).

Reads credentials from environment variables, src/member4_analytics/.env, or
(as a local convenience fallback) src/member3_database/.env.
Never hardcode or commit database passwords.

Uses mysql-connector-python directly (avoids SQLAlchemy Cython DLL issues under
Windows Application Control policies).
"""

from __future__ import annotations

import os
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import mysql.connector
import pandas as pd
from dotenv import load_dotenv

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parents[1]
MEMBER3_ENV = PROJECT_ROOT / "src" / "member3_database" / ".env"
MEMBER4_ENV = MODULE_DIR / ".env"

REPORTS_DIR = MODULE_DIR / "reports"
CSV_REPORTS_DIR = REPORTS_DIR / "csv"
SCREENSHOTS_DIR = MODULE_DIR / "screenshots"
DASHBOARD_DIR = MODULE_DIR / "dashboard"

# Load explicit Member 4 .env first; fall back to Member 3 .env if present
if MEMBER4_ENV.exists():
    load_dotenv(MEMBER4_ENV, override=False)
elif MEMBER3_ENV.exists():
    load_dotenv(MEMBER3_ENV, override=False)


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def get_db_config() -> DBConfig:
    return DBConfig(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "ShopSphere_Ecommerce_DB"),
    )


def get_connection() -> mysql.connector.MySQLConnection:
    """Open a read/query connection to ShopSphere_Ecommerce_DB."""
    cfg = get_db_config()
    return mysql.connector.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        charset="utf8mb4",
        collation="utf8mb4_0900_ai_ci",
    )


def query_df(conn, sql: str, params: tuple | None = None) -> pd.DataFrame:
    """Execute a SQL query via mysql-connector and return a Pandas DataFrame cleanly."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params or ())
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            return pd.DataFrame(rows, columns=columns)
        finally:
            cursor.close()


def query_scalar(conn, sql: str) -> Any:
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        cursor.close()


def split_sql_statements(sql_text: str) -> List[str]:
    """Split a MySQL script into executable statements, ignoring full-line comments."""
    statements: List[str] = []
    buffer: List[str] = []

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("--") or stripped.startswith("#"):
            continue
        buffer.append(raw_line)
        joined = "\n".join(buffer).rstrip()
        if joined.endswith(";"):
            stmt = joined[:-1].strip()
            if stmt:
                statements.append(stmt)
            buffer = []

    trailing = "\n".join(buffer).strip()
    if trailing:
        statements.append(trailing)
    return statements


def test_connection() -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT VERSION() AS mysql_version, "
            "CURRENT_USER() AS connected_user, "
            "DATABASE() AS current_database"
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    info = test_connection()
    print("Member 4 MySQL Connection Successful!")
    for k, v in info.items():
        print(f"  {k}: {v}")
