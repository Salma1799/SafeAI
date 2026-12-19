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
LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


def plan_pdf(site, plan, scores, brief: str, du_jour=None, validation=None) -> bytes:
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

    du_jour = list(du_jour or [])
    if du_jour:
        by = plan.set_index("Code")
        story.append(Paragraph(f"Plan du jour : {len(du_jour)} mesures sur {len(plan)} possibles", h2))
        jt = [["#", "Mesure du jour", "Risque évité", "Type", "Responsable"]]
        for i, c in enumerate(du_jour, 1):
            r = by.loc[c]
            jt.append([str(i), Paragraph(r["Mesure"] + f"<br/><font size=7 color='#4A5163'>Parce que : {r['Origine']}</font>", cell),
                       Paragraph(r["Risque"], cell), Paragraph(r["Type"], cell), Paragraph(r["Responsable"], cell)])
        t0 = Table(jt, colWidths=[7 * mm, 86 * mm, 36 * mm, 15 * mm, 34 * mm], repeatRows=1)
        t0.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), RED), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D1DC"))]))
        story.append(t0)

    story.append(Paragraph("Toutes les mesures possibles, dans l'ordre : urgent et peu coûteux d'abord", h2))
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
              Spacer(1, 14)]
    if validation:
        story.append(Paragraph(f"<b>Plan du jour validé</b> par {validation['par']} le "
                               f"{validation['a'][:16].replace('T', ' à ')}"
                               + (f" · « {validation['commentaire']} »" if validation.get("commentaire") else ""), body))
    else:
        story.append(Paragraph("Validé par (responsable HSE) : ______________________ &nbsp;&nbsp; "
                               "Date : ____________", body))
    doc.build(story)
    return buf.getvalue()


def report_pdf(rep: dict) -> bytes:
    """Rapport de prévention : ce qui a été fait avant l'accident (pilote, assureurs, label Salama II)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Rapport de prévention — {rep['chantier']}", author="SafeAI")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=NAVY, fontSize=18, alignment=0, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=NAVY, fontSize=12, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor("#4A5163"))
    story = []
    if LOGO.exists():
        story.append(Image(str(LOGO), width=46 * mm, height=17 * mm, hAlign="LEFT"))
    story += [Paragraph(f"Rapport de prévention — {rep['chantier']}", h1),
              Paragraph(f"Édité le {date.today():%d/%m/%Y} · données du PC du chantier (hors ligne)", small)]
    p, pr, pa, b, t = rep["plan"], rep["protections"], rep["presque_accidents"], rep["briefings"], rep["temps_hse"]
    kpi = [["Indicateur", "Valeur"],
           ["Mesures possibles → plan du jour", f"{p['possibles']} → {p['du_jour']} (référentiel : {p['referentiel']})"],
           ["Mesures du jour faites", f"{p['faites_du_jour']} / {p['du_jour']}"],
           ["Plan du jour validé par le HSE", "Oui" if p["valide"] else "Non"],
           ["Protections constatées manquantes / corrigées", f"{pr['constatees']} / {pr['corrigees']}"],
           ["Presque-accidents signalés / traités", f"{pa['total']} / {pa['traites']}"],
           ["Délai moyen de traitement", f"{pa['delai_moyen_h']} h" if pa["delai_moyen_h"] is not None else "—"],
           ["Jours avec briefing du matin", str(b["jours"])],
           ["Constats vérifiés par le chef / fausses détections",
            f"{rep['constats']['verifies']} / {rep['constats']['fausses_alertes']}"],
           ["Questions de vérification justes", f"{rep['quiz']['justes']} / {rep['quiz']['reponses']}"],
           ["Temps HSE gagné (hypothèse)", f"≈ {t['plans'] * t['minutes_par_plan']} min "
                                           f"({t['minutes_par_plan']} min par plan, à mesurer)"]]
    tb = Table(kpi, colWidths=[95 * mm, 83 * mm])
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTSIZE", (0, 0), (-1, -1), 9), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D1DC")),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")])]))
    story += [Paragraph("Indicateurs mesurés avant l'accident", h2), tb]
    story.append(Paragraph("Journal (dernières actions)", h2))
    jr = [["Date", "Qui", "Action", "Détail"]] + [
        [j["a"][:16].replace("T", " "), j["acteur"], j["action"].replace("_", " "), Paragraph(j["detail"] or "", small)]
        for j in rep["journal"][:20]]
    tj = Table(jr, colWidths=[30 * mm, 36 * mm, 44 * mm, 68 * mm], repeatRows=1)
    tj.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D1DC"))]))
    story += [tj, Spacer(1, 10),
              Paragraph("SafeAI propose, le responsable HSE décide. Aucune image n'est conservée : seuls les comptages "
                        "et les décisions sont enregistrés. Le temps gagné est une hypothèse, mesurée pendant le pilote.",
                        small)]
    doc.build(story)
    return buf.getvalue()
