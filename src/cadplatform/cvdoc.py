"""One-page study CV. No employer, licence or institution is invented."""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def write_cv(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 22 * mm
    c.setFont("Times-Bold", 18)
    c.drawString(18 * mm, y, "Khin Mg San")
    y -= 7 * mm
    c.setFont("Times-Roman", 11)
    c.drawString(18 * mm, y, "Civil engineering student, Bangkok")
    y -= 6 * mm
    c.setFont("Times-Italic", 10)
    c.drawString(18 * mm, y, "Independent CAD / BIM studies. No professional licence is claimed.")
    y -= 10 * mm
    c.setFont("Times-Bold", 12)
    c.drawString(18 * mm, y, "Portfolio")
    y -= 6 * mm
    c.setFont("Times-Roman", 10)
    for line in (
        "https://khinmgsan271.github.io/cad-bim-3d-portfolio/",
        "https://github.com/Khinmgsan271/cad-bim-3d-portfolio",
        "https://github.com/Khinmgsan271",
    ):
        c.drawString(18 * mm, y, line)
        y -= 5 * mm
    y -= 4 * mm
    c.setFont("Times-Bold", 12)
    c.drawString(18 * mm, y, "Studies in this portfolio")
    y -= 6 * mm
    c.setFont("Times-Roman", 10)
    studies = [
        "Lantern Court House — architectural drawing set (DXF, PDF, SVG), true-scale model.",
        "Vector PDF to DXF — Python converter with a measured round-trip test.",
        "Federated BIM — three IFC4 files, quantities, and a clash list.",
        "Kite S1 — parametric phone, STEP assembly and renders of that model.",
    ]
    for line in studies:
        c.drawString(18 * mm, y, "•  " + line)
        y -= 6 * mm
    y -= 3 * mm
    c.setFont("Times-Bold", 12)
    c.drawString(18 * mm, y, "Tools used on the published work")
    y -= 6 * mm
    c.setFont("Times-Roman", 10)
    c.drawString(18 * mm, y, "Python, ezdxf, ReportLab, pdfminer.six, Matplotlib.")
    y -= 10 * mm
    c.setFont("Times-Bold", 12)
    c.drawString(18 * mm, y, "Education")
    y -= 6 * mm
    c.setFont("Times-Roman", 10)
    for line in (
        "Civil engineering student, Bangkok.",
        "School name, dates and grades are not printed here.",
    ):
        c.drawString(18 * mm, y, line)
        y -= 5 * mm
    y -= 8 * mm
    c.setFont("Times-Italic", 9)
    c.drawString(18 * mm, y, "This CV lists only the independent studies in the public repository.")
    c.showPage()
    c.save()
