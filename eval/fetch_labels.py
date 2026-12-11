import subprocess, json, os
from fetch_issues import REPOS, SKIP_LABELS

def fetch_labels(repo):
    result = subprocess.run(["gh", "label", "list", "-R", repo, "--limit", "200", "--json", "name,description"], capture_output=True, text=True)
    if result.returncode != 0:
            raise RuntimeError(f"{repo} has failed with reason {result.stderr}")
    return json.loads(result.stdout)


if __name__ == "__main__":
    menus = {}
    for repo in REPOS:
        labels = fetch_labels(repo)
        menus[repo] = [label for label in labels if label["name"] not in SKIP_LABELS]
        print(f"name:- {repo} | length:- {len(menus[repo])}")

    os.makedirs("eval/data", exist_ok=True)
    with open("eval/data/labels.json", "w") as f:
        json.dump(menus, f, indent=2)
    
             

         