import httpx
from github_app import API, app_headers

MAX_REDELIVERS = 3
def list_deliveries():
    response = httpx.get(
        API + "/app/hook/deliveries",
        headers=app_headers(),
        params={"per_page": 100}
    )
    response.raise_for_status()
    return response.json()

def group_by_guid(deliveries):
    groups = {}
    for delivery in deliveries: 
        if delivery["guid"] not in groups:
            groups[delivery["guid"]] = []
        groups[delivery["guid"]].append(delivery)
    return groups

def find_to_redeliver(groups):
    to_redeliver = []
    for guid , attempts in groups.items():
        ok_tries = []
        for attempt in attempts:
            if attempt["status"] == "OK":
                ok_tries.append(attempt)
        if ok_tries:
         continue
        if len(attempts) >= MAX_REDELIVERS:
            print(f"giving up on {guid}: {len(attempts)} failed tries, needs a human")
            continue
        to_redeliver.append(attempts[0]["id"])   
    return to_redeliver

def redeliver(delivery_id):
    response = httpx.post(
        f"{API}/app/hook/deliveries/{delivery_id}/attempts",
        headers=app_headers()
    )
    response.raise_for_status()
    return response

deliveries = list_deliveries()
groups = group_by_guid(deliveries)
redo_list = find_to_redeliver(groups)
for delivery_id in redo_list:
    response = redeliver(delivery_id)
    print(f"Resend {delivery_id}")
