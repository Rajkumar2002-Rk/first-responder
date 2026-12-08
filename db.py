import sqlite3

DB_PATH = "first_responder.db"

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """CREATE TABLE IF NOT EXISTS jobs(
        delivery_id TEXT PRIMARY KEY,
        repo TEXT,
        issue_number INTEGER,
        status TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.close()

def add_job(delivery_id, repo, issue_number):
    db = sqlite3.connect(DB_PATH)
    cursor = db.execute("INSERT OR IGNORE INTO jobs (delivery_id, repo, issue_number, status) VALUES (?, ?, ?, ?)",
                        (delivery_id, repo, issue_number, "queued"))
    db.commit()
    db.close()
    return cursor.rowcount == 1
    