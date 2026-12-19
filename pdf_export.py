"""SafeAI : export du plan de prévention en PDF (A4), prêt à imprimer et à signer."""
import io
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0B3A6E")
RED = colors.HexColor("#E30613")
QUAD_BG = {
    "À faire aujourd'hui": colors.HexColor("#FDECEC"),
    "À planifier vite": colors.HexColor("#FFF4D6"),
    "Routine": colors.HexColor("#EEF3FB"),
    "À évaluer": colors.HexColor("#F3F4F6"),
}
LOGO = Path(__file__).parent / "assets" / "logo.png"


def plan_pdf(site, plan, scores, brief: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Plan de prévention — {site.nom}", author="SafeAI")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=NAVY, fontSize=18, alignment=0, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=NAVY, fontSize=12, spaceBefore=8, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor("#4A5163"))
    cell = ParagraphStyle("c", parent=body, fontSize=8.5, leading=10.5)

    story = []
    if LOGO.exists():
        story.append(Image(str(LOGO), width=46 * mm, height=17 * mm, hAlign="LEFT"))
    story += [Paragraph(f"Plan de prévention — {site.nom}", h1),
              Paragraph(f"Établi le {date.today():%d/%m/%Y} · {site.region.capitalize()} · R+{site.nb_etages} · "
                        f"{site.effectif} ouvriers · {site.nb_sous_traitants} sous-traitants", small)]

    if scores:
        story.append(Paragraph("Risque estimé par zone (0 à 100)", h2))
        zt = Table([list(scores.keys()), [f"{v:.0f}" for v in scores.values()]], hAlign="LEFT")
        zt.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                ("ALIGN", (0, 1), (-1, 1), "CENTER")]))
        story.append(zt)

    story.append(Paragraph("Mesures, dans l'ordre : urgent et peu coûteux d'abord", h2))
    head = ["#", "Priorité", "Mesure", "Crit.", "Coût", "Responsable", "Fait"]
    rows = [head]
    styles = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
              ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D1DC"))]
    for i, (_, r) in enumerate(plan.iterrows(), 1):
        mesure = r["Mesure"] + (" <font color='#E30613'><b>[obligatoire]</b></font>" if r["Obligatoire"] else "")
        rows.append([str(i), Paragraph(r["Priorité"], cell), Paragraph(mesure, cell), str(r["Criticité"]),
                     r["Coût"], Paragraph(r["Responsable"], cell), ""])
        styles.append(("BACKGROUND", (1, i), (1, i), QUAD_BG.get(r["Priorité"], colors.white)))
    t = Table(rows, colWidths=[7 * mm, 27 * mm, 78 * mm, 11 * mm, 14 * mm, 31 * mm, 10 * mm], repeatRows=1)
    t.setStyle(TableStyle(styles))
    story.append(t)

    story.append(Paragraph("Briefing du matin", h2))
    for line in brief.splitlines():
        story.append(Paragraph(line or "&nbsp;", body))
    story += [Spacer(1, 10),
              Paragraph("Criticité = gravité × probabilité (1 à 16). Coûts : ordres de grandeur indicatifs. "
                        "Plan proposé par SafeAI, à valider par le responsable HSE.", small),
              Spacer(1, 14),
              Paragraph("Validé par (responsable HSE) : ______________________ &nbsp;&nbsp; Date : ____________", body)]
    doc.build(story)
    return buf.getvalue()
