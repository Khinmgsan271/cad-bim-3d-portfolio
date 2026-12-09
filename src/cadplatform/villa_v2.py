"""A rebuilt two-storey villa. Drawings and the render share these sizes.

Gross floor area is the two plates. It is not the 420 m² figure on the
reference board. Walls are 200 mm. Not for construction.
"""

from __future__ import annotations

import json
from pathlib import Path

from ezdxf.enums import TextEntityAlignment

from cadplatform.dxfutil import Pen, audit, draw_titleblock, export_plots, new_doc

# Millimetres.
GF = (0.0, 0.0, 16500.0, 12000.0)  # x0 y0 x1 y1
FF = (0.0, -1800.0, 16500.0, 12000.0)  # cantilever 1.8 m to the south
GF_H = 3200.0
FF_Z0 = 3000.0
FF_Z1 = 3200.0
FF_H = 6400.0
ROOF_Z0 = 6400.0
ROOF_Z1 = 6650.0
OVER = 900.0
WALL = 200.0
CARPORT = (-6200.0, 2500.0, -400.0, 8500.0)
CARPORT_Z = 2700.0


def gross_areas() -> dict:
    gf = (GF[2] - GF[0]) * (GF[3] - GF[1]) / 1e6
    ff = (FF[2] - FF[0]) * (FF[3] - FF[1]) / 1e6
    return {"gf_m2": round(gf, 1), "ff_m2": round(ff, 1), "gross_m2": round(gf + ff, 1)}


def _save(doc, folder: Path, stem: str) -> None:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} {errors[:2]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)


def _plan(path: Path, plate, title, storey: str) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(msp, "V-101" if storey == "GF" else "V-102", title, "1:100", project="VILLA V2", study_id="VV-01", subtitle="Rebuilt massing. Not for construction.")
    pen = Pen(msp, (40, 70), 100)
    x0, y0, x1, y1 = plate
    pen.solid(x0, y0, x1, y0 + WALL)
    pen.solid(x0, y1 - WALL, x1, y1)
    pen.solid(x0, y0, x0 + WALL, y1)
    pen.solid(x1 - WALL, y0, x1, y1)
    # Furniture blocks, same positions as the render, in millimetres.
    if storey == "GF":
        pen.rect(2500, 2800, 5200, 4000, "A-FURN", 25)  # sofa
        pen.rect(1800, 4500, 2800, 5600, "A-FURN", 18)  # armchair
        pen.rect(3000, 4800, 4600, 6000, "A-FURN", 18)  # coffee table
        pen.rect(10500, 2500, 14500, 4200, "A-FURN", 25)  # dining
        pen.rect(CARPORT[0] + 800, CARPORT[1] + 1500, CARPORT[0] + 4800, CARPORT[1] + 3200, "A-SITE", 18)
        pen.circle(-2500, 2000, 900, "A-SITE", 18)
        pen.circle(4000, -5500, 1100, "A-SITE", 18)
    else:
        pen.rect(3000, 4000, 6200, 6200, "A-FURN", 25)  # bed
    pen.dim_h(x0, x1, y0, -800)
    pen.dim_v(y0, y1, x0, -800)
    pen.text(title, x0, y1 + 400, h=280, align="ml")
    _save(doc, path.parent, path.stem)


def _elevation(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(msp, "V-201", "South elevation", "1:100", project="VILLA V2", study_id="VV-01", subtitle="Cantilever and carport. Not for construction.")
    pen = Pen(msp, (50, 80), 100)
    # GF wall and FF cantilever (deeper in plan, same width on this face).
    pen.hatch_ansi(0, 0, 16500, GF_H, scale=8)
    pen.rect(0, 0, 16500, GF_H, "A-WALL", 50)
    pen.hatch_ansi(0, FF_Z1, 16500, FF_H, scale=8)
    pen.rect(0, FF_Z1, 16500, FF_H, "A-WALL", 50)
    pen.rect(-OVER, ROOF_Z0, 16500 + OVER, ROOF_Z1, "A-ROOF", 35)
    # Glazing.
    pen.rect(1500, 200, 9000, 2800, "A-GLAZ", 25)
    pen.rect(1500, 3600, 9000, 6000, "A-GLAZ", 25)
    pen.rect(CARPORT[0], CARPORT_Z - 150, CARPORT[2], CARPORT_Z, "A-ROOF", 25)
    # Tree and a person, drawn, not a photo.
    pen.circle(-1800, 2800, 1600, "A-SITE", 18)
    pen.line(-1800, 0, -1800, 1400, "A-SITE", 25)
    pen.line(11000, 0, 11000, 1700, "A-ANNO", 35)
    pen.line(10840, 1100, 11160, 1100, "A-ANNO", 25)
    pen.dim_v(0, ROOF_Z1, 16500, 1200)
    _save(doc, path.parent, path.stem)


def _section(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(msp, "V-301", "Section", "1:100", project="VILLA V2", study_id="VV-01", subtitle="Looking west. Not for construction.")
    pen = Pen(msp, (60, 80), 100)
    pen.hatch_ansi(-1800, 0, 12000, ROOF_Z1, scale=8)
    pen.rect(0, 0, 12000, GF_H, "A-WALL", 35)
    pen.rect(-1800, FF_Z0, 12000, FF_H, "A-WALL", 35)
    pen.rect(-1800 - OVER, ROOF_Z0, 12000 + OVER, ROOF_Z1, "A-ROOF", 35)
    for z, label in ((0, "0.00"), (FF_Z1, "3.20"), (ROOF_Z1, "6.65")):
        pen.line(-3000, z, 14000, z, "A-SECT", 18)
        pen.text(label, 14200, z, h=220, align="ml")
    _save(doc, path.parent, path.stem)


def write(folder: Path) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    _plan(folder / "V-101", GF, "Ground floor", "GF")
    _plan(folder / "V-102", FF, "First floor, cantilever south", "FF")
    _elevation(folder / "V-201")
    _section(folder / "V-301")
    facts = gross_areas()
    facts["notes"] = [
        "Gross plates, before wall thickness.",
        "Upper floor cantilevers 1.8 m south.",
        "Roof overhangs the upper plate by 0.9 m.",
        "Carport is outside the plates and is not in the gross floor area.",
        "Not for construction.",
    ]
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts
