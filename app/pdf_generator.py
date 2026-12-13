"""PDF report renderer for BuenChi Spanish BaZi readings."""

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.bazi_engine import BaZiChart


def render_bazi_pdf(
    chart: BaZiChart, interpretation: str, customer_name: str = "Cliente BuenChi"
) -> bytes:
    """Render a branded Spanish BaZi PDF report into memory and return PDF bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=48,
        leftMargin=48,
        topMargin=48,
        bottomMargin=48,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BuenChiTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#8F4F3F"),
        spaceAfter=8,
    )
    sub_style = ParagraphStyle(
        "BuenChiSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#685F57"),
        spaceAfter=16,
    )
    body_style = ParagraphStyle(
        "BuenChiBody",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        spaceAfter=8,
    )

    story = [
        Paragraph("BuenChi · Mapa Energético BaZi", title_style),
        Paragraph(
            f"Preparado para: <b>{customer_name}</b> | Ciudad: {chart.city_resolved} | "
            f"Hora Solar Real: {chart.true_solar_datetime}",
            sub_style,
        ),
    ]

    hour_text = "No proporcionada" if chart.hour_pillar is None else chart.hour_pillar.gan_zhi
    table_data = [
        ["Pilar", "Año", "Mes", "Día (Maestro)", "Hora"],
        [
            "Tronco / Rama",
            chart.year_pillar.gan_zhi,
            chart.month_pillar.gan_zhi,
            chart.day_pillar.gan_zhi,
            hour_text,
        ],
        [
            "Elementos",
            chart.year_pillar.wu_xing,
            chart.month_pillar.wu_xing,
            chart.day_pillar.wu_xing,
            "-" if chart.hour_pillar is None else chart.hour_pillar.wu_xing,
        ],
    ]
    table = Table(table_data, colWidths=[100, 95, 95, 105, 95])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2ECE5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F1B18")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD2")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 16))
    story.append(
        Paragraph(
            f"<b>Elemento Maestro:</b> {chart.day_master_element} &nbsp;|&nbsp; "
            f"<b>Elemento a Fortalecer:</b> {chart.weakest_element}<br/>"
            f"<b>Cristal Sugerido:</b> {chart.recommended_crystal}",
            body_style,
        )
    )
    story.append(Spacer(1, 12))

    for block in interpretation.split("\n\n"):
        clean = block.strip().replace("\n", "<br/>")
        if clean:
            story.append(Paragraph(clean, body_style))

    doc.build(story)
    return buf.getvalue()
