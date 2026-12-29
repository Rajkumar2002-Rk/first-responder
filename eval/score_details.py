import json
from details import missing_details_pip, missing_details_llm, missing_details_vote

with open("eval/data/dev.json") as f:
    dev = json.load(f)

both, flagged_only, asked_only, neither = 0, 0, 0, 0
asked_only_numbers = []
flagged_only_numbers = []
disagreements = []
unsure_issues = []
ask_numbers = []
llm_flagged_count = 0
llm_and_asked = 0
for issue in dev:
    if issue["repo"] == "pypa/pip" and "type: bug" in issue["labels"]:
        rules_missing = missing_details_pip(issue["body"])
        flagged = bool(rules_missing)
        llm_result = missing_details_vote(issue)
        llm_flagged = bool(llm_result["ask"])
        asked = "S: awaiting response" in issue["labels"]
        if llm_flagged:
            llm_flagged_count += 1
            ask_numbers.append((issue["number"], llm_result["ask"]))
        if llm_flagged and asked:
            llm_and_asked += 1
        if llm_result["unsure"]:
            unsure_issues.append({
                "number": issue["number"],
                "unsure": llm_result["unsure"],
                "reasons": llm_result["reasons"],
                "codes": llm_result["reason_codes"],
            })
        if flagged != llm_flagged:
            disagreements.append({
                "issue number": issue["number"],
                "rules": rules_missing,
                "llm": llm_result["ask"],
                "llm reason": llm_result["reasons"]
            })
        if flagged and asked:
            both = both + 1
        elif flagged and not asked:
            flagged_only = flagged_only + 1
            flagged_only_numbers.append(issue["number"])
        elif not flagged and asked:
            asked_only = asked_only + 1
            asked_only_numbers.append(issue["number"])
        else:
            neither = neither + 1

print(f"RULES | both: {both} | flagged only: {flagged_only} | asked_only: {asked_only} | neither: {neither} | asked_only_numbers: {asked_only_numbers} | flagged_only_number: {flagged_only_numbers} ")

print(f"LLM | llm_flagged: {llm_flagged_count} | llm_and_asked: {llm_and_asked} | ask_numbers: {ask_numbers}")

for disagreement in disagreements:
    print(disagreement)

for unsure in unsure_issues:
    print(unsure)


        

