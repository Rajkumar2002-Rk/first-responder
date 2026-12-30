SANDBOX = "Rajkumar2002-Rk/first-responder-sandbox"

PROJECTS = {
    "pypa/pip":{
        "name": "pip",
        "about": "the Python package installer",
        "version_command": "pip --version",
        "steps_request": "the exact commands that reproduce the problem"
    },
    "python-poetry/poetry":{
        "name": "Poetry",
        "about": "the Python dependency manager",
        "version_command": "poetry --version",
        "steps_request": "the exact commands that reproduce the problem"
    },
    "pydantic/pydantic": {
        "name": "Pydantic",
        "about": "the Python data validation library",
        "version_command": 'python -c "import pydantic.version; print(pydantic.version.version_info())"',
        "steps_request": "a short code example that reproduces the problem"
    }
}
# Test repo: behaves like pip
PROJECTS[SANDBOX] = PROJECTS["pypa/pip"]