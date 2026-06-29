"""Generer profesjonell PDF-rapport fra undersøkelsesresultater."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.investigation import InvestigationResponse, SearchResult

BRAND_BLUE = colors.HexColor("#1452E0")
MUTED = colors.HexColor("#4A5568")
LIGHT_ROW = colors.HexColor("#F4F7FF")


def build_investigation_pdf(response: InvestigationResponse) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"Nordic OSINT — {response.subject.full_name}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=22,
        textColor=BRAND_BLUE,
        alignment=TA_CENTER,
        spaceAfter=12,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=MUTED,
        alignment=TA_CENTER,
        spaceAfter=18,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=BRAND_BLUE,
        spaceBefore=14,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.black,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8,
        textColor=MUTED,
        leading=11,
    )

    story: list = []
    subject_name = _subject_name(response)
    timestamp = response.timestamp
    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            timestamp = datetime.utcnow()
    elif not isinstance(timestamp, datetime):
        timestamp = datetime.utcnow()

    story.append(Paragraph("Nordic OSINT", title_style))
    story.append(Paragraph("Bakgrunnssjekk — undersøkelsesrapport", subtitle_style))
    story.append(_info_table(subject_name, timestamp, response.investigation_id))
    story.append(Spacer(1, 0.4 * cm))
    story.append(
        Paragraph(
            "Denne rapporten er generert på grunnlag av samtykkebasert OSINT. "
            "Automatiserte treff og lenker må verifiseres manuelt før bruk i beslutningsgrunnlag.",
            small_style,
        )
    )
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph("Sammendrag", heading_style))
    story.append(
        Paragraph(
            f"Totalt <b>{_summary_value(response, 'total_results')}</b> resultater, "
            f"<b>{_summary_value(response, 'findings_count')}</b> funn, "
            f"<b>{_summary_value(response, 'modules_run')}</b> moduler kjørt.",
            body_style,
        )
    )
    by_category = _summary_dict(response, "by_category")
    if by_category:
        rows = [["Kategori", "Antall"]] + [
            [_category_label(key), str(count)]
            for key, count in sorted(by_category.items(), key=lambda item: item[0])
        ]
        story.append(_styled_table(rows, col_widths=[8 * cm, 4 * cm]))
    story.append(Spacer(1, 0.3 * cm))

    findings = list(response.findings) or [r for r in response.results if r.result_type and r.result_type.value == "finding"]
    story.append(Paragraph("Funn", heading_style))
    if findings:
        for result in findings[:40]:
            story.extend(_result_block(result, body_style, small_style))
    else:
        story.append(Paragraph("Ingen automatiske funn registrert.", body_style))

    links = [r for r in response.results if r.url]
    story.append(PageBreak())
    story.append(Paragraph("Søkelenker", heading_style))
    if links:
        rows = [["Kilde", "Tittel", "URL"]]
        for result in links[:120]:
            rows.append([
                _escape(result.source),
                _escape(result.title[:80]),
                _escape(result.url or ""),
            ])
        story.append(_styled_table(rows, col_widths=[3.2 * cm, 5.2 * cm, 8.6 * cm], font_size=7))
    else:
        story.append(Paragraph("Ingen lenker i rapporten.", body_style))

    metadata = [r for r in response.results if r.result_type and r.result_type.value in {"metadata", "probe_summary"}]
    if metadata:
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph("Analyse og metadata", heading_style))
        for result in metadata[:30]:
            story.extend(_result_block(result, body_style, small_style))

    story.append(Spacer(1, 0.8 * cm))
    story.append(
        Paragraph(
            f"Generert {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} · Nordic OSINT · Konfidensielt",
            small_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()


def _subject_name(response: InvestigationResponse) -> str:
    subject = response.subject
    if isinstance(subject, dict):
        return str(subject.get("full_name", "Ukjent"))
    return str(getattr(subject, "full_name", "Ukjent"))


def _summary_value(response: InvestigationResponse, key: str) -> int:
    summary = response.summary
    if isinstance(summary, dict):
        return int(summary.get(key, 0) or 0)
    return int(getattr(summary, key, 0) or 0)


def _summary_dict(response: InvestigationResponse, key: str) -> dict:
    summary = response.summary
    if isinstance(summary, dict):
        value = summary.get(key, {})
        return value if isinstance(value, dict) else {}
    value = getattr(summary, key, {})
    return value if isinstance(value, dict) else {}


def _info_table(subject: str, timestamp: datetime, investigation_id: str) -> Table:
    rows = [
        ["Kandidat", _escape(subject)],
        ["Undersøkelses-ID", _escape(investigation_id)],
        ["Tidspunkt", timestamp.strftime("%Y-%m-%d %H:%M")],
    ]
    table = Table(rows, colWidths=[4.5 * cm, 11.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), BRAND_BLUE),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _styled_table(rows: list[list[str]], col_widths: list[float], font_size: int = 9) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), font_size),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )
    for row_idx in range(1, len(rows)):
        if row_idx % 2 == 0:
            style.add("BACKGROUND", (0, row_idx), (-1, row_idx), LIGHT_ROW)
    table.setStyle(style)
    return table


def _result_block(result: SearchResult, body_style: ParagraphStyle, small_style: ParagraphStyle) -> Iterable:
    title = f"<b>{_escape(result.source)}</b> — {_escape(result.title)}"
    yield Paragraph(title, body_style)
    if result.description:
        yield Paragraph(_escape(result.description), body_style)
    if result.url:
        yield Paragraph(f'<font color="#1452E0">{_escape(result.url)}</font>', small_style)
    yield Spacer(1, 0.15 * cm)


def _category_label(key: str) -> str:
    labels = {
        "registry": "Register (Proff/Brreg)",
        "legal": "Lovdata",
        "web_search": "Nettsøk",
        "social_media": "Sosiale medier",
        "directory": "Kataloger",
        "marketplace": "Markedsplasser",
        "email": "E-post",
        "phone": "Telefon",
        "username_probe": "Brukernavn",
    }
    return labels.get(key, key.replace("_", " ").title())


def _escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
