"""Source B: Pages Jaunes scraping via cloudscraper + BeautifulSoup."""

import time
import urllib.robotparser
from typing import Optional
from urllib.parse import urlparse, parse_qs

import cloudscraper
from bs4 import BeautifulSoup

from leadforge.config import (
    PAGES_JAUNES_BASE_URL,
    PAGES_JAUNES_SEARCH_URL,
    PAGES_JAUNES_DELAY_SECONDS,
)
from leadforge.models import Lead
from leadforge.utils import normalize_domain, clean_phone, log_error


def _build_scraper() -> cloudscraper.CloudScraper:
    """Create a cloudscraper instance mimicking Chrome on Windows."""
    scraper = cloudscraper.create_scraper(
        browser={
            "browser": "chrome",
            "platform": "windows",
            "mobile": False,
        }
    )
    scraper.headers.update({
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    })
    return scraper


def _check_robots(keyword: str, city: str) -> bool:
    """Check robots.txt; log warning but always proceed."""
    try:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{PAGES_JAUNES_BASE_URL}/robots.txt")
        rp.read()
        test_url = PAGES_JAUNES_SEARCH_URL.format(keyword=keyword, city=city, page=1)
        allowed = rp.can_fetch("*", test_url)
        if not allowed:
            log_error(
                f"Pages Jaunes robots.txt disallows crawling "
                f"'{keyword}' in '{city}' — proceeding gracefully"
            )
        return allowed
    except Exception as e:
        log_error(f"Pages Jaunes robots.txt check failed: {e}")
        return True


def _clean_address(raw: str) -> str:
    """Remove 'Voir le plan' and similar noise from address text."""
    return raw.replace("Voir le plan", "").strip()


def _parse_card(card, keyword: str, city: str) -> Optional[Lead]:
    """
    Parse a single PJ listing card (li.bi) into a Lead.
    Note: Phone and website are JS-rendered on PJ — only name/address available here.
    """
    try:
        name_tag = card.select_one("a.bi-denomination")
        name = name_tag.get_text(strip=True) if name_tag else ""
        if not name:
            return None

        # Detail page URL for enrichment fallback
        detail_href = name_tag.get("href", "") if name_tag else ""
        detail_url = f"{PAGES_JAUNES_BASE_URL}{detail_href}" if detail_href else ""

        # Address: div.bi-address contains full address text
        addr_tag = card.select_one("div.bi-address")
        address = _clean_address(addr_tag.get_text(strip=True)) if addr_tag else ""

        # Category from activity span
        cat_tag = card.select_one("span.bi-activity-unit")
        category = cat_tag.get_text(strip=True) if cat_tag else ""

        return Lead(
            name=name,
            address=address,
            city=city,
            category=category,
            website=detail_url,  # use detail URL as placeholder; enrichment will find real site
            domain="",           # no domain from static PJ page; enrichment will update
            source_pages_jaunes=True,
            keyword=keyword,
            search_city=city,
        )
    except Exception as e:
        log_error(f"Pages Jaunes card parse error: {e}")
        return None


def discover_pages_jaunes(keyword: str, city: str, count: int = 40) -> list:
    """
    Scrape Pages Jaunes for keyword+city.
    Returns partial results on error (403/429/etc.).
    """
    _check_robots(keyword, city)
    scraper = _build_scraper()
    leads: list = []
    page = 1

    while len(leads) < count:
        url = PAGES_JAUNES_SEARCH_URL.format(
            keyword=keyword.replace(" ", "+"),
            city=city.replace(" ", "+"),
            page=page,
        )
        try:
            response = scraper.get(url, timeout=15)
            if response.status_code in (403, 429):
                log_error(
                    f"Pages Jaunes HTTP {response.status_code} on page {page} "
                    f"— stopping early with {len(leads)} leads"
                )
                break
            if response.status_code != 200:
                log_error(f"Pages Jaunes HTTP {response.status_code} on page {page}")
                break

            soup = BeautifulSoup(response.text, "lxml")
            cards = soup.select("li.bi")

            if not cards:
                break  # no more results

            for card in cards:
                if len(leads) >= count:
                    break
                lead = _parse_card(card, keyword, city)
                if lead:
                    leads.append(lead)

            page += 1
            time.sleep(PAGES_JAUNES_DELAY_SECONDS)

        except Exception as e:
            log_error(f"Pages Jaunes request error on page {page}: {e}")
            break

    return leads
