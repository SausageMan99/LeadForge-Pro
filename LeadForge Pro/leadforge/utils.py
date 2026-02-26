"""Shared helpers used across modules."""

import re
from urllib.parse import urlparse
import requests
from leadforge.config import ERROR_LOG, HTTP_TIMEOUT


def normalize_domain(url: str) -> str:
    """Strip scheme, www, path — return lowercase bare domain."""
    if not url:
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        domain = re.sub(r"^www\.", "", domain)
        return domain
    except Exception:
        return ""


def clean_phone(raw: str) -> str:
    """Normalize French phone number to +33 X XX XX XX XX or 0X XX XX XX XX format."""
    if not raw:
        return ""
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("33") and len(digits) == 11:
        digits = "0" + digits[2:]
    if len(digits) == 10 and digits.startswith("0"):
        return " ".join([
            digits[0:2],
            digits[2:4],
            digits[4:6],
            digits[6:8],
            digits[8:10],
        ])
    return raw.strip()


def get_http_session() -> requests.Session:
    """Return a requests.Session with realistic browser headers."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    })
    session.timeout = HTTP_TIMEOUT
    return session


def log_error(msg: str) -> None:
    """Silently append error message to log file."""
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass
