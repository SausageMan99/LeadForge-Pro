"""Generate personalized B2B emails using Claude Haiku."""

import anthropic

from leadforge.config import (
    ANTHROPIC_API_KEY,
    CLAUDE_MODEL,
    SCORE_MIN_FOR_AI,
)
from leadforge.models import Lead
from leadforge.utils import log_error


def _build_email_prompt(lead: Lead) -> str:
    """Build the user prompt for email body generation."""
    parts = [f"Entreprise : {lead.name}"]
    if lead.category:
        parts.append(f"Secteur : {lead.category}")
    if lead.city:
        parts.append(f"Ville : {lead.city}")
    if lead.decision_maker_name:
        parts.append(f"Décideur : {lead.decision_maker_name}")
        if lead.decision_maker_title:
            parts.append(f"Titre : {lead.decision_maker_title}")
    if lead.rating:
        parts.append(f"Note Google : {lead.rating}/5 ({lead.review_count} avis)")
    if lead.business_description:
        # Truncate for prompt efficiency
        desc = lead.business_description[:400]
        parts.append(f"Description : {desc}")
    if lead.keyword:
        parts.append(f"Mot-clé de recherche : {lead.keyword}")

    context = "\n".join(parts)

    return (
        f"Voici les informations sur le prospect :\n\n{context}\n\n"
        "Rédige un email de prospection B2B court (3-4 paragraphes max), "
        "professionnel et personnalisé en français. "
        "L'email doit :\n"
        "- Commencer par une accroche personnalisée liée à leur activité\n"
        "- Mentionner une valeur concrète que nous pouvons apporter\n"
        "- Avoir un appel à l'action clair (demander un appel de 15 minutes)\n"
        "- Être chaleureux mais professionnel\n"
        "Ne pas inclure de ligne d'objet ni de signature. "
        "Commencer directement par 'Bonjour' suivi du prénom si disponible."
    )


def _build_subject_prompt(lead: Lead) -> str:
    """Build the user prompt for subject line generation."""
    return (
        f"Génère une ligne d'objet d'email accrocheur et personnalisé pour "
        f"prospecter '{lead.name}' dans le secteur '{lead.category or lead.keyword}' "
        f"à {lead.city}. "
        "Maximum 60 caractères. Pas de majuscules excessives. "
        "Répondre avec UNIQUEMENT la ligne d'objet, rien d'autre."
    )


def personalize_lead(client: anthropic.Anthropic, lead: Lead) -> None:
    """Generate email body and subject for a single lead. Mutates in place."""
    # Generate email body
    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=400,
            temperature=0.7,
            system=(
                "Tu es un expert en copywriting B2B en français. "
                "Tu rédiges des emails de prospection courts, personnalisés et efficaces "
                "qui obtiennent des réponses. Ton style est professionnel mais humain."
            ),
            messages=[
                {"role": "user", "content": _build_email_prompt(lead)}
            ],
        )
        lead.email_body = response.content[0].text.strip()
    except Exception as e:
        log_error(f"AI email body error for {lead.name}: {e}")

    # Generate subject line
    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=30,
            temperature=0.7,
            system="Tu es un expert en copywriting B2B. Réponds uniquement avec la ligne d'objet.",
            messages=[
                {"role": "user", "content": _build_subject_prompt(lead)}
            ],
        )
        lead.email_subject = response.content[0].text.strip()
    except Exception as e:
        log_error(f"AI subject line error for {lead.name}: {e}")


def personalize_all_leads(leads: list[Lead], use_ai: bool = True) -> int:
    """
    Generate personalized emails for eligible leads.
    Returns count of leads processed.
    """
    if not use_ai or not ANTHROPIC_API_KEY:
        return 0

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    except Exception as e:
        log_error(f"Failed to initialize Anthropic client: {e}")
        return 0

    eligible = [
        lead for lead in leads
        if lead.score >= SCORE_MIN_FOR_AI and lead.business_description
    ]

    for lead in eligible:
        personalize_lead(client, lead)

    return len(eligible)
