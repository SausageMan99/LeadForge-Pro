"""LeadForge Pro CLI — Click + Rich interface."""

import time
import re
from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    BarColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.panel import Panel
from rich.table import Table
from rich import box

from leadforge.config import OUTPUT_DIR
from leadforge.models import Lead, CampaignStats
from leadforge.discovery.google_places import discover_google_places
from leadforge.discovery.pages_jaunes import discover_pages_jaunes
from leadforge.discovery.google_search import discover_google_search
from leadforge.discovery.deduplicator import deduplicate
from leadforge.enrichment.contact_finder import enrich_contact
from leadforge.enrichment.decision_maker import enrich_decision_maker
from leadforge.enrichment.business_intel import enrich_business_intel
from leadforge.enrichment.scorer import score_all_leads
from leadforge.ai.personalizer import personalize_all_leads
from leadforge.export.excel_exporter import export_excel
from leadforge.export.csv_exporter import export_csv
from leadforge.export.txt_exporter import export_txt

console = Console()


def _slugify(text: str) -> str:
    """Convert text to filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:40]


def _build_output_prefix(keyword: str, city: str) -> str:
    date_str = datetime.now().strftime("%Y%m%d")
    kw_slug = _slugify(keyword)
    city_slug = _slugify(city)
    return f"{kw_slug}_{city_slug}_{date_str}"


def _build_stats(
    leads: list[Lead],
    keyword: str,
    city: str,
    duration: float,
    ai_count: int,
    sources_used: list[str],
) -> CampaignStats:
    stats = CampaignStats(
        keyword=keyword,
        city=city,
        total_leads=len(leads),
        leads_with_email=sum(1 for l in leads if l.email),
        leads_with_personal_email=sum(
            1 for l in leads if l.email_type in ("personal", "role")
        ),
        leads_with_decision_maker=sum(1 for l in leads if l.decision_maker_name),
        leads_with_ai_email=ai_count,
        avg_score=sum(l.score for l in leads) / len(leads) if leads else 0.0,
        top_lead_name=leads[0].name if leads else "",
        top_lead_score=leads[0].score if leads else 0,
        sources_used=sources_used,
        duration_seconds=duration,
        time_saved_minutes=len(leads) * 8,
    )
    return stats


def _print_summary(stats: CampaignStats, output_files: list[str]) -> None:
    minutes = stats.time_saved_minutes
    hours = minutes // 60
    remaining_min = minutes % 60

    table = Table(box=box.ROUNDED, show_header=False, padding=(0, 1))
    table.add_column("Metric", style="bold cyan", min_width=28)
    table.add_column("Value", style="white")

    table.add_row("Total leads trouvés", str(stats.total_leads))
    table.add_row("Leads avec email", str(stats.leads_with_email))
    table.add_row("Emails personnels/rôle", str(stats.leads_with_personal_email))
    table.add_row("Décideurs identifiés", str(stats.leads_with_decision_maker))
    table.add_row("Emails IA générés", str(stats.leads_with_ai_email))
    table.add_row("Score moyen", f"{stats.avg_score:.1f}/100")
    table.add_row("Meilleur lead", f"{stats.top_lead_name} ({stats.top_lead_score}/100)")
    table.add_row("Temps économisé", f"{hours}h {remaining_min}min")
    table.add_row("Sources utilisées", ", ".join(stats.sources_used))
    table.add_row("Durée", f"{stats.duration_seconds:.1f}s")
    table.add_section()
    for f in output_files:
        table.add_row("Fichier", f)

    panel = Panel(
        table,
        title="[bold green]LeadForge Pro — Campagne terminée[/bold green]",
        border_style="green",
        padding=(1, 2),
    )
    console.print()
    console.print(panel)


@click.group()
def main():
    """LeadForge Pro — Automated B2B Lead Prospecting."""
    pass


@main.command()
@click.option("--keyword", "-k", required=True, help="Business type to search (e.g. 'boulangerie artisanale')")
@click.option("--city", "-c", required=True, help="Target city (e.g. 'Bordeaux')")
@click.option("--count", "-n", default=40, show_default=True, help="Max leads to collect")
@click.option("--service", "-s", default="", help="Optional service qualifier")
@click.option("--no-ai", "no_ai", is_flag=True, default=False, help="Skip AI email generation")
@click.option(
    "--format", "formats",
    default="excel,csv,txt",
    show_default=True,
    help="Comma-separated export formats: excel,csv,txt",
)
def search(keyword: str, city: str, count: int, service: str, no_ai: bool, formats: str):
    """Search for B2B leads and generate a personalized outreach campaign."""
    start_time = time.time()

    if service:
        keyword = f"{keyword} {service}"

    use_ai = not no_ai
    requested_formats = [f.strip().lower() for f in formats.split(",")]

    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    console.print(
        Panel(
            f"[bold]Recherche[/bold]: [cyan]{keyword}[/cyan]\n"
            f"[bold]Ville[/bold]: [cyan]{city}[/cyan]\n"
            f"[bold]Objectif[/bold]: {count} leads | "
            f"[bold]IA[/bold]: {'[red]désactivée[/red]' if no_ai else '[green]activée[/green]'} | "
            f"[bold]Formats[/bold]: {formats}",
            title="[bold blue]LeadForge Pro[/bold blue]",
            border_style="blue",
        )
    )

    all_leads: list[Lead] = []
    sources_used: list[str] = []

    # ─── Step 1: Discovery ────────────────────────────────────────────────────
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=False,
    ) as progress:
        disc_task = progress.add_task("Step 1/4 — Découverte des leads", total=3)

        # Google Places
        progress.update(disc_task, description="Step 1/4 — Google Places...")
        gp_leads = discover_google_places(keyword, city, count)
        if gp_leads:
            sources_used.append("Google Places")
        all_leads.extend(gp_leads)
        progress.advance(disc_task)

        # Pages Jaunes
        progress.update(disc_task, description="Step 1/4 — Pages Jaunes...")
        pj_leads = discover_pages_jaunes(keyword, city, count)
        if pj_leads:
            sources_used.append("Pages Jaunes")
        all_leads.extend(pj_leads)
        progress.advance(disc_task)

        # Google Search
        progress.update(disc_task, description="Step 1/4 — Google Search organique...")
        gs_leads = discover_google_search(keyword, city)
        if gs_leads:
            sources_used.append("Google Search")
        all_leads.extend(gs_leads)
        progress.advance(disc_task)

    # Deduplicate
    console.print(f"  [dim]Dédoublonnage de {len(all_leads)} résultats bruts...[/dim]")
    leads = deduplicate(all_leads)
    leads = leads[:count]  # cap at requested count
    console.print(f"  [green]✓[/green] {len(leads)} leads uniques identifiés\n")

    if not leads:
        console.print("[bold red]Aucun lead trouvé. Vérifiez vos API keys et connexion.[/bold red]")
        return

    # ─── Step 2: Enrichment ───────────────────────────────────────────────────
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=False,
    ) as progress:
        enrich_task = progress.add_task(
            "Step 2/4 — Enrichissement des leads",
            total=len(leads) * 3,
        )

        for lead in leads:
            progress.update(enrich_task, description=f"Step 2/4 — Contact: {lead.name[:30]}")
            enrich_contact(lead)
            progress.advance(enrich_task)

            progress.update(enrich_task, description=f"Step 2/4 — Décideur: {lead.name[:30]}")
            enrich_decision_maker(lead)
            progress.advance(enrich_task)

            progress.update(enrich_task, description=f"Step 2/4 — Business intel: {lead.name[:30]}")
            enrich_business_intel(lead)
            progress.advance(enrich_task)

    # Score and sort
    score_all_leads(leads)
    console.print(
        f"  [green]✓[/green] Enrichissement terminé — "
        f"{sum(1 for l in leads if l.email)} emails, "
        f"{sum(1 for l in leads if l.decision_maker_name)} décideurs\n"
    )

    # ─── Step 3: AI Personalization ───────────────────────────────────────────
    ai_count = 0
    if use_ai:
        eligible_count = sum(1 for l in leads if l.score >= 50 and l.business_description)
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        ) as progress:
            ai_task = progress.add_task(
                f"Step 3/4 — Génération IA ({eligible_count} leads éligibles)",
                total=max(eligible_count, 1),
            )

            for lead in leads:
                if lead.score >= 50 and lead.business_description:
                    progress.update(ai_task, description=f"Step 3/4 — IA: {lead.name[:30]}")
                    # Individual lead AI (import inside to avoid circular)
                    from leadforge.ai.personalizer import personalize_lead
                    try:
                        import anthropic as _anthropic
                        from leadforge.config import ANTHROPIC_API_KEY
                        if ANTHROPIC_API_KEY:
                            client = _anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
                            personalize_lead(client, lead)
                            ai_count += 1
                    except Exception:
                        pass
                    progress.advance(ai_task)
        console.print(f"  [green]✓[/green] {ai_count} emails IA générés\n")
    else:
        console.print("  [yellow]⚠[/yellow]  Génération IA désactivée (--no-ai)\n")

    # ─── Step 4: Export ───────────────────────────────────────────────────────
    duration = time.time() - start_time
    stats = _build_stats(leads, keyword, city, duration, ai_count, sources_used)
    prefix = _build_output_prefix(keyword, city)
    output_files: list[str] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
        transient=False,
    ) as progress:
        export_task = progress.add_task("Step 4/4 — Export", total=len(requested_formats))

        if "excel" in requested_formats:
            xlsx_path = OUTPUT_DIR / f"{prefix}.xlsx"
            progress.update(export_task, description="Step 4/4 — Export Excel...")
            export_excel(leads, stats, xlsx_path)
            output_files.append(str(xlsx_path))
            progress.advance(export_task)

        if "csv" in requested_formats:
            csv_path = OUTPUT_DIR / f"{prefix}.csv"
            progress.update(export_task, description="Step 4/4 — Export CSV...")
            export_csv(leads, csv_path)
            output_files.append(str(csv_path))
            progress.advance(export_task)

        if "txt" in requested_formats:
            txt_path = OUTPUT_DIR / f"{prefix}.txt"
            progress.update(export_task, description="Step 4/4 — Export TXT...")
            export_txt(leads, stats, txt_path)
            output_files.append(str(txt_path))
            progress.advance(export_task)

    # Print final summary
    _print_summary(stats, output_files)


if __name__ == "__main__":
    main()
