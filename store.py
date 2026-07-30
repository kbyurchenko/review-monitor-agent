"""SQLite store for reviews + CSV export. Dedupe key = review_id (or author+time hash)."""
import csv
import hashlib
import sqlite3

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    review_key  TEXT PRIMARY KEY,
    source      TEXT NOT NULL,          -- 'apify' | 'places_api'
    author      TEXT,
    rating      INTEGER,
    text        TEXT,
    published_at TEXT,                  -- ISO date or epoch string
    fetched_at  TEXT DEFAULT (datetime('now'))
);
"""


def connect() -> sqlite3.Connection:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute(SCHEMA)
    return db


def make_key(review_id: str, author: str, published_at: str) -> str:
    if review_id:
        return review_id
    return hashlib.sha1(f"{author}|{published_at}".encode()).hexdigest()


def upsert(db: sqlite3.Connection, rows: list[dict]) -> int:
    """Insert reviews, skipping already-known keys. Returns number of new rows."""
    new = 0
    for r in rows:
        cur = db.execute(
            "INSERT OR IGNORE INTO reviews (review_key, source, author, rating, text, published_at)"
            " VALUES (?,?,?,?,?,?)",
            (r["review_key"], r["source"], r.get("author"), r.get("rating"),
             r.get("text"), r.get("published_at")),
        )
        new += cur.rowcount
    db.commit()
    return new


def all_reviews(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute("SELECT * FROM reviews ORDER BY published_at DESC").fetchall()


def export_csv(db: sqlite3.Connection) -> None:
    rows = all_reviews(db)
    with open(config.CSV_PATH, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["published_at", "rating", "author", "text", "source"])
        for r in rows:
            writer.writerow([r["published_at"], r["rating"], r["author"], r["text"], r["source"]])
