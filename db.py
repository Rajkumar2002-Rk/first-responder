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


def claim_next_job():
    db = sqlite3.connect(DB_PATH)
    job = db.execute("SELECT delivery_id, repo, issue_number FROM jobs WHERE status = 'queued' ORDER by created_at LIMIT 1").fetchone()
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
