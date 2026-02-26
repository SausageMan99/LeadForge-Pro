"""
Source C: Supplementary Google Places search with alternate query variants.
Uses the same new Places API (v1) but with different query phrasing to surface
additional businesses not returned by the primary keyword search.
"""

import requests

from leadforge.config import GOOGLE_PLACES_API_KEY
from leadforge.models import Lead
from leadforge.utils import normalize_domain, clean_phone, log_error

_PLACES_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
_FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.nationalPhoneNumber",
    "places.websiteUri",
    "places.rating",
    "places.userRatingCount",
    "places.googleMapsUri",
    "places.primaryTypeDisplayName",
])


def _search_places(query: str, count: int = 20) -> list:
    """Run a single Places Text Search query and return raw place dicts."""
    if not GOOGLE_PLACES_API_KEY:
        return []
    try:
        resp = requests.post(
            _PLACES_SEARCH_URL,
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": GOOGLE_PLACES_API_KEY,
                "X-Goog-FieldMask": _FIELD_MASK,
            },
            json={
                "textQuery": query,
                "languageCode": "fr",
                "maxResultCount": min(count, 20),
            },
            timeout=10,
        )
        if resp.status_code != 200:
            log_error(f"Google Search (C) HTTP {resp.status_code} for '{query}'")
            return []
        return resp.json().get("places", [])
    except Exception as e:
        log_error(f"Google Search (C) error for '{query}': {e}")
        return []


def _place_to_lead(place: dict, keyword: str, city: str) -> Lead:
    website = place.get("websiteUri", "") or ""
    phone_raw = place.get("nationalPhoneNumber", "") or ""
    display_name = place.get("displayName", {})
    name = display_name.get("text", "") if display_name else ""
    type_display = place.get("primaryTypeDisplayName", {})
    category = type_display.get("text", "") if type_display else ""

    return Lead(
        name=name,
        address=place.get("formattedAddress", ""),
        city=city,
        phone=clean_phone(phone_raw),
        website=website,
        domain=normalize_domain(website),
        category=category,
        maps_url=place.get("googleMapsUri", ""),
        rating=float(place.get("rating", 0) or 0),
        review_count=int(place.get("userRatingCount", 0) or 0),
        source_google_search=True,
        keyword=keyword,
        search_city=city,
    )


def discover_google_search(keyword: str, city: str) -> list:
    """
    Run two alternate-phrased Google Places queries to find additional leads.
    Results are deduplicated downstream by domain/phone.
    """
    # Use different phrasings than the primary source to surface different results
    queries = [
        f"{keyword} {city} France",
        f"artisan {keyword} {city}",
    ]

    seen_ids: set = set()
    leads: list = []

    for query in queries:
        for place in _search_places(query, count=20):
            place_id = place.get("id", "")
            if place_id and place_id not in seen_ids:
                seen_ids.add(place_id)
                lead = _place_to_lead(place, keyword, city)
                if lead.name:
                    leads.append(lead)

    return leads
