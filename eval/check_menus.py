import json

with open("eval/data/labels.json") as f:
    menus = json.load(f)

with open("eval/data/dev.json") as f:
    dev = json.load(f)


missing = 0
for issue in dev:
    menu = menus[issue["repo"]]
    names = [label["name"] for label in menu]
    for answer in issue["labels"]:
        if answer not in names:
            print(f"Repo {issue["repo"]} has no label named {answer} on issue number {issue["number"]}")
            missing = missing + 1

if missing == 0:
    print("menu check: all answer labels found")
else:
    print(missing)


