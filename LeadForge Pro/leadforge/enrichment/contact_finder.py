"""Visit website pages to extract and classify email addresses."""

import re
import time

from bs4 import BeautifulSoup

from leadforge.config import (
    CONTACT_PAGES,
    GENERIC_EMAIL_PREFIXES,
    ROLE_EMAIL_PREFIXES,
    ENRICHMENT_DELAY_SECONDS,
    HTTP_TIMEOUT,
)
from leadforge.models import Lead
from leadforge.utils import get_http_session, log_error

EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)


def _classify_email(email: str) -> str:
    """Return 'personal', 'role', or 'generic'."""
    prefix = email.split("@")[0].lower()

    # Personal: matches "first.last" or "first_last" or "firstlast" patterns
    if re.match(r"^[a-z]+[.\-_][a-z]+$", prefix):
        return "personal"

    # Role: known executive prefixes
    for role_kw in ROLE_EMAIL_PREFIXES:
        if role_kw in prefix:
            return "role"

    # Generic: known generic prefixes
    for gen_kw in GENERIC_EMAIL_PREFIXES:
        if prefix == gen_kw or prefix.startswith(gen_kw):
            return "generic"

    return "generic"


def _priority(email_type: str) -> int:
    """Higher is better."""
    return {"personal": 3, "role": 2, "generic": 1, "": 0}.get(email_type, 0)


def _extract_emails_from_html(html: str) -> list[str]:
    """Find all email addresses in raw HTML text."""
    return list(set(EMAIL_REGEX.findall(html)))


def _fetch_page_emails(session, base_url: str, path: str) -> list[str]:
    """Fetch a URL and return all emails found."""
    url = base_url.rstrip("/") + path if path else base_url
    try:
        resp = session.get(url, timeout=HTTP_TIMEOUT)
        if resp.status_code != 200:
            return []
        return _extract_emails_from_html(resp.text)
    except Exception as e:
        log_error(f"Contact finder fetch error {url}: {e}")
        return []


def enrich_contact(lead: Lead) -> None:
    """
    Visit website pages in priority order.
    Mutates lead.email, lead.all_emails, lead.email_type.
    """
    if not lead.website and not lead.domain:
        return

    base_url = lead.website or f"https://{lead.domain}"
    session = get_http_session()

    all_found: list[str] = []

    for path in CONTACT_PAGES:
        emails = _fetch_page_emails(session, base_url, path)
        all_found.extend(emails)
        if path != "" and emails:
            break  # stop on first non-homepage page that yields emails
        time.sleep(ENRICHMENT_DELAY_SECONDS)

    # Deduplicate
    seen: set[str] = set()
    unique_emails: list[str] = []
    for em in all_found:
        em_lower = em.lower()
        if em_lower not in seen:
            seen.add(em_lower)
            unique_emails.append(em_lower)

    lead.all_emails = unique_emails

    if not unique_emails:
        return

    # Classify and pick best
    classified = [(em, _classify_email(em)) for em in unique_emails]
    classified.sort(key=lambda x: _priority(x[1]), reverse=True)

    lead.email = classified[0][0]
    lead.email_type = classified[0][1]
