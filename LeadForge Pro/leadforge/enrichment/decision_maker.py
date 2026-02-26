"""Scrape team pages to find the primary decision maker."""

import re
import time

from bs4 import BeautifulSoup

from leadforge.config import (
    TEAM_PAGES,
    DECISION_MAKER_TITLE_KEYWORDS,
    ENRICHMENT_DELAY_SECONDS,
    HTTP_TIMEOUT,
)
from leadforge.models import Lead
from leadforge.utils import get_http_session, log_error

# Capitalized name pattern (French names)
CAPITALIZED_NAME_RE = re.compile(r"\b([A-ZÀÂÄÉÈÊËÎÏÔÙÛÜÇ][a-zàâäéèêëîïôùûüç\-]{1,})\b")


def _find_decision_maker_in_html(html: str) -> tuple[str, str]:
    """
    Search HTML text for title keywords and extract nearby capitalized words as name.
    Returns (name, title) or ("", "").
    """
    soup = BeautifulSoup(html, "lxml")

    # Remove noise tags
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)

    # Look for title keywords in the text
    text_lower = text.lower()

    for kw in DECISION_MAKER_TITLE_KEYWORDS:
        idx = text_lower.find(kw)
        if idx == -1:
            continue

        # Extract a window around the keyword
        window_start = max(0, idx - 120)
        window_end = min(len(text), idx + len(kw) + 120)
        window = text[window_start:window_end]

        # Find capitalized name candidates in this window
        names = CAPITALIZED_NAME_RE.findall(window)

        # Filter out the keyword itself and common noise
        noise = {
            "Le", "La", "Les", "De", "Du", "Des", "Et", "En", "Un", "Une",
            "Notre", "Nos", "Mon", "Ma", "Mes", "Votre", "Vos",
        }
        clean_names = [n for n in names if n not in noise and len(n) > 2]

        if len(clean_names) >= 2:
            name = " ".join(clean_names[:2])
            return name, kw

    return "", ""


def enrich_decision_maker(lead: Lead) -> None:
    """
    Scrape team pages to find decision_maker_name and decision_maker_title.
    Mutates the lead in place.
    """
    if not lead.website and not lead.domain:
        return

    base_url = lead.website or f"https://{lead.domain}"
    session = get_http_session()

    for path in TEAM_PAGES:
        url = base_url.rstrip("/") + path
        try:
            resp = session.get(url, timeout=HTTP_TIMEOUT)
            if resp.status_code != 200:
                continue

            name, title = _find_decision_maker_in_html(resp.text)
            if name:
                lead.decision_maker_name = name
                lead.decision_maker_title = title
                return

            time.sleep(ENRICHMENT_DELAY_SECONDS)

        except Exception as e:
            log_error(f"Decision maker scrape error {url}: {e}")

    # Fallback: try homepage
    try:
        resp = session.get(base_url, timeout=HTTP_TIMEOUT)
        if resp.status_code == 200:
            name, title = _find_decision_maker_in_html(resp.text)
            if name:
                lead.decision_maker_name = name
                lead.decision_maker_title = title
    except Exception as e:
        log_error(f"Decision maker homepage fallback error {base_url}: {e}")
