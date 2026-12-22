import time, os
from db import claim_next_job, finish_job, requeue_stuck_jobs, schedule_retry
from process import process_issue


MAX_ATTEMPTS = 3
rescued_jobs = requeue_stuck_jobs()
print(f"rescued {rescued_jobs} stuck jobs")

def do_work(job):
    if os.path.exists("FAIL"):
        raise RuntimeError("fake outage: Github is down")
    else:
        process_issue(job[1], job[2], job[4])

while True:
    job = claim_next_job()
    if job is None:
        print("No jobs, waiting.....")
        time.sleep(2)
    else:
        print(f"working on {job[0],job[1],job[2]}")
        try:
            do_work(job) 
            if os.path.exists("CRASH"):
                print("CRASH on purpose: posted, but not marked done")
                os._exit(1)
            finish_job(job[0],"done")
            print(f"done, {job[2]}")
        except Exception as e:
            attempts = job[3] + 1
            if attempts < MAX_ATTEMPTS:
                delay = 2 ** attempts
                schedule_retry(job[0], time.time() + delay)
                print(f"failed on {job[2]} | attempt {attempts} | retrying in {delay}s | error: {e}")
            else:
                finish_job(job[0], "failed")
                print(f" gave up on {job[2]} after {MAX_ATTEMPTS} attempts: error {e}")
