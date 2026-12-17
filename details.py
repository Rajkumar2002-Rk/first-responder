import re

OK_VERSION_WORDS = ["any", "latest", "main", "master", "tip of tree"]

def get_sections(body):
    if body is None:
        return {}
    pieces = body.split("###")
    sections = {}
    for piece in pieces[1:]:
        parts = piece.split("\n", 1)
        heading = parts[0].strip()
        if len(parts) == 2:
            content = parts[1].strip()
        else:
            content = ""
        sections[heading] = content
    return sections

def is_empty(text):
    if text is None or text == "" or text == "_No response_":
        return True
    else:
        return False

def mentions_error(body):
    if body is None:
        return False
    if re.search(r"error|traceback|exception", body, re.IGNORECASE):
        return True
    return False

def has_code_block(body):
    if body is None:
        return False
    if "```" in body:
        return True
    return False

def version_given(text):
    if re.search(r"\d+\.\d+", text) or any(word in text.lower() for word in OK_VERSION_WORDS):
        return True
    return False
     

def missing_details_pip(body):
    sections = get_sections(body)
    missing = []
    version = sections.get("pip version")
    steps = sections.get("How to Reproduce")
    output = sections.get("Output")
    if is_empty(version) or not version_given(version):
        missing.append("version")
    if is_empty(steps):
        missing.append("steps")
    if is_empty(output) and mentions_error(body) and not has_code_block(body):
        missing.append("output")
    return missing
    