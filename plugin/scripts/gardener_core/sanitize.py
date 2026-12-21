import re
import unicodedata

SECRET = re.compile(r"(?:gh[po]_|github_pat_|(?<!\w)sk-|AIza)[\w.-]*|BEGIN [^\r\n]*PRIVATE KEY[^\r\n]*")


def clean(value, limit=300):
    text = "".join(c for c in value if not unicodedata.category(c).startswith("C"))
    return SECRET.sub("[REDACTED]", text).replace("<", "‹").replace(">", "›")[:limit]


def wrap(value, nonce, limit=300):
    return f"<<<UNTRUSTED_PR_DATA_{nonce} {clean(value, limit)} >>>"
