from fastapi import FastAPI, Request
import json

app = FastAPI()

@app.post("/webhook")
async def receive_webhook(request: Request):
    event = request.headers.get("X-GitHub-Event")
    delivery = request.headers.get("X-GitHub-Delivery")
    raw = await request.body()
    data = json.loads(raw)
    action = data.get("action")
    if event == "issues" and action == "opened":
        decision = "JOB"
    else:
        decision = "ignored"
    print(f"{delivery}, {event}, {action}, -> {decision}")
    return {"decision": decision}
