DETAIL_REQUESTS = {
    "version": "your pip version (the output of `pip --version`)",
    "steps": "the exact commands that reproduce the problem",
    "output": "the full error output"
}

MARKER = "<!-- first-responder:v1 -->"

def build_comment(ask, unsure, reasons):
    if not ask and not unsure:
        return None
    parts = [MARKER]
    if ask:
        parts.append("Thanks for the report! To help the maintainers look into this, could you add:")
        for detail in ask:
            parts.append(f"- {DETAIL_REQUESTS[detail]}")
    if unsure:
        parts.append("")
        parts.append("<details><summary>Notes for maintainers</summary>")
        parts.append("")
        parts.append(f"Not sure about: {', '.join(unsure)}")
        for reason in reasons:
            parts.append(f"- {reason}")
        parts.append("</details>")
    return "\n".join(parts)
    
