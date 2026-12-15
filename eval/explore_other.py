import json
from collections import Counter
from labeller import is_type_label

with open("eval/data/dev.json") as f:
    dev = json.load(f)
with open("eval/data/labels.json") as f:
    menus = json.load(f)

for repo in menus:
    repo_issues = [issue for issue in dev if issue["repo"] == repo]
    counts = Counter()
    issues_with_other = 0
    for issue in repo_issues:
        gold_other = [label for label in issue["labels"] if not is_type_label(issue["repo"], label)]                      
        if gold_other:
            issues_with_other = issues_with_other + 1 
        counts.update(gold_other)                
    print(repo, len(repo_issues), issues_with_other)
    print(counts.most_common(15))           