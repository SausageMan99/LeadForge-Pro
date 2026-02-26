"""All constants, API keys, thresholds — no magic strings elsewhere."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- API Keys ---
GOOGLE_PLACES_API_KEY: str = os.getenv("GOOGLE_PLACES_API_KEY", "")
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

# --- AI Model ---
CLAUDE_MODEL: str = "claude-haiku-4-5-20251001"

# --- Scoring thresholds ---
SCORE_MIN_FOR_AI: int = 50
SCORE_TOP_LEADS: int = 60

# --- Scoring weights ---
SCORE_EMAIL_PERSONAL_ROLE: int = 30
SCORE_DECISION_MAKER: int = 25
SCORE_RATING_GOOD: int = 10       # rating >= 4.0
SCORE_REVIEWS_ENOUGH: int = 10    # review_count >= 20
SCORE_WEBSITE: int = 10
SCORE_MULTI_SOURCE: int = 15      # appears in 2+ sources

RATING_THRESHOLD: float = 4.0
REVIEW_COUNT_THRESHOLD: int = 20

# --- Rate limits ---
GOOGLE_DELAY_SECONDS: float = 0.5
PAGES_JAUNES_DELAY_SECONDS: float = 1.5
ENRICHMENT_DELAY_SECONDS: float = 0.5
HTTP_TIMEOUT: int = 8

# --- Contact finder pages (in priority order) ---
CONTACT_PAGES: list[str] = [
    "",
    "/contact",
    "/about",
    "/equipe",
    "/nous-contacter",
    "/a-propos",
    "/qui-sommes-nous",
]

# --- Generic email prefixes to deprioritize ---
GENERIC_EMAIL_PREFIXES: list[str] = [
    "contact",
    "info",
    "hello",
    "bonjour",
    "admin",
    "support",
    "service",
    "commercial",
    "vente",
    "accueil",
    "secretariat",
    "courrier",
    "mail",
    "noreply",
    "no-reply",
    "donotreply",
    "webmaster",
    "postmaster",
]

# --- Decision maker title keywords ---
DECISION_MAKER_TITLE_KEYWORDS: list[str] = [
    "directeur",
    "fondateur",
    "gérant",
    "président",
    "ceo",
    "founder",
    "responsable",
    "manager",
    "dg",
    "pdg",
    "dirigeant",
    "directrice",
    "cofondateur",
    "co-fondateur",
    "associé",
    "partner",
]

# --- Role email prefixes ---
ROLE_EMAIL_PREFIXES: list[str] = [
    "direction",
    "dg",
    "pdg",
    "ceo",
    "directeur",
    "president",
    "gerant",
    "fondateur",
    "dirigeant",
]

# --- Team pages to scrape for decision maker ---
TEAM_PAGES: list[str] = [
    "/equipe",
    "/notre-equipe",
    "/about",
    "/team",
    "/a-propos",
    "/qui-sommes-nous",
]

# --- Excel colors ---
EXCEL_HEADER_FILL: str = "1E3A5F"
EXCEL_HEADER_FONT_COLOR: str = "FFFFFF"
EXCEL_COLOR_SCALE_MIN: str = "FF0000"   # red
EXCEL_COLOR_SCALE_MID: str = "FFFF00"   # yellow
EXCEL_COLOR_SCALE_MAX: str = "00B050"   # green

# --- Output ---
OUTPUT_DIR: Path = Path("./leadforge_output")
ERROR_LOG: Path = Path("leadforge_errors.log")

# --- Google Places API fields ---
PLACES_DETAIL_FIELDS: list[str] = [
    "name",
    "formatted_address",
    "formatted_phone_number",
    "website",
    "rating",
    "user_ratings_total",
    "price_level",
    "opening_hours",
    "url",
]

# --- Pages Jaunes ---
PAGES_JAUNES_BASE_URL: str = "https://www.pagesjaunes.fr"
PAGES_JAUNES_SEARCH_URL: str = (
    "https://www.pagesjaunes.fr/annuaire/chercherlespros"
    "?quoiqui={keyword}&ou={city}&page={page}"
)

# --- Misc ---
BUSINESS_DESCRIPTION_MAX_LEN: int = 1200
BODY_TEXT_MAX_LEN: int = 1000
