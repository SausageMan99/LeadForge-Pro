"""Merge leads across sources; award bonus for multi-source presence."""

from leadforge.models import Lead
from leadforge.config import SCORE_MULTI_SOURCE
from leadforge.utils import log_error


def _merge_into(base: Lead, other: Lead) -> None:
    """Merge `other` into `base`, keeping richest data."""
    # Update source flags
    if other.source_google_places:
        base.source_google_places = True
    if other.source_pages_jaunes:
        base.source_pages_jaunes = True
    if other.source_google_search:
        base.source_google_search = True

    # Fill in missing fields from `other` (prefer already-set values in `base`)
    if not base.name and other.name:
        base.name = other.name
    if not base.address and other.address:
        base.address = other.address
    if not base.city and other.city:
        base.city = other.city
    if not base.phone and other.phone:
        base.phone = other.phone
    if not base.website and other.website:
        base.website = other.website
    if not base.domain and other.domain:
        base.domain = other.domain
    if not base.category and other.category:
        base.category = other.category
    if not base.maps_url and other.maps_url:
        base.maps_url = other.maps_url
    if base.rating == 0 and other.rating:
        base.rating = other.rating
    if base.review_count == 0 and other.review_count:
        base.review_count = other.review_count
    if base.price_level is None and other.price_level is not None:
        base.price_level = other.price_level
    if not base.opening_hours and other.opening_hours:
        base.opening_hours = other.opening_hours

    # Keep keyword/city context
    if not base.keyword and other.keyword:
        base.keyword = other.keyword
    if not base.search_city and other.search_city:
        base.search_city = other.search_city


def deduplicate(all_leads: list[Lead]) -> list[Lead]:
    """
    Merge leads by domain (primary) then phone (secondary).
    Awards +15 source_score to leads found in 2+ sources.
    Returns deduplicated list.
    """
    # Index by domain
    by_domain: dict[str, Lead] = {}
    # Index by phone (for leads without domain)
    by_phone: dict[str, Lead] = {}
    # Leads with neither domain nor phone (keep as-is)
    orphans: list[Lead] = []

    for lead in all_leads:
        domain = lead.domain.strip().lower() if lead.domain else ""
        phone = lead.phone.strip() if lead.phone else ""

        if domain:
            if domain in by_domain:
                _merge_into(by_domain[domain], lead)
            else:
                by_domain[domain] = lead
        elif phone:
            if phone in by_phone:
                _merge_into(by_phone[phone], lead)
            else:
                by_phone[phone] = lead
        else:
            orphans.append(lead)

    # Combine all unique leads
    merged: list[Lead] = list(by_domain.values()) + list(by_phone.values()) + orphans

    # Award multi-source bonus
    for lead in merged:
        if lead.source_count() >= 2:
            lead.source_score = SCORE_MULTI_SOURCE

    return merged
