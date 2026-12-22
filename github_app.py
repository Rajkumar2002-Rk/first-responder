import time, os, jwt, httpx

API = "https://api.github.com" 
API_VERSION = "2026-03-10"

def make_jwt():
    client_id = os.environ["GITHUB_APP_CLIENT_ID"]
    key_path = os.environ["GITHUB_APP_PRIVATE_KEY_PATH"]
    with open(key_path) as f:
        private_key = f.read()
    now = int(time.time())
    claims = {
        "iat": now - 60,
        "exp": now + 600,
        "iss": client_id
    }
    return jwt.encode(claims, private_key, algorithm="RS256")

def app_headers():
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {make_jwt()}",
        "X-GitHub-Api-Version": API_VERSION
    }

def list_installations():
    response = httpx.get(
        API + "/app/installations",
        headers = app_headers(),
    )
    response.raise_for_status()
    return response.json()

def installation_token(installation_id):
    response = httpx.post(
        f"{API}/app/installations/{installation_id}/access_tokens",
        headers = app_headers()
    )
    response.raise_for_status()
    return response.json()["token"]

def token_headers(token):
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": API_VERSION
    }

def list_comments(repo, issue_number, token, per_page=100):
    comments = []
    page = 1
    while True:
        response = httpx.get(
            f"{API}/repos/{repo}/issues/{issue_number}/comments",
            headers = token_headers(token),
            params = {"per_page":per_page, "page": page}
        )
        response.raise_for_status()
        batch = response.json()
        comments.extend(batch)
        if len(batch) < per_page:
            break
        else:
            page += 1
    return comments

def create_comment(repo, issue_number, body, token):
    response = httpx.post(
        f"{API}/repos/{repo}/issues/{issue_number}/comments",
        headers = token_headers(token),
        json = {"body": body}
    )
    response.raise_for_status()
    return response.json()

def get_issue(repo, issue_number, token):
    response = httpx.get(
        f"{API}/repos/{repo}/issues/{issue_number}",
        headers = token_headers(token),
    )
    response.raise_for_status()
    return response.json()

def list_labels(repo, token, per_page=100):
    labels = []
    page = 1
    while True:
        response = httpx.get(
            f"{API}/repos/{repo}/labels",
            headers = token_headers(token),
            params = {"per_page": per_page, "page": page},
        )
        response.raise_for_status()
        batch = response.json()
        labels.extend(batch)
        if len(batch) < per_page:
            break
        else:
            page += 1
    return labels

def add_labels(repo, issue_number, labels, token):
    response = httpx.post(
        f"{API}/repos/{repo}/issues/{issue_number}/labels",
        headers = token_headers(token),
        json = {"labels": labels}
    )
    response.raise_for_status()
    return response.json()