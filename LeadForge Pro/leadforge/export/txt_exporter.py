"""Human-readable campaign text file export."""

from pathlib import Path
from datetime import datetime

from leadforge.models import Lead, CampaignStats

BORDER = "=" * 70
THIN_BORDER = "-" * 70


def _format_lead_block(rank: int, lead: Lead) -> str:
    lines = [
        THIN_BORDER,
        f"  #{rank:02d} | Score: {lead.score}/100 | {lead.name}",
        THIN_BORDER,
    ]

    if lead.category:
        lines.append(f"  Secteur     : {lead.category}")
    if lead.address:
        lines.append(f"  Adresse     : {lead.address}")
    if lead.phone:
        lines.append(f"  Téléphone   : {lead.phone}")
    if lead.website:
        lines.append(f"  Site web    : {lead.website}")
    if lead.rating:
        lines.append(f"  Google      : {lead.rating}/5 ({lead.review_count} avis)")
    if lead.decision_maker_name:
        title = f" — {lead.decision_maker_title}" if lead.decision_maker_title else ""
        lines.append(f"  Décideur    : {lead.decision_maker_name}{title}")
    if lead.email:
        lines.append(f"  Email       : {lead.email} [{lead.email_type}]")

    # Sources
    sources = []
    if lead.source_google_places:
        sources.append("Google Places")
    if lead.source_pages_jaunes:
        sources.append("Pages Jaunes")
    if lead.source_google_search:
        sources.append("Google Search")
    if sources:
        lines.append(f"  Sources     : {', '.join(sources)}")

    if lead.email_subject:
        lines.append(f"\n  OBJET       : {lead.email_subject}")
    if lead.email_body:
        lines.append(f"\n  EMAIL PERSONNALISÉ:")
        for email_line in lead.email_body.split("\n"):
            lines.append(f"    {email_line}")

    lines.append("")
    return "\n".join(lines)


def _format_header(stats: CampaignStats) -> str:
    generated_at = datetime.now().strftime("%d/%m/%Y à %H:%M")
    minutes = stats.time_saved_minutes
    hours = minutes // 60
    remaining_min = minutes % 60

    lines = [
        BORDER,
        "  LEADFORGE PRO — RAPPORT DE CAMPAGNE",
        BORDER,
        f"  Généré le    : {generated_at}",
        f"  Mot-clé      : {stats.keyword}",
        f"  Ville        : {stats.city}",
        f"  Durée        : {stats.duration_seconds:.0f} secondes",
        THIN_BORDER,
        "  RÉSULTATS",
        THIN_BORDER,
        f"  Total leads        : {stats.total_leads}",
        f"  Avec email         : {stats.leads_with_email}",
        f"  Emails personnels  : {stats.leads_with_personal_email}",
        f"  Décideurs          : {stats.leads_with_decision_maker}",
        f"  Emails IA générés  : {stats.leads_with_ai_email}",
        f"  Score moyen        : {stats.avg_score:.1f}/100",
        f"  Meilleur lead      : {stats.top_lead_name} ({stats.top_lead_score}/100)",
        THIN_BORDER,
        "  TEMPS ÉCONOMISÉ",
        THIN_BORDER,
        f"  {stats.total_leads} leads × 8 min = {hours}h {remaining_min}min économisées",
        f"  Sources utilisées  : {', '.join(stats.sources_used)}",
        BORDER,
        "",
    ]
    return "\n".join(lines)


def export_txt(
    leads: list[Lead],
    stats: CampaignStats,
    output_path: Path,
) -> None:
    """Write a human-readable campaign report."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(_format_header(stats))
        f.write(f"\n  {len(leads)} LEADS TROUVÉS\n\n")
        for rank, lead in enumerate(leads, start=1):
            f.write(_format_lead_block(rank, lead))
        f.write(BORDER + "\n")
        f.write("  Généré par LeadForge Pro\n")
        f.write(BORDER + "\n")
