PROJECTS = {
    "pypa/pip":{
        "name": "pip",
        "about": "the Python package installer",
        "version_command": "pip --version"
    },
    "python-poetry/poetry":
    {
        "name": "Poetry",
        "about": "the Python dependency manager",
        "version_command": "poetry --version"
    }
}
# Test repo: behaves like pip
PROJECTS["Rajkumar2002-Rk/first-responder-sandbox"] = PROJECTS["pypa/pip"]