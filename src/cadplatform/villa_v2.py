"""Three-volume villa. Drawings and the render share these sizes.

Ground bar, a lower side wing, and a stepped upper floor that cantilevers
south and stops short of the wing. Gross area is the three plates. It is
not the figure on the reference board. Not for construction.
"""

from __future__ import annotations

import json
from pathlib import Path

from cadplatform.dxfutil import Pen, audit, draw_titleblock, export_plots, new_doc

WALL = 200.0
# x0, y0, x1, y1 in millimetres.
MAIN = (0.0, 0.0, 16000.0, 12000.0)
WING = (16000.0, 3000.0, 23000.0, 12000.0)
UPPER = (-200.0, -2200.0, 11000.0, 7800.0)
CARPORT = (-6400.0, 2200.0, -200.0, 8200.0)

# Inner room rectangles. Area is the rectangle, before furniture.
ROOMS_GF = (
    ("LIVING", 200.0, 200.0, 9000.0, 7500.0),
    ("DINING", 9200.0, 200.0, 15800.0, 7500.0),
    ("STUDY", 200.0, 7700.0, 9000.0, 11800.0),
    ("STAIR HALL", 9200.0, 7700.0, 15800.0, 11800.0),
    ("GUEST WING", 16200.0, 3200.0, 22800.0, 11800.0),
)
ROOMS_FF = (
    ("BED 1", 200.0, 200.0, 5200.0, 4400.0),
    ("BED 2", 5600.0, 200.0, 10800.0, 4400.0),
    ("BATH", 200.0, 4800.0, 3800.0, 7600.0),
    ("HALL", 4000.0, 4800.0, 10800.0, 7600.0),
    ("BALCONY", 200.0, -2000.0, 10800.0, 0.0),
)

# mark, kind, width_m, height_m, where, swing note
OPENINGS = (
    ("D1", "door", 1.00, 2.40, "Living, south entry", "Inward, 90°"),
    ("D2", "door", 0.90, 2.10, "Living to dining", "Into dining"),
    ("D3", "door", 0.90, 2.10, "Living to study", "Into study"),
    ("D4", "door", 0.90, 2.10, "Hall to dining", "Into hall"),
    ("D5", "door", 0.90, 2.10, "Main to guest wing", "Into wing"),
    ("D6", "door", 0.80, 2.10, "Bed 1", "Into bed 1"),
    ("D7", "door", 0.80, 2.10, "Bed 2", "Into bed 2"),
    ("W1", "window", 5.00, 2.60, "Living south, mullions", "Sill 0.20"),
    ("W2", "window", 5.00, 2.40, "Dining south, mullions", "Sill 0.40"),
    ("W3", "window", 3.60, 2.20, "Bed 1 south, mullions", "Sill 0.40"),
    ("W6", "window", 4.00, 2.20, "Bed 2 south, mullions", "Sill 0.40"),
    ("W4", "window", 4.00, 2.20, "Stair hall east", "Sill 0.20"),
    ("W5", "window", 3.60, 1.80, "Guest wing east", "Sill 0.60"),
)


def _area(box) -> float:
    return round((box[2] - box[0]) * (box[3] - box[1]) / 1e6, 2)


def gross_areas() -> dict:
    plates = {"main_m2": _area(MAIN), "wing_m2": _area(WING), "upper_m2": _area(UPPER)}
    plates["gross_m2"] = round(sum(plates.values()), 2)
    plates["rooms_gf_m2"] = {name: _area(box) for name, *box in ROOMS_GF}
    plates["rooms_ff_m2"] = {name: _area(box) for name, *box in ROOMS_FF}
    return plates


def _save(doc, folder: Path, stem: str) -> None:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} {errors[:2]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)


def _poche(pen: Pen, x0, y0, x1, y1) -> None:
    pen.solid(x0, y0, x1, y1, "A-WALL")
    pen.rect(x0, y0, x1, y1, "A-WALL", 35)


def _room_label(pen: Pen, name, box) -> None:
    x0, y0, x1, y1 = box
    pen.text(name, (x0 + x1) / 2, (y0 + y1) / 2 + 180, h=220, align="mc")
    pen.text(f"{_area(box):.1f} m²", (x0 + x1) / 2, (y0 + y1) / 2 - 180, h=180, align="mc")


