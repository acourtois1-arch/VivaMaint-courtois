"""Generation a la demande d'une fiche de verification interne.

La validation de la competence du verificateur, la suffisance des essais
et les obligations applicables restent de la responsabilite de l'employeur.
"""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from .vgp_checklists import TEMPLATES


def generate_internal_vgp_report(control):
    if control.kind != control.Kind.VGP:
        raise ValueError("Le rapport structure concerne les VGP.")
    equip = control.equipment
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=16*mm,
                            leftMargin=16*mm, topMargin=17*mm, bottomMargin=17*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CourtoisTitle", parent=styles["Heading1"],
                              alignment=TA_CENTER, textColor=colors.HexColor("#082D57")))
    styles.add(ParagraphStyle(name="CourtoisSmall", parent=styles["Normal"], fontSize=8, leading=11))
    styles.add(ParagraphStyle(name="CourtoisCell", parent=styles["Normal"], fontSize=8, leading=11))
    esc = lambda v: escape(str(v or ""))
    story = [
        Paragraph("COURTOIS TERRAIN - GMAO", styles["CourtoisTitle"]),
        Paragraph("Fiche de verification interne - VGP", styles["Heading2"]),
        Paragraph("Document de suivi interne : la validite reglementaire depend des textes applicables, "
                  "des examens realises et de la competence du verificateur.", styles["CourtoisSmall"]),
        Spacer(1, 5*mm),
        Paragraph("Materiel : %s - %s" % (esc(equip.code), esc(equip.designation)), styles["Normal"]),
        Paragraph("N° serie : %s | Immatriculation : %s" %
                  (esc(equip.serial_number), esc(equip.registration_plate)), styles["Normal"]),
        Paragraph("Date : %s | Prochaine echeance : %s" %
                  (control.performed_on.strftime("%d/%m/%Y"),
                   control.next_due_on.strftime("%d/%m/%Y") if control.next_due_on else "non definie"),
                  styles["Normal"]),
        Paragraph("Verificateur : %s | Rapport : %s" %
                  (esc(control.inspector), esc(control.report_reference)), styles["Normal"]),
        Paragraph("Resultat declare : %s" % esc(control.get_result_display()), styles["Normal"]),
        Spacer(1, 5*mm),
    ]
    template = TEMPLATES.get(control.template_code)
    if template:
        story.append(Paragraph(esc(template["title"]), styles["Heading3"]))
        dual = bool(template.get("dual_state"))
        headers = ["Point controle", "Etat", "Essai", "Observation"] if dual else [
            "Point controle", "Etat", "Observation"]
        rows = [[Paragraph(esc(label), styles["CourtoisCell"]) for label in headers]]
        previous_group = None
        group_rows = []
        for point in template["items"]:
            code, label = point[0], point[1]
            group = point[2] if len(point) > 2 else None
            if group and group != previous_group:
                group_rows.append(len(rows))
                rows.append([Paragraph(esc(group), styles["CourtoisCell"])] +
                            [""] * (len(headers) - 1))
            previous_group = group
            result = control.checklist.get(code, {})
            cells = [Paragraph(esc(label), styles["CourtoisCell"]),
                     Paragraph(esc(result.get("state", "NV")), styles["CourtoisCell"])]
            if dual:
                cells.append(Paragraph(esc(result.get("test_state", "NV")), styles["CourtoisCell"]))
            cells.append(Paragraph(esc(result.get("note", "")), styles["CourtoisCell"]))
            rows.append(cells)
        widths = [82*mm, 16*mm, 16*mm, 62*mm] if dual else [93*mm, 17*mm, 66*mm]
        table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0),(-1,0), colors.HexColor("#E5F1FC")),
            ("VALIGN", (0,0),(-1,-1), "TOP"),
            ("GRID", (0,0),(-1,-1), 0.3, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING",(0,0),(-1,-1),5),
            ("RIGHTPADDING",(0,0),(-1,-1),5),
            ("TOPPADDING",(0,0),(-1,-1),5),
            ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ]))
        if group_rows:
            table.setStyle(TableStyle([
                ("SPAN", (0, idx), (-1, idx)) for idx in group_rows
            ] + [
                ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#EAF0F5"))
                for idx in group_rows
            ]))
        story.append(table)
        anomalies = []
        for point in template["items"]:
            key, label = point[0], point[1]
            values = control.checklist.get(key, {})
            if values.get("state") in {"NS", "NV"} or values.get("test_state") in {"NS", "NV"}:
                anomalies.append((label, values))
        if anomalies:
            story.append(Spacer(1, 5*mm))
            story.append(Paragraph("Anomalies et points non verifies", styles["Heading3"]))
            for index, (label, values) in enumerate(anomalies, 1):
                description = "%s. %s — Etat : %s" % (
                    index, esc(label), esc(values.get("state", "NV")))
                if dual:
                    description += " | Essai : %s" % esc(values.get("test_state", "NV"))
                if values.get("note"):
                    description += " | Observation : %s" % esc(values["note"])
                story.append(Paragraph(description, styles["CourtoisSmall"]))
        story.append(Spacer(1, 5*mm))
        story.append(Paragraph("S = satisfaisant | NS = non satisfaisant | SO = sans objet | "
                               "NV = non verifie | NA = non applicable", styles["CourtoisSmall"]))
    else:
        story.append(Paragraph("Aucune grille detaillee renseignee.", styles["Normal"]))
    if control.notes:
        story.extend([Spacer(1, 5*mm), Paragraph("Observations generales :", styles["Heading3"]),
                      Paragraph(esc(control.notes).replace("\n", "<br/>"), styles["Normal"])])
    story.extend([Spacer(1, 8*mm),
                  Paragraph("Verifier les points marques NV ou NS avant d'etablir une conclusion "
                            "et les eventuelles mesures de restriction d'utilisation.",
                            styles["CourtoisSmall"])])
    doc.build(story)
    buffer.seek(0)
    return buffer
