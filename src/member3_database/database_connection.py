"""Database connection and SQL execution utilities for ShopSphere_Ecommerce_DB.

Reads configuration from environment variables (or src/member3_database/.env).
Never hardcode or commit actual database passwords.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List
from urllib.parse import quote_plus

import mysql.connector
from dotenv import load_dotenv

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parents[1]
CLEANED_DATA_DIR = PROJECT_ROOT / "data" / "cleaned"
REPORTS_DIR = MODULE_DIR / "reports"

# Load .env from src/member3_database/.env if present (never override explicit env vars)
load_dotenv(MODULE_DIR / ".env", override=False)


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def get_db_config() -> DBConfig:
    """Read MySQL connection configuration from environment variables."""
    password = os.getenv("MYSQL_PASSWORD", "")
    return DBConfig(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=password,
        database=os.getenv("MYSQL_DATABASE", "ShopSphere_Ecommerce_DB"),
    )


def get_connection(include_database: bool = True) -> mysql.connector.MySQLConnection:
    """Create a mysql-connector-python connection.

    Set include_database=False when connecting before the database exists.
    """
    cfg = get_db_config()
    kwargs = {
        "host": cfg.host,
        "port": cfg.port,
        "user": cfg.user,
        "password": cfg.password,
        "charset": "utf8mb4",
        "collation": "utf8mb4_0900_ai_ci",
        "autocommit": False,
    }
    if include_database:
        kwargs["database"] = cfg.database
    return mysql.connector.connect(**kwargs)


def get_sqlalchemy_engine():
    """Create a SQLAlchemy engine for Pandas read_sql/to_sql workflows."""
    from sqlalchemy import create_engine

    cfg = get_db_config()
    encoded_user = quote_plus(cfg.user)
    encoded_password = quote_plus(cfg.password)
    url = (
        f"mysql+mysqlconnector://{encoded_user}:{encoded_password}"
        f"@{cfg.host}:{cfg.port}/{cfg.database}?charset=utf8mb4"
    )
    return create_engine(url, pool_pre_ping=True)


def split_sql_statements(sql_text: str) -> List[str]:
    """Split a MySQL script into executable statements, supporting DELIMITER directives."""
    statements: List[str] = []
    delimiter = ";"
    buffer: List[str] = []

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()

        # Skip pure full-line comments
        if not stripped or stripped.startswith("--") or stripped.startswith("#"):
            continue

        # Handle DELIMITER switches (e.g., DELIMITER $$ ... DELIMITER ;)
        if stripped.upper().startswith("DELIMITER "):
            # Flush any pending statement before changing delimiter
            current = "\n".join(buffer).strip()
            if current:
                statements.append(current)
                buffer = []
            delimiter = stripped.split(None, 1)[1].strip()
            continue

        buffer.append(raw_line)
        joined = "\n".join(buffer).rstrip()
        if joined.endswith(delimiter):
            stmt = joined[: -len(delimiter)].strip()
            if stmt:
                statements.append(stmt)
            buffer = []

    trailing = "\n".join(buffer).strip()
    if trailing:
        statements.append(trailing)

    return statements


def execute_sql_file(
    sql_path: Path,
    include_database: bool = True,
    fetch_results: bool = False,
) -> list:
    """Execute all statements in a SQL file sequentially."""
    if not sql_path.exists():
        raise FileNotFoundError(f"SQL file not found: {sql_path}")

    sql_text = sql_path.read_text(encoding="utf-8")
    statements = split_sql_statements(sql_text)
    results = []

    conn = get_connection(include_database=include_database)
    cursor = conn.cursor(dictionary=True)
    try:
        for stmt in statements:
            cursor.execute(stmt)
            if cursor.with_rows:
                rows = cursor.fetchall()
                if fetch_results:
                    results.append(rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return results


def test_connection(include_database: bool = False) -> dict:
    """Verify MySQL connectivity and return server version metadata."""
    conn = get_connection(include_database=include_database)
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
    info = test_connection(include_database=False)
    print("MySQL Connection Successful!")
    for key, value in info.items():
        print(f"  {key}: {value}")