def _gf_walls(pen: Pen) -> None:
    # Outer poche with gaps at the entry and the two south windows.
    for box in (
        (0, 0, 1800, WALL),
        (2800, 0, 4000, WALL),
        (9000, 0, 10000, WALL),
        (15000, 0, 16000, WALL),
        (0, 11800, 16000, 12000),
        (0, 0, WALL, 12000),
        (15800, 0, 16000, 4000),
        (15800, 5200, 16000, 12000),
        (200, 7500, 3500, 7700),
        (4400, 7500, 9000, 7700),
        (9000, 200, 9200, 3000),
        (9000, 3900, 9200, 7500),
        (9200, 7500, 11000, 7700),
        (11900, 7500, 15800, 7700),
    ):
        _poche(pen, *box)
    # Wing, lower volume.
    for box in (
        (16000, 3000, 23000, 3200),
        (16000, 11800, 23000, 12000),
        (22800, 3200, 23000, 5000),
        (22800, 8600, 23000, 11800),
        (16000, 3200, 16200, 11800),
    ):
        _poche(pen, *box)
    # Glass lines in the window gaps.
    pen.line(4000, 100, 9000, 100, "A-GLAZ", 25)
    pen.line(10000, 100, 15000, 100, "A-GLAZ", 25)
    pen.line(22800, 5000, 22800, 8600, "A-GLAZ", 25)
    # Door swings. Hinge, then the open leaf, then the arc.
    pen.line(1800, 200, 1800, 1200, "A-DOOR", 25)
    pen.arc(1800, 200, 1000, 0, 90, "A-DOOR", 18)
    pen.line(9000, 3000, 9900, 3000, "A-DOOR", 25)
    pen.arc(9000, 3000, 900, 0, 90, "A-DOOR", 18)
    pen.line(3500, 7500, 3500, 8400, "A-DOOR", 25)
    pen.arc(3500, 7500, 900, 0, 90, "A-DOOR", 18)
    pen.line(11000, 7700, 11000, 8600, "A-DOOR", 25)
    pen.arc(11000, 7700, 900, 0, 90, "A-DOOR", 18)
    pen.line(16000, 4000, 16900, 4000, "A-DOOR", 25)
    pen.arc(16000, 4000, 900, 0, 90, "A-DOOR", 18)


