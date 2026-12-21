import sqlite3
import time

DB_PATH = "first_responder.db"

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """CREATE TABLE IF NOT EXISTS jobs(
        delivery_id TEXT PRIMARY KEY,
        repo TEXT,
        issue_number INTEGER,
        status TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        attempts INTEGER DEFAULT 0,
        next_try_at REAL DEFAULT 0,
        installation_id INTEGER
        )"""
    )
    db.close()

def add_job(delivery_id, repo, issue_number, installation_id):
    db = sqlite3.connect(DB_PATH)
    cursor = db.execute("INSERT OR IGNORE INTO jobs (delivery_id, repo, issue_number, status, installation_id) VALUES (?, ?, ?, ?, ?)", (delivery_id, repo, issue_number, "queued", installation_id))
    db.commit()
    db.close()
    return cursor.rowcount == 1


def claim_next_job():
    db = sqlite3.connect(DB_PATH)
    job = db.execute("SELECT delivery_id, repo, issue_number, attempts, installation_id FROM jobs WHERE status = 'queued' AND next_try_at <= ? ORDER by created_at LIMIT 1",(time.time(),)).fetchone()
    if job is None:
        db.close()
        return None
    else:
        db.execute("UPDATE jobs SET status = 'running' WHERE delivery_id =?", (job[0],))
        db.commit()
        db.close()
        return job

def finish_job(delivery_id, status):
    db = sqlite3.connect(DB_PATH)
    db.execute("UPDATE jobs SET status = ? WHERE delivery_id = ?",(status, delivery_id))
    db.commit()
    db.close()

def requeue_stuck_jobs():
    db = sqlite3.connect(DB_PATH)
    cursor = db.execute("UPDATE jobs SET status = 'queued' WHERE status = 'running'")
    db.commit()
    db.close()
    return cursor.rowcount

def schedule_retry(delivery_id, next_try_at):
    db = sqlite3.connect(DB_PATH)
    db.execute(
        "UPDATE jobs SET status = 'queued', attempts = attempts + 1, next_try_at = ? WHERE delivery_id = ? ",
        (next_try_at, delivery_id),
        )
    db.commit()
    db.close()
