import json
from details import missing_details_vote
from labeller import MODEL, MODEL_PRICES

REPO = "pydantic/pydantic"
BUG_LABELS = ["bug V1", "bug V2"]
SAMPLE = 25
START = 50
    
with open("eval/data/dev.json") as f:
    dev = json.load(f)

bugs = [issue for issue in dev if issue["repo"] == REPO and any(label in issue["labels"] for label in BUG_LABELS)] [START:START + SAMPLE]

asked, noted, total_in, total_out = 0, 0, 0, 0
for issue in bugs:
    vote = missing_details_vote(issue)
    total_in = total_in + vote["input_tokens"]
    total_out = total_out + vote["output_tokens"]
    if vote["ask"]:
        asked += 1
    if vote["unsure"]:
        noted += 1
    if vote["ask"] or vote["unsure"]:
        print(f"{issue["number"]} | ASK: {vote["ask"]} | NOTE: {vote["unsure"]} | {vote["reason_codes"]} | {vote["reasons"][0]}")

total_cost = (total_in * (MODEL_PRICES[MODEL]["input_tokens"]) / 1_000_000) + (total_out * (MODEL_PRICES[MODEL]["output_tokens"]) / 1_000_000)

print(f"Repo: {REPO} | Number of bugs: {len(bugs)} | ASKED: {asked} | NOTES: {noted} | cost: {total_cost:.4f}")