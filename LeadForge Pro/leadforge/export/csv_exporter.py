"""HubSpot/Lemlist compatible CSV export (utf-8-sig encoding)."""

import csv
from pathlib import Path

from leadforge.models import Lead


HUBSPOT_FIELDS = [
    "First Name",
    "Last Name",
    "Company Name",
    "Email Address",
    "Phone Number",
    "Website URL",
    "City",
    "Industry",
    "Google Rating",
    "Review Count",
    "Lead Score",
    "Decision Maker Name",
    "Decision Maker Title",
    "Email Subject",
    "Email Body",
    "Source",
]


def _split_name(full_name: str) -> tuple[str, str]:
    """Split 'First Last' into ('First', 'Last'). Handles edge cases."""
    parts = full_name.strip().split(" ", 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return parts[0] if parts else "", ""


def _source_string(lead: Lead) -> str:
    """Build a human-readable source string."""
    sources = []
    if lead.source_google_places:
        sources.append("Google Places")
    if lead.source_pages_jaunes:
        sources.append("Pages Jaunes")
    if lead.source_google_search:
        sources.append("Google Search")
    return ", ".join(sources) if sources else "Unknown"


def _lead_to_row(lead: Lead) -> dict:
    first_name, last_name = _split_name(lead.decision_maker_name)
    return {
        "First Name": first_name,
        "Last Name": last_name,
        "Company Name": lead.name,
        "Email Address": lead.email,
        "Phone Number": lead.phone,
        "Website URL": lead.website,
        "City": lead.city,
        "Industry": lead.category,
        "Google Rating": lead.rating if lead.rating else "",
        "Review Count": lead.review_count if lead.review_count else "",
        "Lead Score": lead.score,
        "Decision Maker Name": lead.decision_maker_name,
        "Decision Maker Title": lead.decision_maker_title,
        "Email Subject": lead.email_subject,
        "Email Body": lead.email_body,
        "Source": _source_string(lead),
    }


def export_csv(leads: list[Lead], output_path: Path) -> None:
    """Write HubSpot-compatible CSV with utf-8-sig encoding."""
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=HUBSPOT_FIELDS)
        writer.writeheader()
        for lead in leads:
            writer.writerow(_lead_to_row(lead))
