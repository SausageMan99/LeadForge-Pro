"""Compute 0-100 quality scores and sort leads."""

from leadforge.config import (
    SCORE_EMAIL_PERSONAL_ROLE,
    SCORE_DECISION_MAKER,
    SCORE_RATING_GOOD,
    SCORE_REVIEWS_ENOUGH,
    SCORE_WEBSITE,
    RATING_THRESHOLD,
    REVIEW_COUNT_THRESHOLD,
)
from leadforge.models import Lead


def compute_score(lead: Lead) -> int:
    """Return integer score 0-100 for a single lead."""
    score = 0

    # Email quality
    if lead.email and lead.email_type in ("personal", "role"):
        score += SCORE_EMAIL_PERSONAL_ROLE

    # Decision maker identified
    if lead.decision_maker_name:
        score += SCORE_DECISION_MAKER

    # Google rating
    if lead.rating >= RATING_THRESHOLD:
        score += SCORE_RATING_GOOD

    # Review count
    if lead.review_count >= REVIEW_COUNT_THRESHOLD:
        score += SCORE_REVIEWS_ENOUGH

    # Has website
    if lead.website:
        score += SCORE_WEBSITE

    # Multi-source bonus (already set by deduplicator)
    score += lead.source_score

    return min(score, 100)


def score_all_leads(leads: list[Lead]) -> None:
    """Compute and assign scores in-place, then sort descending."""
    for lead in leads:
        lead.score = compute_score(lead)
    leads.sort(key=lambda x: x.score, reverse=True)
