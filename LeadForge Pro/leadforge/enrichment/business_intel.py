"""Extract business description from homepage meta tags and body text."""

import re

from bs4 import BeautifulSoup

from leadforge.config import (
    BUSINESS_DESCRIPTION_MAX_LEN,
    BODY_TEXT_MAX_LEN,
    HTTP_TIMEOUT,
)
from leadforge.models import Lead
from leadforge.utils import get_http_session, log_error


def _extract_meta_description(soup: BeautifulSoup) -> str:
    """Extract meta name=description or og:description."""
    # Standard meta description
    tag = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
    if tag and tag.get("content"):
        return tag["content"].strip()

    # OG description fallback
    og_tag = soup.find("meta", property="og:description")
    if og_tag and og_tag.get("content"):
        return og_tag["content"].strip()

    return ""


def _extract_body_text(soup: BeautifulSoup) -> str:
    """Remove noise tags and return first N chars of body text."""
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    text = soup.get_text(separator=" ")
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text[:BODY_TEXT_MAX_LEN]


def enrich_business_intel(lead: Lead) -> None:
    """
    Fetch homepage, extract meta description + body text.
    Mutates lead.business_description.
    """
    if not lead.website and not lead.domain:
        return

    base_url = lead.website or f"https://{lead.domain}"
    session = get_http_session()

    try:
        resp = session.get(base_url, timeout=HTTP_TIMEOUT)
        if resp.status_code != 200:
            return

        soup = BeautifulSoup(resp.text, "lxml")
        meta_desc = _extract_meta_description(soup)
        body_text = _extract_body_text(soup)

        combined = f"{meta_desc} | {body_text}" if meta_desc else body_text
        lead.business_description = combined[:BUSINESS_DESCRIPTION_MAX_LEN]

    except Exception as e:
        log_error(f"Business intel error {base_url}: {e}")
