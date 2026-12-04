"""Run a SQL Server statement or script using this project's database settings.

Examples:
    python run_sql.py --sql "SELECT @@ROWCOUNT"
    python run_sql.py --file update_purchase_status.sql
    python run_sql.py --file update_purchase_status.sql --rollback

Statements are committed when they succeed. Use --rollback to inspect the
results without keeping database changes.
"""

import argparse
import os
from pathlib import Path
import sys

import pyodbc
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent


def load_database_settings():
    """Load plain or encrypted project environment settings."""
    if os.getenv("ENV_KEY"):
        from load_secrets import load_secrets

        previous_directory = Path.cwd()
        try:
            os.chdir(PROJECT_ROOT)
            load_secrets()
        finally:
            os.chdir(previous_directory)
    else:
        load_dotenv(PROJECT_ROOT / ".env")

    # Import after loading environment settings.
    from Utility_Functions.config.db_utils import get_odbc_connection_string

    return get_odbc_connection_string()


def print_result_sets(cursor):
    """Print tabular results from every result set returned by the script."""
    result_set_number = 0
    while True:
        if cursor.description:
            result_set_number += 1
            columns = [column[0] for column in cursor.description]
            print(f"\nResult set {result_set_number}:")
            print("\t".join(columns))
            rows = cursor.fetchall()
            for row in rows:
                print("\t".join("NULL" if value is None else str(value) for value in row))
            if not rows:
                print("(0 rows)")
        elif cursor.rowcount >= 0:
            print(f"Statement affected {cursor.rowcount} row(s).")

        if not cursor.nextset():
            break


def parse_args():
    parser = argparse.ArgumentParser(
        description="Execute SQL Server SQL using the project's DATABASE_URL."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sql", help="SQL statement or batch to execute")
    source.add_argument("--file", type=Path, help="Path to a .sql file to execute")
    parser.add_argument(
        "--rollback",
        action="store_true",
        help="Roll back after execution instead of committing changes",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    try:
        sql = args.sql if args.sql is not None else args.file.read_text(encoding="utf-8-sig")
        if not sql.strip():
            raise ValueError("The SQL input is empty.")

        connection_string = load_database_settings()
        with pyodbc.connect(connection_string, timeout=30) as connection:
            cursor = connection.cursor()
            cursor.execute(sql)
            print_result_sets(cursor)

            if args.rollback:
                connection.rollback()
                print("\nTransaction rolled back; database changes were not saved.")
            else:
                connection.commit()
                print("\nTransaction committed.")
        return 0
    except (OSError, ValueError, pyodbc.Error) as exc:
        print(f"SQL execution failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
