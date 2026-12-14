"""HTML escaping and URL checks for values loaded from the jobs database."""
from html import escape
from urllib.parse import urlsplit


def escape_html(value):
    return escape("" if value is None else str(value), quote=True)


def is_web_url(value):
    if not isinstance(value, str):
        return False
    try:
        parts = urlsplit(value.strip())
        return parts.scheme.lower() in {"http", "https"} and bool(parts.hostname)
    except ValueError:
        return False
