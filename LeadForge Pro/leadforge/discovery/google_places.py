"""Source A: Google Places Text Search (new API v1) via direct HTTP."""

import time
from typing import Optional

import requests

from leadforge.config import (
    GOOGLE_PLACES_API_KEY,
    GOOGLE_DELAY_SECONDS,
)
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
    "places.priceLevel",
    "places.regularOpeningHours",
    "places.googleMapsUri",
    "places.primaryTypeDisplayName",
    "nextPageToken",
])


def _build_headers() -> dict:
    return {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_PLACES_API_KEY,
        "X-Goog-FieldMask": _FIELD_MASK,
    }


def fetch_places_page(query: str, page_token: Optional[str] = None) -> tuple:
    """
    Call Places Text Search API. Returns (places_list, next_page_token).
    """
    payload: dict = {
        "textQuery": query,
        "languageCode": "fr",
        "maxResultCount": 20,
    }
    if page_token:
        payload["pageToken"] = page_token

    try:
        resp = requests.post(
            _PLACES_SEARCH_URL,
            headers=_build_headers(),
            json=payload,
            timeout=10,
        )
        if resp.status_code != 200:
            log_error(f"Google Places API HTTP {resp.status_code}: {resp.text[:200]}")
            return [], None
        data = resp.json()
        places = data.get("places", [])
        next_token = data.get("nextPageToken")
        return places, next_token
    except Exception as e:
        log_error(f"Google Places request error: {e}")
        return [], None


def _parse_opening_hours(place: dict) -> list:
    hours_data = place.get("regularOpeningHours", {})
    return hours_data.get("weekdayDescriptions", []) if hours_data else []


def parse_place_to_lead(place: dict, keyword: str, city: str) -> Lead:
    """Convert a new Places API v1 result dict into a Lead."""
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
        price_level=place.get("priceLevel"),
        opening_hours=_parse_opening_hours(place),
        source_google_places=True,
        keyword=keyword,
        search_city=city,
    )


def discover_google_places(keyword: str, city: str, count: int = 40) -> list:
    """
    Fetch up to `count` leads from Google Places new API for keyword+city.
    Returns empty list if API key missing or errors occur.
    """
    if not GOOGLE_PLACES_API_KEY:
        log_error("Google Places: no API key configured — skipping source")
        return []

    query = f"{keyword} {city}"
    leads: list = []
    page_token: Optional[str] = None
    page_num = 0

    while len(leads) < count:
        if page_num > 0:
            time.sleep(2)  # pause between pages

        places, page_token = fetch_places_page(query, page_token if page_num > 0 else None)

        for place in places:
            if len(leads) >= count:
                break
            lead = parse_place_to_lead(place, keyword, city)
            if lead.name:
                leads.append(lead)

        page_num += 1
        if not page_token:
            break

        time.sleep(GOOGLE_DELAY_SECONDS)

    return leads
