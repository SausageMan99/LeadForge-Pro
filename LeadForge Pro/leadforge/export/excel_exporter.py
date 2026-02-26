"""3-sheet XLSX export with conditional formatting."""

from pathlib import Path

import openpyxl
from openpyxl.styles import (
    PatternFill,
    Font,
    Alignment,
    Border,
    Side,
)
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

from leadforge.config import (
    SCORE_TOP_LEADS,
    EXCEL_HEADER_FILL,
    EXCEL_HEADER_FONT_COLOR,
    EXCEL_COLOR_SCALE_MIN,
    EXCEL_COLOR_SCALE_MID,
    EXCEL_COLOR_SCALE_MAX,
)
from leadforge.models import Lead, CampaignStats


COLUMNS = [
    "Rang",
    "Score",
    "Nom",
    "Décideur",
    "Titre",
    "Email",
    "Téléphone",
    "Site",
    "Catégorie",
    "Note Google",
    "Avis",
    "Ville",
    "Email Personnalisé",
    "Objet Email",
]

COL_WIDTHS = [6, 8, 30, 25, 20, 35, 18, 35, 25, 12, 8, 20, 60, 50]


def _header_style(cell, fill_hex: str, font_color_hex: str) -> None:
    cell.fill = PatternFill("solid", fgColor=fill_hex)
    cell.font = Font(bold=True, color=font_color_hex, size=11)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _write_headers(ws) -> None:
    ws.append(COLUMNS)
    for col_idx, (col_name, width) in enumerate(zip(COLUMNS, COL_WIDTHS), start=1):
        cell = ws.cell(row=1, column=col_idx)
        _header_style(cell, EXCEL_HEADER_FILL, EXCEL_HEADER_FONT_COLOR)
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def _lead_row(rank: int, lead: Lead) -> list:
    return [
        rank,
        lead.score,
        lead.name,
        lead.decision_maker_name,
        lead.decision_maker_title,
        lead.email,
        lead.phone,
        lead.website,
        lead.category,
        lead.rating if lead.rating else "",
        lead.review_count if lead.review_count else "",
        lead.city,
        lead.email_body,
        lead.email_subject,
    ]


def _write_leads(ws, leads: list[Lead], start_rank: int = 1) -> None:
    _write_headers(ws)
    for rank, lead in enumerate(leads, start=start_rank):
        row_data = _lead_row(rank, lead)
        ws.append(row_data)
        row_num = ws.max_row
        # Email Personnalisé column (index 13, col M) — wrap text + tall row
        email_col_idx = 13
        cell = ws.cell(row=row_num, column=email_col_idx)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row_num].height = 80


def _apply_score_color_scale(ws, num_rows: int) -> None:
    """Apply red-yellow-green color scale to the Score column (B)."""
    if num_rows < 1:
        return
    score_range = f"B2:B{1 + num_rows}"
    rule = ColorScaleRule(
        start_type="num", start_value=0, start_color=EXCEL_COLOR_SCALE_MIN,
        mid_type="num", mid_value=50, mid_color=EXCEL_COLOR_SCALE_MID,
        end_type="num", end_value=100, end_color=EXCEL_COLOR_SCALE_MAX,
    )
    ws.conditional_formatting.add(score_range, rule)


def _write_stats_sheet(ws, stats: CampaignStats, top_categories: list[tuple]) -> None:
    """Write campaign statistics to the Stats sheet."""
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 25

    header_fill = PatternFill("solid", fgColor=EXCEL_HEADER_FILL)
    header_font = Font(bold=True, color=EXCEL_HEADER_FONT_COLOR, size=12)

    def heading(title: str):
        ws.append([title])
        cell = ws.cell(row=ws.max_row, column=1)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left")

    def row(label: str, value):
        ws.append([label, value])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)

    heading("Campagne")
    row("Mot-clé", stats.keyword)
    row("Ville", stats.city)
    row("Durée (secondes)", f"{stats.duration_seconds:.1f}")
    ws.append([])

    heading("Résultats")
    row("Total leads", stats.total_leads)
    row("Leads avec email", stats.leads_with_email)
    row("Emails personnels", stats.leads_with_personal_email)
    row("Décideurs identifiés", stats.leads_with_decision_maker)
    row("Emails IA générés", stats.leads_with_ai_email)
    row("Score moyen", f"{stats.avg_score:.1f}")
    row("Meilleur lead", stats.top_lead_name)
    row("Score meilleur lead", stats.top_lead_score)
    ws.append([])

    heading("Sources utilisées")
    for src in stats.sources_used:
        ws.append(["", src])
    ws.append([])

    heading("Top 5 Catégories")
    for cat, count in top_categories[:5]:
        row(cat, count)
    ws.append([])

    heading("Temps économisé")
    minutes = stats.time_saved_minutes
    hours = minutes // 60
    remaining_min = minutes % 60
    row("Temps économisé estimé", f"{hours}h {remaining_min}min")
    row("(vs. prospection manuelle)", f"{stats.total_leads} leads × 8 min")


def export_excel(
    leads: list[Lead],
    stats: CampaignStats,
    output_path: Path,
) -> None:
    """Write a 3-sheet XLSX file."""
    wb = openpyxl.Workbook()

    # Sheet 1: Top Leads (score >= SCORE_TOP_LEADS)
    ws1 = wb.active
    ws1.title = "🏆 Top Leads"
    top_leads = [l for l in leads if l.score >= SCORE_TOP_LEADS]
    _write_leads(ws1, top_leads)
    _apply_score_color_scale(ws1, len(top_leads))

    # Sheet 2: All Leads
    ws2 = wb.create_sheet("📋 All Leads")
    _write_leads(ws2, leads)
    _apply_score_color_scale(ws2, len(leads))

    # Sheet 3: Stats
    ws3 = wb.create_sheet("📊 Stats")
    from collections import Counter
    category_counts = Counter(l.category for l in leads if l.category)
    top_categories = category_counts.most_common(5)
    _write_stats_sheet(ws3, stats, top_categories)

    wb.save(output_path)
