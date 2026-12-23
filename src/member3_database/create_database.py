"""Create ShopSphere_Ecommerce_DB, all 6 tables, indexes, and SQL views.

Usage:
    python src/member3_database/create_database.py
"""

from __future__ import annotations

import logging
import sys

from database_connection import (
    MODULE_DIR,
    execute_sql_file,
    get_connection,
    get_db_config,
    test_connection,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> int:
    cfg = get_db_config()
    logger.info("Connecting to MySQL at %s:%s as %s", cfg.host, cfg.port, cfg.user)

    try:
        info = test_connection(include_database=False)
        logger.info(
            "Connected | MySQL %s | user=%s",
            info["mysql_version"],
            info["connected_user"],
        )
    except Exception as exc:
        logger.error("Failed to connect to MySQL: %s", exc)
        logger.error(
            "Ensure MySQL 8.0+ is running and src/member3_database/.env is configured."
        )
        return 1

    steps = [
        ("Creating database and 6 tables (create_tables.sql)", MODULE_DIR / "create_tables.sql", False),
        ("Creating non-duplicate indexes (indexes.sql)", MODULE_DIR / "indexes.sql", True),
        ("Creating business & reconciliation views (business_views.sql)", MODULE_DIR / "business_views.sql", True),
    ]

    for description, sql_file, include_db in steps:
        logger.info("%s ...", description)
        try:
            execute_sql_file(sql_file, include_database=include_db)
            logger.info("Completed: %s", sql_file.name)
        except Exception as exc:
            logger.error("Failed executing %s: %s", sql_file.name, exc)
            return 1

    # Verify created objects
    conn = get_connection(include_database=True)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT TABLE_NAME, TABLE_TYPE
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s
            ORDER BY TABLE_TYPE, TABLE_NAME
            """,
            (cfg.database,),
        )
        objects = cursor.fetchall()
        tables = [o["TABLE_NAME"] for o in objects if o["TABLE_TYPE"] == "BASE TABLE"]
        views = [o["TABLE_NAME"] for o in objects if o["TABLE_TYPE"] == "VIEW"]

        cursor.execute(
            """
            SELECT TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME,
                   REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s
              AND REFERENCED_TABLE_NAME IS NOT NULL
            ORDER BY TABLE_NAME, CONSTRAINT_NAME
            """,
            (cfg.database,),
        )
        fks = cursor.fetchall()

        logger.info("Database '%s' ready!", cfg.database)
        logger.info("Tables created (%d): %s", len(tables), ", ".join(tables))
        logger.info("Foreign keys created (%d):", len(fks))
        for fk in fks:
            logger.info(
                "  %s.%s -> %s.%s (%s)",
                fk["TABLE_NAME"],
                fk["COLUMN_NAME"],
                fk["REFERENCED_TABLE_NAME"],
                fk["REFERENCED_COLUMN_NAME"],
                fk["CONSTRAINT_NAME"],
            )
        logger.info("Views created (%d): %s", len(views), ", ".join(views))
    finally:
        cursor.close()
        conn.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
