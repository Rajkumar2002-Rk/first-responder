import json
from details import missing_details_pip

with open("eval/data/dev.json") as f:
    dev = json.load(f)

both, flagged_only, asked_only, neither = 0, 0, 0, 0
asked_only_numbers = []
flagged_only_numbers = []
for issue in dev:
    if issue["repo"] == "pypa/pip" and "type: bug" in issue["labels"]:
        flagged = bool(missing_details_pip(issue["body"]))
        asked = "S: awaiting response" in issue["labels"]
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

print(f"both: {both} | flagged only: {flagged_only} | asked_only: {asked_only} | neither: {neither} | aksed_only_numbers: {asked_only_numbers} | flagged_only_number: {flagged_only_numbers}")


        

