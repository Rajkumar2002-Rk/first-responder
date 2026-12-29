from labeller import TYPE_LABELS, BUG_LABELS, suggest_labels, is_type_label
from details import missing_details_vote
from comment import build_comment
def triage(issue, menu):
    if issue["repo"] not in TYPE_LABELS:
        print(f"{issue["repo"]} was skipped because no name {issue["repo"]} in type labels")
        return {
            "labels": [],
            "comment": None
        }
    existing  = [label for label in issue.get("current_labels", []) if is_type_label(issue["repo"], label)]
    if existing:
        labels = existing
    else:
        response = suggest_labels(issue, menu)
        labels = response["labels"]
    if BUG_LABELS.get(issue["repo"]) not in labels:
        return {
            "labels": labels,
            "comment": None
        }
    vote = missing_details_vote(issue)
    comment = build_comment(vote["ask"], vote["unsure"], vote["reason_codes"], issue["repo"])
    return {
        "labels": labels,
        "comment": comment
    }
