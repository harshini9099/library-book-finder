"""Create the demo catalog and read it using parameterized SQLite queries."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

SEED_FILE = Path(__file__).resolve().parent / "data" / "sample_books.json"
FILTERS = ("branch", "genre", "format", "availability")


def initialize(database_path):
    """Load all demo rows in one transaction on the first startup."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database_path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""
            CREATE TABLE IF NOT EXISTS holdings (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                branch TEXT NOT NULL,
                genre TEXT NOT NULL,
                format TEXT NOT NULL,
                availability TEXT NOT NULL CHECK (
                    availability IN ('Available', 'Checked out', 'On hold')
                ),
                UNIQUE (title, author, branch, format)
            )
        """)
        if db.execute("SELECT 1 FROM holdings LIMIT 1").fetchone() is None:
            records = json.loads(SEED_FILE.read_text(encoding="utf-8"))
            db.executemany("""
                INSERT INTO holdings (title, author, branch, genre, format, availability)
                VALUES (:title, :author, :branch, :genre, :format, :availability)
            """, records)


def find_holdings(database_path, search, filters):
    """Combine title/author search with any selected holding filters."""
    conditions = []
    parameters = []
    if search:
        conditions.append("(instr(lower(title), lower(?)) > 0 OR instr(lower(author), lower(?)) > 0)")
        parameters.extend((search, search))
    for field in FILTERS:
        if filters[field]:
            conditions.append(f"{field} = ?")
            parameters.append(filters[field])

    query = "SELECT * FROM holdings"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY title COLLATE NOCASE, branch, format"

    with closing(sqlite3.connect(database_path)) as db:
        db.row_factory = sqlite3.Row
        return db.execute(query, parameters).fetchall()


def filter_options(database_path):
    with closing(sqlite3.connect(database_path)) as db:
        return {
            field: [
                row[0] for row in db.execute(f"SELECT DISTINCT {field} FROM holdings ORDER BY {field}")
            ]
            for field in FILTERS
        }
