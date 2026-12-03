from pathlib import Path
import sqlite3


PROJECT_DIR = Path(__file__).resolve().parent


def initialize_database(connection):
    scripts = [(PROJECT_DIR / name).read_text(encoding="utf-8") for name in ("schema.sql", "seed.sql")]
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.executescript("\n".join(["BEGIN IMMEDIATE;", *scripts, "PRAGMA user_version = 1;", "COMMIT;"]))
    except sqlite3.Error:
        connection.rollback()
        raise


def connect_api_database(path):
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_demo_database(*, check_same_thread=True):
    connection = sqlite3.connect(":memory:", check_same_thread=check_same_thread)
    try:
        initialize_database(connection)
    except Exception:
        connection.close()
        raise
    return connection
