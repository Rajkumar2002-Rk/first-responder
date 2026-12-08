import time
from db import claim_next_job, finish_job, requeue_stuck_jobs

rescued_jobs = requeue_stuck_jobs()
print(f"rescued {rescued_jobs} stuck jobs")

while True:
    job = claim_next_job()
    if job is None:
        print("No jobs, waiting.....")
        time.sleep(2)
    else:
        print(f"working on {job[0],job[1],job[2]}")
        time.sleep(5)
        finish_job(job[0],"done")
        print(f"done, {job[2]}")
