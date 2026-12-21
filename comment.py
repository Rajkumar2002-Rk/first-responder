DETAIL_REQUESTS = {
    "version": "your pip version (the output of `pip --version`)",
    "steps": "the exact commands that reproduce the problem",
    "output": "the full error output"
}

MARKER = "<!-- first-responder:v1 -->"
REASON_SENTENCES = {
    "cannot_reproduce": "The reporter says they couldn't reproduce the problem themselves, so it may depend on their environment. Asking for their full setup might help.",
    "external_reference": "The steps rely on a file, script or project that isn't included in the issue, so the bug can't be reproduced from the issue alone.",
    "error_not_pasted": "An error is mentioned, but its full text isn't pasted, so the exact failure is unknown.",
    "unclear_if_bug": "It isn't clear this reports something broken. It may be a question or a feature request rather than a bug."
}
BOT_LOGIN = "issue-first-responder[bot]"

def build_comment(ask, unsure, reason_codes):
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
        for code in reason_codes:
            sentence = REASON_SENTENCES.get(code)
            if sentence:
                parts.append(f"- {sentence}")
        parts.append("</details>")  
    return "\n".join(parts)
    
def already_commented(comments):
   return any(comment["user"]["login"] == BOT_LOGIN and MARKER in comment["body"] for comment in comments)
   
       