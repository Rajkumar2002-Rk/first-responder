from github_app import installation_token, get_issue, list_comments, list_labels, create_comment, add_labels
from comment import already_commented
from triage import triage
import os

LIVE = os.environ.get("FIRST_RESPONDER_LIVE") == "1"

def process_issue(repo, issue_number, installation_id):
    token = installation_token(installation_id)
    comments = list_comments(repo, issue_number, token)
    if already_commented(comments):
        print(f"Issue on {repo} and {issue_number} already has bot's comment!")
        return
    raw = get_issue(repo, issue_number, token)
    issue = {
        "repo": repo,   
        "number": raw["number"],
        "title": raw["title"],
        "body": raw["body"],
        "current_labels": [label["name"] for label in raw["labels"]],
        "author_association": raw["author_association"]
    }
    menu = list_labels(repo, token)
    result = triage(issue, menu)
    if LIVE and result["labels"]:
        add_labels(repo, issue_number, result["labels"], token)
        print(f"Bot LABELED {result["labels"]} on issue number #{issue_number} in repo {repo}")
    else:
        print(f"SHADOW {repo} #{issue_number} would label: {result["labels"]}")
    if result["comment"] is None:
        print(f" There is no comment to post")
    elif LIVE:
        create_comment(repo, issue_number, result["comment"], token)
        print(f"POSTED {repo} #{issue_number}")
    else:
        print(f"SHADOW Bot WOULD POST: {result["comment"]}")
    return result

