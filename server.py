from fastapi import FastAPI, Request, HTTPException
import json
import hmac, hashlib
import os
from db import init_db, add_job
app = FastAPI()

WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
init_db()

def make_signature(secret, body):
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest() 
    return f"sha256={digest}"

def is_valid_signature(secret ,body ,signature_header):
    if signature_header is None:
        return False
    expected = make_signature(secret, body)
    return hmac.compare_digest(expected, signature_header)

@app.post("/webhook")
async def receive_webhook(request: Request):
    event = request.headers.get("X-GitHub-Event")
    delivery = request.headers.get("X-GitHub-Delivery")
    signature = request.headers.get("X-Hub-Signature-256")
    raw = await request.body()
    if not is_valid_signature(WEBHOOK_SECRET, raw, signature):
        print(f"{delivery} REJECTED: bad signature")
        raise HTTPException(status_code=403)
    
    data = json.loads(raw)
    action = data.get("action")
    if event == "issues" and action == "opened":
        repo = data["repository"]["full_name"]
        issue_number = data["issue"]["number"]
        installation_id = data["installation"]["id"]
        if add_job(delivery, repo, issue_number, installation_id):
            decision = "JOB"
        else:
            decision = "duplicate"
    else:
        decision = "ignored"
    print(f"{delivery}, {event}, {action}, -> {decision}")
    return {"decision": decision}
