import re
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

LOGIN_WALL_PATTERNS = re.compile(
    r"sign in|log in|login required|join linkedin|create an account",
    re.IGNORECASE,
)


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    query = parse_qs(parsed.query)
    for key in list(query.keys()):
        if key.startswith("utm_") or key in {"ref", "source", "fbclid", "gclid"}:
            del query[key]
    clean_query = urlencode({k: v[0] for k, v in query.items()}, doseq=False)
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (parsed.scheme.lower(), parsed.netloc.lower(), path, "", clean_query, "")
    )


def infer_platform_and_type(url: str) -> tuple[str, str]:
    lower = url.lower()
    if "reddit.com/r/" in lower and "/comments/" in lower:
        return "Reddit", "post"
    if "reddit.com/r/" in lower:
        return "Reddit", "community"
    if "linkedin.com/in/" in lower:
        return "LinkedIn", "profile"
    if "linkedin.com/posts/" in lower or "linkedin.com/feed/update/" in lower:
        return "LinkedIn", "post"
    if "github.com/" in lower:
        parts = urlparse(url).path.strip("/").split("/")
        if len(parts) >= 2:
            return "GitHub", "project"
        if len(parts) == 1 and parts[0]:
            return "GitHub", "profile"
    return "Web", "page"


def is_login_wall(title: str, snippet: str) -> bool:
    text = f"{title} {snippet}"
    return bool(LOGIN_WALL_PATTERNS.search(text))