def _plan_gf(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(
        msp, "V-101", "Ground floor", "1:100",
        project="VILLA V2", study_id="VV-02",
        subtitle="Three volumes. Wall poche and door swings. Not for construction.",
    )
    pen = Pen(msp, (40, 70), 100)
    _gf_walls(pen)
    for name, *box in ROOMS_GF:
        _room_label(pen, name, box)
    # Car, trees, pool, outside the plates.
    pen.rect(CARPORT[0], CARPORT[1], CARPORT[2], CARPORT[3], "A-SITE", 25)
    pen.rect(-5600, 4200, -1800, 6000, "A-SITE", 18)
    pen.circle(-3500, -500, 1200, "A-SITE", 18)
    pen.circle(4000, -5500, 1400, "A-SITE", 18)
    pen.rect(2000, -8200, 9000, -4500, "A-SITE", 25)
    pen.dim_h(0, 16000, 0, -1400)
    pen.dim_h(16000, 23000, 3000, -1400)
    pen.dim_v(0, 12000, 0, -1400)
    _save(doc, path.parent, path.stem)


def _plan_ff(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(
        msp, "V-102", "First floor", "1:100",
        project="VILLA V2", study_id="VV-02",
        subtitle="Two bedrooms, bath, hall and a south balcony. Not for construction.",
    )
    pen = Pen(msp, (40, 70), 100)
    x0, y0, x1, y1 = UPPER
    pen.rect(MAIN[0], MAIN[1], MAIN[2], MAIN[3], "A-WALL", 18)
    for box in (
        (x0, y0, 800, y0 + WALL),
        (4800, y0, 5600, y0 + WALL),
        (10000, y0, x1, y0 + WALL),
        (x0, y1 - WALL, x1, y1),
        (x0, y0, x0 + WALL, y1),
        (x1 - WALL, y0, x1, y1),
        (5200, 200, 5400, 2800),
        (5200, 3600, 5400, 4400),
        (200, 4400, 2200, 4600),
        (3000, 4400, 5200, 4600),
        (200, 4600, 400, 7600),
        (3600, 4800, 3800, 7600),
    ):
        _poche(pen, *box)
    pen.line(800, y0 + 100, 4800, y0 + 100, "A-GLAZ", 25)
    pen.line(5600, y0 + 100, 10000, y0 + 100, "A-GLAZ", 25)
    pen.line(2200, 4400, 2200, 5200, "A-DOOR", 25)
    pen.arc(2200, 4400, 800, 0, 90, "A-DOOR", 18)
    pen.line(5400, 2800, 6200, 2800, "A-DOOR", 25)
    pen.arc(5400, 2800, 800, 0, 90, "A-DOOR", 18)
    for name, *box in ROOMS_FF:
        _room_label(pen, name, box)
    pen.text("cantilever 2.2 m", (x0 + x1) / 2, y0 - 500, h=220, align="mc")
    pen.dim_h(x0, x1, y0, -1200)
    pen.dim_v(y0, y1, x0, -1200)
    _save(doc, path.parent, path.stem)


def _elevation(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(
        msp, "V-201", "South elevation", "1:100",
        project="VILLA V2", study_id="VV-02",
        subtitle="Main bar, stepped upper floor, lower wing. Not for construction.",
    )
    pen = Pen(msp, (50, 80), 100)
    pen.hatch_ansi(0, 0, 16000, 3200, scale=8)
    pen.rect(0, 0, 16000, 3200, "A-WALL", 50)
    pen.hatch_ansi(-200, 3200, 11000, 6600, scale=8)
    pen.rect(-200, 3200, 11000, 6600, "A-WALL", 50)
    pen.rect(-1100, 6400, 11900, 6700, "A-ROOF", 35)
    pen.rect(16000, 0, 23000, 2900, "A-WALL", 35)
    pen.rect(4000, 200, 9000, 2800, "A-GLAZ", 25)
    pen.rect(10000, 400, 15000, 2800, "A-GLAZ", 25)
    pen.rect(400, 3600, 6800, 6000, "A-GLAZ", 25)
    pen.rect(19000, 600, 22600, 2400, "A-GLAZ", 25)
    pen.rect(CARPORT[0], 2550, CARPORT[2], 2700, "A-ROOF", 25)
    pen.rect(-5200, 400, -1600, 1400, "A-SITE", 25)
    pen.circle(-9000, 2200, 1400, "A-SITE", 18)
    pen.line(-9000, 0, -9000, 1000, "A-SITE", 25)
    pen.line(12500, 0, 12500, 1750, "A-ANNO", 35)
    pen.line(12340, 1100, 12660, 1100, "A-ANNO", 25)
    pen.circle(12500, 1600, 180, "A-ANNO", 18)
    for z, label in ((0, "0.00"), (3200, "3.20"), (6600, "6.60"), (2900, "2.90 wing")):
        pen.text(label, 23600, z, h=200, align="ml")
    _save(doc, path.parent, path.stem)


def _section(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(
        msp, "V-301", "Section", "1:100",
        project="VILLA V2", study_id="VV-02",
        subtitle="Looking west. Upper floor steps back from the north. Not for construction.",
    )
    pen = Pen(msp, (60, 80), 100)
    pen.hatch_ansi(0, 0, 12000, 3200, scale=8)
    pen.rect(0, 0, 12000, 3200, "A-WALL", 35)
    pen.hatch_ansi(-2200, 3000, 7800, 6600, scale=8)
    pen.rect(-2200, 3000, 7800, 6600, "A-WALL", 35)
    pen.rect(-3100, 6400, 8700, 6700, "A-ROOF", 35)
    for z, label in ((0, "0.00"), (3200, "3.20"), (6600, "6.60")):
        pen.line(-4000, z, 14000, z, "A-SECT", 18)
        pen.text(label, 14200, z, h=220, align="ml")
    _save(doc, path.parent, path.stem)


def _schedule(path: Path) -> None:
    doc = new_doc(100, 100)
    msp = doc.modelspace()
    draw_titleblock(
        msp, "V-401", "Door and window schedule", "NTS",
        project="VILLA V2", study_id="VV-02",
        subtitle="Marks match the plan. Sizes are the modelled openings. Not for construction.",
    )
    pen = Pen(msp, (40, 160), 100)
    headers = ("Mark", "Kind", "Width m", "Height m", "Where")
    xs = (0, 1800, 4000, 6500, 9500)
    for x, header in zip(xs, headers):
        pen.text(header, x, 0, h=280, align="ml")
    pen.line(0, -200, 18000, -200, "A-ANNO", 35)
    y = -700
    for mark, kind, width, height, where, _swing in OPENINGS:
        values = (mark, kind, f"{width:.2f}", f"{height:.2f}", where)
        for x, value in zip(xs, values):
            pen.text(value, x, y, h=240, align="ml")
        y -= 550
    _save(doc, path.parent, path.stem)


def write(folder: Path) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    _plan_gf(folder / "V-101")
    _plan_ff(folder / "V-102")
    _elevation(folder / "V-201")
    _section(folder / "V-301")
    _schedule(folder / "V-401")
    facts = gross_areas()
    facts["notes"] = [
        "Three plates: main bar, lower guest wing, stepped upper floor.",
        "The upper floor cantilevers 2.2 m south and stops at x = 11.0 m, short of the wing.",
        "The wing roof is at 2.90 m. The main wall head is 3.20 m. The upper roof is 6.60 m.",
        "Room areas are the inner rectangles on the plan, not the gross plates.",
        "The carport and the pool are outside the plates and are not in the gross area.",
        "Door swings are drawn at 90 degrees. They are not a hardware specification.",
        "Not for construction. No survey, no client, no permit.",
    ]
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts
