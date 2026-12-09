import time, os, jwt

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