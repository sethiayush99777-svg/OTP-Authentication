import argparse
import os
import sqlite3
import sys

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.db")


def get_db_connection():
    if not os.path.exists(DB_PATH):
        print(f"Database file not found: {DB_PATH}")
        sys.exit(1)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def show_tables(conn):
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    rows = cursor.fetchall()
    print("Tables:")
    for row in rows:
        print(" -", row["name"])


def show_table_info(conn, table_name):
    cursor = conn.execute(f"PRAGMA table_info({table_name})")
    rows = cursor.fetchall()
    if not rows:
        print(f"Table not found: {table_name}")
        return
    print(f"Columns in {table_name}:")
    for row in rows:
        print(f" - {row['name']} ({row['type']})", "NOT NULL" if row['notnull'] else "", "PRIMARY KEY" if row['pk'] else "")


def list_users(conn):
    cursor = conn.execute("SELECT email, name, created_at FROM users ORDER BY created_at DESC")
    rows = cursor.fetchall()
    if not rows:
        print("No users found in the users table.")
        return
    print(f"Found {len(rows)} user(s):")
    for row in rows:
        print(f" - {row['email']} | {row['name']} | created_at={row['created_at']}")


def run_query(conn, sql):
    try:
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if rows:
            headers = rows[0].keys()
            print(" | ".join(headers))
            print("-" * 80)
            for row in rows:
                print(" | ".join(str(row[h]) for h in headers))
        else:
            print("Query executed successfully. No rows returned.")
    except sqlite3.Error as e:
        print("SQLite error:", e)


def main():
    parser = argparse.ArgumentParser(description="Simple DB inspection helper for backend/users.db")
    parser.add_argument("--list-users", action="store_true", help="List all users in the users table")
    parser.add_argument("--show-tables", action="store_true", help="Show available tables")
    parser.add_argument("--show-table-info", metavar="TABLE", help="Show schema info for a table")
    parser.add_argument("--sql", metavar="SQL", help="Run a custom SQL query against the database")

    args = parser.parse_args()
    conn = get_db_connection()

    if args.list_users:
        list_users(conn)
    elif args.show_tables:
        show_tables(conn)
    elif args.show_table_info:
        show_table_info(conn, args.show_table_info)
    elif args.sql:
        run_query(conn, args.sql)
    else:
        print("No action specified. Use --help for options.")

    conn.close()


if __name__ == "__main__":
    main()
