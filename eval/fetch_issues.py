import subprocess, json, os

SKIP_LABELS = {"S: needs triage", "status/triage", "pending"}
REPOS = ["python-poetry/poetry", "pypa/pip", "psf/black", "pydantic/pydantic"]
DEV_SHARE = 0.7

def fetch_closed_issues(repo, limit):
    result = subprocess.run(["gh", "issue", "list", "-R", repo, "--state", "closed", "--limit", str(limit), "--json", "number,title,body,labels,stateReason,createdAt"], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{repo} has failed with reason {result.stderr}")
    return json.loads(result.stdout)

def clean_issues(repo, issues):
    kept = []
    for issue in issues:
        names = [label["name"] for label in issue["labels"] if label["name"] not in SKIP_LABELS]
        if not names:
            continue
        kept.append(
            {
                "repo": repo,
                "number": issue["number"],
                "title": issue["title"],
                "body": issue["body"],
                "labels": names,
                "state_reason": issue["stateReason"],
                "created_at": issue["createdAt"]
            }
        )
    return kept

if __name__ == "__main__":
    dev = []
    test = []
    for repo in REPOS:
        issues = fetch_closed_issues(repo, 300)
        kept = clean_issues(repo, issues)
        kept.sort(key=lambda issue: issue["created_at"])
        print(f"Repo Name: {repo}, {len(issues)} fetched, {len(kept)} Kept")
        cut = int(len(kept) * DEV_SHARE)
        dev.extend(kept[:cut])
        test.extend(kept[cut:])

    os.makedirs("eval/data", exist_ok=True)
    with open("eval/data/dev.json", "w") as f:
        json.dump(dev, f, indent=2)

    os.makedirs("eval/data", exist_ok=True)
    with open("eval/data/test.json", "w") as f:
        json.dump(test, f, indent=2)



