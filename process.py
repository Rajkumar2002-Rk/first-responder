from github_app import installation_token, get_issue, list_comments, list_labels
from comment import already_commented
from triage import triage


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
        "body": raw["body"]
    }
    menu = list_labels(repo, token)
    result = triage(issue, menu)
    print(f"SHADOW {repo} #{issue_number} would label: {result["labels"]}")
    if result["comment"] is None:
        print(f"SHADOW There is no comment to post")
    else:
        print(f"SHADOW Bot WOULD POST: {result["comment"]}")
    return result

