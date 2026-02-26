"""Shared data contracts for LeadForge Pro."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Lead:
    # Basic business info
    name: str = ""
    address: str = ""
    city: str = ""
    phone: str = ""
    website: str = ""
    domain: str = ""
    category: str = ""
    maps_url: str = ""

    # Google Places specific
    rating: float = 0.0
    review_count: int = 0
    price_level: Optional[int] = None
    opening_hours: list[str] = field(default_factory=list)

    # Source tracking
    source_google_places: bool = False
    source_pages_jaunes: bool = False
    source_google_search: bool = False
    source_score: int = 0

    # Contact enrichment
    email: str = ""
    all_emails: list[str] = field(default_factory=list)
    email_type: str = ""  # "personal" | "role" | "generic" | ""

    # Decision maker
    decision_maker_name: str = ""
    decision_maker_title: str = ""

    # Business intel
    business_description: str = ""

    # Scoring
    score: int = 0

    # AI personalization
    email_body: str = ""
    email_subject: str = ""

    # Search context
    keyword: str = ""
    search_city: str = ""

    def source_count(self) -> int:
        """Return how many sources found this lead."""
        return sum([
            self.source_google_places,
            self.source_pages_jaunes,
            self.source_google_search,
        ])


@dataclass
class CampaignStats:
    keyword: str = ""
    city: str = ""
    total_leads: int = 0
    leads_with_email: int = 0
    leads_with_personal_email: int = 0
    leads_with_decision_maker: int = 0
    leads_with_ai_email: int = 0
    avg_score: float = 0.0
    top_lead_name: str = ""
    top_lead_score: int = 0
    sources_used: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    time_saved_minutes: int = 0
